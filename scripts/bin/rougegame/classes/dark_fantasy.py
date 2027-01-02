"""Dark Fantasy Class Pack (6 Classes): Death Knight, Hemomancer, Plague Doctor, Demonologist, Soul Reaper, Umbral Weaver."""

from __future__ import annotations

from ..ai import find_free_adjacent
from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    _occupied_positions,
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    visible_enemies,
)

# --- 1. Death Knight ---------------------------------------------------------

def _death_grip(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    tgt = foes[-1]  # Pull the farthest visible enemy right to you!
    spot = find_free_adjacent(gs.floor, gs.player.pos, _occupied_positions(gs), radius=1)
    if spot is not None:
        tgt.x, tgt.y = spot
    dmg = int(gs.total_stats()["atk"] * 2.0)
    deal_ability_damage(gs, tgt, dmg, color=(105, 195, 255), glyph="!", lifesteal_ratio=0.45)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 1)
    gs.add_log(f"DEATH GRIP yanks {tgt.name} into melee for {dmg} runic dmg!", (105, 195, 255))
    return True


def _army_of_dead(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Risen Ghoul", "z", (125, 215, 235),
            hp=38 + st["atk"], atk=11 + st["atk"] // 3, defense=4, ai_role="melee", ttl=20,
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"ARMY OF THE DEAD! {cnt} Risen Ghoul(s) claw out of the floor!", (125, 215, 235))
        return True
    return False


def _antimagic_shell(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 6
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.30), (115, 235, 195))
    gs.add_log(f"Anti-Magic Shell! +{healed} HP & 6-turn Runic Barrier!", (115, 235, 195))
    return True


register_class(ClassSpec(
    class_id="death_knight",
    name="Death Knight",
    pack="Dark Fantasy",
    tagline="Yanks enemies with Death Grip & raises an Army of the Dead.",
    color=(105, 185, 245),
    base_hp=146, base_mp=65, base_atk=17, base_def=8, base_crit=0.14, base_lifesteal=0.12,
    base_spell_pwr=12, base_minion_cap=4, base_minion_pwr=3, base_vision=10, attack_range=1,
    stat_weights={"atk": 3.0, "defense": 2.8, "lifesteal": 130.0, "minion_cap": 20.0},
    passive_name="Runic Leech",
    passive_desc="12% native lifesteal + high plate armor + 4-minion undead cap.",
    abilities=[
        AbilitySpec("dgrip", "Death Grip", 10, 3, "Yank farthest visible enemy beside you + smash + stun.", "damage", _death_grip),
        AbilitySpec("army", "Army of Dead", 18, 6, "Raise 3 Risen Ghouls to overwhelm foes.", "summon", _army_of_dead),
        AbilitySpec("ams", "Runic Shell", 12, 5, "30% Max HP heal + 6-turn heavy Shield.", "heal", _antimagic_shell),
    ],
))

# --- 2. Hemomancer (Blood Mage) ----------------------------------------------

