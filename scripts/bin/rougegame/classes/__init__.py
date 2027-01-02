"""Plugin-based Character Class Registry & Shared Ability Primitives.

Any `.py` file dropped into `rougegame/classes/` OR `~/.config/rouge/classes/`
(or passed via `--plugin-dir`) is automatically discovered and loaded!

Minimal custom class plugin example (`~/.config/rouge/classes/my_hero.py`):
    from rougegame.models import AbilitySpec, ClassSpec
    from rougegame.classes import register_class, spawn_minion, deal_ability_damage

    register_class(ClassSpec(
        class_id="my_hero",
        name="My Custom Hero",
        pack="Custom",
        tagline="Custom plugin class!",
        ...
    ))
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import random
from typing import Dict, List, Optional, Set, Tuple

from ..ai import chebyshev, find_free_adjacent
from ..fov import has_line_of_sight
from ..models import Actor, ClassSpec, GameState, Pos, RGB

_CLASS_REGISTRY: Dict[str, ClassSpec] = {}
_PLUGIN_ERRORS: List[str] = []
_LOADED = False


def register_class(spec: ClassSpec) -> ClassSpec:
    """Register a ClassSpec plugin (later user plugins can override or extend built-ins)."""
    _CLASS_REGISTRY[spec.class_id] = spec
    return spec


def get_plugin_errors() -> List[str]:
    return list(_PLUGIN_ERRORS)


def _occupied_positions(gs: GameState) -> Set[Pos]:
    occ: Set[Pos] = {gs.player.pos}
    for m in gs.minions:
        if m.alive:
            occ.add(m.pos)
    for e in gs.enemies:
        if e.alive:
            occ.add(e.pos)
    return occ


def spawn_minion(
    gs: GameState,
    name: str,
    glyph: str,
    color: RGB,
    hp: int,
    atk: int,
    defense: int = 2,
    attack_range: int = 1,
    ai_role: str = "melee",
    ttl: Optional[int] = None,
    origin: Optional[Pos] = None,
    respect_cap: bool = True,
) -> Optional[Actor]:
    """Spawn an autonomous minion near origin (or player), scaled by player's minion_pwr."""
    st = gs.total_stats()
    living = [m for m in gs.minions if m.alive]
    cap = max(1, st["minion_cap"])
    if respect_cap and len(living) >= cap:
        # Replace oldest temporary/weakest minion if at cap
        victim = min(living, key=lambda m: (m.ttl is None, m.hp))
        victim.hp = 0
        gs.minions = [m for m in gs.minions if m.alive]

    occ = _occupied_positions(gs)
    spot = find_free_adjacent(gs.floor, origin or gs.player.pos, occ, radius=3)
    if spot is None:
        return None

    mpwr = st["minion_pwr"]
    scaled_hp = max(12, hp + mpwr * 4 + (gs.player.level - 1) * 6)
    scaled_atk = max(4, atk + mpwr + (gs.player.level - 1) * 2)
    m = Actor(
        uid=gs.next_uid("m"),
        name=name,
        faction="minion",
        x=spot[0],
        y=spot[1],
        glyph=glyph,
        color=color,
        hp=scaled_hp,
        max_hp=scaled_hp,
        atk=scaled_atk,
        defense=defense + gs.player.level // 3,
        attack_range=attack_range,
        ai_role=ai_role,
        level=gs.player.level,
        ttl=ttl,
    )
    gs.minions.append(m)
    gs.add_flash(m.x, m.y, color, "+", 3)
    return m


def visible_enemies(gs: GameState, max_range: int = 12) -> List[Actor]:
    out: List[Actor] = []
    for e in gs.enemies:
        if not e.alive:
            continue
        if chebyshev(gs.player.pos, e.pos) <= max_range and (
            gs.floor.visible[e.y][e.x] or has_line_of_sight(gs.floor, gs.player.x, gs.player.y, e.x, e.y)
        ):
            out.append(e)
    out.sort(key=lambda e: chebyshev(gs.player.pos, e.pos))
    return out


def nearest_visible_enemy(gs: GameState, max_range: int = 10) -> Optional[Actor]:
    vis = visible_enemies(gs, max_range)
    return vis[0] if vis else None


def enemies_in_radius(gs: GameState, center: Pos, radius: int) -> List[Actor]:
    return [e for e in gs.enemies if e.alive and chebyshev(center, e.pos) <= radius]


