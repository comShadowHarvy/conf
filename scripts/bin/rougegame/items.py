"""Procedural Loot Generation, Power Scoring & Smart Auto-Equip Engine."""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Tuple

from .models import ClassSpec, EQUIP_SLOTS, GameState, Item, Pos, RARITY_COLORS, RARITY_MULT, RARITY_ORDER

SLOT_GLYPHS: Dict[str, str] = {
    "weapon": "/",
    "armor":  "]",
    "helm":   "^",
    "ring":   "=",
    "amulet": '"',
    "relic":  "*",
    "potion": "!",
    "scroll": "?",
}

SLOT_BASES: Dict[str, Tuple[str, ...]] = {
    "weapon": ("Shortsword", "Greatsword", "Scythe", "Runeblade", "Warhammer", "Katana", "Soul Staff", "Dagger", "Halberd"),
    "armor":  ("Chainmail", "Plate Mail", "Shadow Cloak", "Bone Cuirass", "Dragonscale", "Archmage Robe", "Blood Coat"),
    "helm":   ("Iron Helm", "Crown", "Death Mask", "Cowl", "Horns", "Diadem", "Visor"),
    "ring":   ("Signet", "Band", "Ring", "Loop", "Coil"),
    "amulet": ("Amulet", "Talisman", "Pendant", "Choker", "Locket"),
    "relic":  ("Grimoire", "Phylactery", "Totem", "Orb", "Idol", "Chalice", "Codex"),
}

PREFIXES: Tuple[Tuple[str, Dict[str, float]], ...] = (
    ("Keen",        {"atk": 1.35, "crit": 0.04}),
    ("Vampiric",    {"atk": 1.15, "lifesteal": 0.08}),
    ("Necrotic",    {"spell_pwr": 1.3, "minion_pwr": 1.4, "minion_cap": 1}),
    ("Titan's",     {"max_hp": 1.5, "defense": 1.35}),
    ("Arcane",      {"spell_pwr": 1.45, "max_mp": 1.4}),
    ("Shadow",      {"crit": 0.09, "atk": 1.2, "vision": 1}),
    ("Aegis",       {"defense": 1.55, "max_hp": 1.25}),
    ("Overlord's",  {"minion_cap": 1, "minion_pwr": 1.5, "atk": 1.15}),
    ("Crimson",     {"lifesteal": 0.10, "max_hp": 1.2}),
    ("Radiant",     {"atk": 1.2, "defense": 1.2, "vision": 2}),
    ("Godslayer",   {"atk": 1.65, "crit": 0.12, "spell_pwr": 1.35}),
    ("Cursed",      {"atk": 1.55, "lifesteal": 0.07, "crit": 0.06}),
)

SUFFIXES: Tuple[Tuple[str, Dict[str, float]], ...] = (
    ("of Ruin",         {"atk": 1.25}),
    ("of the Lich",     {"minion_pwr": 1.4, "spell_pwr": 1.25}),
    ("of Blood",        {"lifesteal": 0.06, "max_hp": 1.2}),
    ("of the Eagle",    {"crit": 0.07, "vision": 2}),
    ("of Fortitude",    {"max_hp": 1.35, "defense": 1.2}),
    ("of Mastery",      {"spell_pwr": 1.3, "max_mp": 1.25}),
    ("of the Swarm",    {"minion_cap": 1, "minion_pwr": 1.25}),
    ("of Doom",         {"atk": 1.35, "crit": 0.08}),
)

DEFAULT_WEIGHTS: Dict[str, float] = {
    "atk":        2.6,
    "defense":    2.1,
    "max_hp":     0.32,
    "max_mp":     0.22,
    "spell_pwr":  1.7,
    "crit":       95.0,
    "lifesteal":  110.0,
    "minion_cap": 18.0,
    "minion_pwr": 2.0,
    "vision":     2.5,
}


def item_power_score(item: Optional[Item], cls: Optional[ClassSpec] = None) -> float:
    """Compute a class-aware numeric power score for comparing & auto-equipping gear."""
    if item is None or not item.is_equipment:
        return -1.0
    w = dict(DEFAULT_WEIGHTS)
    if cls and cls.stat_weights:
        w.update(cls.stat_weights)
    score = (
        item.atk * w["atk"]
        + item.defense * w["defense"]
        + item.max_hp * w["max_hp"]
        + item.max_mp * w["max_mp"]
        + item.spell_pwr * w["spell_pwr"]
        + item.crit * w["crit"]
        + item.lifesteal * w["lifesteal"]
        + item.minion_cap * w["minion_cap"]
        + item.minion_pwr * w["minion_pwr"]
        + item.vision * w["vision"]
    )
    return round(score, 2)


def roll_rarity(level: int, rng: random.Random, min_rarity: str = "common", luck_bonus: float = 0.0) -> str:
    min_idx = RARITY_ORDER.index(min_rarity) if min_rarity in RARITY_ORDER else 0
    r = rng.random() + luck_bonus + min(0.28, level * 0.018)
    if r > 1.08:
        idx = 5  # mythic
    elif r > 0.94:
        idx = 4  # legendary
    elif r > 0.78:
        idx = 3  # epic
    elif r > 0.56:
        idx = 2  # rare
    elif r > 0.30:
        idx = 1  # uncommon
    else:
        idx = 0  # common
    return RARITY_ORDER[max(min_idx, idx)]


