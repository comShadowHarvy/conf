"""Sci-Fi & Cyber Class Pack (6 Classes): Netrunner, Titan Mech Pilot, Chronomancer, Nanite Swarm, Star Marine, Psionic Esper."""

from __future__ import annotations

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

# --- 1. Cyber Netrunner ------------------------------------------------------

def _short_circuit(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    dmg = 24 + int(gs.total_stats()["spell_pwr"] * 2.2)
    deal_ability_damage(gs, tgt, dmg, color=(75, 245, 255), glyph="!", ignore_def=True)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"QUICKHACK: Short-Circuit fries {tgt.name} for {dmg} true dmg & stuns 2t!", (75, 245, 255))
    return True


def _sys_overheat(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.9)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(255, 135, 65), glyph="#")
        e.defense = max(0, e.defense - 2)
    gs.add_log(f"QUICKHACK: System Overheat melts {min(5, len(foes))} target(s)!", (255, 145, 75))
    return True


def _spider_bot(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Combat Spider-Bot", "x", (85, 245, 235),
        hp=44 + st["spell_pwr"], atk=14 + st["spell_pwr"] // 2, defense=5, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Deployed an autonomous range-6 Combat Spider-Bot!", (85, 245, 235))
    return True


register_class(ClassSpec(
    class_id="netrunner",
    name="Cyber Netrunner",
    pack="Sci-Fi",
    tagline="Uploads Short-Circuit quickhacks & deploys Combat Spider-Bots.",
    color=(65, 245, 255),
    base_hp=94, base_mp=100, base_atk=12, base_def=4, base_crit=0.18, base_spell_pwr=21,
    base_minion_cap=3, base_vision=13, attack_range=7,
    stat_weights={"spell_pwr": 3.2, "max_mp": 0.45, "vision": 3.5},
    passive_name="Neural Deck",
    passive_desc="13-tile scanner vision, +3 RAM (MP) per turn & range-7 smartgun.",
    abilities=[
        AbilitySpec("scirc", "Short-Circuit", 12, 2, "Range-10 true-dmg neural fry + 2t stun.", "damage", _short_circuit),
        AbilitySpec("overheat", "System Overheat", 14, 3, "Thermal breach hitting & melting DEF on 5 foes.", "aoe", _sys_overheat),
        AbilitySpec("spider", "Spider-Bot", 16, 5, "Deploy a range-6 Combat Spider-Bot.", "summon", _spider_bot),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))

# --- 2. Titan Mech Pilot -----------------------------------------------------

def _missile_salvo(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 1.9 + 12)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(255, 165, 55), glyph="#")
    gs.add_log(f"MISSILE SALVO locks onto {min(5, len(foes))} target(s) for {dmg} blast dmg!", (255, 165, 55))
    return True


def _orbital_laser(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.5 + st["spell_pwr"] * 1.6)
    deal_ability_damage(gs, tgt, dmg, color=(95, 225, 255), glyph="|", ignore_def=True)
    gs.add_log(f"CORE LASER beam melts {tgt.name} for {dmg} true dmg!", (95, 225, 255))
    return True


def _repair_drone(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Repair Drone", "d", (115, 245, 195),
        hp=52 + st["defense"] * 2, atk=12 + st["spell_pwr"] // 2, defense=6, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("Launched an automated Hull Repair Drone!", (115, 245, 195))
    return True


register_class(ClassSpec(
    class_id="mech_pilot",
    name="Titan Mech Pilot",
    pack="Sci-Fi",
    tagline="Heavy armored Titan chassis with Missile Salvos & Repair Drones.",
    color=(255, 175, 70),
    base_hp=185, base_mp=70, base_atk=17, base_def=11, base_crit=0.12, base_spell_pwr=12,
    base_minion_cap=2, base_vision=11, attack_range=5,
    stat_weights={"defense": 3.4, "max_hp": 0.50, "atk": 3.0},
    passive_name="Titan Plating",
    passive_desc="Massive 185 HP & 11 DEF armored cockpit with range-5 autocannon.",
    abilities=[
        AbilitySpec("salvo", "Missile Salvo", 14, 3, "Fire homing rockets at up to 5 visible foes.", "aoe", _missile_salvo),
        AbilitySpec("claser", "Core Laser", 14, 3, "Armor-melting true-damage energy beam.", "damage", _orbital_laser),
        AbilitySpec("rdrone", "Repair Drone", 16, 6, "Deploy a Repair Drone that welds your hull.", "summon", _repair_drone),
    ],
))

# --- 3. Chronomancer ---------------------------------------------------------

def _time_freeze(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 12)
    if not foes:
        return False
    dmg = 16 + int(gs.total_stats()["spell_pwr"] * 1.5)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(155, 225, 255), glyph="*", ignore_def=True)
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"TIME FREEZE! Halted {len(foes)} visible enemy(s) in stasis for 2 turns!", (155, 225, 255))
    return True


