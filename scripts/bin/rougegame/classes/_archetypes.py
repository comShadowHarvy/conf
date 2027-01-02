"""Composable Ability & Passive Builders for ROUGE Class Plugins.

Prefixed with `_` so `load_all_classes()` treats this as a shared helper module
rather than a class plugin file. Every builder produces an authentic, closure-bound
ability handler with distinct scaling, visual FX, tactical tags, and combat logs.
"""

from __future__ import annotations

import random
from typing import Callable, List, Optional, Tuple

from ..models import AbilitySpec, Actor, ClassSpec, GameState, RGB
from . import (
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    teleport_actor_random,
    visible_enemies,
)


# --- Offensive Single-Target Abilities ---------------------------------------

def make_strike(
    key: str,
    name: str,
    mp: int,
    cd: int,
    desc: str,
    color: RGB,
    *,
    rng_tiles: int = 4,
    stat: str = "atk",            # "atk", "spell_pwr", "defense", "gold", "minions"
    mult: float = 2.4,
    flat: int = 12,
    ignore_def: bool = False,
    lifesteal: float = 0.0,
    stun: int = 0,
    shred_def: int = 0,
    execute_mult: float = 0.0,    # If >0, boosts mult when target <= 50% HP or Boss/Elite
    gold_bonus: int = 0,
    reduce_cds: bool = False,
    glyph: str = "!",
    verb: str = "strikes",
) -> AbilitySpec:
    def _handler(gs: GameState, _actor: Actor) -> bool:
        tgt = nearest_visible_enemy(gs, rng_tiles)
        if tgt is None:
            return False
        st = gs.total_stats()
        eff_mult = mult
        if execute_mult > 0.0 and (tgt.hp <= tgt.max_hp // 2 or tgt.tier in ("elite", "miniboss", "boss", "major_boss")):
            eff_mult = execute_mult
        if stat == "gold":
            base_v = st["atk"] + min(180, gs.gold // 10)
            dmg = int(base_v * eff_mult) + flat
        elif stat == "minions":
            n_m = len([m for m in gs.minions if m.alive])
            dmg = int(st["spell_pwr"] * eff_mult) + flat + n_m * 14
        else:
            dmg = int(st[stat] * eff_mult) + flat
        if shred_def > 0:
            tgt.defense = max(0, tgt.defense - shred_def)
        dealt = deal_ability_damage(gs, tgt, dmg, color=color, glyph=glyph, lifesteal_ratio=lifesteal, ignore_def=ignore_def)
        if stun > 0:
            tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), stun)
        if gold_bonus > 0:
            gs.gold += gold_bonus
        if reduce_cds:
            for k in list(gs.player.cooldowns.keys()):
                if k != key and gs.player.cooldowns[k] > 0:
                    gs.player.cooldowns[k] -= 1
        extras: List[str] = []
        if ignore_def:
            extras.append("true")
        if stun:
            extras.append(f"{stun}t stun")
        if shred_def:
            extras.append(f"-{shred_def} DEF")
        if lifesteal > 0:
            extras.append(f"{int(lifesteal * 100)}% drain")
        if gold_bonus:
            extras.append(f"+{gold_bonus}g")
        note = f" ({', '.join(extras)})" if extras else ""
        gs.add_log(f"{name} {verb} {tgt.name} for {dealt} dmg{note}!", color)
        return True

    return AbilitySpec(key, name, mp, cd, desc, "damage", _handler)


# --- Offensive AOE Abilities -------------------------------------------------

