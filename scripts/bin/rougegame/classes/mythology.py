"""Mythology Class Pack (6 Classes):
Sun Pharaoh, Olympian Storm-Lord, Frost Giant Jotunn, Trickster Kitsune, Underworld Ferryman, Celestial Phoenix.
"""

from __future__ import annotations

from ..models import AbilitySpec, Actor, ClassSpec, GameState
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

# --- 1. Sun Pharaoh ----------------------------------------------------------

def _solar_beam(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    dmg = 28 + int(gs.total_stats()["spell_pwr"] * 2.5)
    deal_ability_damage(gs, tgt, dmg, color=(255, 225, 75), glyph="!", ignore_def=True)
    gs.add_log(f"SOLAR BEAM sears {tgt.name} for {dmg} radiant true dmg!", (255, 225, 75))
    return True


def _scarab_swarm(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 10)
    if not foes:
        return False
    dmg = 18 + int(gs.total_stats()["spell_pwr"] * 1.7)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(235, 185, 55), glyph="*", lifesteal_ratio=0.35)
    gs.add_log(f"Scarab Swarm devours {len(foes)} foe(s) for {dmg} dmg (35% drain)!", (235, 185, 55))
    return True


def _anubis_guard(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Anubis Guardian", "A", (255, 205, 75),
        hp=120 + st["spell_pwr"] * 2, atk=16 + st["spell_pwr"] // 2, defense=9, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Summoned an immortal jackal-headed Anubis Guardian!", (255, 205, 75))
    return True


def _pharaoh_start(gs: GameState) -> None:
    spawn_minion(gs, "Anubis Guardian", "A", (255, 205, 75), hp=95, atk=14, defense=7, ai_role="tank")


register_class(ClassSpec(
    class_id="sun_pharaoh",
    name="Sun Pharaoh",
    pack="Mythology",
    tagline="Golden god-king commanding Anubis Guards, Scarabs & Solar Beams.",
    color=(255, 215, 65),
    base_hp=112, base_mp=90, base_atk=13, base_def=6, base_crit=0.14, base_spell_pwr=20,
    base_minion_cap=3, base_minion_pwr=4, base_vision=12, attack_range=6,
    stat_weights={"spell_pwr": 3.4, "minion_pwr": 2.8, "defense": 2.0},
    passive_name="Radiant Dynasty",
    passive_desc="Blazing 12-tile solar aura & starts with an Anubis Guardian tank.",
    abilities=[
        AbilitySpec("sbeam", "Solar Beam", 12, 2, "Range-10 searing true-damage beam of Ra.", "damage", _solar_beam),
        AbilitySpec("scarabs", "Scarab Swarm", 15, 4, "Hit EVERY visible enemy with 35% lifesteal scarabs.", "aoe", _scarab_swarm),
        AbilitySpec("anubis", "Anubis Guard", 15, 6, "Summon a golden armored Anubis Guardian tank.", "summon", _anubis_guard),
    ],
    on_start=_pharaoh_start,
))

# --- 2. Olympian Storm-Lord --------------------------------------------------

def _master_bolt(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    dmg = 30 + int(gs.total_stats()["spell_pwr"] * 2.6)
    deal_ability_damage(gs, tgt, dmg, color=(255, 245, 135), glyph="!", ignore_def=True)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"MASTER THUNDERBOLT smites {tgt.name} for {dmg} true dmg & 2t stun!", (255, 245, 135))
    return True


def _aegis_ward(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.35), (255, 235, 135))
    gs.player.buffs["shield"] = 6
    gs.add_log(f"Aegis of Olympus! +{healed} HP & 6-turn divine Shield!", (255, 235, 135))
    return True


def _golden_eagle(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Storm Eagle", "E", (255, 225, 115),
        hp=60 + st["spell_pwr"], atk=17 + st["spell_pwr"] // 2, defense=5, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Summoned a soaring Olympian Storm Eagle!", (255, 225, 115))
    return True


def _storm_lord_on_kill(gs: GameState, _killer: Actor, _victim: Actor) -> None:
    foes = visible_enemies(gs, 9)
    if foes:
        bolt = 14 + gs.total_stats()["spell_pwr"]
        deal_ability_damage(gs, foes[0], bolt, color=(255, 245, 135), glyph="!", ignore_def=True)
        gs.add_log(f"Wrath of Olympus strikes {foes[0].name} for {bolt} true lightning dmg!", (255, 245, 135))


register_class(ClassSpec(
    class_id="storm_lord",
    name="Olympian Storm-Lord",
    pack="Mythology",
    tagline="Calls down Thunderbolts on every kill & wields the Aegis Shield.",
    color=(255, 240, 125),
    base_hp=118, base_mp=90, base_atk=15, base_def=6, base_crit=0.16, base_spell_pwr=21,
    base_minion_cap=2, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.5, "atk": 2.2, "defense": 2.0},
    passive_name="Wrath of Olympus",
    passive_desc="Every kill calls down a free true-damage lightning bolt on another foe.",
    abilities=[
        AbilitySpec("mbolt", "Master Thunderbolt", 14, 3, "Range-10 massive true-dmg bolt + 2-turn stun.", "damage", _master_bolt),
        AbilitySpec("aegisw", "Aegis Shield", 12, 5, "Heal 35% Max HP & gain 6-turn Olympian Shield.", "heal", _aegis_ward),
        AbilitySpec("geagle", "Storm Eagle", 14, 6, "Summon a range-6 Olympian Storm Eagle.", "summon", _golden_eagle),
    ],
    on_kill=_storm_lord_on_kill,
))

