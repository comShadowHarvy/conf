"""Overpowered Expanded Class Pack (6 Classes): Root Admin, Eldritch Outer God, Shonen Protagonist, Arch-Chrono Deity, Galactic Emperor, Game Dev."""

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

# --- 1. Root Admin (sudo) ----------------------------------------------------

def _sudo_rm(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 14)
    if not foes:
        return False
    dmg = 420 + gs.total_stats()["spell_pwr"] * 6
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(95, 255, 135), glyph="#", ignore_def=True)
    gs.add_log(f"# sudo rm -rf /enemies — deleted {len(foes)} process(es) ({dmg} true dmg)!", (95, 255, 135))
    return True


def _fork_bomb(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Root Daemon", "d", (95, 255, 155),
            hp=130 + st["spell_pwr"] * 2, atk=34 + st["spell_pwr"] // 2, defense=10, attack_range=6, ai_role="ranged",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f":(){{ :|:& }};: Spawned {cnt} elite Root Daemon(s)!", (95, 255, 155))
        return True
    return False


def _chmod_777(gs: GameState, _actor: Actor) -> bool:
    gs.player.hp = gs.player.max_hp
    gs.player.mp = gs.player.max_mp
    gs.player.buffs["shield"] = 10
    gs.player.buffs["rage"] = 8
    gs.add_log("# chmod 777 /self — 100% HP/MP + 10t Shield + 8t Rage!", (125, 255, 175))
    return True


register_class(ClassSpec(
    class_id="reality_hacker",
    name="Root Admin (sudo)",
    pack="Overpowered",
    tagline="[OP] Runs `sudo rm -rf` on rooms & spawns Root Daemon fork bombs.",
    color=(85, 255, 135),
    base_hp=340, base_mp=240, base_atk=48, base_def=20, base_crit=0.50, base_lifesteal=0.20,
    base_spell_pwr=60, base_minion_cap=6, base_minion_pwr=14, base_vision=14, attack_range=8,
    stat_weights={"spell_pwr": 3.0, "minion_cap": 24.0},
    passive_name="UID 0",
    passive_desc="14-tile root sight, +12 MP/turn & 6-daemon fork-bomb cap.",
    abilities=[
        AbilitySpec("sudorm", "sudo rm -rf", 18, 2, "Delete every visible enemy for 420+ true dmg!", "aoe", _sudo_rm),
        AbilitySpec("forkb", "Fork Bomb", 18, 4, "Spawn 3 ranged Root Daemons.", "summon", _fork_bomb),
        AbilitySpec("chmod", "chmod 777", 10, 4, "Full HP/MP + 10t Shield + 8t Rage.", "heal", _chmod_777),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 12)),
))

# --- 2. Eldritch Outer God ---------------------------------------------------

def _eldritch_start(gs: GameState) -> None:
    spawn_minion(gs, "Shoggoth", "Q", (185, 95, 255), hp=240, atk=34, defense=14, ai_role="tank")


def _madness_gaze(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 14)
    if not foes:
        return False
    dmg = 180 + gs.total_stats()["spell_pwr"] * 4
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(205, 85, 255), glyph="*", ignore_def=True)
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 3)
    gs.add_log(f"MADNESS GAZE shatters {len(foes)} mind(s) ({dmg} dmg + 3t stun)!", (205, 85, 255))
    return True


def _spawn_shoggoth(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Elder Shoggoth", "Q", (195, 105, 255),
        hp=260 + st["spell_pwr"] * 3, atk=40 + st["spell_pwr"], defense=15, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Manifested a writhing 260+ HP Elder Shoggoth!", (195, 105, 255))
    return True


def _devour_sanity(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 10)
    if not foes:
        return False
    dmg = 120 + gs.total_stats()["spell_pwr"] * 3
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(235, 75, 215), glyph="~", lifesteal_ratio=1.0, ignore_def=True)
    gs.add_log(f"Devour Sanity drains {min(4, len(foes))} foe(s) at 100% lifesteal!", (235, 75, 215))
    return True


register_class(ClassSpec(
    class_id="eldritch_horror",
    name="Eldritch Outer God",
    pack="Overpowered",
    tagline="[OP] Unspeakable cosmic entity with Madness Gaze & Elder Shoggoths.",
    color=(195, 85, 255),
    base_hp=380, base_mp=250, base_atk=44, base_def=18, base_crit=0.40, base_lifesteal=0.30,
    base_spell_pwr=62, base_minion_cap=5, base_minion_pwr=16, base_vision=14, attack_range=7,
    stat_weights={"spell_pwr": 3.2, "lifesteal": 150.0, "minion_pwr": 3.4},
    passive_name="Beyond Geometry",
    passive_desc="30% Lifesteal, 14-tile all-seeing gaze & starts with a Shoggoth.",
    abilities=[
        AbilitySpec("mgaze", "Madness Gaze", 18, 2, "Nuke & stun EVERY visible enemy for 3 turns!", "aoe", _madness_gaze),
        AbilitySpec("shog", "Spawn Shoggoth", 20, 4, "Summon a 260+ HP Elder Shoggoth tank.", "summon", _spawn_shoggoth),
        AbilitySpec("dsan", "Devour Sanity", 14, 3, "100% lifesteal cosmic drain on up to 4 foes.", "heal", _devour_sanity),
    ],
    on_start=_eldritch_start,
))