def make_aoe(
    key: str,
    name: str,
    mp: int,
    cd: int,
    desc: str,
    color: RGB,
    *,
    mode: str = "self_rad",       # "self_rad", "target_rad", "visible"
    radius: int = 3,
    rng_tiles: int = 10,
    max_targets: int = 99,
    stat: str = "spell_pwr",      # "atk", "spell_pwr", "defense", "minions"
    mult: float = 1.9,
    flat: int = 18,
    ignore_def: bool = False,
    lifesteal: float = 0.0,
    stun: int = 0,
    shred_def: int = 0,
    zero_def: bool = False,
    self_heal_pct: float = 0.0,
    self_shield: int = 0,
    glyph: str = "#",
    verb: str = "blasts",
) -> AbilitySpec:
    def _handler(gs: GameState, _actor: Actor) -> bool:
        if mode == "self_rad":
            hits = enemies_in_radius(gs, gs.player.pos, radius)
        elif mode == "target_rad":
            tgt = nearest_visible_enemy(gs, rng_tiles)
            if tgt is None:
                return False
            hits = enemies_in_radius(gs, tgt.pos, radius)
        else:
            hits = visible_enemies(gs, rng_tiles)
        if not hits:
            return False
        hits = hits[:max_targets]
        st = gs.total_stats()
        if stat == "minions":
            n_m = len([m for m in gs.minions if m.alive])
            dmg = int(st["spell_pwr"] * mult) + flat + n_m * 10
        else:
            dmg = int(st[stat] * mult) + flat
        for e in hits:
            if zero_def:
                e.defense = 0
            elif shred_def > 0:
                e.defense = max(0, e.defense - shred_def)
            deal_ability_damage(gs, e, dmg, color=color, glyph=glyph, lifesteal_ratio=lifesteal, ignore_def=ignore_def)
            if stun > 0:
                e.buffs["stun"] = max(e.buffs.get("stun", 0), stun)
        if self_heal_pct > 0:
            heal_actor(gs, gs.player, int(gs.player.max_hp * self_heal_pct), color)
        if self_shield > 0:
            gs.player.buffs["shield"] = max(gs.player.buffs.get("shield", 0), self_shield)
        extras: List[str] = []
        if stun:
            extras.append(f"{stun}t stun")
        if zero_def:
            extras.append("0 DEF")
        elif shred_def:
            extras.append(f"-{shred_def} DEF")
        if lifesteal:
            extras.append(f"{int(lifesteal * 100)}% drain")
        note = f" ({', '.join(extras)})" if extras else ""
        gs.add_log(f"{name} {verb} {len(hits)} foe(s) for {dmg} dmg{note}!", color)
        return True

    return AbilitySpec(key, name, mp, cd, desc, "aoe", _handler)


# --- Summon Abilities --------------------------------------------------------

def make_summon(
    key: str,
    name: str,
    mp: int,
    cd: int,
    desc: str,
    color: RGB,
    *,
    minion_name: str,
    glyph: str,
    count: int = 1,
    hp: int = 55,
    atk: int = 15,
    defense: int = 4,
    attack_range: int = 1,
    ai_role: str = "melee",       # melee, tank, ranged, fast, healer, bomber
    ttl: Optional[int] = None,
    scale_stat: str = "spell_pwr",
    grant_stealth: int = 0,
    grant_surge: int = 0,
    heal_minions_pct: float = 0.0,
) -> AbilitySpec:
    def _handler(gs: GameState, _actor: Actor) -> bool:
        st = gs.total_stats()
        sc = st.get(scale_stat, 0)
        n = 0
        for _ in range(count):
            m = spawn_minion(
                gs,
                minion_name,
                glyph,
                color,
                hp=hp + int(sc * (2.0 if ai_role == "tank" else 1.0)),
                atk=atk + sc // 2,
                defense=defense,
                attack_range=attack_range,
                ai_role=ai_role,
                ttl=ttl,
            )
            if m is not None:
                n += 1
        if n == 0 and grant_stealth <= 0 and grant_surge <= 0:
            return False
        if grant_stealth > 0:
            gs.player.buffs["stealth"] = max(gs.player.buffs.get("stealth", 0), grant_stealth)
        if grant_surge > 0:
            gs.player.buffs["surge"] = max(gs.player.buffs.get("surge", 0), grant_surge)
        if heal_minions_pct > 0:
            for m in gs.minions:
                if m.alive:
                    heal_actor(gs, m, int(m.max_hp * heal_minions_pct), color)
        gs.add_log(f"{name}! Summoned {n} {minion_name}(s)!", color)
        return True

    return AbilitySpec(key, name, mp, cd, desc, "summon", _handler)


# --- Heal / Buff / Blink Abilities ------------------------------------------

def make_buff_or_heal(
    key: str,
    name: str,
    mp: int,
    cd: int,
    desc: str,
    color: RGB,
    *,
    ai_tag: str = "buff",         # "heal", "buff", "blink"
    heal_pct: float = 0.0,
    full_restore: bool = False,
    mp_gain: int = 0,
    rage: int = 0,
    shield: int = 0,
    stealth: int = 0,
    mutagen: int = 0,
    surge: int = 0,
    heal_minions_pct: float = 0.0,
    blink_range: Optional[Tuple[int, int]] = None,
    landing_dmg: int = 0,
    landing_stun: int = 0,
    gold_gain: int = 0,
) -> AbilitySpec:
    def _handler(gs: GameState, _actor: Actor) -> bool:
        if blink_range is not None:
            if not teleport_actor_random(gs, gs.player, blink_range[0], blink_range[1]):
                return False
            if landing_dmg > 0 or landing_stun > 0:
                foes = enemies_in_radius(gs, gs.player.pos, 2)
                for e in foes:
                    if landing_dmg > 0:
                        deal_ability_damage(gs, e, landing_dmg + gs.total_stats()["spell_pwr"], color=color, glyph="*")
                    if landing_stun > 0:
                        e.buffs["stun"] = max(e.buffs.get("stun", 0), landing_stun)
        if full_restore:
            gs.player.hp = gs.player.max_hp
            gs.player.mp = gs.player.max_mp
            gs.add_flash(gs.player.x, gs.player.y, color, "+", 4)
        elif heal_pct > 0:
            heal_actor(gs, gs.player, int(gs.player.max_hp * heal_pct), color)
        if mp_gain > 0:
            gs.player.mp = min(gs.player.max_mp, gs.player.mp + mp_gain)
        for bname, dur in (("rage", rage), ("shield", shield), ("stealth", stealth), ("mutagen", mutagen), ("surge", surge)):
            if dur > 0:
                gs.player.buffs[bname] = max(gs.player.buffs.get(bname, 0), dur)
        if heal_minions_pct > 0:
            for m in gs.minions:
                if m.alive:
                    heal_actor(gs, m, int(m.max_hp * heal_minions_pct), color)
        if gold_gain > 0:
            gs.gold += gold_gain
        gs.add_log(f"{name} activated!", color)
        return True

    return AbilitySpec(key, name, mp, cd, desc, ai_tag, _handler)