# --- 3. Frost Giant Jotunn ---------------------------------------------------

def _glacial_quake(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.2) + 14
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(135, 225, 255), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"GLACIAL QUAKE shatters the earth around {len(foes)} foe(s) (2t stun)!", (135, 225, 255))
    return True


def _rime_hide(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 6
    gs.player.buffs["mutagen"] = 6
    gs.add_log("Rime Hide! Encased in Jotunheim ice (6t Shield + Titan Strength)!", (155, 235, 255))
    return True


def _fenrir_spawn(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Fenrir Spawn", "W", (165, 225, 255),
        hp=110 + st["atk"] * 2, atk=18 + st["atk"] // 2, defense=7, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Called forth a monstrous Fenrir Spawn dire-wolf!", (165, 225, 255))
    return True


register_class(ClassSpec(
    class_id="frost_giant",
    name="Frost Giant Jotunn",
    pack="Mythology",
    tagline="Colossal 165-HP titan of Jotunheim smashing rooms with Glacial Quakes.",
    color=(145, 215, 255),
    base_hp=165, base_mp=55, base_atk=20, base_def=8, base_crit=0.12, base_spell_pwr=8,
    base_minion_cap=2, base_vision=9, attack_range=2,
    stat_weights={"max_hp": 2.0, "atk": 3.5, "defense": 2.6},
    passive_name="Jotunn Vitality",
    passive_desc="Massive 165 base HP, reach-2 frost axe & restores +12 HP on every kill.",
    abilities=[
        AbilitySpec("gquake", "Glacial Quake", 13, 3, "Radius-3 colossal tremor + 2-turn freeze stun.", "aoe", _glacial_quake),
        AbilitySpec("rimeh", "Rime Hide", 12, 6, "6-turn Shield + 6-turn Titan Might (+40% ATK/+6 DEF).", "buff", _rime_hide),
        AbilitySpec("fenrir", "Fenrir Spawn", 14, 6, "Summon an armored Fenrir Spawn dire-wolf.", "summon", _fenrir_spawn),
    ],
    on_kill=lambda gs, _k, _v: heal_actor(gs, gs.player, 12, (135, 235, 255)),
))

# --- 4. Trickster Kitsune ----------------------------------------------------

def _foxfire_barrage(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.9)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(255, 135, 215), glyph="*", lifesteal_ratio=0.35)
    gs.add_log(f"Foxfire Barrage scorches {min(5, len(foes))} foe(s) for {dmg} spirit dmg!", (255, 135, 215))
    return True


def _nine_tail_illusion(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    n = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Fox Illusion", "f", (255, 165, 230),
            hp=42 + st["spell_pwr"], atk=15 + st["spell_pwr"] // 2, defense=3, attack_range=4, ai_role="ranged", ttl=18,
        )
        if m is not None:
            n += 1
    gs.player.buffs["stealth"] = 3
    gs.add_log(f"Nine-Tail Illusion! Created {n} Fox Clone(s) & vanished (3t Stealth)!", (255, 165, 230))
    return True


def _spirit_blink(gs: GameState, _actor: Actor) -> bool:
    if teleport_actor_random(gs, gs.player, 4, 8):
        healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.30), (255, 175, 235))
        gs.player.mp = min(gs.player.max_mp, gs.player.mp + 20)
        gs.add_log(f"Spirit Blink! Warped away (+{healed} HP, +20 MP)!", (255, 175, 235))
        return True
    return False


register_class(ClassSpec(
    class_id="kitsune",
    name="Trickster Kitsune",
    pack="Mythology",
    tagline="Nine-tailed spirit fox with Foxfire, Stealth Clones & high crit.",
    color=(255, 145, 220),
    base_hp=96, base_mp=90, base_atk=14, base_def=4, base_crit=0.26, base_lifesteal=0.16, base_spell_pwr=20,
    base_minion_cap=4, base_vision=11, attack_range=5,
    stat_weights={"spell_pwr": 3.2, "crit": 150.0, "lifesteal": 110.0},
    passive_name="Nine-Tailed Grace",
    passive_desc="26% base Crit, 16% Lifesteal & 4-clone illusion cap.",
    abilities=[
        AbilitySpec("foxfire", "Foxfire Barrage", 13, 3, "Hit up to 5 visible foes with 35% lifesteal spirit fire.", "aoe", _foxfire_barrage),
        AbilitySpec("nintail", "Nine-Tail Illusion", 14, 5, "Summon 2 ranged Fox Illusions & enter 3t Stealth.", "summon", _nine_tail_illusion),
        AbilitySpec("spblink", "Spirit Blink", 10, 4, "Warp across room, healing 30% HP & +20 MP.", "blink", _spirit_blink),
    ],
))

