"""Necromancy Class Pack: Necromancer & Lich Lord."""

from __future__ import annotations

from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    enemies_in_radius,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    visible_enemies,
)


def _necro_start(gs: GameState) -> None:
    spawn_minion(gs, "Skeleton Warrior", "s", (215, 225, 235), hp=32, atk=9, defense=2, ai_role="melee")
    spawn_minion(gs, "Skeleton Archer", "a", (180, 235, 210), hp=24, atk=10, defense=1, attack_range=5, ai_role="ranged")


def _necro_on_kill(gs: GameState, killer: Actor, victim: Actor) -> None:
    if killer.faction in ("player", "minion") and len([m for m in gs.minions if m.alive]) < gs.total_stats()["minion_cap"]:
        m = spawn_minion(
            gs,
            f"Risen {victim.name[:12]}",
            "z",
            (135, 245, 165),
            hp=max(24, victim.max_hp // 2),
            atk=max(8, victim.atk),
            defense=max(2, victim.defense),
            ai_role="melee",
            origin=victim.pos,
        )
        if m:
            gs.add_log(f"☠ Raised {m.name} from the fallen corpse!", (145, 250, 175))


def _raise_golem(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Bone Golem", "G", (225, 235, 245),
        hp=75 + st["spell_pwr"] * 2, atk=13 + st["spell_pwr"] // 2, defense=7, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("☠ Bone Golem erupts from the crypt floor to guard you!", (165, 245, 215))
    return True


def _corpse_explosion(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = 22 + st["spell_pwr"] * 2
    hits = enemies_in_radius(gs, tgt.pos, 2)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(125, 255, 145), glyph="*")
    gs.add_log(f"☠ Corpse Explosion blasts {len(hits)} foe(s) for ~{dmg} necrotic dmg!", (125, 255, 145))
    return True


def _soul_harvest(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 6)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = 14 + int(st["spell_pwr"] * 1.4)
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(175, 110, 255), glyph="~", lifesteal_ratio=0.55)
    gs.add_log(f"☠ Soul Harvest drains {min(4, len(foes))} enemies and restores your vitality!", (185, 125, 255))
    return True


register_class(ClassSpec(
    class_id="necromancer",
    name="Necromancer",
    pack="Necromancy",
    tagline="Raises an undead army from every slain enemy.",
    glyph="@",
    color=(135, 250, 165),
    base_hp=92,
    base_mp=75,
    base_atk=10,
    base_def=3,
    base_crit=0.08,
    base_spell_pwr=15,
    base_minion_cap=5,
    base_minion_pwr=4,
    base_vision=9,
    attack_range=4,
    stat_weights={"minion_cap": 28.0, "minion_pwr": 3.4, "spell_pwr": 2.4, "atk": 1.6},
    passive_name="Grave Caller",
    passive_desc="Every kill raises a free undead minion up to your cap. Starts with 2 skeletons.",
    abilities=[
        AbilitySpec("golem", "Bone Golem", 16, 6, "Summon a high-HP Bone Golem tank.", "summon", _raise_golem),
        AbilitySpec("cexp", "Corpse Explosion", 14, 4, "Detonate necrotic blast (radius 2) around nearest foe.", "aoe", _corpse_explosion),
        AbilitySpec("harvest", "Soul Harvest", 12, 4, "Drain HP from up to 4 visible enemies.", "heal", _soul_harvest),
    ],
    on_start=_necro_start,
    on_kill=_necro_on_kill,
))


# --- Lich Lord ---------------------------------------------------------------

def _lich_start(gs: GameState) -> None:
    spawn_minion(gs, "Dread Wraith", "W", (165, 115, 255), hp=44, atk=14, defense=3, attack_range=4, ai_role="ranged")


def _death_nova(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = 28 + st["spell_pwr"] * 2
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(190, 95, 255), glyph="#", lifesteal_ratio=0.35)
    gs.add_log(f"☠ Death Nova obliterates {len(foes)} nearby foes!", (195, 105, 255))
    return True


def _raise_wraiths(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    count = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Banshee Wraith", "w", (185, 130, 255),
            hp=36 + st["spell_pwr"], atk=14 + st["spell_pwr"] // 2, defense=3, attack_range=4, ai_role="ranged",
        )
        if m:
            count += 1
    if count:
        gs.add_log(f"☠ Conjured {count} Banshee Wraith(s)!", (185, 130, 255))
        return True
    return False


def _frost_lance(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = 26 + int(st["spell_pwr"] * 2.2)
    deal_ability_damage(gs, tgt, dmg, color=(110, 225, 255), glyph="*", ignore_def=True)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"❄ Frost Lance pierces {tgt.name} for {dmg} true dmg & FREEZES (2t)!", (110, 225, 255))
    return True


register_class(ClassSpec(
    class_id="lich_lord",
    name="Lich Lord",
    pack="Necromancy",
    tagline="Immortal Phylactery mage commanding Dread Wraiths.",
    glyph="@",
    color=(190, 115, 255),
    base_hp=88,
    base_mp=95,
    base_atk=11,
    base_def=4,
    base_crit=0.12,
    base_spell_pwr=20,
    base_minion_cap=4,
    base_minion_pwr=5,
    base_vision=10,
    attack_range=5,
    stat_weights={"spell_pwr": 3.0, "minion_pwr": 2.8, "minion_cap": 22.0, "max_mp": 0.4},
    passive_name="Phylactery",
    passive_desc="Once per floor, lethal damage triggers Phylactery Rebirth at 60% HP + shockwave.",
    abilities=[
        AbilitySpec("dnova", "Death Nova", 18, 4, "Necrotic ring (radius 3) draining all nearby foes.", "aoe", _death_nova),
        AbilitySpec("wraiths", "Summon Wraiths", 20, 6, "Summon 2 ranged Banshee Wraiths.", "summon", _raise_wraiths),
        AbilitySpec("flance", "Frost Lance", 12, 3, "True-damage ice bolt that freezes target 2 turns.", "damage", _frost_lance),
    ],
    on_start=_lich_start,
))
