"""Meme Class Pack: Florida Man, Gigachad, Keyboard Warrior."""

from __future__ import annotations

import random

from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    visible_enemies,
)

# --- Florida Man -------------------------------------------------------------

def _florida_start(gs: GameState) -> None:
    spawn_minion(gs, "Swamp Gator", "g", (75, 225, 95), hp=52, atk=13, defense=5, ai_role="melee")


def _summon_gator(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Tactical Alligator", "g", (75, 235, 95),
        hp=64 + st["atk"] * 2, atk=15 + st["atk"] // 2, defense=6, ai_role="melee",
    )
    if m is None:
        return False
    gs.add_log("🐊 Released a Tactical Alligator straight from the Everglades!", (85, 240, 105))
    return True


def _folding_chair(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 7)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.3 + random.randint(4, 18))
    deal_ability_damage(gs, tgt, dmg, color=(255, 220, 65), glyph="!")
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"🪑 YEETED a Steel Folding Chair at {tgt.name} for {dmg} dmg & STUNNED (2t)!", (255, 220, 65))
    return True


def _energy_drink(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["rage"] = 5
    healed = heal_actor(gs, gs.player, 35 + gs.player.level * 8, (95, 255, 210))
    gs.add_log(f"⚡ Chugged Gas Station Energy Drink! +{healed} HP & +55% ATK (5t)!", (95, 255, 210))
    return True


register_class(ClassSpec(
    class_id="florida_man",
    name="Florida Man",
    pack="Meme",
    tagline="Summons Tactical Alligators & throws Steel Folding Chairs.",
    glyph="@",
    color=(255, 195, 55),
    base_hp=135,
    base_mp=55,
    base_atk=16,
    base_def=5,
    base_crit=0.22,
    base_spell_pwr=12,
    base_minion_cap=3,
    base_minion_pwr=3,
    base_vision=9,
    attack_range=2,
    stat_weights={"atk": 3.0, "crit": 125.0, "minion_pwr": 2.4},
    passive_name="Headline Immunity",
    passive_desc="Starts with a Swamp Gator ally and has wild +22% chaotic crit chance.",
    abilities=[
        AbilitySpec("gator", "Summon Gator", 14, 5, "Release a high-DEF Tactical Alligator into the dungeon.", "summon", _summon_gator),
        AbilitySpec("chair", "Folding Chair", 10, 3, "Hurl a steel chair (range 7) for huge dmg + 2t stun.", "damage", _folding_chair),
        AbilitySpec("drink", "Energy Drink", 10, 5, "Heal HP + trigger 5-turn Chaos Rage (+55% ATK).", "heal", _energy_drink),
    ],
    on_start=_florida_start,
))

# --- Gigachad ----------------------------------------------------------------

def _giga_flex(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 1.8)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(235, 240, 255), glyph="*")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.player.buffs["shield"] = 4
    gs.add_log(f"💪 GIGA-FLEX! Stunned {len(foes)} foe(s) in awe (2t) + Shield!", (235, 240, 255))
    return True


def _gym_bros(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Gym Bro", "M", (215, 225, 245),
            hp=52 + st["defense"] * 3, atk=13 + st["atk"] // 3, defense=5, ai_role="tank",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"💪 Summoned {cnt} Spotter Gym Bro(s) who never skip leg day!", (215, 225, 245))
        return True
    return False


def _ratio_strike(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 6)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.5 + st["defense"] * 2)
    deal_ability_damage(gs, tgt, dmg, color=(255, 225, 95), glyph="!", ignore_def=True)
    gs.add_log(f"🗿 RATIO'D {tgt.name} for {dmg} emotional & physical true dmg!", (255, 225, 95))
    return True


register_class(ClassSpec(
    class_id="gigachad",
    name="Gigachad",
    pack="Meme",
    tagline="Giga-Flexes to stun rooms, summons Gym Bros & deals Ratio true dmg.",
    glyph="@",
    color=(235, 242, 255),
    base_hp=150,
    base_mp=55,
    base_atk=18,
    base_def=9,
    base_crit=0.20,
    base_lifesteal=0.10,
    base_spell_pwr=10,
    base_minion_cap=3,
    base_vision=10,
    attack_range=1,
    stat_weights={"atk": 3.2, "defense": 3.0, "max_hp": 0.45},
    passive_name="Jawline of Steel",
    passive_desc="Massive base HP/DEF + passive 10% Lifesteal from sheer confidence.",
    abilities=[
        AbilitySpec("flex", "Giga-Flex", 12, 4, "Radius-3 shockwave stunning foes 2t + 4t Shield.", "aoe", _giga_flex),
        AbilitySpec("bros", "Summon Gym Bros", 14, 5, "Summon 2 tanky Gym Bro spotters.", "summon", _gym_bros),
        AbilitySpec("ratio", "L + Ratio", 12, 3, "True-damage Ratio scaling off ATK + DEF.", "damage", _ratio_strike),
    ],
))

# --- Keyboard Warrior --------------------------------------------------------

def _wall_of_text(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 7)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = 18 + int(st["spell_pwr"] * 1.8)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(95, 245, 255), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 1)
    gs.add_log(f"⌨ Posted a 12-Paragraph Wall of Text hitting {min(5, len(foes))} foe(s)!", (95, 245, 255))
    return True


def _summon_trolls(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Internet Troll", "t", (125, 245, 135),
            hp=32 + st["spell_pwr"], atk=12 + st["spell_pwr"] // 2, defense=2, attack_range=5, ai_role="ranged",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"⌨ Spawned {cnt} ranged Internet Troll(s) flinging hot takes!", (125, 245, 135))
        return True
    return False


def _well_actually(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 5
    heal_actor(gs, gs.player, 24 + gs.total_stats()["spell_pwr"], (120, 235, 255))
    gs.add_log("⌨ 'Well, ACTUALLY...' — deflected incoming arguments (+Shield & Heal)!", (120, 235, 255))
    return True


register_class(ClassSpec(
    class_id="keyboard_warrior",
    name="Keyboard Warrior",
    pack="Meme",
    tagline="Stuns rooms with Walls of Text & swarms foes with Internet Trolls.",
    glyph="@",
    color=(85, 245, 215),
    base_hp=98,
    base_mp=90,
    base_atk=11,
    base_def=4,
    base_crit=0.15,
    base_spell_pwr=19,
    base_minion_cap=4,
    base_minion_pwr=4,
    base_vision=10,
    attack_range=6,
    stat_weights={"spell_pwr": 3.0, "minion_cap": 24.0, "minion_pwr": 2.6},
    passive_name="140 WPM",
    passive_desc="Types fast (+3 MP/turn) and flings arguments from 6 tiles away.",
    abilities=[
        AbilitySpec("wot", "Wall of Text", 14, 3, "Hit & stun up to 5 visible enemies with pure pedantry.", "aoe", _wall_of_text),
        AbilitySpec("trolls", "Summon Trolls", 14, 5, "Summon 2 ranged Internet Troll minions.", "summon", _summon_trolls),
        AbilitySpec("actually", "Well, Actually", 10, 4, "5-turn Shield + self-heal from smugness.", "heal", _well_actually),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))