# --- 5. Underworld Ferryman --------------------------------------------------

def _oar_of_styx(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.2) + gs.total_stats()["spell_pwr"]
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(95, 215, 205), glyph="/", lifesteal_ratio=0.40, ignore_def=True)
    gs.add_log(f"Oar of Styx reaps {len(foes)} foe(s) for {dmg} true dmg (40% drain)!", (95, 215, 205))
    return True


def _river_of_souls(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 10)
    if not foes:
        return False
    dmg = 19 + int(gs.total_stats()["spell_pwr"] * 1.8)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(75, 195, 215), glyph="~")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"River of Souls floods {len(foes)} visible foe(s) for {dmg} dmg & 2t stun!", (75, 195, 215))
    return True


def _lost_souls(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    n = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Styx Shade", "s", (105, 225, 215),
            hp=48 + st["spell_pwr"], atk=15 + st["spell_pwr"] // 2, defense=3, attack_range=4, ai_role="ranged",
        )
        if m is not None:
            n += 1
    if n == 0:
        return False
    gs.add_log(f"Ferryman's Toll! Summoned {n} ranged Styx Shade(s)!", (105, 225, 215))
    return True


def _ferryman_on_kill(gs: GameState, _killer: Actor, _victim: Actor) -> None:
    gs.gold += 15
    heal_actor(gs, gs.player, 8, (95, 225, 205))


register_class(ClassSpec(
    class_id="ferryman",
    name="Underworld Ferryman",
    pack="Mythology",
    tagline="Grim navigator of the Styx collecting gold tolls & flooding rooms.",
    color=(95, 215, 205),
    base_hp=116, base_mp=82, base_atk=16, base_def=6, base_crit=0.12, base_lifesteal=0.14, base_spell_pwr=18,
    base_minion_cap=3, base_vision=10, attack_range=2,
    stat_weights={"spell_pwr": 3.0, "atk": 2.8, "lifesteal": 115.0},
    passive_name="Charon's Toll",
    passive_desc="Every kill pays +15 bonus Gold & heals +8 HP.",
    abilities=[
        AbilitySpec("styxoar", "Oar of Styx", 12, 2, "Radius-2 true-damage cleave with 40% lifesteal.", "aoe", _oar_of_styx),
        AbilitySpec("styxriv", "River of Souls", 16, 4, "Damage & stun EVERY visible enemy for 2 turns.", "aoe", _river_of_souls),
        AbilitySpec("shades", "Styx Shades", 14, 5, "Summon 2 ranged Styx Shade spirits.", "summon", _lost_souls),
    ],
    on_kill=_ferryman_on_kill,
))

# --- 6. Celestial Phoenix ----------------------------------------------------

def _supernova_wings(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 4)
    if not foes:
        return False
    dmg = 24 + int(gs.total_stats()["spell_pwr"] * 2.1)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 145, 55), glyph="#")
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.25), (255, 205, 75))
    gs.add_log(f"SUPERNOVA WINGS scorches {len(foes)} foe(s) for {dmg} dmg (+{healed} HP)!", (255, 145, 55))
    return True


def _solar_rebirth(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.75), (255, 225, 85))
    gs.player.buffs["rage"] = 5
    gs.player.buffs["shield"] = 5
    gs.add_log(f"SOLAR REBIRTH! Restored +{healed} HP + 5t Rage & Shield!", (255, 225, 85))
    return True


def _ember_spirit(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Ember Phoenix", "p", (255, 175, 65),
        hp=58 + st["spell_pwr"], atk=16 + st["spell_pwr"] // 2, defense=4, attack_range=5, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("Hatched a radiant healing Ember Phoenix!", (255, 175, 65))
    return True


def _phoenix_turn(gs: GameState) -> None:
    gs.player.hp = min(gs.player.max_hp, gs.player.hp + 3)
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 2)


register_class(ClassSpec(
    class_id="phoenix_avatar",
    name="Celestial Phoenix",
    pack="Mythology",
    tagline="Immortal firebird radiating 12-tile sunlight, constant regen & rebirth.",
    color=(255, 155, 55),
    base_hp=112, base_mp=95, base_atk=14, base_def=5, base_crit=0.16, base_spell_pwr=21,
    base_minion_cap=2, base_vision=12, attack_range=5,
    stat_weights={"spell_pwr": 3.4, "max_hp": 1.6, "crit": 120.0},
    passive_name="Undying Flame",
    passive_desc="12-tile blazing aura & regenerates +3 HP and +2 MP every single turn.",
    abilities=[
        AbilitySpec("snova", "Supernova Wings", 15, 3, "Radius-4 solar inferno + heals 25% Max HP.", "aoe", _supernova_wings),
        AbilitySpec("srebirth", "Solar Rebirth", 18, 7, "Heal 75% Max HP + 5-turn Rage & Shield!", "heal", _solar_rebirth),
        AbilitySpec("ephoenix", "Ember Phoenix", 14, 6, "Summon a healing Ember Phoenix companion.", "summon", _ember_spirit),
    ],
    on_turn=_phoenix_turn,
))
