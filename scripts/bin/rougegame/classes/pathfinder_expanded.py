"""Pathfinder Expanded Class Pack (6 Classes): Magus, Gunslinger, Witch, Oracle, Thaumaturge, Swashbuckler."""

from __future__ import annotations

from ..ai import chebyshev, find_free_adjacent
from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    _occupied_positions,
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    teleport_actor_random,
    visible_enemies,
)

# --- 1. Spellblade Magus -----------------------------------------------------

def _spellstrike(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 3)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 1.9 + st["spell_pwr"] * 2.0)
    deal_ability_damage(gs, tgt, dmg, color=(95, 215, 255), glyph="!", ignore_def=True)
    gs.add_log(f"SPELLSTRIKE! Lightning blade cleaves {tgt.name} for {dmg} arcane dmg!", (95, 215, 255))
    return True


def _shocking_arc(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    if not foes:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] + st["spell_pwr"] * 1.6)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(125, 235, 255), glyph="*")
    gs.add_log(f"Shocking Arc sweeps {len(foes)} nearby foe(s) for {dmg} dmg!", (125, 235, 255))
    return True


def _dim_slide(gs: GameState, _actor: Actor) -> bool:
    if teleport_actor_random(gs, gs.player, 3, 7):
        gs.player.buffs["shield"] = 4
        gs.add_log("Dimensional Slide warps you through space (+4t Arcane Shield)!", (145, 215, 255))
        return True
    return False


register_class(ClassSpec(
    class_id="magus",
    name="Spellblade Magus",
    pack="Pathfinder",
    tagline="Channels lightning spells straight through melee weapon strikes.",
    color=(100, 205, 255),
    base_hp=112, base_mp=80, base_atk=16, base_def=5, base_crit=0.16, base_spell_pwr=17,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"atk": 3.0, "spell_pwr": 3.0, "crit": 120.0},
    passive_name="Arcane Cascade",
    passive_desc="Every basic hit deals bonus arcane true damage equal to 35% of Spell Power.",
    abilities=[
        AbilitySpec("sstrike", "Spellstrike", 14, 3, "Combine weapon + spell into one massive true-dmg strike.", "damage", _spellstrike),
        AbilitySpec("sarc", "Shocking Arc", 12, 3, "Radius-2 electrified blade sweep.", "aoe", _shocking_arc),
        AbilitySpec("dslide", "Dimensional Slide", 10, 4, "Blink 3-7 tiles away with a 4-turn Arcane Shield.", "blink", _dim_slide),
    ],
    on_hit=lambda gs, _a, d, _dmg: deal_ability_damage(gs, d, max(2, int(gs.total_stats()["spell_pwr"] * 0.35)), (105, 225, 255), "*", ignore_def=True) if d.alive else None,
))

# --- 2. Pistolero Gunslinger -------------------------------------------------

def _deadeye_snipe(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 10)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.8)
    deal_ability_damage(gs, tgt, dmg, color=(255, 215, 75), glyph="!", ignore_def=True)
    gs.add_log(f"DEADEYE SNIPE! Bullseye on {tgt.name} for {dmg} piercing dmg!", (255, 215, 75))
    return True


def _scattergun(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 5)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 1.9)
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(255, 165, 65), glyph="#")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 1)
    gs.add_log(f"Scattergun Blast rocks {min(4, len(foes))} foe(s) for {dmg} dmg & knockback!", (255, 165, 65))
    return True


def _clockwork_turret(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Clockwork Turret", "T", (235, 195, 95),
        hp=46 + st["atk"], atk=15 + st["atk"] // 3, defense=6, attack_range=7, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Deployed an automated range-7 Clockwork Gatling Turret!", (235, 195, 95))
    return True


register_class(ClassSpec(
    class_id="gunslinger",
    name="Gunslinger",
    pack="Pathfinder",
    tagline="High-crit Deadeye sniper with Scattergun & Clockwork Turrets.",
    color=(245, 195, 90),
    base_hp=104, base_mp=60, base_atk=18, base_def=4, base_crit=0.30,
    base_minion_cap=2, base_vision=11, attack_range=7,
    stat_weights={"atk": 3.5, "crit": 150.0, "vision": 3.5},
    passive_name="Grit Reload",
    passive_desc="30% Crit chance, range-7 firearms & every kill restores +10 Grit (MP).",
    abilities=[
        AbilitySpec("deadeye", "Deadeye Snipe", 12, 3, "Range-10 guaranteed armor-piercing 2.8x headshot.", "damage", _deadeye_snipe),
        AbilitySpec("scatter", "Scattergun Blast", 12, 3, "Hit & stagger up to 4 enemies within 5 tiles.", "aoe", _scattergun),
        AbilitySpec("turret", "Clockwork Turret", 16, 6, "Deploy a range-7 automated firing turret.", "summon", _clockwork_turret),
    ],
    on_kill=lambda gs, k, _v: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 10)) if k.faction == "player" else None,
))