# --- Passive Hook Builders ---------------------------------------------------

def passive_regen(hp: int = 0, mp: int = 0) -> Callable[[GameState], None]:
    def _on_turn(gs: GameState) -> None:
        if hp > 0:
            gs.player.hp = min(gs.player.max_hp, gs.player.hp + hp)
        if mp > 0:
            gs.player.mp = min(gs.player.max_mp, gs.player.mp + mp)
    return _on_turn


def passive_on_kill(
    hp: int = 0,
    mp: int = 0,
    gold: int = 0,
    summon: Optional[Tuple[str, str, RGB, int, int, str]] = None,
    summon_chance: float = 1.0,
    arc_color: Optional[RGB] = None,
) -> Callable[[GameState, Actor, Actor], None]:
    def _on_kill(gs: GameState, _killer: Actor, victim: Actor) -> None:
        if hp > 0:
            heal_actor(gs, gs.player, hp, (95, 255, 165))
        if mp > 0:
            gs.player.mp = min(gs.player.max_mp, gs.player.mp + mp)
        if gold > 0:
            gs.gold += gold
        if summon is not None and random.random() < summon_chance:
            nm, gl, col, mhp, matk, role = summon
            spawn_minion(gs, nm, gl, col, hp=mhp, atk=matk, defense=3, ai_role=role, origin=victim.pos, ttl=22)
        if arc_color is not None:
            foes = visible_enemies(gs, 8)
            if foes:
                dmg = 12 + gs.total_stats()["spell_pwr"]
                deal_ability_damage(gs, foes[0], dmg, color=arc_color, glyph="!", ignore_def=True)
    return _on_kill


def passive_on_hit(
    bonus_true_ratio: float = 0.0,
    boss_only: bool = False,
    shred_def: int = 0,
    hp_gain: int = 0,
    mp_gain: int = 0,
    splash_ratio: float = 0.0,
    color: RGB = (255, 225, 115),
) -> Callable[[GameState, Actor, Actor, int], None]:
    def _on_hit(gs: GameState, _attacker: Actor, defender: Actor, dmg: int) -> None:
        if hp_gain > 0:
            gs.player.hp = min(gs.player.max_hp, gs.player.hp + hp_gain)
        if mp_gain > 0:
            gs.player.mp = min(gs.player.max_mp, gs.player.mp + mp_gain)
        if defender.alive and shred_def > 0:
            defender.defense = max(0, defender.defense - shred_def)
        if defender.alive and bonus_true_ratio > 0:
            if not boss_only or defender.tier in ("elite", "miniboss", "boss", "major_boss"):
                defender.hp -= max(2, int(dmg * bonus_true_ratio))
                gs.add_flash(defender.x, defender.y, color, "!", 2)
        if splash_ratio > 0:
            near = [e for e in enemies_in_radius(gs, defender.pos, 2) if e is not defender and e.alive]
            if near:
                deal_ability_damage(gs, near[0], max(3, int(dmg * splash_ratio)), color=color, glyph="*")
    return _on_hit


def passive_start_minions(
    name: str,
    glyph: str,
    color: RGB,
    hp: int,
    atk: int,
    defense: int = 4,
    attack_range: int = 1,
    ai_role: str = "melee",
    count: int = 1,
) -> Callable[[GameState], None]:
    def _on_start(gs: GameState) -> None:
        for _ in range(count):
            spawn_minion(gs, name, glyph, color, hp=hp, atk=atk, defense=defense, attack_range=attack_range, ai_role=ai_role)
    return _on_start


def add_class(**kwargs) -> ClassSpec:
    return register_class(ClassSpec(**kwargs))
