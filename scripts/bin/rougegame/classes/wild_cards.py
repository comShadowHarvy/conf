"""Wild Card Expansion Pack (6 Classes):
D&D (Draconic Sorcerer, Gloomstalker), Pathfinder (Psychic), Meme (Goblin CEO, Raccoon Trenchcoat), OP (Patch Notes God).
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

# --- 1. Draconic Sorcerer (D&D) ----------------------------------------------

def _twinned_disintegrate(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = 30 + int(gs.total_stats()["spell_pwr"] * 2.5)
    for e in foes[:2]:
        deal_ability_damage(gs, e, dmg, color=(255, 115, 165), glyph="!", ignore_def=True)
    gs.add_log(f"TWINNED DISINTEGRATE vaporizes {min(2, len(foes))} foe(s) for {dmg} true dmg!", (255, 115, 165))
    return True


def _draconic_wings(gs: GameState, _actor: Actor) -> bool:
    if not teleport_actor_random(gs, gs.player, 3, 7):
        return False
    gs.player.buffs["shield"] = 4
    gs.player.buffs["rage"] = 4
    gs.add_log("Draconic Wings! Soared across the battlefield (+Shield & +Rage)!", (255, 145, 95))
    return True


def _wyrmling_ally(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Red Wyrmling", "d", (255, 105, 85),
        hp=65 + st["spell_pwr"], atk=17 + st["spell_pwr"] // 2, defense=5, attack_range=5, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Summoned a fire-breathing Red Wyrmling!", (255, 105, 85))
    return True


register_class(ClassSpec(
    class_id="draconic_sorcerer",
    name="Draconic Sorcerer",
    pack="D&D",
    tagline="Metamagic twin-spell caster with dragon scales & Wyrmling allies.",
    color=(255, 115, 135),
    base_hp=104, base_mp=95, base_atk=12, base_def=6, base_crit=0.18, base_spell_pwr=23,
    base_minion_cap=2, base_vision=10, attack_range=6,
    stat_weights={"spell_pwr": 3.6, "crit": 130.0, "defense": 2.0},
    passive_name="Draconic Resilience",
    passive_desc="Natural 6 DEF dragon scales & +3 MP/turn sorcery font.",
    abilities=[
        AbilitySpec("twindis", "Twinned Disintegrate", 16, 3, "Blast up to 2 visible foes for massive true damage.", "aoe", _twinned_disintegrate),
        AbilitySpec("dwings", "Draconic Wings", 11, 4, "Fly to a safe tile with 4t Shield & 4t Rage.", "blink", _draconic_wings),
        AbilitySpec("wyrmling", "Red Wyrmling", 14, 6, "Summon a range-5 fire-breathing Red Wyrmling.", "summon", _wyrmling_ally),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))

# --- 2. Gloomstalker (D&D) ---------------------------------------------------

def _dread_ambush(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 3.2) + 16
    deal_ability_damage(gs, tgt, dmg, color=(155, 125, 245), glyph="!", ignore_def=True)
    gs.add_log(f"DREAD AMBUSH deletes {tgt.name} from the dark for {dmg} true dmg!", (155, 125, 245))
    return True


def _umbral_shroud(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["stealth"] = 4
    gs.player.buffs["rage"] = 5
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.25), (165, 135, 255))
    gs.add_log(f"Umbral Sight! 4t Stealth, 5t Rage & +{healed} HP!", (165, 135, 255))
    return True


def _shadow_panther(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Shadow Panther", "p", (145, 115, 225),
        hp=62 + st["atk"], atk=18 + st["atk"] // 2, defense=4, ai_role="fast",
    )
    if m is None:
        return False
    gs.add_log("Summoned a silent Shadow Panther stalker!", (145, 115, 225))
    return True


register_class(ClassSpec(
    class_id="gloomstalker",
    name="Gloomstalker",
    pack="D&D",
    tagline="Pitch-black ambush ranger with 12-tile darkvision & 30% base crit.",
    color=(155, 125, 245),
    base_hp=106, base_mp=68, base_atk=19, base_def=4, base_crit=0.30, base_spell_pwr=10,
    base_minion_cap=2, base_vision=12, attack_range=6,
    stat_weights={"atk": 3.6, "crit": 175.0, "vision": 3.0},
    passive_name="Umbral Hunter",
    passive_desc="12-tile darkvision, range-6 duskbow & lethal 30% base Crit!",
    abilities=[
        AbilitySpec("dambush", "Dread Ambush", 13, 3, "Range-8 3.2x ATK true-damage shadow assassination.", "damage", _dread_ambush),
        AbilitySpec("ushroud", "Umbral Sight", 11, 5, "Enter 4t Stealth, 5t Rage & heal 25% HP.", "buff", _umbral_shroud),
        AbilitySpec("spanther", "Shadow Panther", 13, 6, "Summon a high-speed Shadow Panther.", "summon", _shadow_panther),
    ],
))

# --- 3. Psychic Mind-Bender (Pathfinder) -------------------------------------

def _tk_rend(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    dmg = 24 + int(gs.total_stats()["spell_pwr"] * 2.2)
    hits = enemies_in_radius(gs, tgt.pos, 3)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(215, 115, 255), glyph="#", ignore_def=True)
    gs.add_log(f"TELEKINETIC REND tears {len(hits)} foe(s) for {dmg} true psychic dmg!", (215, 115, 255))
    return True


def _unleash_psyche(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["rage"] = 6
    gs.player.buffs["shield"] = 4
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 30)
    gs.add_log("UNLEASH PSYCHE! +30 MP, 6t Rage & 4t Psychic Barrier!", (225, 145, 255))
    return True


def _astral_thoughtform(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Thoughtform", "t", (205, 155, 255),
        hp=56 + st["spell_pwr"], atk=18 + st["spell_pwr"] // 2, defense=4, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Projected a range-6 Astral Thoughtform construct!", (205, 155, 255))
    return True


register_class(ClassSpec(
    class_id="psychic",
    name="Unleashed Psychic",
    pack="Pathfinder",
    tagline="PF2e mind-caster unleashing true-damage Telekinetic Rends & Psyche bursts.",
    color=(215, 125, 255),
    base_hp=94, base_mp=105, base_atk=12, base_def=3, base_crit=0.16, base_spell_pwr=24,
    base_minion_cap=2, base_vision=11, attack_range=7,
    stat_weights={"spell_pwr": 3.8, "max_mp": 1.3, "crit": 120.0},
    passive_name="Infinite Mind",
    passive_desc="11-tile mind-sense, range-7 psi-bolts & +3 MP/turn.",
    abilities=[
        AbilitySpec("tkrend", "Telekinetic Rend", 15, 3, "Range-10 radius-3 true psychic AoE.", "aoe", _tk_rend),
        AbilitySpec("upsyche", "Unleash Psyche", 8, 6, "Gain +30 MP, 6t Rage & 4t Shield!", "buff", _unleash_psyche),
        AbilitySpec("thoughtf", "Thoughtform", 14, 5, "Summon a range-6 Astral Thoughtform.", "summon", _astral_thoughtform),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))

# --- 4. Goblin CEO (Meme) ----------------------------------------------------

def _hostile_takeover(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    gold_bonus = min(140, gs.gold // 12)
    dmg = 22 + gs.total_stats()["atk"] + gold_bonus
    deal_ability_damage(gs, tgt, dmg, color=(255, 225, 65), glyph="$", ignore_def=True)
    gs.gold += 35
    gs.add_log(f"HOSTILE TAKEOVER! {dmg} true capital dmg to {tgt.name} (+35g dividend)!", (255, 225, 65))
    return True


def _synergy_interns(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    n = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Unpaid Intern", "i", (145, 235, 115),
            hp=26 + st["minion_pwr"], atk=17 + st["atk"] // 2, defense=1, ai_role="bomber", ttl=16,
        )
        if m is not None:
            n += 1
    if n == 0:
        return False
    gs.add_log(f"Disrupted the dungeon with {n} explosive Unpaid Intern(s)!", (145, 235, 115))
    return True


def _golden_parachute(gs: GameState, _actor: Actor) -> bool:
    if not teleport_actor_random(gs, gs.player, 4, 9):
        return False
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.50), (255, 225, 75))
    gs.player.buffs["shield"] = 5
    gs.gold += 50
    gs.add_log(f"GOLDEN PARACHUTE! Bailed out (+{healed} HP, 5t Shield, +50g bonus)!", (255, 225, 75))
    return True


register_class(ClassSpec(
    class_id="goblin_ceo",
    name="Goblin CEO",
    pack="Meme",
    tagline="Venture-capitalist goblin with Hostile Takeovers & Unpaid Interns.",
    color=(145, 235, 105),
    base_hp=102, base_mp=78, base_atk=15, base_def=4, base_crit=0.20, base_spell_pwr=15,
    base_minion_cap=4, base_vision=10, attack_range=4,
    stat_weights={"atk": 3.0, "crit": 135.0, "minion_cap": 24.0},
    passive_name="Quarterly Earnings",
    passive_desc="Extracts +25 bonus Gold on every kill; Hostile Takeover scales with Gold!",
    abilities=[
        AbilitySpec("takeover", "Hostile Takeover", 12, 2, "Gold-scaling true dmg nuke + steals +35g.", "damage", _hostile_takeover),
        AbilitySpec("interns", "Unpaid Interns", 13, 5, "Deploy 3 explosive Unpaid Interns.", "summon", _synergy_interns),
        AbilitySpec("gparach", "Golden Parachute", 12, 6, "Bail out to safety: +50% HP, 5t Shield & +50g!", "blink", _golden_parachute),
    ],
    on_kill=lambda gs, _k, _v: setattr(gs, "gold", gs.gold + 25),
))

# --- 5. Raccoons in a Trenchcoat (Meme) --------------------------------------

def _trash_lid(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    gs.player.buffs["shield"] = 5
    dmg = int(gs.total_stats()["atk"] * 1.9) + 10
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(195, 205, 215), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"CLANG! Trash Can Lid grants 5t Shield & stuns {len(foes)} foe(s)!", (195, 205, 215))
    return True


def _scatter_raccoons(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    n = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Feral Raccoon", "r", (175, 180, 195),
            hp=38 + st["minion_pwr"] * 2, atk=14 + st["atk"] // 2, defense=3, ai_role="fast", ttl=20,
        )
        if m is not None:
            n += 1
    gs.player.buffs["stealth"] = 3
    gs.add_log(f"SCATTER!! {n} Feral Raccoon(s) burst out of the trenchcoat (3t Stealth)!", (185, 195, 210))
    return True


def _dumpster_feast(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.45), (125, 245, 145))
    gs.player.buffs["rage"] = 5
    gs.add_log(f"Dumpster Feast! Ate suspicious floor pizza (+{healed} HP & 5t Rage)!", (125, 245, 145))
    return True


def _trenchcoat_start(gs: GameState) -> None:
    for _ in range(2):
        spawn_minion(gs, "Trash Panda", "r", (175, 185, 200), hp=36, atk=11, defense=2, ai_role="fast")


register_class(ClassSpec(
    class_id="trenchcoat_raccoons",
    name="Trenchcoat Raccoons",
    pack="Meme",
    tagline="Definitely one normal human adventurer (actually 4 rabid raccoons).",
    color=(185, 195, 210),
    base_hp=114, base_mp=68, base_atk=16, base_def=5, base_crit=0.22, base_lifesteal=0.12, base_spell_pwr=10,
    base_minion_cap=4, base_minion_pwr=3, base_vision=10, attack_range=1,
    stat_weights={"atk": 3.2, "minion_cap": 25.0, "crit": 135.0},
    passive_name="Definitely Human",
    passive_desc="Starts with 2 Trash Pandas & a 4-raccoon swarm cap.",
    abilities=[
        AbilitySpec("trashlid", "Trash Can Lid", 10, 3, "5t Shield + radius-2 metallic bash & 2t stun.", "aoe", _trash_lid),
        AbilitySpec("rscatter", "SCATTER!!", 13, 5, "Burst 3 Feral Raccoons from the coat + 3t Stealth!", "summon", _scatter_raccoons),
        AbilitySpec("dfeast", "Dumpster Feast", 11, 5, "Heal 45% Max HP & gain 5-turn Rabid Rage.", "heal", _dumpster_feast),
    ],
    on_start=_trenchcoat_start,
))

# --- 6. Patch Notes God (Overpowered) ----------------------------------------

def _delete_mechanics(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 14)
    if not foes:
        return False
    dmg = 75 + int(gs.total_stats()["spell_pwr"] * 3.5)
    for e in foes:
        e.defense = 0
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 3)
        deal_ability_damage(gs, e, dmg, color=(95, 255, 225), glyph="!", ignore_def=True)
    gs.add_log(f"PATCH 9.9: Deleted mechanics on {len(foes)} foe(s) (0 DEF, 3t stun, {dmg} true dmg)!", (95, 255, 225))
    return True


def _spawn_raid_party(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    roles = (("Raid Tank", "T", "tank", 1), ("Raid Healer", "H", "healer", 5), ("Raid DPS", "D", "ranged", 6))
    n = 0
    for nm, gl, role, rng_a in roles:
        m = spawn_minion(
            gs, nm, gl, (115, 255, 235),
            hp=130 + st["spell_pwr"] * 2, atk=28 + st["spell_pwr"] // 2, defense=10,
            attack_range=rng_a, ai_role=role,
        )
        if m is not None:
            n += 1
    if n == 0:
        return False
    gs.add_log(f"PATCH 9.9: Spawned a {n}-hero Raid Party (Tank + Healer + DPS)!", (115, 255, 235))
    return True


def _buff_self_500(gs: GameState, _actor: Actor) -> bool:
    gs.player.hp = gs.player.max_hp
    gs.player.mp = gs.player.max_mp
    gs.player.buffs["rage"] = 8
    gs.player.buffs["shield"] = 8
    gs.player.buffs["surge"] = 8
    gs.add_log("PATCH 9.9: Buffed self +500% (Full HP/MP + 8t Rage/Shield/Surge)!", (255, 245, 95))
    return True


def _patch_turn(gs: GameState) -> None:
    gs.player.hp = min(gs.player.max_hp, gs.player.hp + 10)
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 5)


register_class(ClassSpec(
    class_id="patch_notes",
    name="Patch Notes God",
    pack="Overpowered",
    tagline="[OP] Writes live balance patches mid-combat & spawns full Raid Parties.",
    color=(95, 255, 225),
    base_hp=215, base_mp=150, base_atk=28, base_def=11, base_crit=0.40, base_lifesteal=0.20, base_spell_pwr=34,
    base_minion_cap=4, base_minion_pwr=10, base_vision=14, attack_range=7,
    stat_weights={"spell_pwr": 4.0, "atk": 3.5, "crit": 150.0},
    passive_name="Live Hotfix Aura",
    passive_desc="[OP] Regenerates +10 HP & +5 MP every turn with 40% Crit & 14-tile sight.",
    abilities=[
        AbilitySpec("delmech", "Delete Mechanics", 18, 3, "Zero DEF, 3t stun & massive true dmg to EVERY visible foe!", "aoe", _delete_mechanics),
        AbilitySpec("raidpty", "Spawn Raid Party", 18, 6, "Summon an elite Tank + Healer + DPS Raid Party.", "summon", _spawn_raid_party),
        AbilitySpec("buff500", "Buff Self +500%", 0, 6, "Full HP/MP restore + 8t Rage, Shield & Surge!", "heal", _buff_self_500),
    ],
    on_turn=_patch_turn,
))