def deal_ability_damage(
    gs: GameState,
    target: Actor,
    raw_damage: int,
    color: RGB = (255, 190, 75),
    glyph: str = "*",
    lifesteal_ratio: float = 0.0,
    ignore_def: bool = False,
) -> int:
    """Apply ability damage, flash FX, lifesteal, and trigger on_kill cleanup lazily in engine."""
    dmg = max(1, raw_damage if ignore_def else (raw_damage - target.defense // 2))
    target.hp -= dmg
    gs.add_flash(target.x, target.y, color, glyph, 3)
    ls = max(lifesteal_ratio, gs.total_stats()["lifesteal"] * 0.5)
    if ls > 0 and gs.player.alive:
        heal = max(1, int(dmg * ls))
        gs.player.hp = min(gs.player.max_hp, gs.player.hp + heal)
    return dmg


def heal_actor(gs: GameState, actor: Actor, amount: int, color: RGB = (95, 255, 175)) -> int:
    before = actor.hp
    actor.hp = min(actor.max_hp, actor.hp + max(1, amount))
    healed = actor.hp - before
    gs.add_flash(actor.x, actor.y, color, "+", 3)
    return healed


def teleport_actor_random(gs: GameState, actor: Actor, min_dist: int = 4, max_dist: int = 9) -> bool:
    occ = _occupied_positions(gs)
    fmap = gs.floor
    cands: List[Pos] = []
    for dy in range(-max_dist, max_dist + 1):
        for dx in range(-max_dist, max_dist + 1):
            d = max(abs(dx), abs(dy))
            if min_dist <= d <= max_dist:
                nx, ny = actor.x + dx, actor.y + dy
                if fmap.is_walkable(nx, ny) and (nx, ny) not in occ:
                    cands.append((nx, ny))
    if not cands:
        return False
    nx, ny = random.choice(cands)
    gs.add_flash(actor.x, actor.y, (120, 210, 255), "~", 2)
    actor.x, actor.y = nx, ny
    gs.add_flash(actor.x, actor.y, (120, 235, 255), "@", 3)
    return True


def _load_plugin_file(path: Path, source_tag: str) -> None:
    mod_name = f"rougegame_plugin_{source_tag}_{path.stem}"
    try:
        spec = importlib.util.spec_from_file_location(mod_name, str(path))
        if spec is None or spec.loader is None:
            return
        before = set(_CLASS_REGISTRY.keys())
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for cid in set(_CLASS_REGISTRY.keys()) - before:
            _CLASS_REGISTRY[cid].source_plugin = source_tag
    except Exception as exc:
        _PLUGIN_ERRORS.append(f"{path.name}: {exc}")


def load_all_classes(extra_plugin_dirs: Optional[List[str]] = None, force_reload: bool = False) -> Dict[str, ClassSpec]:
    """Discover and load built-in + user plugin classes."""
    global _LOADED
    if _LOADED and not force_reload and not extra_plugin_dirs:
        return dict(_CLASS_REGISTRY)
    if force_reload:
        _CLASS_REGISTRY.clear()
        _PLUGIN_ERRORS.clear()

    # 1. Built-in class plugin modules in rougegame/classes/
    builtin_dir = Path(__file__).resolve().parent
    for py_file in sorted(builtin_dir.glob("*.py")):
        if py_file.name.startswith("_"):
            continue
        mod_rel = f"rougegame.classes.{py_file.stem}"
        try:
            before = set(_CLASS_REGISTRY.keys())
            __import__(mod_rel)
            for cid in set(_CLASS_REGISTRY.keys()) - before:
                _CLASS_REGISTRY[cid].source_plugin = f"builtin:{py_file.stem}"
        except Exception as exc:
            _PLUGIN_ERRORS.append(f"{py_file.name}: {exc}")

    # 2. User custom plugin folder: ~/.config/rouge/classes/
    user_dir = Path(os.path.expanduser("~/.config/rouge/classes"))
    if user_dir.is_dir():
        for py_file in sorted(user_dir.glob("*.py")):
            if not py_file.name.startswith("_"):
                _load_plugin_file(py_file, "user")

    # 3. Extra CLI --plugin-dir folders
    for raw_dir in (extra_plugin_dirs or []):
        pdir = Path(os.path.expanduser(raw_dir))
        if pdir.is_dir():
            for py_file in sorted(pdir.glob("*.py")):
                if not py_file.name.startswith("_"):
                    _load_plugin_file(py_file, f"ext:{pdir.name}")

    _LOADED = True
    return dict(_CLASS_REGISTRY)


def ordered_classes(extra_plugin_dirs: Optional[List[str]] = None) -> List[ClassSpec]:
    reg = load_all_classes(extra_plugin_dirs)
    pack_rank = {
        "Necromancy": 0,
        "Vampire": 1,
        "Dark Fantasy": 2,
        "Eldritch": 3,
        "D&D": 4,
        "Pathfinder": 5,
        "Martial": 6,
        "Elemental": 7,
        "Mythology": 8,
        "Nature": 9,
        "Steampunk": 10,
        "Sci-Fi": 11,
        "Cyberpunk": 12,
        "Anime & Retro": 13,
        "Meme": 14,
        "Overpowered": 15,
    }
    return sorted(reg.values(), key=lambda c: (pack_rank.get(c.pack, 99), c.pack, c.name))