def generate_item(
    uid: str,
    level: int,
    rng: random.Random,
    pos: Optional[Pos] = None,
    slot: Optional[str] = None,
    min_rarity: str = "common",
    luck_bonus: float = 0.0,
) -> Item:
    """Generate a procedural piece of equipment, potion, or scroll scaled to dungeon level."""
    if slot is None:
        roll = rng.random()
        if roll < 0.22 and min_rarity == "common":
            slot = "potion"
        elif roll < 0.30 and min_rarity == "common":
            slot = "scroll"
        else:
            slot = rng.choice(EQUIP_SLOTS)

    if slot == "potion":
        if rng.random() < 0.72:
            heal = 35 + level * 14
            return Item(
                uid=uid, name="Crimson Health Potion", slot="potion", rarity="uncommon",
                level=level, heal_hp=heal, glyph=SLOT_GLYPHS["potion"], pos=pos,
            )
        mp_heal = 28 + level * 8
        return Item(
            uid=uid, name="Azure Mana Elixir", slot="potion", rarity="rare",
            level=level, heal_mp=mp_heal, glyph=SLOT_GLYPHS["potion"], pos=pos,
        )

    if slot == "scroll":
        eff, nm = rng.choice((
            ("nova", "Scroll of Arcane Nova"),
            ("teleport", "Scroll of Phase Blink"),
            ("summon", "Scroll of Phantom Legion"),
        ))
        return Item(
            uid=uid, name=nm, slot="scroll", rarity="rare",
            level=level, scroll_effect=eff, glyph=SLOT_GLYPHS["scroll"], pos=pos,
        )

    rarity = roll_rarity(level, rng, min_rarity=min_rarity, luck_bonus=luck_bonus)
    rmult = RARITY_MULT[rarity]
    r_idx = RARITY_ORDER.index(rarity)
    scale = (1.0 + (level - 1) * 0.32) * rmult

    base_name = rng.choice(SLOT_BASES[slot])
    atk = defense = max_hp = max_mp = spell_pwr = minion_cap = minion_pwr = vision = 0
    crit = lifesteal = 0.0

    # Primary slot archetype stats
    if slot == "weapon":
        atk = max(3, int(round(rng.uniform(4.5, 7.5) * scale)))
        if rng.random() < 0.45:
            crit = round(rng.uniform(0.02, 0.05) * (1 + r_idx * 0.35), 3)
        if "Staff" in base_name or "Runeblade" in base_name or "Scythe" in base_name:
            spell_pwr = max(2, int(round(rng.uniform(2.5, 5.0) * scale)))
    elif slot == "armor":
        defense = max(2, int(round(rng.uniform(2.6, 4.4) * scale)))
        max_hp = max(10, int(round(rng.uniform(12.0, 20.0) * scale)))
    elif slot == "helm":
        defense = max(1, int(round(rng.uniform(1.5, 2.8) * scale)))
        max_hp = max(6, int(round(rng.uniform(7.0, 13.0) * scale)))
        if rng.random() < 0.4:
            vision = 1 + (1 if r_idx >= 4 else 0)
    elif slot == "ring":
        atk = max(1, int(round(rng.uniform(1.6, 3.2) * scale)))
        crit = round(rng.uniform(0.02, 0.045) * (1 + r_idx * 0.32), 3)
        if rng.random() < 0.35:
            lifesteal = round(rng.uniform(0.02, 0.04) * (1 + r_idx * 0.25), 3)
    elif slot == "amulet":
        max_hp = max(8, int(round(rng.uniform(10.0, 16.0) * scale)))
        max_mp = max(6, int(round(rng.uniform(7.0, 12.0) * scale)))
        spell_pwr = max(2, int(round(rng.uniform(2.5, 4.5) * scale)))
    elif slot == "relic":
        spell_pwr = max(2, int(round(rng.uniform(2.5, 5.0) * scale)))
        minion_pwr = max(2, int(round(rng.uniform(2.5, 4.5) * scale)))
        if r_idx >= 2 or rng.random() < 0.45:
            minion_cap = 1 + (1 if r_idx >= 5 else 0)

    # Apply prefix (uncommon+) and suffix (rare+)
    name_parts: List[str] = []
    if r_idx >= 1:
        p_name, p_mods = rng.choice(PREFIXES)
        name_parts.append(p_name)
        atk = int(round(atk * p_mods.get("atk", 1.0))) if atk else (int(round(2 * scale)) if "atk" in p_mods else 0)
        defense = int(round(defense * p_mods.get("defense", 1.0))) if defense else (int(round(1.5 * scale)) if "defense" in p_mods else 0)
        max_hp = int(round(max_hp * p_mods.get("max_hp", 1.0))) if max_hp else (int(round(8 * scale)) if "max_hp" in p_mods else 0)
        max_mp = int(round(max_mp * p_mods.get("max_mp", 1.0))) if max_mp else (int(round(6 * scale)) if "max_mp" in p_mods else 0)
        spell_pwr = int(round(spell_pwr * p_mods.get("spell_pwr", 1.0))) if spell_pwr else (int(round(2.5 * scale)) if "spell_pwr" in p_mods else 0)
        minion_pwr = int(round(minion_pwr * p_mods.get("minion_pwr", 1.0))) if minion_pwr else (int(round(2.2 * scale)) if "minion_pwr" in p_mods else 0)
        minion_cap += int(p_mods.get("minion_cap", 0))
        vision += int(p_mods.get("vision", 0))
        crit = round(min(0.45, crit + p_mods.get("crit", 0.0)), 3)
        lifesteal = round(min(0.35, lifesteal + p_mods.get("lifesteal", 0.0)), 3)

    name_parts.append(base_name)

    if r_idx >= 2:
        s_name, s_mods = rng.choice(SUFFIXES)
        name_parts.append(s_name)
        if "atk" in s_mods:
            atk = max(atk + int(round(2 * scale)), int(round(atk * s_mods["atk"])))
        if "defense" in s_mods:
            defense = max(defense + int(round(1.5 * scale)), int(round(defense * s_mods["defense"])))
        if "max_hp" in s_mods:
            max_hp = max(max_hp + int(round(8 * scale)), int(round(max_hp * s_mods["max_hp"])))
        if "spell_pwr" in s_mods:
            spell_pwr = max(spell_pwr + int(round(2 * scale)), int(round(spell_pwr * s_mods["spell_pwr"])))
        if "minion_pwr" in s_mods:
            minion_pwr = max(minion_pwr + int(round(2 * scale)), int(round(minion_pwr * s_mods["minion_pwr"])))
        minion_cap += int(s_mods.get("minion_cap", 0))
        vision += int(s_mods.get("vision", 0))
        crit = round(min(0.50, crit + s_mods.get("crit", 0.0)), 3)
        lifesteal = round(min(0.40, lifesteal + s_mods.get("lifesteal", 0.0)), 3)

    return Item(
        uid=uid,
        name=" ".join(name_parts),
        slot=slot,
        rarity=rarity,
        level=level,
        atk=atk,
        defense=defense,
        max_hp=max_hp,
        max_mp=max_mp,
        crit=crit,
        lifesteal=lifesteal,
        spell_pwr=spell_pwr,
        minion_cap=minion_cap,
        minion_pwr=minion_pwr,
        vision=vision,
        glyph=SLOT_GLYPHS[slot],
        pos=pos,
    )


