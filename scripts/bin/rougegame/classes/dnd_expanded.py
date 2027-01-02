"""D&D Expanded Class Pack (6 Classes): Warlock, Druid, Bard, Monk, Ranger, Cleric."""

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

# --- 1. Hexblade Warlock -----------------------------------------------------

def _eldritch_barrage(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = 16 + int(st["spell_pwr"] * 1.5)
    for e in foes[:3]:
        deal_ability_damage(gs, e, dmg, color=(185, 95, 255), glyph="*", ignore_def=True)
        e.defense = max(0, e.defense - 1)
    gs.add_log(f"Eldritch Blast hammers {min(3, len(foes))} hexed foe(s) for {dmg} force dmg!", (190, 105, 255))
    return True


def _pact_imp(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Pact Imp", "i", (225, 95, 255),
        hp=38 + st["spell_pwr"], atk=14 + st["spell_pwr"] // 2, defense=3, attack_range=5, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Summoned a cackling Pact Imp from the Nine Hells!", (225, 95, 255))
    return True


def _hex_detonate(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = 24 + int(st["spell_pwr"] * 2.1)
    hits = enemies_in_radius(gs, tgt.pos, 2)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(205, 75, 235), glyph="#", lifesteal_ratio=0.35)
    gs.add_log(f"Hex Detonation shatters {len(hits)} foe(s) in dark fire!", (205, 75, 235))
    return True


register_class(ClassSpec(
    class_id="warlock",
    name="Hexblade Warlock",
    pack="D&D",
    tagline="Force-bolt caster with Pact Imp & Dark One's Blessing heal-on-kill.",
    color=(185, 95, 255),
    base_hp=102, base_mp=85, base_atk=14, base_def=4, base_crit=0.14, base_spell_pwr=19,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.0, "atk": 2.4, "crit": 110.0},
    passive_name="Dark One's Blessing",
    passive_desc="Every kill grants +12% Max HP & +8 MP via your Otherworldly Patron.",
    abilities=[
        AbilitySpec("eblast", "Eldritch Blast", 10, 2, "3-target force beam (true dmg + DEF shred).", "aoe", _eldritch_barrage),
        AbilitySpec("pimp", "Pact Imp", 14, 5, "Summon a ranged Pact Imp familiar.", "summon", _pact_imp),
        AbilitySpec("hexdet", "Hex Detonation", 16, 4, "Radius-2 dark explosion with 35% lifesteal.", "heal", _hex_detonate),
    ],
    on_kill=lambda gs, k, _v: (
        heal_actor(gs, gs.player, max(6, gs.player.max_hp // 8), (195, 110, 255)),
        setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 8)),
    ) if k.faction == "player" else None,
))

# --- 2. Circle of Moon Druid -------------------------------------------------

def _wildshape_bear(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["rage"] = 6
    gs.player.buffs["shield"] = 6
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.35), (105, 235, 125))
    gs.add_log(f"WILDSHAPE: Dire Bear! +Rage, +Shield (6t) & +{healed} HP!", (105, 235, 125))
    return True


def _entangling_vines(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        foes = visible_enemies(gs, 6)[:3]
    if not foes:
        return False
    dmg = 16 + gs.total_stats()["spell_pwr"] * 2
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(75, 215, 95), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"Entangling Vines root & crush {len(foes)} foe(s) for 2 turns!", (75, 215, 95))
    return True


def _summon_wolves(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Dire Wolf", "w", (145, 225, 135),
            hp=46 + st["spell_pwr"], atk=13 + st["spell_pwr"] // 2, defense=4, ai_role="melee",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"Called {cnt} ferocious Dire Wolf ally(s) from the wilds!", (145, 225, 135))
        return True
    return False


register_class(ClassSpec(
    class_id="druid",
    name="Moon Druid",
    pack="D&D",
    tagline="Shapeshifts into a Dire Bear, roots rooms & commands Wolf packs.",
    color=(85, 225, 115),
    base_hp=124, base_mp=80, base_atk=13, base_def=6, base_spell_pwr=16,
    base_minion_cap=4, base_minion_pwr=3, base_vision=10, attack_range=3,
    stat_weights={"max_hp": 0.45, "spell_pwr": 2.6, "minion_cap": 22.0},
    passive_name="Verdant Pulse",
    passive_desc="Regenerates +3 HP every 3 turns & commands up to 4 woodland beasts.",
    abilities=[
        AbilitySpec("bear", "Wildshape Bear", 14, 6, "Transform: +Rage, +Shield (6t) & 35% Max HP heal.", "heal", _wildshape_bear),
        AbilitySpec("vines", "Entangling Vines", 12, 4, "Thorny vines damage & stun nearby foes (2t).", "aoe", _entangling_vines),
        AbilitySpec("wolves", "Pack of Wolves", 16, 6, "Summon 2 fast Dire Wolf hunters.", "summon", _summon_wolves),
    ],
    on_turn=lambda gs: heal_actor(gs, gs.player, 3) if (gs.turn % 3 == 0 and gs.player.hp < gs.player.max_hp) else None,
))

# --- 3. College of Lore Bard -------------------------------------------------

def _vicious_mockery(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 2.0)
    deal_ability_damage(gs, tgt, dmg, color=(255, 135, 215), glyph="!", ignore_def=True)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"Vicious Mockery roasts {tgt.name} for {dmg} psychic dmg & stuns (2t)!", (255, 135, 215))
    return True