# --- 3. Shonen Protagonist ---------------------------------------------------

def _shonen_start(gs: GameState) -> None:
    spawn_minion(gs, "Rival Bestie", "R", (255, 165, 65), hp=150, atk=32, defense=10, ai_role="melee")


def _power_of_friendship(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    spawn_minion(gs, "Nakama Ally", "N", (255, 210, 75), hp=140 + st["atk"], atk=34 + st["atk"] // 2, defense=10, ai_role="melee")
    for m in gs.minions:
        if m.alive:
            m.hp = m.max_hp
            m.atk += 15
    gs.player.buffs["rage"] = 8
    heal_actor(gs, gs.player, int(gs.player.max_hp * 0.50), (255, 225, 95))
    gs.add_log("POWER OF FRIENDSHIP! Flashback speech heals & gives all allies +15 ATK!", (255, 225, 95))
    return True


def _final_beam(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 12)
    if not foes:
        return False
    dmg = 280 + gs.total_stats()["atk"] * 5
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(95, 235, 255), glyph="=", ignore_def=True)
    gs.add_log(f"FINAL SPIRIT BEAM! Screamed for 3 episodes & blasted {len(foes)} foe(s) ({dmg} dmg)!", (95, 235, 255))
    return True


def _super_form(gs: GameState, _actor: Actor) -> bool:
    gs.player.hp = gs.player.max_hp
    gs.player.buffs["rage"] = 10
    gs.player.buffs["shield"] = 10
    gs.add_log("ASCENDED SUPER FORM! Hair turns gold (+10t Rage, +10t Shield, 100% HP)!", (255, 235, 65))
    return True


register_class(ClassSpec(
    class_id="anime_protagonist",
    name="Shonen Hero",
    pack="Overpowered",
    tagline="[OP] Plot Armor survives lethal hits + Power of Friendship buffs.",
    color=(255, 215, 65),
    base_hp=340, base_mp=180, base_atk=58, base_def=18, base_crit=0.50, base_lifesteal=0.20,
    base_spell_pwr=45, base_minion_cap=5, base_minion_pwr=14, base_vision=12, attack_range=4,
    stat_weights={"atk": 3.6, "crit": 150.0, "minion_cap": 24.0},
    passive_name="Plot Armor",
    passive_desc="Once per floor, lethal hits trigger a Plot-Armor comeback at 80% HP + Rage!",
    abilities=[
        AbilitySpec("nakama", "Friendship Power", 16, 4, "Summon Nakama, full-heal & permanently +15 ATK to all allies!", "summon", _power_of_friendship),
        AbilitySpec("fbeam", "Final Beam", 18, 2, "Screen-wide 280+ true-dmg anime beam!", "aoe", _final_beam),
        AbilitySpec("sform", "Super Form", 12, 5, "100% HP + 10t Rage + 10t Shield!", "heal", _super_form),
    ],
    on_start=_shonen_start,
))

# --- 4. Arch-Chrono Deity ----------------------------------------------------

def _stop_universe(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 15)
    if not foes:
        return False
    dmg = 220 + gs.total_stats()["spell_pwr"] * 4
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(155, 240, 255), glyph="*", ignore_def=True)
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 4)
    gs.add_log(f"UNIVERSE FROZEN! {len(foes)} foe(s) stopped for 4 TURNS ({dmg} dmg)!", (155, 240, 255))
    return True


def _paradox_legion(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Time Wraith", "T", (145, 235, 255),
            hp=165 + st["spell_pwr"] * 2, atk=38 + st["spell_pwr"], defense=12, attack_range=7, ai_role="ranged",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"Summoned {cnt} immortal Time Wraith(s) from alternate timelines!", (145, 235, 255))
        return True
    return False


def _timeline_reset(gs: GameState, _actor: Actor) -> bool:
    gs.player.hp = gs.player.max_hp
    gs.player.mp = gs.player.max_mp
    gs.player.buffs["shield"] = 9
    gs.add_log("TIMELINE RESET! 100% HP/MP + 9-turn Paradox Shield!", (175, 245, 255))
    return True


register_class(ClassSpec(
    class_id="time_lord",
    name="Arch-Chrono Deity",
    pack="Overpowered",
    tagline="[OP] Freezes the entire universe for 4 turns & commands Time Wraiths.",
    color=(145, 240, 255),
    base_hp=330, base_mp=260, base_atk=44, base_def=18, base_crit=0.45, base_spell_pwr=65,
    base_minion_cap=5, base_minion_pwr=15, base_vision=15, attack_range=8,
    stat_weights={"spell_pwr": 3.4, "vision": 3.5},
    passive_name="Outside Time",
    passive_desc="15-tile omniscience + +12 MP/turn.",
    abilities=[
        AbilitySpec("ustop", "Stop Universe", 18, 2, "4-turn global freeze + 220+ true dmg!", "aoe", _stop_universe),
        AbilitySpec("plegion", "Paradox Legion", 18, 4, "Summon 2 range-7 Time Wraiths.", "summon", _paradox_legion),
        AbilitySpec("treset", "Timeline Reset", 10, 4, "Full 100% HP/MP + 9t Shield.", "heal", _timeline_reset),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 12)),
))

