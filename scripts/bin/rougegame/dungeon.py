"""Procedural multi-floor dungeon generator with Biomes, Mini-Boss & Boss Sanctums."""

from __future__ import annotations

import random
from typing import List, Tuple

from .models import (
    BiomeDef,
    FloorMap,
    LightSource,
    Pos,
    TILE_FLOOR,
    TILE_PILLAR,
    TILE_SHRINE,
    TILE_STAIRS,
    TILE_TORCH,
    TILE_VOID,
    TILE_WALL,
)

BIOMES: Tuple[BiomeDef, ...] = (
    BiomeDef("Sunken Catacombs",  (86, 98, 128),  (28, 34, 48),  (48, 56, 72),   (16, 20, 28),  (95, 220, 255)),
    BiomeDef("Obsidian Crypt",    (112, 82, 138), (36, 24, 48),  (58, 44, 72),   (20, 14, 26),  (195, 115, 255)),
    BiomeDef("Crimson Sanctum",   (138, 66, 76),  (48, 20, 26),  (74, 42, 46),   (24, 12, 16),  (255, 95, 115)),
    BiomeDef("Verdant Abyss",     (66, 122, 92),  (20, 42, 32),  (40, 66, 54),   (12, 24, 18),  (85, 245, 165)),
    BiomeDef("Astral Citadel",    (96, 125, 168), (28, 38, 58),  (50, 64, 88),   (14, 20, 32),  (255, 215, 85)),
)


