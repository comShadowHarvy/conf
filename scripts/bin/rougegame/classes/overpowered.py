"""Overpowered / God-Mode Class Pack: Cosmic God & One-Punch Hero."""

from __future__ import annotations

from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    visible_enemies,
)

# --- Cosmic God --------------------------------------------------------------

def _cosmic_start(gs: GameState) -> None:
    spawn_minion(gs, "Astral Seraph", "S", (255, 235, 130), hp=180, atk=34, defense=12, attack_range=6, ai_role="ranged")


def _delete_reality(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 14)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = 120 + st["spell_pwr"] * 4
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 240, 120), glyph="#", ignore_def=True)
    gs.add_log(f"★ REALITY ERASED! Dealt {dmg} cosmic true dmg to {len(foes)} foe(s)!", (255, 240, 120))
    return True


def _summon_seraphim(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Astral Seraph", "S", (255, 235, 130),
            hp=160 + st["spell_pwr"] * 3, atk=36 + st["spell_pwr"], defense=12, attack_range=6, ai_role="ranged",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"★ Summoned {cnt} radiant Astral Seraphim!", (255, 235, 130))
        return True
    return False


def _divine_restore(gs: GameState, _actor: Actor) -> bool:
    gs.player.hp = gs.player.max_hp
    gs.player.mp = gs.player.max_mp
    gs.player.buffs["shield"] = 8
    gs.add_flash(gs.player.x, gs.player.y, (255, 245, 160), "*", 4)
    gs.add_log("★ Omnipotence! Restored 100% HP & MP + 8-turn Cosmic Shield!", (255, 245, 160))
    return True


register_class(ClassSpec(
    class_id="cosmic_god",
    name="Cosmic God",
    pack="Overpowered",
    tagline="[OP] Erases entire rooms from existence & commands Seraphim.",
    glyph="@",
    color=(255, 235, 115),
    base_hp=320,
    base_mp=220,
    base_atk=42,
    base_def=18,
    base_crit=0.45,
    base_lifesteal=0.25,
    base_spell_pwr=55,
    base_minion_cap=5,
    base_minion_pwr=15,
    base_vision=14,
    attack_range=8,
    stat_weights={"spell_pwr": 3.0, "atk": 3.0, "minion_cap": 20.0},
    passive_name="Omniscient Aura",
    passive_desc="Massive stats, 14-tile cosmic vision, +10 MP/turn & starts with an Astral Seraph.",
    abilities=[
        AbilitySpec("erase", "Delete Reality", 20, 2, "Deal colossal cosmic true dmg to EVERY visible enemy!", "aoe", _delete_reality),
        AbilitySpec("seraph", "Summon Seraphim", 20, 4, "Summon 2 ranged Astral Seraphim guardians.", "summon", _summon_seraphim),
        AbilitySpec("omni", "Omnipotence", 10, 4, "Full 100% HP/MP restore + 8-turn Cosmic Shield.", "heal", _divine_restore),
    ],
    on_start=_cosmic_start,
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 10)),
))

# --- One-Punch Hero ----------------------------------------------------------

def _opm_start(gs: GameState) -> None:
    spawn_minion(gs, "Cyborg Disciple", "R", (255, 195, 75), hp=130, atk=28, defense=9, attack_range=6, ai_role="ranged")


def _serious_punch(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 5)
    if tgt is None:
        return False
    dmg = 999 + gs.total_stats()["atk"] * 10
    deal_ability_damage(gs, tgt, dmg, color=(255, 85, 75), glyph="!", ignore_def=True)
    gs.add_log(f"👊 SERIOUS PUNCH! {tgt.name} is vaporized for {dmg:,} dmg!", (255, 95, 85))
    return True


def _consecutive_punches(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 4)
    if not foes:
        return False
    dmg = 220 + gs.total_stats()["atk"] * 4
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 175, 65), glyph="*", ignore_def=True)
    gs.add_log(f"👊 Consecutive Normal Punches flattens {len(foes)} foe(s) for {dmg} dmg!", (255, 185, 75))
    return True


def _call_cyborg(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Cyborg Disciple", "R", (255, 200, 80),
        hp=150 + st["max_hp"] // 4, atk=32 + st["atk"] // 3, defense=10, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("🤖 Cyborg Disciple arrives with Incinerate Cannons!", (255, 200, 80))
    return True


register_class(ClassSpec(
    class_id="one_punch",
    name="One-Punch Hero",
    pack="Overpowered",
    tagline="[OP] 100 push-ups a day. Serious Punch deletes bosses + Cyborg Disciple.",
    glyph="@",
    color=(255, 225, 65),
    base_hp=420,
    base_mp=100,
    base_atk=95,
    base_def=28,
    base_crit=0.60,
    base_lifesteal=0.15,
    base_spell_pwr=30,
    base_minion_cap=2,
    base_minion_pwr=10,
    base_vision=11,
    attack_range=2,
    stat_weights={"atk": 4.0, "crit": 150.0, "max_hp": 0.5},
    passive_name="Broken Limiter",
    passive_desc="Absurd physical stats (95 ATK, 28 DEF, 60% Crit) + starts with Cyborg Disciple.",
    abilities=[
        AbilitySpec("spunch", "Serious Punch", 10, 2, "Deal 999+ true damage to a target within 5 tiles.", "damage", _serious_punch),
        AbilitySpec("cpunch", "Consecutive Punches", 10, 2, "Obliterate every enemy within 4 tiles.", "aoe", _consecutive_punches),
        AbilitySpec("cyborg", "Call Cyborg", 15, 5, "Summon your ranged Incinerate Cyborg Disciple.", "summon", _call_cyborg),
    ],
    on_start=_opm_start,
))