# --- 3. Hex Witch ------------------------------------------------------------

def _witch_start(gs: GameState) -> None:
    spawn_minion(gs, "Hex Raven", "r", (175, 135, 245), hp=34, atk=12, defense=2, attack_range=5, ai_role="ranged")


def _evil_eye(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.9)
    deal_ability_damage(gs, tgt, dmg, color=(195, 110, 255), glyph="*", ignore_def=True)
    tgt.defense = max(0, tgt.defense - 4)
    tgt.atk = max(3, int(tgt.atk * 0.80))
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"Evil Eye hexes {tgt.name}: -20% ATK, -4 DEF, 2t stun & {dmg} dmg!", (195, 110, 255))
    return True


def _cackle_plague(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 7)
    if not foes:
        return False
    dmg = 18 + int(gs.total_stats()["spell_pwr"] * 1.7)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(145, 235, 115), glyph="~", lifesteal_ratio=0.35)
    gs.add_log(f"Cackle Plague curses {min(5, len(foes))} foe(s) with draining hexes!", (145, 235, 115))
    return True


def _coven_familiars(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Coven Toad", "f", (145, 235, 155),
        hp=44 + st["spell_pwr"], atk=12 + st["spell_pwr"] // 2, defense=3, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("Summoned a mystical Coven Toad healer familiar!", (145, 235, 155))
    return True


register_class(ClassSpec(
    class_id="witch",
    name="Hex Witch",
    pack="Pathfinder",
    tagline="Cripples bosses with Evil Eye hexes & commands Coven familiars.",
    color=(175, 115, 245),
    base_hp=94, base_mp=95, base_atk=11, base_def=3, base_crit=0.14, base_spell_pwr=21,
    base_minion_cap=4, base_minion_pwr=4, base_vision=10, attack_range=6,
    stat_weights={"spell_pwr": 3.2, "minion_cap": 24.0, "minion_pwr": 2.8},
    passive_name="Patron Familiar",
    passive_desc="Starts with a ranged Hex Raven familiar and +2 MP/turn.",
    abilities=[
        AbilitySpec("eeye", "Evil Eye", 12, 3, "Shreds target ATK & DEF, stuns 2t & deals true dmg.", "damage", _evil_eye),
        AbilitySpec("cplague", "Cackle Plague", 14, 4, "Drain up to 5 visible foes with hex-plague.", "aoe", _cackle_plague),
        AbilitySpec("toad", "Coven Familiar", 14, 5, "Summon a healing Coven Toad minion.", "summon", _coven_familiars),
    ],
    on_start=_witch_start,
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
))

# --- 4. Battle Oracle --------------------------------------------------------

def _prophetic_smite(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 6)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.0 + st["spell_pwr"] * 1.8)
    deal_ability_damage(gs, tgt, dmg, color=(255, 230, 125), glyph="!", ignore_def=True)
    gs.add_log(f"Prophetic Strike seals {tgt.name}'s fate for {dmg} true dmg!", (255, 230, 125))
    return True


def _revelation_mend(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.42), (255, 240, 155))
    gs.player.buffs["shield"] = 5
    gs.add_log(f"Divine Revelation! +{healed} HP & 5-turn Foresight Shield!", (255, 240, 155))
    return True