def equip_item(gs: GameState, item: Item, silent: bool = False) -> bool:
    """Equip an equipment item from inventory (swapping old item back to inventory)."""
    if not item.is_equipment:
        return False
    prev = gs.equipped.get(item.slot)
    if item in gs.inventory:
        gs.inventory.remove(item)
    if prev is not None:
        gs.inventory.append(prev)
    gs.equipped[item.slot] = item
    gs.sync_player_stats()
    if not silent:
        old_s = item_power_score(prev, gs.cls) if prev else 0.0
        new_s = item_power_score(item, gs.cls)
        delta = new_s - old_s
        sign = "+" if delta >= 0 else ""
        gs.add_log(f"Equipped [{item.rarity.upper()}] {item.name} ({item.stat_summary()}, {sign}{delta:.0f} PWR)", item.color)
    return True


def auto_equip_best(gs: GameState, candidate: Optional[Item] = None) -> int:
    """Equip the highest-scoring gear per slot (either checking one item or entire inventory)."""
    upgraded = 0
    if candidate is not None:
        if not candidate.is_equipment:
            return 0
        cur = gs.equipped.get(candidate.slot)
        if item_power_score(candidate, gs.cls) > item_power_score(cur, gs.cls) + 0.05:
            old_s = item_power_score(cur, gs.cls) if cur else 0.0
            new_s = item_power_score(candidate, gs.cls)
            equip_item(gs, candidate, silent=True)
            gs.add_log(
                f"↑ Auto-equipped [{candidate.rarity.upper()}] {candidate.name} ({candidate.stat_summary()}, +{new_s - old_s:.0f} PWR)!",
                candidate.color,
            )
            return 1
        return 0

    for slot in EQUIP_SLOTS:
        cur = gs.equipped.get(slot)
        best = cur
        best_score = item_power_score(cur, gs.cls)
        for it in list(gs.inventory):
            if it.slot == slot:
                sc = item_power_score(it, gs.cls)
                if sc > best_score + 0.05:
                    best_score = sc
                    best = it
        if best is not None and best is not cur:
            old_s = item_power_score(cur, gs.cls) if cur else 0.0
            equip_item(gs, best, silent=True)
            gs.add_log(
                f"↑ Auto-equipped [{best.rarity.upper()}] {best.name} (+{best_score - old_s:.0f} PWR)!",
                best.color,
            )
            upgraded += 1
    return upgraded