def _temporal_echo(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Temporal Echo", "@", (145, 215, 255),
        hp=55 + st["max_hp"] // 3, atk=int(st["atk"] + st["spell_pwr"] // 2), defense=5, attack_range=5, ai_role="ranged", ttl=18,
    )
    if m is None:
        return False
    gs.add_log("Pulled a Temporal Echo of yourself from 5 seconds in the future!", (145, 215, 255))
    return True


def _time_rewind(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.60), (165, 235, 255))
    gs.player.buffs["shield"] = 4
    gs.add_log(f"REWIND! Reversed wounds (+{healed} HP) & gained 4t Chrono-Shield!", (165, 235, 255))
    return True


register_class(ClassSpec(
    class_id="chronomancer",
    name="Chronomancer",
    pack="Sci-Fi",
    tagline="Freezes entire rooms in stasis, rewinds wounds & pulls future clones.",
    color=(145, 220, 255),
    base_hp=98, base_mp=95, base_atk=12, base_def=4, base_crit=0.16, base_spell_pwr=20,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.2, "max_mp": 0.45, "max_hp": 0.38},
    passive_name="Temporal Loop",
    passive_desc="Regenerates +3 MP/turn and controls battlefield tempo with room-wide stuns.",
    abilities=[
        AbilitySpec("tfreeze", "Time Freeze", 16, 4, "Damage & stun EVERY visible enemy for 2 turns!", "aoe", _time_freeze),
        AbilitySpec("techo", "Temporal Echo", 16, 5, "Summon a future ranged clone of yourself.", "summon", _temporal_echo),
        AbilitySpec("rewind", "Time Rewind", 14, 5, "Restore 60% Max HP + 4-turn Chrono-Shield.", "heal", _time_rewind),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))

# --- 4. Nanite Swarm ---------------------------------------------------------

def _nano_start(gs: GameState) -> None:
    spawn_minion(gs, "Nanite Cloud", "n", (105, 250, 205), hp=32, atk=10, defense=3, ai_role="melee")
    spawn_minion(gs, "Nanite Cloud", "n", (105, 250, 205), hp=32, atk=10, defense=3, ai_role="melee")


def _grey_goo(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        foes = visible_enemies(gs, 6)[:4]
    if not foes:
        return False
    dmg = 18 + int(gs.total_stats()["spell_pwr"] * 1.8)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(95, 250, 195), glyph="~", lifesteal_ratio=0.55)
    gs.add_log(f"Grey Goo Wave dissolves {len(foes)} foe(s) & harvests 55% biomass!", (95, 250, 195))
    return True