def _blood_boil(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 6)
    if not foes:
        return False
    hp_cost = min(gs.player.hp - 1, max(4, gs.player.max_hp // 12))
    gs.player.hp -= hp_cost
    dmg = 24 + int(gs.total_stats()["spell_pwr"] * 2.2)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(235, 45, 75), glyph="#", lifesteal_ratio=0.25)
    gs.add_log(f"Blood Boil ({hp_cost} HP paid) erupts across {min(5, len(foes))} foe(s)!", (235, 55, 85))
    return True


def _crimson_golem(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Blood Golem", "G", (225, 55, 85),
        hp=95 + st["spell_pwr"] * 2, atk=15 + st["spell_pwr"] // 2, defense=7, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Sculpted a towering Blood Golem out of pure crimson essence!", (225, 55, 85))
    return True


def _sanguine_drain(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 7)
    if tgt is None:
        return False
    dmg = 22 + int(gs.total_stats()["spell_pwr"] * 2.0)
    deal_ability_damage(gs, tgt, dmg, color=(255, 65, 95), glyph="~", lifesteal_ratio=0.85, ignore_def=True)
    gs.add_log(f"Transfusion drains {tgt.name} for {dmg} true dmg (85% lifesteal!)", (255, 65, 95))
    return True


register_class(ClassSpec(
    class_id="blood_mage",
    name="Hemomancer",
    pack="Dark Fantasy",
    tagline="Spends blood for massive AOE eruptions, then drinks it all back.",
    color=(235, 50, 80),
    base_hp=128, base_mp=60, base_atk=12, base_def=4, base_crit=0.14, base_lifesteal=0.20,
    base_spell_pwr=20, base_minion_cap=3, base_vision=10, attack_range=5,
    stat_weights={"spell_pwr": 3.0, "max_hp": 0.50, "lifesteal": 160.0},
    passive_name="Crimson Reservoir",
    passive_desc="20% native lifesteal and Blood Boil costs 0 MP (pays a sliver of HP).",
    abilities=[
        AbilitySpec("bboil", "Blood Boil", 0, 2, "0 MP! Costs 8% HP to blast up to 5 visible foes.", "aoe", _blood_boil),
        AbilitySpec("bgolem", "Blood Golem", 16, 6, "Summon a 95+ HP Crimson Golem tank.", "summon", _crimson_golem),
        AbilitySpec("sdrain", "Transfusion", 10, 3, "True-dmg blood siphon healing 85% of dmg dealt.", "heal", _sanguine_drain),
    ],
))

# --- 3. Plague Doctor --------------------------------------------------------

def _blight_cloud(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 7)
    if not foes:
        return False
    dmg = 18 + int(gs.total_stats()["spell_pwr"] * 1.9)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(155, 245, 75), glyph="~")
        e.defense = max(0, e.defense - 3)
    gs.add_log(f"Blight Cloud chokes {min(5, len(foes))} foe(s) (-3 DEF, {dmg} toxic dmg)!", (155, 245, 75))
    return True


def _plague_rats(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Plague Rat", "r", (165, 225, 85),
            hp=26 + st["spell_pwr"], atk=11 + st["spell_pwr"] // 2, defense=2, ai_role="bomber",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"Unleashed {cnt} explosive Plague Rat(s)!", (165, 225, 85))
        return True
    return False


def _leech_tonic(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.45), (140, 255, 130))
    gs.player.buffs["mutagen"] = 5
    gs.add_log(f"Leech Tonic! Restored +{healed} HP & +Mutagen (5t)!", (140, 255, 130))
    return True


register_class(ClassSpec(
    class_id="plague_doctor",
    name="Plague Doctor",
    pack="Dark Fantasy",
    tagline="Melts armor with Blight Clouds & unleashes explosive Plague Rats.",
    color=(145, 235, 85),
    base_hp=106, base_mp=80, base_atk=12, base_def=5, base_spell_pwr=19,
    base_minion_cap=5, base_minion_pwr=3, base_vision=10, attack_range=5,
    stat_weights={"spell_pwr": 3.0, "minion_cap": 26.0, "minion_pwr": 2.8},
    passive_name="Beak Mask",
    passive_desc="Can command up to 5 Plague Rats and brews potent self-heals.",
    abilities=[
        AbilitySpec("blight", "Blight Cloud", 12, 3, "Toxic cloud melting -3 DEF on up to 5 visible foes.", "aoe", _blight_cloud),
        AbilitySpec("prats", "Plague Rats", 14, 5, "Summon 3 explosive Plague Rat bombers.", "summon", _plague_rats),
        AbilitySpec("tonic", "Leech Tonic", 12, 5, "Restore 45% Max HP + 5-turn Mutagen.", "heal", _leech_tonic),
    ],
))

# --- 4. Demonologist ---------------------------------------------------------

def _demo_start(gs: GameState) -> None:
    spawn_minion(gs, "Fire Imp", "i", (255, 115, 55), hp=34, atk=12, defense=2, attack_range=5, ai_role="ranged")


def _pit_fiend(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Pit Fiend", "D", (255, 75, 55),
        hp=105 + st["spell_pwr"] * 3, atk=19 + st["spell_pwr"] // 2, defense=8, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Ripped open a Hellgate — a towering Pit Fiend steps forth!", (255, 85, 65))
    return True


def _hellfire_rain(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = 24 + int(gs.total_stats()["spell_pwr"] * 2.1)
    for e in foes[:6]:
        deal_ability_damage(gs, e, dmg, color=(255, 105, 45), glyph="#")
    gs.add_log(f"HELLFIRE RAIN scorches {min(6, len(foes))} foe(s) for {dmg} brimstone dmg!", (255, 105, 45))
    return True


def _demonic_pact(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["surge"] = 6
    n = 0
    for m in gs.minions:
        if m.alive:
            m.hp = m.max_hp
            m.atk += 5
            n += 1
    heal_actor(gs, gs.player, 20 + gs.total_stats()["spell_pwr"], (255, 120, 75))
    gs.add_log(f"Demonic Pact! Full-healed & supercharged {n} demon(s) (+5 ATK)!", (255, 120, 75))
    return True


register_class(ClassSpec(
    class_id="demonologist",
    name="Demonologist",
    pack="Dark Fantasy",
    tagline="Calls Pit Fiends from Hellgates & rains brimstone Hellfire.",
    color=(255, 95, 60),
    base_hp=102, base_mp=95, base_atk=12, base_def=4, base_spell_pwr=20,
    base_minion_cap=4, base_minion_pwr=6, base_vision=10, attack_range=5,
    stat_weights={"minion_cap": 28.0, "minion_pwr": 3.5, "spell_pwr": 3.0},
    passive_name="Infernal Contract",
    passive_desc="Starts with a Fire Imp and +6 native Minion Power.",
    abilities=[
        AbilitySpec("pitfiend", "Pit Fiend", 20, 6, "Summon a colossal 105+ HP Pit Fiend demon.", "summon", _pit_fiend),
        AbilitySpec("hellfire", "Hellfire Rain", 16, 4, "Brimstone barrage hitting up to 6 visible foes.", "aoe", _hellfire_rain),
        AbilitySpec("dpact", "Demonic Pact", 14, 5, "Full-heal all demons & grant permanent +5 ATK.", "buff", _demonic_pact),
    ],
    on_start=_demo_start,
))

# --- 5. Soul Reaper ----------------------------------------------------------

def _scythe_execute(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 3)
    if tgt is None:
        return False
    st = gs.total_stats()
    mult = 3.8 if tgt.hp <= tgt.max_hp // 2 else 2.1
    dmg = int(st["atk"] * mult)
    deal_ability_damage(gs, tgt, dmg, color=(205, 115, 255), glyph="!", lifesteal_ratio=0.40, ignore_def=True)
    gs.add_log(f"REAP! Scythe Execute {'EXECUTES' if mult > 3 else 'cleaves'} {tgt.name} for {dmg} true dmg!", (215, 125, 255))
    return True


def _soul_tether(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 1.4 + gs.total_stats()["spell_pwr"])
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(165, 95, 255), glyph="~", lifesteal_ratio=0.50)
    gs.add_log(f"Soul Tether drains {len(foes)} nearby foe(s) (50% lifesteal)!", (165, 95, 255))
    return True


def _grim_shade(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Grim Shade", "S", (175, 130, 235),
        hp=50 + st["atk"], atk=17 + st["atk"] // 2, defense=4, ai_role="melee",
    )
    if m is None:
        return False
    gs.add_log("Summoned a scythe-wielding Grim Shade!", (175, 130, 235))
    return True


register_class(ClassSpec(
    class_id="reaper",
    name="Soul Reaper",
    pack="Dark Fantasy",
    tagline="3.8x Execute Scythe against wounded foes & high lifesteal.",
    color=(185, 105, 255),
    base_hp=118, base_mp=65, base_atk=18, base_def=5, base_crit=0.24, base_lifesteal=0.14,
    base_spell_pwr=13, base_minion_cap=3, base_vision=11, attack_range=2,
    stat_weights={"atk": 3.4, "crit": 135.0, "lifesteal": 140.0},
    passive_name="Harvest of Souls",
    passive_desc="14% Lifesteal, 24% Crit & 2-tile sweeping scythe reach.",
    abilities=[
        AbilitySpec("reap", "Scythe Execute", 10, 2, "3.8x true dmg to foes under 50% HP (2.1x otherwise)!", "damage", _scythe_execute),
        AbilitySpec("tether", "Soul Tether", 12, 4, "Drain all enemies within 3 tiles (50% lifesteal).", "heal", _soul_tether),
        AbilitySpec("gshade", "Grim Shade", 14, 5, "Summon a high-ATK Grim Shade.", "summon", _grim_shade),
    ],
))

# --- 6. Umbral Weaver (Shadowmancer) -----------------------------------------

def _dark_tendrils(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 7)
    if not foes:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.9)
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(125, 95, 225), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"Dark Tendrils ensnare {min(4, len(foes))} foe(s) for 2 turns!", (125, 95, 225))
    return True


def _living_shadow(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Living Shadow", "x", (135, 115, 215),
        hp=48 + st["max_hp"] // 3, atk=int(st["atk"] + st["spell_pwr"] * 0.7), defense=4, ai_role="melee",
    )
    if m is None:
        return False
    gs.add_log("Your shadow detaches from the floor to hunt enemies!", (135, 115, 215))
    return True


def _eclipse_shroud(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["stealth"] = 4
    gs.player.buffs["rage"] = 4
    gs.add_log("Eclipse Shroud! Vanished in shadow (+4t Stealth & +4t Rage)!", (145, 120, 235))
    return True


register_class(ClassSpec(
    class_id="shadowmancer",
    name="Umbral Weaver",
    pack="Dark Fantasy",
    tagline="Binds rooms in Dark Tendrils & animates Living Shadows.",
    color=(135, 110, 235),
    base_hp=98, base_mp=85, base_atk=13, base_def=4, base_crit=0.20, base_spell_pwr=20,
    base_minion_cap=3, base_vision=12, attack_range=5,
    stat_weights={"spell_pwr": 3.0, "crit": 120.0, "minion_pwr": 2.6},
    passive_name="Umbral Sight",
    passive_desc="12-tile nightvision & 20% Crit from the shadows.",
    abilities=[
        AbilitySpec("tendrils", "Dark Tendrils", 14, 3, "Damage & stun up to 4 visible foes for 2 turns.", "aoe", _dark_tendrils),
        AbilitySpec("lshadow", "Living Shadow", 14, 5, "Summon a Living Shadow scaling off ATK + Spell Power.", "summon", _living_shadow),
        AbilitySpec("eclipse", "Eclipse Shroud", 12, 5, "4-turn Stealth + 4-turn Rage buff.", "buff", _eclipse_shroud),
    ],
))