def biome_for_level(level: int) -> BiomeDef:
    idx = ((max(1, level) - 1) // 5) % len(BIOMES)
    return BIOMES[idx]


def _carve_rect(tiles: List[List[int]], x1: int, y1: int, x2: int, y2: int) -> None:
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            tiles[y][x] = TILE_FLOOR


def _carve_corridor(tiles: List[List[int]], a: Pos, b: Pos, rng: random.Random) -> None:
    x1, y1 = a
    x2, y2 = b
    if rng.random() < 0.5:
        for x in range(min(x1, x2), max(x1, x2) + 1):
            tiles[y1][x] = TILE_FLOOR
        for y in range(min(y1, y2), max(y1, y2) + 1):
            tiles[y][x2] = TILE_FLOOR
    else:
        for y in range(min(y1, y2), max(y1, y2) + 1):
            tiles[y][x1] = TILE_FLOOR
        for x in range(min(x1, x2), max(x1, x2) + 1):
            tiles[y2][x] = TILE_FLOOR


def _wrap_walls(tiles: List[List[int]], width: int, height: int) -> None:
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            if tiles[y][x] != TILE_VOID:
                continue
            has_floor = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if tiles[y + dy][x + dx] in (TILE_FLOOR, TILE_STAIRS, TILE_SHRINE, TILE_TORCH):
                        has_floor = True
                        break
                if has_floor:
                    break
            if has_floor:
                tiles[y][x] = TILE_WALL


def generate_floor(level: int, rng: random.Random, width: int = 68, height: int = 34) -> FloorMap:
    """Generate a procedural dungeon floor, Mini-Boss (5th), Boss (10th), or Major Boss Citadel (50th)."""
    biome = biome_for_level(level)
    is_major_boss = (level % 50 == 0)
    is_boss = (level % 10 == 0) and not is_major_boss
    is_miniboss = (level % 5 == 0) and not is_boss and not is_major_boss

    if is_major_boss:
        width = max(width, 76)
        height = max(height, 38)

    tiles: List[List[int]] = [[TILE_VOID] * width for _ in range(height)]
    rooms: List[Tuple[int, int, int, int]] = []
    lights: List[LightSource] = []

    if is_major_boss:
        # Grand Major Boss Citadel (Every 50th Floor): Sanctuary -> Brazier Causeway -> Colossal Throne Arena
        cy = height // 2
        r_entry = (3, cy - 5, 13, cy + 5)
        r_arena = (22, 3, width - 5, height - 4)
        rooms = [r_entry, r_arena]
        for r in rooms:
            _carve_rect(tiles, *r)

        # Wide 5-tile Ceremonial Causeway lined with crimson-gold braziers
        for x in range(13, 23):
            for dy in (-2, -1, 0, 1, 2):
                tiles[cy + dy][x] = TILE_FLOOR
        for tx in (15, 20):
            for ty in (cy - 2, cy + 2):
                tiles[ty][tx] = TILE_TORCH
                lights.append(LightSource(tx, ty, 6.5, (255, 95, 145), intensity=0.95, flicker=True))

        # Colossal pillared Citadel Arena with 8 obsidian pillars & blazing braziers
        ax1, ay1, ax2, ay2 = r_arena
        mid_x = (ax1 + ax2) // 2
        for px in (ax1 + 6, mid_x - 7, mid_x + 7, ax2 - 6):
            for py in (ay1 + 5, ay2 - 5):
                tiles[py][px] = TILE_PILLAR
                if tiles[py][px - 1] == TILE_FLOOR:
                    tiles[py][px - 1] = TILE_TORCH
                    lights.append(LightSource(px - 1, py, 8.0, (255, 105, 85), intensity=1.08, flicker=True))

        # Sanctuary Healing Shrine in entry chamber
        tiles[cy - 3][8] = TILE_SHRINE
        lights.append(LightSource(8, cy - 3, 6.0, (90, 245, 210), intensity=0.90, flicker=True))

        spawn = (6, cy)
        stairs = (ax2 - 2, cy)
        tiles[stairs[1]][stairs[0]] = TILE_STAIRS
        lights.append(LightSource(stairs[0], stairs[1], 7.0, (255, 215, 75), intensity=0.95, flicker=True))

    elif is_boss:
        # Grand Boss Sanctum: Entry Antechamber -> Pillared Corridor -> Colossal Boss Arena
        r_entry = (4, height // 2 - 4, 12, height // 2 + 4)
        r_arena = (22, 4, width - 6, height - 5)
        rooms = [r_entry, r_arena]
        for r in rooms:
            _carve_rect(tiles, *r)
        # Wide 3-tile ceremonial hall
        cy = height // 2
        for x in range(12, 23):
            for dy in (-1, 0, 1):
                tiles[cy + dy][x] = TILE_FLOOR

        # Symmetrical obsidian pillars & flaming braziers inside Boss Sanctum
        ax1, ay1, ax2, ay2 = r_arena
        for px in (ax1 + 5, (ax1 + ax2) // 2, ax2 - 5):
            for py in (ay1 + 4, ay2 - 4):
                tiles[py][px] = TILE_PILLAR
                if tiles[py][px - 1] == TILE_FLOOR:
                    tiles[py][px - 1] = TILE_TORCH
                    lights.append(LightSource(px - 1, py, 7.5, (255, 130, 55), intensity=1.05, flicker=True))

        # Sanctuary healing shrine in entry antechamber
        tiles[cy - 2][8] = TILE_SHRINE
        lights.append(LightSource(8, cy - 2, 5.5, (90, 245, 210), intensity=0.85, flicker=True))

        spawn = (7, cy)
        stairs = (ax2 - 2, cy)
        tiles[stairs[1]][stairs[0]] = TILE_STAIRS
        lights.append(LightSource(stairs[0], stairs[1], 6.0, (255, 215, 75), intensity=0.9, flicker=True))

    elif is_miniboss:
        # Mini-Boss Gauntlet: 4 side rooms leading into a central fortified Mini-Boss Keep
        cx, cy = width // 2, height // 2
        r_keep = (cx - 11, cy - 7, cx + 11, cy + 7)
        r_west = (4, cy - 4, 13, cy + 4)
        r_east = (width - 14, cy - 4, width - 5, cy + 4)
        r_north = (cx - 6, 3, cx + 6, 8)
        r_south = (cx - 6, height - 9, cx + 6, height - 4)
        rooms = [r_west, r_keep, r_north, r_south, r_east]
        for r in rooms:
            _carve_rect(tiles, *r)
        _carve_corridor(tiles, (12, cy), (cx - 11, cy), rng)
        _carve_corridor(tiles, (cx + 11, cy), (width - 14, cy), rng)
        _carve_corridor(tiles, (cx, 8), (cx, cy - 7), rng)
        _carve_corridor(tiles, (cx, cy + 7), (cx, height - 9), rng)

        # Corner pillars + braziers inside Mini-Boss Keep
        for px in (cx - 7, cx + 7):
            for py in (cy - 4, cy + 4):
                tiles[py][px] = TILE_PILLAR
                lights.append(LightSource(px, py - 1, 6.5, (255, 165, 65), intensity=0.95, flicker=True))

        # Shrine in north alcove
        tiles[5][cx] = TILE_SHRINE
        lights.append(LightSource(cx, 5, 5.0, (90, 245, 210), intensity=0.85, flicker=True))

        spawn = (7, cy)
        stairs = (width - 8, cy)
        tiles[stairs[1]][stairs[0]] = TILE_STAIRS

    else:
        # Standard Multi-Room Dungeon with loops, pillars, shrines & warm torches
        target_rooms = min(14, 8 + level // 2)
        for _ in range(target_rooms * 7):
            if len(rooms) >= target_rooms:
                break
            rw = rng.randint(6, 13)
            rh = rng.randint(4, 8)
            rx = rng.randint(2, width - rw - 3)
            ry = rng.randint(2, height - rh - 3)
            x1, y1, x2, y2 = rx, ry, rx + rw - 1, ry + rh - 1
            overlap = False
            for ox1, oy1, ox2, oy2 in rooms:
                if x1 <= ox2 + 2 and x2 + 2 >= ox1 and y1 <= oy2 + 2 and y2 + 2 >= oy1:
                    overlap = True
                    break
            if not overlap:
                _carve_rect(tiles, x1, y1, x2, y2)
                if rooms:
                    prev = rooms[-1]
                    pa = ((prev[0] + prev[2]) // 2, (prev[1] + prev[3]) // 2)
                    pb = ((x1 + x2) // 2, (y1 + y2) // 2)
                    _carve_corridor(tiles, pa, pb, rng)
                rooms.append((x1, y1, x2, y2))

        # Extra loop corridors for tactical flanking & minion maneuvering
        for _ in range(max(2, len(rooms) // 3)):
            if len(rooms) >= 3:
                ra, rb = rng.sample(rooms, 2)
                pa = ((ra[0] + ra[2]) // 2, (ra[1] + ra[3]) // 2)
                pb = ((rb[0] + rb[2]) // 2, (rb[1] + rb[3]) // 2)
                _carve_corridor(tiles, pa, pb, rng)

        # Add torches & occasional shrine / pillars in interior rooms
        for idx, (x1, y1, x2, y2) in enumerate(rooms):
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            if rng.random() < 0.72:
                tx, ty = x1 + 1, y1 + 1
                tiles[ty][tx] = TILE_TORCH
                lights.append(LightSource(tx, ty, 6.2, (255, 165, 70), intensity=0.88, flicker=True))
            if idx == len(rooms) // 2 and (x2 - x1) >= 7:
                tiles[cy][cx] = TILE_SHRINE
                lights.append(LightSource(cx, cy, 5.2, (85, 245, 215), intensity=0.85, flicker=True))
            elif idx not in (0, len(rooms) - 1) and (x2 - x1) >= 9 and (y2 - y1) >= 6:
                tiles[y1 + 2][x1 + 2] = TILE_PILLAR
                tiles[y2 - 2][x2 - 2] = TILE_PILLAR

        r0 = rooms[0]
        spawn = ((r0[0] + r0[2]) // 2, (r0[1] + r0[3]) // 2)
        # Pick farthest room from spawn for stairs
        best_r = max(rooms[1:] or rooms, key=lambda r: ((r[0] + r[2]) // 2 - spawn[0]) ** 2 + ((r[1] + r[3]) // 2 - spawn[1]) ** 2)
        stairs = ((best_r[0] + best_r[2]) // 2, (best_r[1] + best_r[3]) // 2)
        tiles[stairs[1]][stairs[0]] = TILE_STAIRS

    _wrap_walls(tiles, width, height)

    return FloorMap(
        level=level,
        width=width,
        height=height,
        biome=biome,
        tiles=tiles,
        rooms=rooms,
        spawn=spawn,
        stairs=stairs,
        lights=lights,
        explored=[[False] * width for _ in range(height)],
        visible=[[False] * width for _ in range(height)],
        light_rgb=[[(0, 0, 0)] * width for _ in range(height)],
        is_miniboss_floor=is_miniboss,
        is_boss_floor=is_boss,
        is_major_boss_floor=is_major_boss,
        stairs_locked=(is_miniboss or is_boss or is_major_boss),
    )


def random_floor_pos_in_room(fmap: FloorMap, room: Tuple[int, int, int, int], occupied: set[Pos], rng: random.Random) -> Pos:
    x1, y1, x2, y2 = room
    for _ in range(40):
        x = rng.randint(x1, x2)
        y = rng.randint(y1, y2)
        if fmap.is_walkable(x, y) and (x, y) not in occupied and fmap.tiles[y][x] == TILE_FLOOR:
            return (x, y)
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    return (cx, cy)
