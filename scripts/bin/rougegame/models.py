"""Core data models for rougegame."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

RGB = Tuple[int, int, int]
Pos = Tuple[int, int]

# Tile constants
TILE_VOID = 0
TILE_WALL = 1
TILE_FLOOR = 2
TILE_STAIRS = 3
TILE_SHRINE = 4
TILE_TORCH = 5
TILE_PILLAR = 6

EQUIP_SLOTS: Tuple[str, ...] = ("weapon", "armor", "helm", "ring", "amulet", "relic")

RARITY_ORDER: Tuple[str, ...] = ("common", "uncommon", "rare", "epic", "legendary", "mythic")
RARITY_COLORS: Dict[str, RGB] = {
    "common":    (195, 205, 218),
    "uncommon":  (85, 235, 135),
    "rare":      (75, 175, 255),
    "epic":      (200, 110, 255),
    "legendary": (255, 195, 55),
    "mythic":    (255, 85, 135),
}

RARITY_MULT: Dict[str, float] = {
    "common":    1.0,
    "uncommon":  1.35,
    "rare":      1.8,
    "epic":      2.4,
    "legendary": 3.3,
    "mythic":    4.6,
}

DIFFICULTY_ORDER: Tuple[str, ...] = ("normal", "hard", "nightmare")

DIFFICULTY_CONFIG: Dict[str, Dict[str, Any]] = {
    "normal": {
        "label": "NORMAL",
        "color": (125, 225, 165),
        "enemy_hp_mult": 1.0,
        "enemy_atk_mult": 1.0,
        "floor_scale_step": 0.28,
        "atk_scale_step": 0.22,
        "enemy_def_add": 0,
        "enemy_crit_add": 0.0,
        "enemy_count_mult": 1.0,
        "elite_chance": 0.16,
        "elite_min_floor": 2,
        "affix_elite_chance": 0.0,
        "affix_boss_chance": 0.0,
        "extra_boss_guards": 0,
        "boss_p2_hp_ratio": 0.50,
        "boss_p2_atk_mult": 1.32,
        "boss_skill_cd": 4,
        "miniboss_skill_cd": 5,
        "boss_summon_count": 2,
        "boss_shockwave_mult": 1.35,
        "sense_bonus": 0,
        "aggro_turns": 7,
        "fast_step_chance": 0.35,
        "vision_mod": 0,
        "ambient_light": 0.24,
        "shrine_heal_pct": 1.0,
        "levelup_heal_pct": 1.0,
        "descend_hp_pct": 0.20,
        "descend_mp_pct": 0.33,
        "enemy_armor_pen": 0.0,
        "mp_regen": 2,
        "starter_potions": 2,
        "xp_mult": 1.0,
        "gold_mult": 1.0,
        "loot_luck": 0.0,
    },
    "hard": {
        "label": "HARD",
        "color": (255, 195, 65),
        "enemy_hp_mult": 1.45,
        "enemy_atk_mult": 1.45,
        "floor_scale_step": 0.36,
        "atk_scale_step": 0.28,
        "enemy_def_add": 2,
        "enemy_crit_add": 0.07,
        "enemy_count_mult": 1.25,
        "elite_chance": 0.28,
        "elite_min_floor": 1,
        "affix_elite_chance": 0.45,
        "affix_boss_chance": 1.0,
        "extra_boss_guards": 1,
        "boss_p2_hp_ratio": 0.58,
        "boss_p2_atk_mult": 1.38,
        "boss_skill_cd": 3,
        "miniboss_skill_cd": 4,
        "boss_summon_count": 2,
        "boss_shockwave_mult": 1.45,
        "sense_bonus": 2,
        "aggro_turns": 9,
        "fast_step_chance": 0.45,
        "vision_mod": -1,
        "ambient_light": 0.17,
        "shrine_heal_pct": 0.70,
        "levelup_heal_pct": 0.60,
        "descend_hp_pct": 0.10,
        "descend_mp_pct": 0.20,
        "enemy_armor_pen": 0.15,
        "mp_regen": 2,
        "starter_potions": 1,
        "xp_mult": 0.95,
        "gold_mult": 1.30,
        "loot_luck": 0.03,
    },
    "nightmare": {
        "label": "NIGHTMARE",
        "color": (255, 65, 85),
        "enemy_hp_mult": 2.25,
        "enemy_atk_mult": 2.15,
        "floor_scale_step": 0.50,
        "atk_scale_step": 0.38,
        "enemy_def_add": 5,
        "enemy_crit_add": 0.18,
        "enemy_count_mult": 1.55,
        "elite_chance": 0.44,
        "elite_min_floor": 1,
        "affix_elite_chance": 1.0,
        "affix_boss_chance": 1.0,
        "extra_boss_guards": 2,
        "boss_p2_hp_ratio": 0.65,
        "boss_p2_atk_mult": 1.50,
        "boss_skill_cd": 3,
        "miniboss_skill_cd": 3,
        "boss_summon_count": 3,
        "boss_shockwave_mult": 1.60,
        "sense_bonus": 4,
        "aggro_turns": 12,
        "fast_step_chance": 0.60,
        "vision_mod": -2,
        "ambient_light": 0.10,
        "shrine_heal_pct": 0.40,
        "levelup_heal_pct": 0.25,
        "descend_hp_pct": 0.05,
        "descend_mp_pct": 0.15,
        "enemy_armor_pen": 0.35,
        "mp_regen": 1,
        "starter_potions": 1,
        "xp_mult": 0.80,
        "gold_mult": 1.75,
        "loot_luck": 0.06,
    },
}


def get_difficulty_cfg(difficulty: str) -> Dict[str, Any]:
    return DIFFICULTY_CONFIG.get(difficulty, DIFFICULTY_CONFIG["normal"])


@dataclass
class Item:
    uid: str
    name: str
    slot: str                     # weapon, armor, helm, ring, amulet, relic, potion, scroll
    rarity: str = "common"
    level: int = 1
    atk: int = 0
    defense: int = 0
    max_hp: int = 0
    max_mp: int = 0
    crit: float = 0.0             # 0.05 = +5% crit chance
    lifesteal: float = 0.0        # 0.10 = +10% lifesteal
    spell_pwr: int = 0
    minion_cap: int = 0
    minion_pwr: int = 0
    vision: int = 0
    heal_hp: int = 0              # For consumables
    heal_mp: int = 0
    scroll_effect: str = ""       # "nova", "teleport", "summon"
    glyph: str = "!"
    pos: Optional[Pos] = None     # Non-None when lying on the dungeon floor

    @property
    def color(self) -> RGB:
        return RARITY_COLORS.get(self.rarity, (200, 210, 220))

    @property
    def is_equipment(self) -> bool:
        return self.slot in EQUIP_SLOTS

    def stat_summary(self) -> str:
        bits: List[str] = []
        if self.atk:
            bits.append(f"+{self.atk} ATK")
        if self.defense:
            bits.append(f"+{self.defense} DEF")
        if self.max_hp:
            bits.append(f"+{self.max_hp} HP")
        if self.max_mp:
            bits.append(f"+{self.max_mp} MP")
        if self.spell_pwr:
            bits.append(f"+{self.spell_pwr} SP")
        if self.crit:
            bits.append(f"+{int(round(self.crit * 100))}% CRT")
        if self.lifesteal:
            bits.append(f"+{int(round(self.lifesteal * 100))}% LS")
        if self.minion_cap:
            bits.append(f"+{self.minion_cap} MIN")
        if self.minion_pwr:
            bits.append(f"+{self.minion_pwr} MPWR")
        if self.vision:
            bits.append(f"+{self.vision} VIS")
        if self.heal_hp:
            bits.append(f"Heals {self.heal_hp} HP")
        if self.heal_mp:
            bits.append(f"Restores {self.heal_mp} MP")
        if self.scroll_effect:
            bits.append(f"Cast {self.scroll_effect.upper()}")
        return " ".join(bits) if bits else "Trinket"


@dataclass
class AbilitySpec:
    key: str
    name: str
    mp_cost: int
    cooldown: int
    description: str
    ai_tag: str = "damage"        # "damage", "aoe", "summon", "heal", "buff", "blink"
    handler: Optional[Callable[["GameState", "Actor"], bool]] = None


@dataclass
class ClassSpec:
    class_id: str
    name: str
    pack: str                     # Necromancy, D&D, Pathfinder, Vampire, Meme, Overpowered, Custom
    tagline: str
    glyph: str = "@"
    color: RGB = (85, 245, 255)
    base_hp: int = 100
    base_mp: int = 50
    base_atk: int = 12
    base_def: int = 4
    base_crit: float = 0.08
    base_lifesteal: float = 0.0
    base_spell_pwr: int = 10
    base_minion_cap: int = 2
    base_minion_pwr: int = 0
    base_vision: int = 9
    attack_range: int = 1
    stat_weights: Dict[str, float] = field(default_factory=dict)
    passive_name: str = ""
    passive_desc: str = ""
    abilities: List[AbilitySpec] = field(default_factory=list)
    on_start: Optional[Callable[["GameState"], None]] = None
    on_kill: Optional[Callable[["GameState", "Actor", "Actor"], None]] = None
    on_hit: Optional[Callable[["GameState", "Actor", "Actor", int], None]] = None
    on_turn: Optional[Callable[["GameState"], None]] = None
    source_plugin: str = "builtin"


@dataclass
class Actor:
    uid: str
    name: str
    faction: str                  # "player", "minion", "enemy"
    x: int
    y: int
    glyph: str
    color: RGB
    hp: int
    max_hp: int
    mp: int = 0
    max_mp: int = 0
    atk: int = 8
    defense: int = 2
    crit: float = 0.05
    lifesteal: float = 0.0
    spell_pwr: int = 0
    attack_range: int = 1
    ai_role: str = "melee"        # melee, fast, ranged, healer, tank, summoner, bomber, miniboss, boss, major_boss
    tier: str = "normal"          # normal, elite, miniboss, boss, major_boss
    xp_value: int = 15
    level: int = 1
    ttl: Optional[int] = None     # Optional turn lifetime for temporary minions
    cooldowns: Dict[str, int] = field(default_factory=dict)
    buffs: Dict[str, int] = field(default_factory=dict)  # e.g. {"rage": 5, "shield": 4, "stun": 2, "stealth": 3}
    last_seen_target: Optional[Pos] = None
    aggro_timer: int = 0
    phase2: bool = False          # Boss phase 2 flag
    phase3: bool = False          # Major Boss phase 3 cataclysm flag
    encounter_tier: int = 0       # Major Boss encounter index (1=F50, 2=F100, 3=F150...)
    phylactery_used: bool = False
    affix: str = ""               # Hard/Nightmare Elite & Boss affix (Vampiric, Ironclad, Frenzied, Cursed)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def pos(self) -> Pos:
        return (self.x, self.y)


@dataclass
class LightSource:
    x: int
    y: int
    radius: float
    color: RGB
    intensity: float = 1.0
    flicker: bool = False


@dataclass
class BiomeDef:
    name: str
    wall_lit: RGB
    wall_dark: RGB
    floor_lit: RGB
    floor_dark: RGB
    accent: RGB


@dataclass
class FloorMap:
    level: int
    width: int
    height: int
    biome: BiomeDef
    tiles: List[List[int]]
    rooms: List[Tuple[int, int, int, int]]
    spawn: Pos
    stairs: Pos
    lights: List[LightSource] = field(default_factory=list)
    explored: List[List[bool]] = field(default_factory=list)
    visible: List[List[bool]] = field(default_factory=list)
    light_rgb: List[List[RGB]] = field(default_factory=list)
    is_miniboss_floor: bool = False
    is_boss_floor: bool = False
    is_major_boss_floor: bool = False
    stairs_locked: bool = False

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_walkable(self, x: int, y: int) -> bool:
        if not self.in_bounds(x, y):
            return False
        t = self.tiles[y][x]
        return t not in (TILE_VOID, TILE_WALL, TILE_PILLAR)

    def is_opaque(self, x: int, y: int) -> bool:
        if not self.in_bounds(x, y):
            return True
        t = self.tiles[y][x]
        return t in (TILE_VOID, TILE_WALL, TILE_PILLAR)


@dataclass
class FxFlash:
    x: int
    y: int
    color: RGB
    glyph: str = "*"
    ttl: int = 3


@dataclass
class GameState:
    cls: ClassSpec
    player: Actor
    floor: FloorMap
    enemies: List[Actor] = field(default_factory=list)
    minions: List[Actor] = field(default_factory=list)
    ground_items: List[Item] = field(default_factory=list)
    inventory: List[Item] = field(default_factory=list)
    equipped: Dict[str, Optional[Item]] = field(default_factory=lambda: {s: None for s in EQUIP_SLOTS})
    xp: int = 0
    xp_to_next: int = 60
    gold: int = 0
    turn: int = 0
    kills: int = 0
    bosses_slain: int = 0
    max_floor: int = 1
    auto_battle: bool = True
    auto_battle_radius: int = 5
    auto_tactic: str = "smart"         # smart, aggressive, conserve
    last_auto_reason: str = ""
    autopilot: bool = False            # Hidden full smart Auto-Play AI
    known_enemy_spots: Dict[str, Pos] = field(default_factory=dict)  # Last-seen pos of visible enemies
    seen_item_uids: Set[str] = field(default_factory=set)            # Items actually seen in player FOV
    tile_last_seen: Dict[Pos, int] = field(default_factory=dict)     # Turn each tile was last visible (for patrolling)
    auto_equip: bool = True
    minion_stance: str = "aggressive"  # aggressive, guard, follow
    log: List[Tuple[str, RGB]] = field(default_factory=list)
    flashes: List[FxFlash] = field(default_factory=list)
    game_over: bool = False
    uid_counter: int = 0
    seed: int = 0
    difficulty: str = "normal"    # normal, hard, nightmare

    def next_uid(self, prefix: str = "e") -> str:
        self.uid_counter += 1
        return f"{prefix}{self.uid_counter}"

    def add_log(self, msg: str, color: RGB = (210, 222, 238)) -> None:
        self.log.append((msg, color))
        if len(self.log) > 80:
            del self.log[:20]

    def add_flash(self, x: int, y: int, color: RGB, glyph: str = "*", ttl: int = 3) -> None:
        self.flashes.append(FxFlash(x, y, color, glyph, ttl))

    def decay_flashes(self) -> None:
        self.flashes = [FxFlash(f.x, f.y, f.color, f.glyph, f.ttl - 1) for f in self.flashes if f.ttl > 1]

    def total_stats(self) -> Dict[str, Any]:
        """Compute effective player stats combining base class, level scaling, equipment, and active buffs."""
        lvl_bonus = self.player.level - 1
        atk = self.cls.base_atk + lvl_bonus * 3
        defense = self.cls.base_def + lvl_bonus * 1
        max_hp = self.cls.base_hp + lvl_bonus * 16
        max_mp = self.cls.base_mp + lvl_bonus * 7
        crit = self.cls.base_crit
        lifesteal = self.cls.base_lifesteal
        spell_pwr = self.cls.base_spell_pwr + lvl_bonus * 3
        minion_cap = self.cls.base_minion_cap + (lvl_bonus // 3)
        minion_pwr = self.cls.base_minion_pwr + lvl_bonus * 2
        vision = self.cls.base_vision + int(get_difficulty_cfg(self.difficulty)["vision_mod"])

        for it in self.equipped.values():
            if it is None:
                continue
            atk += it.atk
            defense += it.defense
            max_hp += it.max_hp
            max_mp += it.max_mp
            crit += it.crit
            lifesteal += it.lifesteal
            spell_pwr += it.spell_pwr
            minion_cap += it.minion_cap
            minion_pwr += it.minion_pwr
            vision += it.vision

        if self.player.buffs.get("rage", 0) > 0:
            atk = int(atk * 1.55)
            crit += 0.20
        if self.player.buffs.get("mutagen", 0) > 0:
            atk = int(atk * 1.40)
            defense += 6
        if self.player.buffs.get("shield", 0) > 0:
            defense += 10 + spell_pwr // 3
        if self.player.buffs.get("surge", 0) > 0:
            minion_pwr += 10 + spell_pwr // 2
            atk += 6

        return {
            "atk": max(1, atk),
            "defense": max(0, defense),
            "max_hp": max(20, max_hp),
            "max_mp": max(10, max_mp),
            "crit": min(0.95, max(0.0, crit)),
            "lifesteal": min(0.85, max(0.0, lifesteal)),
            "spell_pwr": max(0, spell_pwr),
            "minion_cap": max(0, minion_cap),
            "minion_pwr": max(0, minion_pwr),
            "vision": max(5, min(18, vision)),
        }

    def sync_player_stats(self) -> None:
        st = self.total_stats()
        old_max_hp = self.player.max_hp
        old_max_mp = self.player.max_mp
        self.player.max_hp = st["max_hp"]
        self.player.max_mp = st["max_mp"]
        if self.player.max_hp > old_max_hp and old_max_hp > 0:
            self.player.hp += (self.player.max_hp - old_max_hp)
        if self.player.max_mp > old_max_mp and old_max_mp > 0:
            self.player.mp += (self.player.max_mp - old_max_mp)
        self.player.hp = min(self.player.hp, self.player.max_hp)
        self.player.mp = min(self.player.mp, self.player.max_mp)
        self.player.atk = st["atk"]
        self.player.defense = st["defense"]
        self.player.crit = st["crit"]
        self.player.lifesteal = st["lifesteal"]
        self.player.spell_pwr = st["spell_pwr"]
