"""Pathfinder Class Pack: Alchemist, Summoner, Kineticist."""

from __future__ import annotations

from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
)

# --- Alchemist ---------------------------------------------------------------

def _acid_bomb(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = 20 + int(st["spell_pwr"] * 1.9)
    hits = enemies_in_radius(gs, tgt.pos, 2)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(130, 255, 85), glyph="*")
        e.defense = max(0, e.defense - 2)
    gs.add_log(f"⚗ Acid Bomb splashes {len(hits)} foe(s) for {dmg} dmg & melts armor!", (135, 255, 95))
    return True


def _feral_mutagen(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["mutagen"] = 7
    healed = heal_actor(gs, gs.player, 20 + gs.player.level * 5, (140, 255, 115))
    gs.add_log(f"⚗ Feral Mutagen! +40% ATK, +6 DEF (7t) & +{healed} HP!", (140, 255, 115))
    return True


def _homunculus(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Bomb Homunculus", "h", (150, 255, 110),
        hp=32 + st["spell_pwr"], atk=16 + st["spell_pwr"] // 2, defense=2, ai_role="bomber",
    )
    if m is None:
        return False
    gs.add_log("⚗ Deployed an explosive Clockwork Homunculus!", (150, 255, 110))
    return True


register_class(ClassSpec(
    class_id="alchemist",
    name="Alchemist",
    pack="Pathfinder",
    tagline="Splash Acid Bombs, Feral Mutagen & explosive Homunculi.",
    glyph="@",
    color=(135, 245, 95),
    base_hp=104,
    base_mp=70,
    base_atk=13,
    base_def=5,
    base_crit=0.11,
    base_spell_pwr=17,
    base_minion_cap=3,
    base_vision=10,
    attack_range=5,
    stat_weights={"spell_pwr": 2.8, "atk": 2.4, "minion_pwr": 2.2},
    passive_name="Brewmaster",
    passive_desc="Potions heal +40% more HP and Acid Bombs permanently shred enemy DEF.",
    abilities=[
        AbilitySpec("acid", "Acid Bomb", 12, 3, "Splash radius-2 acid bomb that melts enemy armor.", "aoe", _acid_bomb),
        AbilitySpec("mutagen", "Feral Mutagen", 12, 6, "+40% ATK & +6 DEF for 7 turns + heal.", "buff", _feral_mutagen),
        AbilitySpec("homunc", "Bomb Homunculus", 14, 5, "Summon a Homunculus that detonates on enemies.", "summon", _homunculus),
    ],
))

# --- Summoner ----------------------------------------------------------------

def _summoner_start(gs: GameState) -> None:
    spawn_minion(gs, "Astral Eidolon", "E", (95, 235, 255), hp=90, atk=16, defense=6, ai_role="tank")


def _call_eidolon(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Astral Eidolon", "E", (95, 235, 255),
        hp=95 + st["spell_pwr"] * 3, atk=18 + int(st["spell_pwr"] * 0.8), defense=7, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("✦ Your mighty Astral Eidolon materializes from the Outer Planes!", (95, 235, 255))
    return True


def _evolution_surge(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["surge"] = 6
    healed_m = 0
    for m in gs.minions:
        if m.alive:
            m.hp = min(m.max_hp, m.hp + m.max_hp // 2)
            m.atk += 3
            gs.add_flash(m.x, m.y, (110, 245, 255), "+", 3)
            healed_m += 1
    gs.add_log(f"✦ Evolution Surge empowers {healed_m} minion(s) (+3 ATK & +50% HP)!", (110, 245, 255))
    return True


def _planar_rift(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    spawned = 0
    for nm, role, rng_a in (("Planar Hound", "melee", 1), ("Star Sprite", "ranged", 5)):
        m = spawn_minion(gs, nm, "p", (145, 215, 255), hp=36 + st["spell_pwr"], atk=12 + st["spell_pwr"] // 2, attack_range=rng_a, ai_role=role, ttl=20)
        if m:
            spawned += 1
    if spawned:
        gs.add_log(f"✦ Planar Rift pulls {spawned} outsider ally(s) into battle!", (145, 215, 255))
        return True
    return False


register_class(ClassSpec(
    class_id="summoner",
    name="Summoner",
    pack="Pathfinder",
    tagline="Bound to a towering Astral Eidolon + Planar Rift minions.",
    glyph="@",
    color=(85, 225, 255),
    base_hp=96,
    base_mp=85,
    base_atk=10,
    base_def=4,
    base_spell_pwr=16,
    base_minion_cap=4,
    base_minion_pwr=6,
    base_vision=10,
    attack_range=4,
    stat_weights={"minion_cap": 30.0, "minion_pwr": 3.8, "spell_pwr": 2.6},
    passive_name="Life Link",
    passive_desc="Starts with a tanky Astral Eidolon champion. Evolution Surge permanently buffs minions.",
    abilities=[
        AbilitySpec("eidolon", "Call Eidolon", 18, 6, "Summon a colossal Astral Eidolon champion.", "summon", _call_eidolon),
        AbilitySpec("surge", "Evolution Surge", 14, 5, "Heal all minions 50% & permanently grant +3 ATK!", "buff", _evolution_surge),
        AbilitySpec("rift", "Planar Rift", 18, 6, "Summon a melee Planar Hound + ranged Star Sprite.", "summon", _planar_rift),
    ],
    on_start=_summoner_start,
))

# --- Kineticist --------------------------------------------------------------

def _plasma_blast(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = 24 + int(st["spell_pwr"] * 2.4)
    deal_ability_damage(gs, tgt, dmg, color=(255, 195, 55), glyph="*", ignore_def=True)
    gs.add_log(f"⚡ Plasma Blast vaporizes {tgt.name} for {dmg} energy dmg!", (255, 205, 65))
    return True


def _kinetic_wall(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 5
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    dmg = 14 + gs.total_stats()["spell_pwr"]
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 175, 65), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 1)
    gs.add_log(f"⚡ Kinetic Barrier! +Shield (5t) & stunned {len(foes)} nearby foe(s)!", (255, 185, 75))
    return True


def _earth_elemental(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Earth Elemental", "O", (215, 165, 95),
        hp=82 + st["spell_pwr"] * 2, atk=14 + st["spell_pwr"] // 2, defense=8, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("⚡ Shaped a towering Earth Elemental from dungeon stone!", (215, 165, 95))
    return True


register_class(ClassSpec(
    class_id="kineticist",
    name="Kineticist",
    pack="Pathfinder",
    tagline="Channel pure Plasma Blasts, Kinetic Barriers & Earth Elementals.",
    glyph="@",
    color=(255, 195, 65),
    base_hp=112,
    base_mp=80,
    base_atk=13,
    base_def=6,
    base_crit=0.14,
    base_spell_pwr=19,
    base_minion_cap=2,
    base_vision=10,
    attack_range=6,
    stat_weights={"spell_pwr": 3.2, "max_hp": 0.4, "defense": 2.4},
    passive_name="Gather Power",
    passive_desc="Every turn restores +2 MP and attacks shoot elemental bolts up to 6 tiles.",
    abilities=[
        AbilitySpec("plasma", "Plasma Blast", 12, 2, "High-velocity true-damage plasma beam (range 9).", "damage", _plasma_blast),
        AbilitySpec("kbarrier", "Kinetic Barrier", 12, 5, "5-turn shield + stun shockwave around you.", "buff", _kinetic_wall),
        AbilitySpec("elem", "Earth Elemental", 18, 6, "Summon a high-armor Earth Elemental tank.", "summon", _earth_elemental),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
))