# --- 5. Galactic Emperor -----------------------------------------------------

def _orbital_bombard(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 15)
    if not foes:
        return False
    dmg = 340 + gs.total_stats()["atk"] * 5
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 95, 75), glyph="#", ignore_def=True)
    gs.add_log(f"ORBITAL BOMBARDMENT! Glassed {len(foes)} hostile(s) for {dmg} dmg!", (255, 95, 75))
    return True


def _death_squad(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Imperial Trooper", "I", (235, 240, 255),
            hp=155 + st["atk"] * 2, atk=36 + st["atk"] // 2, defense=13, attack_range=7, ai_role="ranged",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"Deployed {cnt} elite Imperial Star Trooper(s)!", (235, 240, 255))
        return True
    return False


def _imperial_aegis(gs: GameState, _actor: Actor) -> bool:
    gs.player.hp = gs.player.max_hp
    gs.player.buffs["shield"] = 10
    gs.add_log("Imperial Aegis! Full fleet shield restore (100% HP + 10t Shield)!", (255, 205, 115))
    return True


register_class(ClassSpec(
    class_id="galactic_emperor",
    name="Galactic Emperor",
    pack="Overpowered",
    tagline="[OP] Calls Orbital Bombardments & elite Imperial Star Troopers.",
    color=(255, 115, 95),
    base_hp=370, base_mp=220, base_atk=56, base_def=22, base_crit=0.45, base_lifesteal=0.20,
    base_spell_pwr=50, base_minion_cap=5, base_minion_pwr=15, base_vision=14, attack_range=7,
    stat_weights={"atk": 3.4, "defense": 3.0, "minion_cap": 22.0},
    passive_name="Fleet Supremacy",
    passive_desc="370 HP, 22 DEF & +10 Command MP/turn.",
    abilities=[
        AbilitySpec("obomb", "Orbital Strike", 20, 2, "Vaporize every visible enemy for 340+ true dmg!", "aoe", _orbital_bombard),
        AbilitySpec("dsquad", "Imperial Squad", 18, 4, "Deploy 2 range-7 Imperial Star Troopers.", "summon", _death_squad),
        AbilitySpec("iaegis", "Imperial Aegis", 12, 4, "100% HP restore + 10t Heavy Shield.", "heal", _imperial_aegis),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 10)),
))

# --- 6. Game Developer -------------------------------------------------------

def _dev_hotfix_nerf(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 15)
    if not foes:
        return False
    for e in foes:
        half = max(1, e.hp // 2)
        deal_ability_damage(gs, e, half + 40, color=(255, 145, 225), glyph="!", ignore_def=True)
        e.defense = 0
        e.atk = max(2, e.atk // 2)
    gs.add_log(f"PATCH 1.0.1 NERF! Halved HP & ATK and zeroed DEF on {len(foes)} foe(s)!", (255, 145, 225))
    return True


def _dev_spawn_boss(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Pet Mini-Boss", "B", (255, 175, 235),
        hp=320 + st["spell_pwr"] * 3, atk=48 + st["atk"] // 2, defense=16, attack_range=3, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("dev.spawn('miniboss', team='player') — Tamed Mini-Boss deployed!", (255, 175, 235))
    return True


def _dev_godmode(gs: GameState, _actor: Actor) -> bool:
    gs.player.hp = gs.player.max_hp
    gs.player.mp = gs.player.max_mp
    gs.player.buffs["shield"] = 12
    gs.player.buffs["rage"] = 10
    gs.add_log("dev.godmode(True) — 100% HP/MP + 12t Shield + 10t Rage!", (125, 255, 225))
    return True


register_class(ClassSpec(
    class_id="dev_debugger",
    name="Game Developer",
    pack="Overpowered",
    tagline="[OP] Nerfs bosses with live hotfixes & spawns tame Pet Mini-Bosses.",
    color=(255, 135, 220),
    base_hp=350, base_mp=260, base_atk=52, base_def=20, base_crit=0.55, base_lifesteal=0.25,
    base_spell_pwr=58, base_minion_cap=5, base_minion_pwr=16, base_vision=15, attack_range=8,
    stat_weights={"spell_pwr": 3.2, "atk": 3.2},
    passive_name="Debug Console",
    passive_desc="15-tile dev vision, 55% Crit & +12 MP/turn.",
    abilities=[
        AbilitySpec("nerf", "Hotfix Nerf", 14, 2, "Halve HP & ATK and zero DEF of EVERY visible enemy!", "aoe", _dev_hotfix_nerf),
        AbilitySpec("petboss", "Spawn Pet Boss", 20, 4, "Spawn a 320+ HP tame Pet Mini-Boss ally!", "summon", _dev_spawn_boss),
        AbilitySpec("godm", "dev.godmode()", 10, 4, "100% HP/MP + 12t Shield + 10t Rage.", "heal", _dev_godmode),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 12)),
))