def _replicate_swarm(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Nanite Cloud", "n", (105, 250, 205),
            hp=36 + st["spell_pwr"], atk=12 + st["spell_pwr"] // 2, defense=3, ai_role="melee",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"Self-replicated {cnt} new Nanite Cloud(s)!", (105, 250, 205))
        return True
    return False


def _nano_carapace(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 5
    heal_actor(gs, gs.player, 26 + gs.total_stats()["spell_pwr"], (115, 255, 215))
    gs.add_log("Nanite Carapace hardens around you (+5t Shield & cellular repair)!", (115, 255, 215))
    return True


register_class(ClassSpec(
    class_id="nanomancer",
    name="Nanite Swarm",
    pack="Sci-Fi",
    tagline="Self-replicating grey-goo swarm host with 55% biomass drain.",
    color=(95, 250, 200),
    base_hp=108, base_mp=80, base_atk=13, base_def=5, base_lifesteal=0.12, base_spell_pwr=17,
    base_minion_cap=5, base_minion_pwr=4, base_vision=10, attack_range=4,
    stat_weights={"minion_cap": 28.0, "minion_pwr": 3.4, "lifesteal": 130.0},
    passive_name="Grey Goo",
    passive_desc="Starts with 2 Nanite Clouds, 5-minion swarm cap & 12% native lifesteal.",
    abilities=[
        AbilitySpec("ggoo", "Grey Goo Wave", 12, 3, "Dissolve nearby foes with 55% lifesteal.", "aoe", _grey_goo),
        AbilitySpec("repli", "Replicate Swarm", 14, 4, "Spawn 2 self-replicating Nanite Clouds.", "summon", _replicate_swarm),
        AbilitySpec("ncara", "Nanite Carapace", 10, 4, "5-turn Shield + cellular repair heal.", "heal", _nano_carapace),
    ],
    on_start=_nano_start,
))

# --- 5. Star Marine ----------------------------------------------------------

def _bolter_burst(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    st = gs.total_stats()
    total = 0
    for _ in range(3):
        if not tgt.alive:
            break
        total += deal_ability_damage(gs, tgt, int(st["atk"] * 0.95), color=(255, 205, 85), glyph="*")
    gs.add_log(f"BOLTER BURST hammers {tgt.name} with 3 explosive shells ({total} dmg)!", (255, 205, 85))
    return True


def _frag_grenade(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 7)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.1 + 10)
    hits = enemies_in_radius(gs, tgt.pos, 2)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(255, 130, 55), glyph="#")
    gs.add_log(f"FRAG OUT! Shrapnel blasts {len(hits)} foe(s) for {dmg} dmg!", (255, 135, 65))
    return True


def _drop_sentry(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Drop-Pod Sentry", "S", (135, 195, 255),
        hp=60 + st["defense"] * 2, atk=16 + st["atk"] // 3, defense=7, attack_range=7, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Orbital Drop-Pod deploys a heavy range-7 Autocannon Sentry!", (135, 195, 255))
    return True


register_class(ClassSpec(
    class_id="space_marine",
    name="Star Marine",
    pack="Sci-Fi",
    tagline="Power-armored shock trooper with Bolter Bursts, Frags & Drop Sentries.",
    color=(115, 175, 255),
    base_hp=152, base_mp=60, base_atk=17, base_def=9, base_crit=0.16,
    base_minion_cap=2, base_vision=11, attack_range=6,
    stat_weights={"atk": 3.2, "defense": 3.0, "max_hp": 0.45},
    passive_name="Ceramite Armor",
    passive_desc="152 HP, 9 DEF Power Armor & range-6 heavy bolter.",
    abilities=[
        AbilitySpec("bolter", "Bolter Burst", 10, 2, "Fire 3 rapid shells at nearest target (range 8).", "damage", _bolter_burst),
        AbilitySpec("frag", "Frag Grenade", 12, 3, "Radius-2 explosive grenade blast.", "aoe", _frag_grenade),
        AbilitySpec("sentry", "Drop Sentry", 16, 6, "Call down an armored range-7 Sentry turret.", "summon", _drop_sentry),
    ],
))

# --- 6. Psionic Esper --------------------------------------------------------

def _mind_crush(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 11)
    if tgt is None:
        return False
    dmg = 26 + int(gs.total_stats()["spell_pwr"] * 2.3)
    deal_ability_damage(gs, tgt, dmg, color=(235, 120, 255), glyph="!", ignore_def=True)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"MIND CRUSH shatters {tgt.name}'s psyche for {dmg} true dmg & stuns 2t!", (235, 120, 255))
    return True


def _tk_slam(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 8)
    if not foes:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.9)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(215, 145, 255), glyph="#")
    gs.add_log(f"Telekinetic Slam crushes {min(5, len(foes))} foe(s) against the walls!", (215, 145, 255))
    return True


def _astral_proj(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Psionic Avatar", "P", (235, 145, 255),
        hp=46 + st["spell_pwr"] * 2, atk=16 + st["spell_pwr"] // 2, defense=4, attack_range=7, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Projected a glowing Psionic Avatar across the room!", (235, 145, 255))
    return True


register_class(ClassSpec(
    class_id="psion",
    name="Psionic Esper",
    pack="Sci-Fi",
    tagline="Telepathic powerhouse with 13-tile sight, Mind Crush & TK Slams.",
    color=(230, 125, 255),
    base_hp=92, base_mp=105, base_atk=12, base_def=4, base_crit=0.18, base_spell_pwr=22,
    base_minion_cap=2, base_vision=13, attack_range=7,
    stat_weights={"spell_pwr": 3.4, "vision": 3.5, "crit": 115.0},
    passive_name="Telepathic Radar",
    passive_desc="13-tile sight radius, range-7 mind bolts & +3 MP/turn.",
    abilities=[
        AbilitySpec("mcrush", "Mind Crush", 14, 3, "Range-11 true-dmg psychic nuke + 2t stun.", "damage", _mind_crush),
        AbilitySpec("tkslam", "TK Slam", 14, 3, "Telekinetic wave crushing up to 5 visible enemies.", "aoe", _tk_slam),
        AbilitySpec("pavatar", "Psionic Avatar", 16, 6, "Summon a range-7 Psionic Avatar.", "summon", _astral_proj),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))