def _ancestor_host(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Oracle Ancestor", "A", (255, 225, 135),
        hp=66 + st["spell_pwr"] * 2, atk=16 + st["spell_pwr"] // 2, defense=6, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Summoned an armored Oracle Ancestor from beyond time!", (255, 225, 135))
    return True


register_class(ClassSpec(
    class_id="oracle",
    name="Battle Oracle",
    pack="Pathfinder",
    tagline="Sees the future: extended vision, fatal prophecies & Ancestor spirits.",
    color=(255, 220, 120),
    base_hp=120, base_mp=80, base_atk=15, base_def=6, base_crit=0.22, base_spell_pwr=17,
    base_minion_cap=3, base_vision=13, attack_range=3,
    stat_weights={"spell_pwr": 2.6, "atk": 2.8, "crit": 125.0, "vision": 3.5},
    passive_name="Prophetic Sight",
    passive_desc="13-tile oracle vision and 22% Crit chance.",
    abilities=[
        AbilitySpec("psmite", "Prophetic Strike", 12, 3, "True-dmg fated blow within 6 tiles.", "damage", _prophetic_smite),
        AbilitySpec("rmend", "Revelation Ward", 14, 5, "Restore 42% Max HP + 5-turn Shield.", "heal", _revelation_mend),
        AbilitySpec("oanc", "Ancestor Spirit", 16, 6, "Summon a tanky Oracle Ancestor.", "summon", _ancestor_host),
    ],
))

# --- 5. Esoteric Thaumaturge -------------------------------------------------

def _exploit_vuln(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 6)
    if tgt is None:
        return False
    st = gs.total_stats()
    tgt.defense = max(0, tgt.defense - 5)
    bonus = 25 if tgt.tier in ("boss", "miniboss", "elite") else 0
    dmg = int(st["atk"] * 2.2 + st["spell_pwr"] * 1.4 + bonus)
    deal_ability_damage(gs, tgt, dmg, color=(255, 195, 95), glyph="!", ignore_def=True)
    gs.add_log(f"Exploit Vulnerability! Shredded {tgt.name}'s DEF (-5) & hit for {dmg}!", (255, 195, 95))
    return True


def _amulet_ward(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 6
    gs.player.buffs["rage"] = 4
    heal_actor(gs, gs.player, 22 + gs.total_stats()["spell_pwr"], (255, 220, 120))
    gs.add_log("Esoteric Talisman! +Shield (6t), +Rage (4t) & HP restored!", (255, 220, 120))
    return True


def _living_implement(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Living Tome", "L", (255, 205, 105),
        hp=48 + st["spell_pwr"], atk=15 + st["spell_pwr"] // 2, defense=4, attack_range=5, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Animated a floating Living Tome relic that blasts enemies!", (255, 205, 105))
    return True


register_class(ClassSpec(
    class_id="thaumaturge",
    name="Thaumaturge",
    pack="Pathfinder",
    tagline="Boss-hunter who exploits weaknesses & animates occult relics.",
    color=(255, 185, 85),
    base_hp=116, base_mp=70, base_atk=16, base_def=6, base_crit=0.18, base_spell_pwr=16,
    base_minion_cap=3, base_vision=11, attack_range=3,
    stat_weights={"atk": 3.0, "spell_pwr": 2.6, "crit": 115.0},
    passive_name="Esoteric Lore",
    passive_desc="Deals bonus damage against Elites, Mini-Bosses & Floor Bosses.",
    abilities=[
        AbilitySpec("exploit", "Exploit Weakness", 10, 2, "Shred -5 DEF & deal massive true dmg (+boss bonus).", "damage", _exploit_vuln),
        AbilitySpec("talisman", "Esoteric Ward", 14, 5, "6t Shield + 4t Rage + self-heal.", "buff", _amulet_ward),
        AbilitySpec("tome", "Living Tome", 14, 5, "Summon a ranged occult Living Tome.", "summon", _living_implement),
    ],
))

# --- 6. Panache Swashbuckler -------------------------------------------------

def _confident_finisher(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 5)
    if tgt is None:
        return False
    spot = find_free_adjacent(gs.floor, tgt.pos, _occupied_positions(gs), radius=1)
    if spot is not None and chebyshev(gs.player.pos, tgt.pos) > 1:
        gs.player.x, gs.player.y = spot
    dmg = int(gs.total_stats()["atk"] * 2.9)
    deal_ability_damage(gs, tgt, dmg, color=(255, 130, 170), glyph="!", ignore_def=True)
    gs.add_log(f"CONFIDENT FINISHER! Lunge-skewered {tgt.name} for {dmg} panache dmg!", (255, 130, 170))
    return True


def _opportune_riposte(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 4
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    dmg = int(gs.total_stats()["atk"] * 1.7)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 165, 195), glyph="/")
    gs.add_log(f"Opportune Riposte! +4t Parry Shield & countered {len(foes)} foe(s)!", (255, 165, 195))
    return True


def _dueling_partner(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Bravo Duelist", "d", (255, 155, 185),
        hp=54 + st["atk"], atk=16 + st["atk"] // 3, defense=5, ai_role="melee",
    )
    if m is None:
        return False
    gs.add_log("A dashing Bravo Duelist leaps in to flank your enemies!", (255, 155, 185))
    return True


register_class(ClassSpec(
    class_id="swashbuckler",
    name="Swashbuckler",
    pack="Pathfinder",
    tagline="Acrobatic duelist with 2.9x Confident Finisher & Parry Ripostes.",
    color=(255, 125, 165),
    base_hp=110, base_mp=60, base_atk=17, base_def=6, base_crit=0.28, base_lifesteal=0.06,
    base_minion_cap=2, base_vision=10, attack_range=1,
    stat_weights={"atk": 3.4, "crit": 150.0, "defense": 2.4},
    passive_name="Panache",
    passive_desc="28% Crit chance; every kill restores +10 MP and grants +2t Shield.",
    abilities=[
        AbilitySpec("finish", "Confident Finisher", 12, 3, "Dash beside target & pierce for 2.9x true dmg.", "damage", _confident_finisher),
        AbilitySpec("riposte", "Parry Riposte", 10, 4, "4-turn Shield + radius-2 counter-slash.", "aoe", _opportune_riposte),
        AbilitySpec("bravo", "Bravo Duelist", 14, 6, "Summon a skilled melee Bravo Duelist.", "summon", _dueling_partner),
    ],
    on_kill=lambda gs, k, _v: (
        setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 10)),
        gs.player.buffs.__setitem__("shield", max(gs.player.buffs.get("shield", 0), 2)),
    ) if k.faction == "player" else None,
))