def _bardic_inspiration(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["surge"] = 6
    heal_actor(gs, gs.player, 24 + gs.total_stats()["spell_pwr"], (255, 175, 235))
    n = 0
    for m in gs.minions:
        if m.alive:
            m.hp = min(m.max_hp, m.hp + m.max_hp // 2)
            m.atk += 4
            n += 1
    gs.add_log(f"Bardic Anthem! Healed you & permanently buffed {n} bandmate(s) (+4 ATK)!", (255, 175, 235))
    return True


def _backup_band(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m1 = spawn_minion(gs, "Lute Minstrel", "b", (255, 160, 225), hp=42 + st["spell_pwr"], atk=11 + st["spell_pwr"] // 2, defense=3, ai_role="healer")
    m2 = spawn_minion(gs, "Drum Bruiser", "d", (255, 195, 120), hp=52 + st["spell_pwr"], atk=13 + st["spell_pwr"] // 2, defense=5, ai_role="tank")
    cnt = int(m1 is not None) + int(m2 is not None)
    if cnt:
        gs.add_log(f"Summoned {cnt} Backup Band member(s) to rock the dungeon!", (255, 165, 225))
        return True
    return False


register_class(ClassSpec(
    class_id="bard",
    name="Lore Bard",
    pack="D&D",
    tagline="Stuns foes with Vicious Mockery & supercharges a Backup Band.",
    color=(255, 145, 220),
    base_hp=102, base_mp=85, base_atk=12, base_def=4, base_crit=0.14, base_spell_pwr=17,
    base_minion_cap=4, base_minion_pwr=4, base_vision=10, attack_range=5,
    stat_weights={"spell_pwr": 2.8, "minion_cap": 24.0, "minion_pwr": 3.0},
    passive_name="Encore",
    passive_desc="Restores +2 MP every turn and empowers minions with every anthem.",
    abilities=[
        AbilitySpec("mock", "Vicious Mockery", 10, 2, "Psychic true-dmg insult that stuns target 2t.", "damage", _vicious_mockery),
        AbilitySpec("inspire", "Bardic Anthem", 14, 5, "Heal yourself & permanently give all minions +4 ATK.", "heal", _bardic_inspiration),
        AbilitySpec("band", "Backup Band", 18, 6, "Summon a healing Lute Minstrel + tank Drum Bruiser.", "summon", _backup_band),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
))

# --- 4. Way of Shadow Monk ---------------------------------------------------

def _flurry_of_blows(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 2)
    if tgt is None:
        return False
    st = gs.total_stats()
    total = 0
    for _ in range(3):
        if not tgt.alive:
            break
        total += deal_ability_damage(gs, tgt, int(st["atk"] * 0.95), color=(115, 245, 225), glyph="!")
    gs.add_log(f"Flurry of Blows lands 3 rapid strikes on {tgt.name} for {total} dmg!", (115, 245, 225))
    return True


def _stunning_strike(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 3)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 1.9)
    deal_ability_damage(gs, tgt, dmg, color=(255, 235, 110), glyph="*", ignore_def=True)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 3)
    gs.add_log(f"Stunning Strike paralyzes {tgt.name} for 3 TURNS ({dmg} dmg)!", (255, 235, 110))
    return True


def _ki_mirror(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 5
    heal_actor(gs, gs.player, 26 + gs.player.level * 5, (125, 255, 225))
    gs.add_log("Wholeness of Body! Restored HP & gained 5-turn Ki Deflection Shield!", (125, 255, 225))
    return True


register_class(ClassSpec(
    class_id="monk",
    name="Shadow Monk",
    pack="D&D",
    tagline="3-hit Flurry of Blows, 3-turn Stunning Strike & Ki Shields.",
    color=(110, 245, 220),
    base_hp=116, base_mp=65, base_atk=17, base_def=7, base_crit=0.26, base_lifesteal=0.08,
    base_spell_pwr=10, base_minion_cap=2, base_vision=11, attack_range=1,
    stat_weights={"atk": 3.2, "crit": 140.0, "defense": 2.6},
    passive_name="Unarmored Flow",
    passive_desc="26% base Crit, +2 Ki/turn, and killing an enemy grants a brief Ki Shield.",
    abilities=[
        AbilitySpec("flurry", "Flurry of Blows", 10, 2, "Strike nearest adjacent foe 3 times in one turn.", "damage", _flurry_of_blows),
        AbilitySpec("stunstr", "Stunning Strike", 12, 4, "True-dmg nerve strike that stuns target 3 turns!", "damage", _stunning_strike),
        AbilitySpec("wholeness", "Ki Meditation", 12, 5, "Self-heal + 5-turn Ki Deflection Shield.", "heal", _ki_mirror),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
    on_kill=lambda gs, k, _v: gs.player.buffs.__setitem__("shield", max(gs.player.buffs.get("shield", 0), 2)) if k.faction == "player" else None,
))

# --- 5. Beastmaster Ranger ---------------------------------------------------

def _ranger_start(gs: GameState) -> None:
    spawn_minion(gs, "Timber Wolf", "w", (185, 215, 145), hp=52, atk=13, defense=4, ai_role="melee")


def _arrow_volley(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 1.65)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(155, 235, 125), glyph="/")
    gs.add_log(f"Arrow Volley rains steel across {min(5, len(foes))} foe(s) for {dmg} dmg!", (155, 235, 125))
    return True


def _hunters_mark(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.5)
    deal_ability_damage(gs, tgt, dmg, color=(255, 215, 85), glyph="!", ignore_def=True)
    tgt.defense = max(0, tgt.defense - 3)
    gs.add_log(f"Hunter's Mark snipes {tgt.name} for {dmg} true dmg & shreds DEF!", (255, 215, 85))
    return True


def _summon_grizzly(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Grizzly Bear", "B", (195, 155, 105),
        hp=85 + st["atk"] * 2, atk=15 + st["atk"] // 3, defense=7, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Summoned a massive Grizzly Bear companion to hold the line!", (195, 155, 105))
    return True


register_class(ClassSpec(
    class_id="ranger",
    name="Beastmaster Ranger",
    pack="D&D",
    tagline="Longbow sniper starting with a Timber Wolf + Grizzly tank.",
    color=(140, 225, 115),
    base_hp=112, base_mp=60, base_atk=16, base_def=5, base_crit=0.22,
    base_minion_cap=3, base_minion_pwr=4, base_vision=12, attack_range=7,
    stat_weights={"atk": 3.2, "crit": 130.0, "vision": 3.5, "minion_pwr": 2.6},
    passive_name="Keen Tracker",
    passive_desc="12-tile sight radius, range-7 bow attacks & starts with a Timber Wolf.",
    abilities=[
        AbilitySpec("volley", "Arrow Volley", 12, 3, "Fire arrows at up to 5 visible enemies.", "aoe", _arrow_volley),
        AbilitySpec("hmark", "Hunter's Mark", 10, 3, "Range-10 true-damage snipe that shreds DEF.", "damage", _hunters_mark),
        AbilitySpec("grizzly", "Call Grizzly", 16, 6, "Summon a high-HP Grizzly Bear tank.", "summon", _summon_grizzly),
    ],
    on_start=_ranger_start,
))

# --- 6. Tempest Cleric -------------------------------------------------------

def _call_lightning(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 8)
    if not foes:
        return False
    dmg = 22 + int(gs.total_stats()["spell_pwr"] * 2.0)
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(125, 225, 255), glyph="!", ignore_def=True)
    gs.add_log(f"Call Lightning strikes {min(4, len(foes))} foe(s) for {dmg} thunder dmg!", (125, 225, 255))
    return True


def _spirit_guardians(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.8)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 240, 145), glyph="*")
    gs.player.buffs["shield"] = 5
    heal_actor(gs, gs.player, 24 + gs.total_stats()["spell_pwr"], (255, 245, 165))
    gs.add_log(f"Spirit Guardians! Healed, +Shield (5t) & smote {len(foes)} nearby foe(s)!", (255, 240, 145))
    return True


def _guardian_angel(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Storm Angel", "A", (195, 235, 255),
        hp=68 + st["spell_pwr"] * 2, atk=14 + st["spell_pwr"] // 2, defense=6, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("A radiant Storm Angel descends to heal and smite!", (195, 235, 255))
    return True


register_class(ClassSpec(
    class_id="cleric",
    name="Tempest Cleric",
    pack="D&D",
    tagline="Armored storm priest with Call Lightning & Spirit Guardians.",
    color=(165, 225, 255),
    base_hp=126, base_mp=85, base_atk=13, base_def=7, base_crit=0.10, base_spell_pwr=18,
    base_minion_cap=2, base_vision=10, attack_range=4,
    stat_weights={"spell_pwr": 2.8, "defense": 2.8, "max_hp": 0.45},
    passive_name="Wrath of the Storm",
    passive_desc="Regenerates +2 HP and +2 MP every 2 turns.",
    abilities=[
        AbilitySpec("clight", "Call Lightning", 14, 3, "True-dmg storm bolts hitting up to 4 visible foes.", "aoe", _call_lightning),
        AbilitySpec("sguard", "Spirit Guardians", 14, 5, "Radius-3 radiant smite + self-heal + 5t Shield.", "heal", _spirit_guardians),
        AbilitySpec("sangel", "Storm Angel", 18, 7, "Summon a tanky Storm Angel healer.", "summon", _guardian_angel),
    ],
    on_turn=lambda gs: (
        heal_actor(gs, gs.player, 2) if gs.player.hp < gs.player.max_hp else None,
        setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
    ) if gs.turn % 2 == 0 else None,
))
