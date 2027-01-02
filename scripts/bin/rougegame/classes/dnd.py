"""D&D Classic Class Pack: Paladin, Wizard, Barbarian, Rogue."""

from __future__ import annotations

from ..ai import chebyshev, find_free_adjacent
from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    teleport_actor_random,
    _occupied_positions,
)

# --- Paladin -----------------------------------------------------------------

def _divine_smite(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 3)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.1 + st["spell_pwr"] * 1.4)
    deal_ability_damage(gs, tgt, dmg, color=(255, 235, 95), glyph="*", ignore_def=True)
    gs.add_log(f"✦ Divine Smite obliterates {tgt.name} for {dmg} radiant dmg!", (255, 235, 95))
    return True


def _lay_on_hands(gs: GameState, _actor: Actor) -> bool:
    amt = int(gs.player.max_hp * 0.45) + gs.total_stats()["spell_pwr"]
    healed = heal_actor(gs, gs.player, amt, (255, 240, 145))
    gs.player.buffs["shield"] = max(gs.player.buffs.get("shield", 0), 4)
    gs.add_log(f"✦ Lay on Hands restores +{healed} HP and grants Divine Shield (4t)!", (255, 240, 145))
    return True


def _summon_celestial(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Celestial Cleric", "C", (255, 240, 130),
        hp=58 + st["spell_pwr"], atk=11 + st["spell_pwr"] // 2, defense=5, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("✦ A Celestial Cleric descends to heal you and smite evil!", (255, 240, 130))
    return True


register_class(ClassSpec(
    class_id="paladin",
    name="Paladin",
    pack="D&D",
    tagline="Radiant tank with Divine Smite, Lay on Hands & Celestial healer.",
    glyph="@",
    color=(255, 230, 110),
    base_hp=132,
    base_mp=60,
    base_atk=14,
    base_def=8,
    base_crit=0.10,
    base_spell_pwr=12,
    base_minion_cap=2,
    base_vision=10,
    attack_range=1,
    stat_weights={"defense": 3.0, "max_hp": 0.45, "atk": 2.8, "spell_pwr": 1.8},
    passive_name="Aura of Protection",
    passive_desc="Regenerates +2 HP every 3 turns and starts with strong armor & torchlight.",
    abilities=[
        AbilitySpec("smite", "Divine Smite", 12, 3, "Radiant true-damage strike within 3 tiles.", "damage", _divine_smite),
        AbilitySpec("loh", "Lay on Hands", 14, 5, "Heal 45% Max HP + 4-turn Shield buff.", "heal", _lay_on_hands),
        AbilitySpec("celest", "Summon Celestial", 18, 7, "Summon a Celestial Cleric minion that heals you.", "summon", _summon_celestial),
    ],
    on_turn=lambda gs: heal_actor(gs, gs.player, 2) if (gs.turn % 3 == 0 and gs.player.hp < gs.player.max_hp) else None,
))

# --- Wizard ------------------------------------------------------------------

def _fireball(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = 24 + int(st["spell_pwr"] * 2.3)
    hits = enemies_in_radius(gs, tgt.pos, 2)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(255, 130, 45), glyph="#")
    gs.add_log(f"🔥 Fireball engulfs {len(hits)} foe(s) for ~{dmg} fire dmg!", (255, 135, 55))
    return True


def _arcane_blink(gs: GameState, _actor: Actor) -> bool:
    if teleport_actor_random(gs, gs.player, 4, 8):
        gs.player.buffs["shield"] = max(gs.player.buffs.get("shield", 0), 3)
        gs.add_log("✦ Arcane Blink warps you to safety with a Mana Barrier!", (110, 215, 255))
        return True
    return False


def _arcane_familiar(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Arcane Familiar", "f", (105, 215, 255),
        hp=34 + st["spell_pwr"], atk=13 + st["spell_pwr"] // 2, defense=2, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("✦ Summoned an Arcane Familiar (long-range bolt caster)!", (105, 215, 255))
    return True


register_class(ClassSpec(
    class_id="wizard",
    name="Wizard",
    pack="D&D",
    tagline="High-voltage Fireball nuker with Blink & Arcane Familiar.",
    glyph="@",
    color=(95, 195, 255),
    base_hp=80,
    base_mp=105,
    base_atk=10,
    base_def=3,
    base_crit=0.14,
    base_spell_pwr=22,
    base_minion_cap=2,
    base_vision=11,
    attack_range=6,
    stat_weights={"spell_pwr": 3.4, "max_mp": 0.45, "crit": 110.0},
    passive_name="Arcane Recovery",
    passive_desc="Regenerates +3 extra MP every turn and attacks from 6 tiles away.",
    abilities=[
        AbilitySpec("fireball", "Fireball", 16, 3, "Massive radius-2 Fireball at nearest visible enemy.", "aoe", _fireball),
        AbilitySpec("blink", "Arcane Blink", 10, 4, "Teleport 4-8 tiles away + 3-turn Mana Barrier.", "blink", _arcane_blink),
        AbilitySpec("familiar", "Arcane Familiar", 16, 6, "Summon a range-6 Arcane Familiar turret.", "summon", _arcane_familiar),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))

# --- Barbarian ---------------------------------------------------------------

def _whirlwind_cleave(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 1.9)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 105, 85), glyph="*")
    gs.add_log(f"⚔ Reckless Cleave smashes {len(foes)} foe(s) for {dmg} dmg!", (255, 115, 85))
    return True


def _berserk_rage(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["rage"] = 6
    healed = heal_actor(gs, gs.player, 15 + gs.player.level * 4, (255, 120, 90))
    gs.add_log(f"🔥 BERSERK RAGE! +55% ATK, +20% Crit (6t) & +{healed} HP!", (255, 95, 75))
    return True


def _ancestral_spirit(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Ancestral Berserker", "B", (255, 145, 95),
        hp=65 + st["atk"], atk=15 + st["atk"] // 3, defense=4, ai_role="melee",
    )
    if m is None:
        return False
    gs.add_log("⚔ An Ancestral Berserker charges into battle beside you!", (255, 145, 95))
    return True


register_class(ClassSpec(
    class_id="barbarian",
    name="Barbarian",
    pack="D&D",
    tagline="Unstoppable melee juggernaut with Rage & Reckless Cleave.",
    glyph="@",
    color=(255, 115, 85),
    base_hp=155,
    base_mp=40,
    base_atk=18,
    base_def=6,
    base_crit=0.16,
    base_lifesteal=0.06,
    base_spell_pwr=6,
    base_minion_cap=2,
    base_vision=9,
    attack_range=1,
    stat_weights={"atk": 3.4, "max_hp": 0.50, "crit": 115.0, "lifesteal": 125.0},
    passive_name="Bloodlust",
    passive_desc="Killing an enemy restores 10% Max HP automatically.",
    abilities=[
        AbilitySpec("cleave", "Reckless Cleave", 8, 3, "Brutal radius-2 axe cleave hitting all nearby foes.", "aoe", _whirlwind_cleave),
        AbilitySpec("rage", "Berserk Rage", 10, 6, "+55% ATK & +20% Crit for 6 turns + battle heal.", "buff", _berserk_rage),
        AbilitySpec("ancestor", "Ancestral Spirit", 14, 7, "Summon a fierce Ancestral Berserker warrior.", "summon", _ancestral_spirit),
    ],
    on_kill=lambda gs, k, _v: heal_actor(gs, gs.player, max(5, gs.player.max_hp // 10)) if k.faction == "player" else None,
))

# --- Rogue -------------------------------------------------------------------

def _shadowstep(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    spot = find_free_adjacent(gs.floor, tgt.pos, _occupied_positions(gs), radius=1)
    if spot is not None and chebyshev(gs.player.pos, tgt.pos) > 1:
        gs.player.x, gs.player.y = spot
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.6)
    deal_ability_damage(gs, tgt, dmg, color=(190, 140, 255), glyph="!", ignore_def=True)
    gs.add_log(f"🗡 Shadowstep Backstab crits {tgt.name} for {dmg} true dmg!", (200, 150, 255))
    return True


def _smoke_vanish(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["stealth"] = 4
    gs.add_log("💨 Smoke Bomb! Enemies lose track of you for 4 turns!", (180, 195, 225))
    return True


def _shadow_clone(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Shadow Clone", "k", (165, 130, 235),
        hp=42 + st["max_hp"] // 4, atk=int(st["atk"] * 0.9), defense=3, ai_role="melee", ttl=18,
    )
    if m is None:
        return False
    gs.add_log("🗡 Created a deadly Shadow Clone decoy!", (175, 140, 245))
    return True


register_class(ClassSpec(
    class_id="rogue",
    name="Rogue",
    pack="D&D",
    tagline="High-crit assassin with Shadowstep Backstab & Shadow Clones.",
    glyph="@",
    color=(185, 155, 255),
    base_hp=96,
    base_mp=55,
    base_atk=16,
    base_def=4,
    base_crit=0.32,
    base_spell_pwr=10,
    base_minion_cap=2,
    base_vision=11,
    attack_range=2,
    stat_weights={"crit": 150.0, "atk": 3.2, "vision": 3.5},
    passive_name="Keen Eye",
    passive_desc="32% base Crit chance + extended darkvision (+2 sight radius).",
    abilities=[
        AbilitySpec("sstep", "Shadowstep", 12, 3, "Teleport beside nearest foe and backstab for 2.6x true dmg.", "damage", _shadowstep),
        AbilitySpec("smoke", "Smoke Bomb", 10, 5, "Vanish in smoke for 4 turns (enemies cannot target you).", "buff", _smoke_vanish),
        AbilitySpec("clone", "Shadow Clone", 14, 5, "Summon a high-ATK Shadow Clone assassin.", "summon", _shadow_clone),
    ],
))
