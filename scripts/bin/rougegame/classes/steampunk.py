"""Steampunk Class Pack (6 Classes):
Clockwork Artificer, Aether Aeronaut, Steam Juggernaut, Tesla Arcanist, Chrono-Watchmaker, Railgun Sniper.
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

# --- 1. Clockwork Artificer --------------------------------------------------

def _brass_automaton(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Brass Automaton", "A", (235, 185, 95),
        hp=120 + st["minion_pwr"] * 3, atk=16 + st["minion_pwr"], defense=9, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Deployed an armored Brass Automaton!", (235, 185, 95))
    return True


def _tesla_turret(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Tesla Coil", "t", (125, 225, 255),
        hp=52 + st["spell_pwr"], atk=17 + st["spell_pwr"] // 2, defense=5, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Anchored a crackling Range-6 Tesla Coil turret!", (125, 225, 255))
    return True


def _overclock_gears(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["surge"] = 6
    gs.player.buffs["shield"] = 4
    n = 0
    for m in gs.minions:
        if m.alive:
            heal_actor(gs, m, int(m.max_hp * 0.60), (245, 205, 95))
            n += 1
    gs.add_log(f"Overclock Gears! +Surge, +Shield & repaired {n} construct(s)!", (245, 205, 95))
    return True


def _artificer_start(gs: GameState) -> None:
    spawn_minion(gs, "Brass Automaton", "A", (235, 185, 95), hp=95, atk=13, defense=7, ai_role="tank")


register_class(ClassSpec(
    class_id="clockwork_artificer",
    name="Clockwork Artificer",
    pack="Steampunk",
    tagline="Master brass engineer fielding Automatons & Tesla Coil turrets.",
    color=(235, 185, 95),
    base_hp=112, base_mp=85, base_atk=13, base_def=6, base_crit=0.10, base_spell_pwr=17,
    base_minion_cap=4, base_minion_pwr=5, base_vision=10, attack_range=4,
    stat_weights={"minion_cap": 28.0, "minion_pwr": 4.2, "spell_pwr": 2.5},
    passive_name="Master Tinkerer",
    passive_desc="Starts with a Brass Automaton & generates +2 MP/turn.",
    abilities=[
        AbilitySpec("bauto", "Brass Automaton", 15, 6, "Deploy an armored Brass Automaton tank.", "summon", _brass_automaton),
        AbilitySpec("tcoil", "Tesla Coil", 13, 5, "Deploy a range-6 lightning Tesla Coil turret.", "summon", _tesla_turret),
        AbilitySpec("overclk", "Overclock Gears", 12, 5, "Buff Surge + Shield & repair all constructs 60% HP.", "buff", _overclock_gears),
    ],
    on_start=_artificer_start,
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
))

# --- 2. Aether Aeronaut ------------------------------------------------------

def _carpet_bomb(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    dmg = 24 + int(gs.total_stats()["atk"] * 1.45) + gs.total_stats()["spell_pwr"]
    hits = enemies_in_radius(gs, tgt.pos, 3)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(255, 165, 65), glyph="#")
    gs.add_log(f"CARPET BOMB blasts {len(hits)} foe(s) for {dmg} explosive dmg!", (255, 165, 65))
    return True


def _jetpack_leap(gs: GameState, _actor: Actor) -> bool:
    if not teleport_actor_random(gs, gs.player, 4, 8):
        return False
    gs.player.buffs["shield"] = 4
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    for e in foes:
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"Jetpack Thrusters! Repositioned + 4t Shield (stunned {len(foes)} nearby)!", (135, 225, 255))
    return True


def _sky_drone(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Airship Drone", "d", (185, 225, 245),
        hp=50 + st["atk"], atk=16 + st["atk"] // 2, defense=4, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Launched an armed brass Airship Drone!", (185, 225, 245))
    return True


register_class(ClassSpec(
    class_id="aether_aeronaut",
    name="Aether Aeronaut",
    pack="Steampunk",
    tagline="Jetpack sky-pirate with 12-tile aerial vision, Carpet Bombs & Drones.",
    color=(165, 215, 245),
    base_hp=104, base_mp=75, base_atk=16, base_def=4, base_crit=0.18, base_spell_pwr=15,
    base_minion_cap=2, base_vision=12, attack_range=6,
    stat_weights={"atk": 3.0, "spell_pwr": 2.4, "crit": 125.0},
    passive_name="Aerial Vantage",
    passive_desc="12-tile eagle-eye vision & range-6 Aether Carbine.",
    abilities=[
        AbilitySpec("cbomb", "Carpet Bomb", 14, 3, "Range-10 radius-3 explosive bombing run.", "aoe", _carpet_bomb),
        AbilitySpec("jetpack", "Jetpack Thrusters", 10, 4, "Blast-leap away, gain 4t Shield & stun landing foes.", "blink", _jetpack_leap),
        AbilitySpec("skydrone", "Airship Drone", 13, 5, "Launch a range-6 Airship Drone wingman.", "summon", _sky_drone),
    ],
))

# --- 3. Steam Juggernaut -----------------------------------------------------

def _piston_slam(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.15) + gs.total_stats()["defense"] * 2
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 195, 95), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"PISTON SLAM crushes {len(foes)} foe(s) for {dmg} dmg & 2t stun!", (255, 195, 95))
    return True


def _pressure_vent(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 6
    gs.player.buffs["rage"] = 5
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    dmg = 18 + gs.total_stats()["defense"] * 2
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(225, 235, 245), glyph="*", ignore_def=True)
    gs.add_log(f"Pressure Vent! +6t Shield, +5t Rage & scalded {len(foes)} foe(s)!", (225, 235, 245))
    return True


def _boiler_bot(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Boiler-Bomb Bot", "b", (255, 145, 75),
        hp=44 + st["defense"] * 2, atk=22 + st["atk"] // 2, defense=5, ai_role="bomber",
    )
    if m is None:
        return False
    gs.add_log("Ejected a pressurized Boiler-Bomb Bot!", (255, 145, 75))
    return True


register_class(ClassSpec(
    class_id="steam_juggernaut",
    name="Steam Juggernaut",
    pack="Steampunk",
    tagline="Walking brass boiler-suit with 11 base DEF, Piston Slams & Steam Vents.",
    color=(225, 165, 85),
    base_hp=152, base_mp=55, base_atk=17, base_def=11, base_crit=0.08, base_spell_pwr=8,
    base_minion_cap=2, base_vision=8, attack_range=1,
    stat_weights={"defense": 3.8, "max_hp": 1.8, "atk": 3.0},
    passive_name="Riveted Boilerplate",
    passive_desc="Colossal 11 base DEF & 152 HP; Piston Slam scales with your DEF!",
    abilities=[
        AbilitySpec("pslam", "Piston Slam", 12, 3, "Radius-2 DEF-scaling hydraulic slam + 2t stun.", "aoe", _piston_slam),
        AbilitySpec("pvent", "Pressure Vent", 13, 6, "6t Shield + 5t Rage + scalding radius-3 steam burst.", "buff", _pressure_vent),
        AbilitySpec("bbot", "Boiler-Bomb Bot", 11, 5, "Eject a high-damage explosive Boiler-Bomb Bot.", "summon", _boiler_bot),
    ],
))

# --- 4. Tesla Arcanist -------------------------------------------------------

def _arc_discharge(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 10)
    if not foes:
        return False
    dmg = 22 + int(gs.total_stats()["spell_pwr"] * 2.1)
    for e in foes[:5]:
        e.defense = max(0, e.defense - 3)
        deal_ability_damage(gs, e, dmg, color=(115, 225, 255), glyph="!", ignore_def=True)
    gs.add_log(f"ARC DISCHARGE zaps {min(5, len(foes))} foe(s) for {dmg} true dmg (-3 DEF)!", (115, 225, 255))
    return True


def _static_cage(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = 12 + gs.total_stats()["spell_pwr"]
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(155, 245, 255), glyph="*")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"Static Cage locks down ALL {len(foes)} visible foe(s) for 2 turns!", (155, 245, 255))
    return True


def _lightning_orb(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Ball Lightning", "o", (145, 240, 255),
        hp=46 + st["spell_pwr"], atk=17 + st["spell_pwr"] // 2, defense=3, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Manifested a floating Ball Lightning orb!", (145, 240, 255))
    return True


def _tesla_on_hit(gs: GameState, _attacker: Actor, defender: Actor, dmg: int) -> None:
    nearby = [e for e in enemies_in_radius(gs, defender.pos, 3) if e is not defender and e.alive]
    if nearby:
        arc = max(4, dmg // 2)
        deal_ability_damage(gs, nearby[0], arc, color=(125, 235, 255), glyph="!", ignore_def=True)


register_class(ClassSpec(
    class_id="tesla_arcanist",
    name="Tesla Arcanist",
    pack="Steampunk",
    tagline="High-voltage coil-mage whose attacks chain lightning to nearby foes.",
    color=(115, 230, 255),
    base_hp=96, base_mp=95, base_atk=12, base_def=4, base_crit=0.16, base_spell_pwr=22,
    base_minion_cap=2, base_vision=10, attack_range=6,
    stat_weights={"spell_pwr": 3.6, "crit": 120.0},
    passive_name="Arc Conductor",
    passive_desc="Every attack arcs 50% true lightning damage to a nearby foe.",
    abilities=[
        AbilitySpec("arcd", "Arc Discharge", 15, 3, "Hit up to 5 foes for true shock dmg & -3 DEF.", "aoe", _arc_discharge),
        AbilitySpec("scage", "Static Cage", 15, 5, "Paralyze EVERY visible enemy for 2 turns.", "aoe", _static_cage),
        AbilitySpec("lorb", "Ball Lightning", 13, 5, "Summon a range-6 Ball Lightning spirit.", "summon", _lightning_orb),
    ],
    on_hit=_tesla_on_hit,
))

# --- 5. Chrono-Watchmaker ----------------------------------------------------

def _pendulum_strike(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 5)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.8) + 12
    deal_ability_damage(gs, tgt, dmg, color=(255, 225, 115), glyph="!", ignore_def=True)
    for k in list(gs.player.cooldowns.keys()):
        if k != "pendul" and gs.player.cooldowns[k] > 0:
            gs.player.cooldowns[k] -= 1
    gs.add_log(f"Pendulum Strike hits {tgt.name} for {dmg} true dmg & speeds up cooldowns!", (255, 225, 115))
    return True


def _windup_army(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    n = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Wind-Up Bomber", "w", (245, 195, 85),
            hp=26 + st["minion_pwr"], atk=18 + st["spell_pwr"] // 2, defense=2, ai_role="bomber", ttl=16,
        )
        if m is not None:
            n += 1
    if n == 0:
        return False
    gs.add_log(f"Wound up {n} ticking Wind-Up Bomber(s)!", (245, 195, 85))
    return True


def _rewind_spring(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.45), (255, 235, 125))
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 25)
    gs.player.buffs["shield"] = 4
    gs.add_log(f"Rewind Spring! Restored +{healed} HP, +25 MP & 4t Shield!", (255, 235, 125))
    return True


register_class(ClassSpec(
    class_id="watchmaker",
    name="Chrono-Watchmaker",
    pack="Steampunk",
    tagline="Clockwork duelist accelerating cooldowns & deploying Wind-Up Bombers.",
    color=(255, 215, 95),
    base_hp=104, base_mp=85, base_atk=16, base_def=5, base_crit=0.22, base_spell_pwr=16,
    base_minion_cap=3, base_vision=10, attack_range=3,
    stat_weights={"atk": 3.0, "crit": 140.0, "spell_pwr": 2.4},
    passive_name="Swiss Precision",
    passive_desc="22% base Crit & +2 MP/turn from perpetual clockwork springs.",
    abilities=[
        AbilitySpec("pendul", "Pendulum Strike", 11, 2, "Range-5 2.8x true dmg strike; cuts other cooldowns by 1t.", "damage", _pendulum_strike),
        AbilitySpec("windup", "Wind-Up Army", 14, 5, "Deploy 3 ticking explosive Wind-Up Bombers.", "summon", _windup_army),
        AbilitySpec("rspring", "Rewind Spring", 12, 6, "Heal 45% HP, restore +25 MP & gain 4t Shield.", "heal", _rewind_spring),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
))

# --- 6. Railgun Sniper -------------------------------------------------------

def _hyper_slug(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 11)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 3.1) + 18
    deal_ability_damage(gs, tgt, dmg, color=(135, 245, 255), glyph="!", ignore_def=True)
    gs.add_log(f"HYPER-VELOCITY SLUG obliterates {tgt.name} for {dmg} true dmg!", (135, 245, 255))
    return True


def _emp_shrapnel(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 1.55) + 14
    hits = enemies_in_radius(gs, tgt.pos, 3)
    for e in hits:
        e.defense = max(0, e.defense - 5)
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
        deal_ability_damage(gs, e, dmg, color=(115, 210, 255), glyph="#")
    gs.add_log(f"EMP Shrapnel blasts {len(hits)} foe(s) (-5 DEF, 2t stun)!", (115, 210, 255))
    return True


def _spotter_owl(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Clockwork Owl", "o", (235, 215, 135),
        hp=48 + st["atk"], atk=14 + st["atk"] // 2, defense=4, attack_range=6, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("Deployed a Clockwork Spotter Owl support drone!", (235, 215, 135))
    return True


register_class(ClassSpec(
    class_id="railgun_sniper",
    name="Railgun Sniper",
    pack="Steampunk",
    tagline="Range-8 electromagnetic marksman with 28% crit & EMP Shrapnel.",
    color=(145, 230, 255),
    base_hp=94, base_mp=72, base_atk=19, base_def=3, base_crit=0.28, base_spell_pwr=12,
    base_minion_cap=2, base_vision=12, attack_range=8,
    stat_weights={"atk": 3.6, "crit": 165.0, "vision": 3.0},
    passive_name="Magnetic Accelerator",
    passive_desc="Range-8 railgun, 12-tile scope & 28% base critical chance.",
    abilities=[
        AbilitySpec("hslug", "Hyper-Velocity Slug", 13, 3, "Range-11 3.1x ATK armor-piercing railgun shot.", "damage", _hyper_slug),
        AbilitySpec("empshrap", "EMP Shrapnel", 14, 4, "Radius-3 EMP blast shredding -5 DEF & stunning 2t.", "aoe", _emp_shrapnel),
        AbilitySpec("sowl", "Spotter Owl", 13, 6, "Deploy a healing Clockwork Spotter Owl.", "summon", _spotter_owl),
    ],
))
