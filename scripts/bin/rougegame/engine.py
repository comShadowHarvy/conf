"""Core Turn Engine, Proximity Auto-Battle, Enemy/Boss Spawning & Combat Resolution."""

from __future__ import annotations

import random
from typing import List, Optional, Set, Tuple

from .ai import astar_next_step, chebyshev, find_free_adjacent, run_enemy_ai, run_minion_ai
from .classes import deal_ability_damage, nearest_visible_enemy, spawn_minion, teleport_actor_random, visible_enemies
from .dungeon import generate_floor, random_floor_pos_in_room
from .fov import compute_pathtraced_fov, has_line_of_sight
from .items import auto_equip_best, generate_item
from .tactics import choose_best_ability, pick_ranged_kite_step
from .models import (
    Actor,
    ClassSpec,
    EQUIP_SLOTS,
    GameState,
    Item,
    LightSource,
    Pos,
    RGB,
    TILE_FLOOR,
    TILE_SHRINE,
    TILE_STAIRS,
    get_difficulty_cfg,
)

NIGHTMARE_AFFIXES: Tuple[str, ...] = ("Vampiric", "Ironclad", "Frenzied", "Cursed")

# Normal enemy templates: (name, glyph, color, hp_base, atk_base, def_base, range, ai_role, xp_base)
ENEMY_TEMPLATES: Tuple[Tuple[str, str, RGB, int, int, int, int, str, int], ...] = (
    ("Crypt Goblin",     "g", (125, 220, 105), 24,  7, 1, 1, "melee",    14),
    ("Bone Archer",      "a", (220, 215, 170), 22,  8, 1, 5, "ranged",   18),
    ("Shadow Stalker",   "k", (175, 125, 245), 26, 10, 2, 1, "fast",     22),
    ("Orc Bruiser",      "O", (195, 130, 85),  44, 12, 4, 1, "melee",    26),
    ("Dark Acolyte",     "c", (195, 95, 235),  30,  9, 2, 5, "summoner", 30),
    ("Blood Hound",      "h", (235, 90, 95),   28, 11, 2, 1, "fast",     22),
    ("Dread Knight",     "K", (215, 105, 125), 54, 14, 6, 1, "melee",    36),
    ("Plague Alchemist", "p", (140, 235, 95),  34, 11, 2, 5, "ranged",   28),
)

MINIBOSS_TEMPLATES: Tuple[Tuple[str, str, RGB, int, int, int, int], ...] = (
    ("Dread Warden",       "W", (255, 155, 55),  175, 18, 7, 2),
    ("Bone Colossus",      "B", (235, 235, 245), 210, 19, 9, 1),
    ("Crimson Inquisitor", "I", (255, 85, 115),  185, 21, 7, 4),
    ("Void Stalker Alpha", "V", (195, 105, 255), 170, 22, 6, 3),
    ("Arch-Necromancer",   "N", (115, 245, 145), 165, 20, 6, 5),
)

BOSS_TEMPLATES: Tuple[Tuple[str, str, RGB, int, int, int, int], ...] = (
    ("Lich Sovereign",        "L", (205, 95, 255),  390, 26, 10, 5),
    ("Crimson Elder Dragon",  "D", (255, 75, 85),   460, 29, 12, 4),
    ("Abyssal Overlord",      "A", (255, 125, 55),  430, 28, 11, 3),
    ("Arch-Demon Malakor",    "M", (255, 65, 135),  490, 31, 12, 4),
    ("Entropy Incarnate",     "X", (95, 235, 255),  520, 33, 13, 5),
)

# Every 50th Floor: Major Bosses + their themed minion rosters (more minions each time!)
# Format: (name, glyph, color, hp_base, atk_base, def_base, range, minions_tuple)
# Each minion spec: (name, glyph, color, hp_factor, atk_factor, def_add, range, ai_role)
MAJOR_BOSS_TEMPLATES: Tuple[
    Tuple[str, str, RGB, int, int, int, int, Tuple[Tuple[str, str, RGB, float, float, int, int, str], ...]],
    ...,
] = (
    (
        "Sovereign of the Abyss", "Z", (255, 65, 185), 1150, 46, 16, 5,
        (
            ("Abyssal Zealot", "z", (215, 95, 235),  1.15, 1.05, 3, 1, "melee"),
            ("Void Reaver",    "v", (185, 85, 255),  0.90, 1.18, 1, 1, "fast"),
            ("Soul Weaver",    "s", (245, 115, 215), 0.85, 1.10, 1, 5, "ranged"),
        ),
    ),
    (
        "Chrono-Lich Eternus", "E", (95, 245, 255), 1280, 50, 18, 6,
        (
            ("Bone Praetorian", "b", (225, 235, 245), 1.25, 1.05, 4, 1, "melee"),
            ("Time Wraith",     "w", (115, 235, 255), 0.90, 1.20, 1, 1, "fast"),
            ("Chrono Acolyte",  "c", (145, 195, 255), 0.85, 1.12, 2, 5, "ranged"),
        ),
    ),
    (
        "World-Eater Ignis", "W", (255, 110, 45), 1420, 54, 19, 5,
        (
            ("Magma Juggernaut", "m", (255, 125, 55), 1.30, 1.08, 5, 1, "melee"),
            ("Cinder Drake",     "d", (255, 175, 65), 0.95, 1.22, 2, 1, "fast"),
            ("Flame Cultist",    "f", (255, 85, 75),  0.85, 1.15, 1, 5, "ranged"),
        ),
    ),
    (
        "Plague-God Malphas", "P", (125, 255, 95), 1360, 52, 18, 5,
        (
            ("Blight Knight",   "k", (115, 215, 105), 1.25, 1.08, 4, 1, "melee"),
            ("Plague Hound",    "h", (165, 245, 95),  0.90, 1.20, 1, 1, "fast"),
            ("Venom Alchemist", "p", (95, 245, 165),  0.88, 1.14, 2, 5, "ranged"),
        ),
    ),
    (
        "Astral Singularity", "S", (255, 235, 145), 1520, 58, 20, 6,
        (
            ("Star Construct",   "g", (255, 225, 125), 1.30, 1.10, 5, 1, "melee"),
            ("Eclipse Assassin", "x", (215, 165, 255), 0.92, 1.25, 2, 1, "fast"),
            ("Void Herald",      "r", (135, 225, 255), 0.90, 1.16, 2, 6, "ranged"),
        ),
    ),
)


def _occupied_set(gs: GameState) -> Set[Pos]:
    occ: Set[Pos] = {gs.player.pos}
    for m in gs.minions:
        if m.alive:
            occ.add(m.pos)
    for e in gs.enemies:
        if e.alive:
            occ.add(e.pos)
    return occ


def _apply_affix(e: Actor, rng: random.Random) -> None:
    """Attach a deadly Hard/Nightmare affix to an Elite, Mini-Boss, or Boss."""
    affix = rng.choice(NIGHTMARE_AFFIXES)
    e.affix = affix
    e.name = f"{affix} {e.name}"
    if affix == "Vampiric":
        e.lifesteal = max(e.lifesteal, 0.25)
    elif affix == "Ironclad":
        e.defense += 5
        bonus_hp = max(10, int(e.max_hp * 0.15))
        e.max_hp += bonus_hp
        e.hp += bonus_hp
    elif affix == "Frenzied":
        e.crit = min(0.85, e.crit + 0.18)
    elif affix == "Cursed":
        e.atk = max(e.atk + 2, int(e.atk * 1.08))


def spawn_enemy_on_floor(gs: GameState, kind: str, pos: Pos, rng: random.Random) -> Optional[Actor]:
    lvl = gs.floor.level
    dcfg = get_difficulty_cfg(gs.difficulty)
    hp_mult = float(dcfg["enemy_hp_mult"])
    atk_mult = float(dcfg["enemy_atk_mult"])
    def_add = int(dcfg["enemy_def_add"])
    crit_add = float(dcfg["enemy_crit_add"])
    xp_mult = float(dcfg["xp_mult"])
    scale = 1.0 + (lvl - 1) * float(dcfg["floor_scale_step"])
    atk_scale = 1.0 + (lvl - 1) * float(dcfg["atk_scale_step"])

    if kind == "major_boss":
        enc = max(1, lvl // 50)
        idx = (enc - 1) % len(MAJOR_BOSS_TEMPLATES)
        nm, gl, col, hp_b, atk_b, def_b, rng_a, _minions = MAJOR_BOSS_TEMPLATES[idx]
        cycle = (enc - 1) // len(MAJOR_BOSS_TEMPLATES)
        cycle_tag = f" {('I' * (cycle + 1))}" if cycle > 0 else ""
        # Scales strongly across 50th floors (50, 100, 150, ...)
        enc_hp_scale = 1.0 + (enc - 1) * 0.65 + max(0, lvl - 50) * 0.015
        enc_atk_scale = 1.0 + (enc - 1) * 0.42 + max(0, lvl - 50) * 0.008
        hp = int(hp_b * enc_hp_scale * hp_mult)
        atk = int(atk_b * enc_atk_scale * atk_mult)
        dfn = def_b + (lvl // 6) + (enc - 1) * 4 + def_add
        e = Actor(
            uid=gs.next_uid("Z"),
            name=f"{nm}{cycle_tag} [MAJOR BOSS #{enc}]",
            faction="enemy",
            x=pos[0], y=pos[1], glyph=gl, color=col,
            hp=hp, max_hp=hp, atk=atk, defense=dfn,
            crit=min(0.90, 0.24 + (enc - 1) * 0.04 + crit_add),
            attack_range=rng_a, ai_role="major_boss", tier="major_boss",
            xp_value=int((800 + lvl * 65 + enc * 250) * xp_mult),
            level=lvl,
            encounter_tier=enc,
        )
        if rng.random() < float(dcfg["affix_boss_chance"]):
            _apply_affix(e, rng)
        gs.enemies.append(e)
        return e

    if kind == "major_minion":
        enc = max(1, lvl // 50)
        idx = (enc - 1) % len(MAJOR_BOSS_TEMPLATES)
        minion_pool = MAJOR_BOSS_TEMPLATES[idx][7]
        m_nm, m_gl, m_col, hp_f, atk_f, def_b, m_rng, m_role = rng.choice(minion_pool)
        # Later Major Boss encounters spawn higher rates of Elite lieutenants!
        elite_prob = min(0.75, 0.14 + 0.12 * enc + (0.18 if gs.difficulty == "nightmare" else (0.08 if gs.difficulty == "hard" else 0.0)))
        is_elite = rng.random() < elite_prob
        e_mult = 1.45 if is_elite else 1.0
        hp = max(35, int((34 * scale * hp_f * (1.0 + (enc - 1) * 0.20)) * e_mult * hp_mult))
        atk = max(10, int((11 * atk_scale * atk_f * (1.0 + (enc - 1) * 0.15)) * (1.20 if is_elite else 1.0) * atk_mult))
        dfn = int((def_b + lvl // 5 + (enc - 1) * 2) * (1.25 if is_elite else 1.0)) + (def_add if is_elite else def_add // 2)
        e = Actor(
            uid=gs.next_uid("m"),
            name=(f"Elite {m_nm}" if is_elite else m_nm),
            faction="enemy",
            x=pos[0], y=pos[1],
            glyph=m_gl.upper() if is_elite else m_gl,
            color=(255, 195, 75) if is_elite else m_col,
            hp=hp, max_hp=hp, atk=atk, defense=dfn,
            crit=min(0.85, (0.14 if is_elite else 0.07) + crit_add),
            attack_range=m_rng, ai_role=m_role,
            tier="elite" if is_elite else "normal",
            xp_value=int((32 + lvl * 8) * (1.6 if is_elite else 1.0) * xp_mult),
            level=lvl,
            encounter_tier=enc,
        )
        if is_elite and rng.random() < float(dcfg["affix_elite_chance"]):
            _apply_affix(e, rng)
        gs.enemies.append(e)
        return e

    if kind == "boss":
        idx = ((lvl // 10) - 1) % len(BOSS_TEMPLATES)
        nm, gl, col, hp_b, atk_b, def_b, rng_a = BOSS_TEMPLATES[idx]
        base_hp = int(hp_b * (1.0 + (lvl - 10) * 0.14)) if lvl >= 10 else hp_b
        base_atk = int(atk_b * (1.0 + max(0, lvl - 10) * 0.10))
        hp = int(base_hp * hp_mult)
        atk = int(base_atk * atk_mult)
        dfn = def_b + lvl // 5 + def_add
        e = Actor(
            uid=gs.next_uid("B"), name=f"{nm} [BOSS]", faction="enemy",
            x=pos[0], y=pos[1], glyph=gl, color=col,
            hp=hp, max_hp=hp, atk=atk, defense=dfn, crit=min(0.85, 0.18 + crit_add),
            attack_range=rng_a, ai_role="boss", tier="boss",
            xp_value=int((240 + lvl * 45) * xp_mult), level=lvl,
        )
        if rng.random() < float(dcfg["affix_boss_chance"]):
            _apply_affix(e, rng)
        gs.enemies.append(e)
        return e

    if kind == "miniboss":
        idx = ((lvl // 5) - 1) % len(MINIBOSS_TEMPLATES)
        nm, gl, col, hp_b, atk_b, def_b, rng_a = MINIBOSS_TEMPLATES[idx]
        base_hp = int(hp_b * (1.0 + max(0, lvl - 5) * 0.18))
        base_atk = int(atk_b * (1.0 + max(0, lvl - 5) * 0.12))
        hp = int(base_hp * hp_mult)
        atk = int(base_atk * atk_mult)
        dfn = def_b + lvl // 5 + def_add
        e = Actor(
            uid=gs.next_uid("M"), name=f"{nm} [MINI-BOSS]", faction="enemy",
            x=pos[0], y=pos[1], glyph=gl, color=col,
            hp=hp, max_hp=hp, atk=atk, defense=dfn, crit=min(0.85, 0.14 + crit_add),
            attack_range=rng_a, ai_role="miniboss", tier="miniboss",
            xp_value=int((115 + lvl * 28) * xp_mult), level=lvl,
        )
        if rng.random() < float(dcfg["affix_boss_chance"]):
            _apply_affix(e, rng)
        gs.enemies.append(e)
        return e

    if kind == "add":
        hp = int(26 * scale * hp_mult)
        atk = int(9 * atk_scale * atk_mult)
        e = Actor(
            uid=gs.next_uid("a"), name="Abyssal Guard", faction="enemy",
            x=pos[0], y=pos[1], glyph="z", color=(215, 110, 235),
            hp=hp, max_hp=hp, atk=atk, defense=2 + lvl // 4 + def_add // 2,
            crit=min(0.80, 0.05 + crit_add),
            attack_range=1, ai_role="melee", tier="normal",
            xp_value=int((12 + lvl * 3) * xp_mult), level=lvl,
        )
        gs.enemies.append(e)
        return e

    # Normal or Elite enemy
    max_t = min(len(ENEMY_TEMPLATES), 3 + lvl + (2 if gs.difficulty == "nightmare" else 0))
    nm, gl, col, hp_b, atk_b, def_b, rng_a, role, xp_b = ENEMY_TEMPLATES[rng.randrange(max_t)]
    is_elite = (lvl >= int(dcfg["elite_min_floor"]) and rng.random() < float(dcfg["elite_chance"]))
    e_mult = 1.55 if is_elite else 1.0
    hp = max(16, int(hp_b * scale * e_mult * hp_mult))
    atk = max(5, int(atk_b * atk_scale * (1.25 if is_elite else 1.0) * atk_mult))
    dfn = int((def_b + lvl // 3) * (1.3 if is_elite else 1.0)) + (def_add if is_elite else def_add // 2)
    e = Actor(
        uid=gs.next_uid("e"),
        name=(f"Elite {nm}" if is_elite else nm),
        faction="enemy",
        x=pos[0], y=pos[1],
        glyph=gl.upper() if is_elite else gl,
        color=(255, 195, 75) if is_elite else col,
        hp=hp, max_hp=hp, atk=atk, defense=dfn,
        crit=min(0.85, (0.12 if is_elite else 0.05) + crit_add),
        attack_range=rng_a,
        ai_role=role,
        tier="elite" if is_elite else "normal",
        xp_value=int((xp_b + lvl * 6) * (1.8 if is_elite else 1.0) * xp_mult),
        level=lvl,
    )
    if is_elite and rng.random() < float(dcfg["affix_elite_chance"]):
        _apply_affix(e, rng)
    gs.enemies.append(e)
    return e


def populate_floor(gs: GameState, rng: random.Random) -> None:
    """Populate enemies, Mini-Boss (every 5th), Boss (every 10th), and floor loot."""
    fmap = gs.floor
    dcfg = get_difficulty_cfg(gs.difficulty)
    luck = float(dcfg["loot_luck"])
    extra_guards = int(dcfg["extra_boss_guards"])
    gs.enemies.clear()
    gs.ground_items.clear()
    gs.known_enemy_spots.clear()
    gs.seen_item_uids.clear()
    gs.tile_last_seen.clear()
    occupied: Set[Pos] = {fmap.spawn, fmap.stairs}

    # Relocate surviving minions cleanly around player spawn
    gs.minions = [m for m in gs.minions if m.alive]
    for m in gs.minions:
        sp = find_free_adjacent(fmap, fmap.spawn, occupied, radius=3)
        if sp is not None:
            m.x, m.y = sp
            occupied.add(sp)

    if fmap.is_major_boss_floor:
        # Every 50th Floor: Major Boss + Escalating Minion Army (more each encounter!)
        enc = max(1, fmap.level // 50)
        arena = fmap.rooms[-1]
        bx, by = (arena[0] + arena[2]) // 2 + 5, (arena[1] + arena[3]) // 2
        mboss = spawn_enemy_on_floor(gs, "major_boss", (bx, by), rng)
        occupied.add((bx, by))

        # Starting retinue scales strictly up every 50 floors: 6 (F50), 10 (F100), 14 (F150), 18 (F200)...
        n_retinue = min(28, 2 + 4 * enc) + extra_guards
        spawned_minions = 0
        for _ in range(n_retinue):
            p = random_floor_pos_in_room(fmap, arena, occupied, rng)
            if p not in occupied:
                spawn_enemy_on_floor(gs, "major_minion", p, rng)
                occupied.add(p)
                spawned_minions += 1

        # Pre-fight supplies in the Entry Sanctuary (2 potions + 1 scroll)
        for slot_s in ("potion", "potion", "scroll"):
            p_sup = random_floor_pos_in_room(fmap, fmap.rooms[0], occupied, rng)
            gs.ground_items.append(generate_item(gs.next_uid("i"), fmap.level, rng, pos=p_sup, slot=slot_s, luck_bonus=luck))
            occupied.add(p_sup)

        bname = mboss.name if mboss else f"Major Boss #{enc}"
        gs.add_log(
            f"★★ FLOOR {fmap.level} MAJOR BOSS CITADEL — {bname} awaits with {spawned_minions} minions!",
            (255, 75, 165),
        )

    elif fmap.is_boss_floor:
        # Boss in center of the Grand Sanctum + honor guards + pre-fight supplies
        arena = fmap.rooms[-1]
        bx, by = (arena[0] + arena[2]) // 2 + 3, (arena[1] + arena[3]) // 2
        spawn_enemy_on_floor(gs, "boss", (bx, by), rng)
        occupied.add((bx, by))
        for _ in range(3 + extra_guards):
            p = random_floor_pos_in_room(fmap, arena, occupied, rng)
            spawn_enemy_on_floor(gs, "normal", p, rng)
            occupied.add(p)
        # Drop a health potion in the entry antechamber!
        p_pot = random_floor_pos_in_room(fmap, fmap.rooms[0], occupied, rng)
        gs.ground_items.append(generate_item(gs.next_uid("i"), fmap.level, rng, pos=p_pot, slot="potion"))
        gs.add_log(f"★ FLOOR {fmap.level} BOSS SANCTUM — Defeat the Floor Boss to unlock stairs!", (255, 85, 105))

    elif fmap.is_miniboss_floor:
        keep = fmap.rooms[1]
        mx, my = (keep[0] + keep[2]) // 2, (keep[1] + keep[3]) // 2
        spawn_enemy_on_floor(gs, "miniboss", (mx, my), rng)
        occupied.add((mx, my))
        for rm in fmap.rooms[2:]:
            for _ in range(2 + (1 if extra_guards >= 2 else 0)):
                p = random_floor_pos_in_room(fmap, rm, occupied, rng)
                spawn_enemy_on_floor(gs, "normal", p, rng)
                occupied.add(p)
        for rm in fmap.rooms[2:]:
            p_it = random_floor_pos_in_room(fmap, rm, occupied, rng)
            gs.ground_items.append(generate_item(gs.next_uid("i"), fmap.level, rng, pos=p_it, min_rarity="uncommon", luck_bonus=luck))
        gs.add_log(f"◆ FLOOR {fmap.level} MINI-BOSS KEEP — Slay the Mini-Boss to unlock stairs!", (255, 175, 65))

    else:
        base_enemies = min(18, 7 + fmap.level * 2)
        n_enemies = min(26, int(round(base_enemies * float(dcfg["enemy_count_mult"]))))
        non_spawn_rooms = fmap.rooms[1:] or fmap.rooms
        for _ in range(n_enemies):
            rm = rng.choice(non_spawn_rooms)
            p = random_floor_pos_in_room(fmap, rm, occupied, rng)
            if chebyshev(p, fmap.spawn) >= 4:
                spawn_enemy_on_floor(gs, "normal", p, rng)
                occupied.add(p)

        n_items = 4 + min(4, fmap.level // 2)
        for _ in range(n_items):
            rm = rng.choice(fmap.rooms)
            p = random_floor_pos_in_room(fmap, rm, occupied, rng)
            gs.ground_items.append(generate_item(gs.next_uid("i"), fmap.level, rng, pos=p, luck_bonus=luck))

        gs.add_log(f"Entered Floor {fmap.level}: {fmap.biome.name}", fmap.biome.accent)


def refresh_fov(gs: GameState, tick: int = 0) -> None:
    st = gs.total_stats()
    extras: List[LightSource] = []
    # Bosses & active spell flashes cast dynamic colored light into the pathtracer!
    for e in gs.enemies:
        if e.alive and e.tier in ("miniboss", "boss", "major_boss"):
            rad_l = 8.0 if e.tier == "major_boss" else (6.0 if e.tier == "boss" else 4.5)
            extras.append(LightSource(e.x, e.y, rad_l, e.color, intensity=0.95 if e.tier == "major_boss" else 0.85, flicker=True))
    for f in gs.flashes:
        extras.append(LightSource(f.x, f.y, 3.8, f.color, intensity=0.9, flicker=False))
    dcfg = get_difficulty_cfg(gs.difficulty)
    compute_pathtraced_fov(
        gs.floor,
        gs.player.x,
        gs.player.y,
        st["vision"],
        player_light_color=gs.cls.color,
        extra_lights=extras,
        tick=tick,
        ambient=float(dcfg["ambient_light"]),
    )
    # Update player's true sensory memory (ONLY what is currently visible in FOV!)
    vis = gs.floor.visible
    now_t = gs.turn
    for y in range(gs.floor.height):
        vrow = vis[y]
        for x in range(gs.floor.width):
            if vrow[x]:
                gs.tile_last_seen[(x, y)] = now_t

    living_ids = {e.uid for e in gs.enemies if e.alive}
    # Drop memories of enemies we saw die or spots we can currently see are empty
    for uid in list(gs.known_enemy_spots.keys()):
        spot = gs.known_enemy_spots[uid]
        if uid not in living_ids:
            if vis[spot[1]][spot[0]]:
                del gs.known_enemy_spots[uid]
        elif vis[spot[1]][spot[0]]:
            # We can see that spot; if the enemy isn't there anymore, clear stale memory
            del gs.known_enemy_spots[uid]
    for e in gs.enemies:
        if e.alive and vis[e.y][e.x]:
            gs.known_enemy_spots[e.uid] = e.pos

    for it in gs.ground_items:
        if it.pos is not None and vis[it.pos[1]][it.pos[0]]:
            gs.seen_item_uids.add(it.uid)


def create_new_game(cls: ClassSpec, seed: Optional[int] = None, difficulty: str = "normal", start_floor: int = 1) -> Tuple[GameState, random.Random]:
    if seed is None:
        seed = random.randrange(1, 10**9)
    start_lvl = max(1, int(start_floor))
    rng = random.Random(seed)
    dcfg = get_difficulty_cfg(difficulty)
    fmap = generate_floor(start_lvl, rng)
    player = Actor(
        uid="player",
        name=cls.name,
        faction="player",
        x=fmap.spawn[0],
        y=fmap.spawn[1],
        glyph=cls.glyph,
        color=cls.color,
        hp=cls.base_hp,
        max_hp=cls.base_hp,
        mp=cls.base_mp,
        max_mp=cls.base_mp,
        atk=cls.base_atk,
        defense=cls.base_def,
        crit=cls.base_crit,
        lifesteal=cls.base_lifesteal,
        spell_pwr=cls.base_spell_pwr,
        attack_range=cls.attack_range,
    )
    gs = GameState(cls=cls, player=player, floor=fmap, max_floor=start_lvl, seed=seed, difficulty=difficulty)
    gs.sync_player_stats()
    # Starter Health Potions (fewer on Hard/Nightmare) + 1 starter Weapon
    for _ in range(int(dcfg["starter_potions"])):
        gs.inventory.append(generate_item(gs.next_uid("i"), start_lvl, rng, slot="potion"))
    starter_w = generate_item(gs.next_uid("i"), start_lvl, rng, slot="weapon", min_rarity="common")
    gs.inventory.append(starter_w)
    auto_equip_best(gs, starter_w)

    if cls.on_start is not None:
        cls.on_start(gs)
    populate_floor(gs, rng)
    refresh_fov(gs, 0)
    gs.add_log(f"Welcome, {cls.name} ({cls.pack})! Passive: {cls.passive_name}", cls.color)
    if difficulty == "nightmare":
        gs.add_log("☠ NIGHTMARE MODE ACTIVE: 2.25x HP, 2.15x ATK, 35% Armor Pen, Affixed Elites, Darker Crypts!", (255, 65, 85))
    elif difficulty == "hard":
        gs.add_log("◆ HARD MODE ACTIVE: Stronger foes, Affixed Elites/Bosses, 15% Armor Pen & higher gold/loot!", (255, 195, 65))
    return gs, rng


def _grant_xp(gs: GameState, amount: int) -> None:
    gs.xp += amount
    dcfg = get_difficulty_cfg(gs.difficulty)
    heal_pct = float(dcfg["levelup_heal_pct"])
    while gs.xp >= gs.xp_to_next:
        gs.xp -= gs.xp_to_next
        gs.player.level += 1
        gs.xp_to_next = int(gs.xp_to_next * 1.42) + 25
        gs.sync_player_stats()
        if heal_pct >= 0.99:
            gs.player.hp = gs.player.max_hp
            gs.player.mp = gs.player.max_mp
            heal_note = "Full HP/MP restored!"
        else:
            gs.player.hp = min(gs.player.max_hp, gs.player.hp + int(gs.player.max_hp * heal_pct))
            gs.player.mp = min(gs.player.max_mp, gs.player.mp + int(gs.player.max_mp * heal_pct))
            heal_note = f"+{int(round(heal_pct * 100))}% HP/MP recovered!"
        gs.add_flash(gs.player.x, gs.player.y, (255, 235, 85), "*", 4)
        gs.add_log(f"★ LEVEL UP! You reached Level {gs.player.level}! {heal_note}", (255, 235, 85))


def handle_enemy_deaths(gs: GameState, killer: Actor, rng: random.Random) -> None:
    """Process newly slain enemies: XP, gold, loot drops, boss explosions, unlock stairs, class on_kill!"""
    dcfg = get_difficulty_cfg(gs.difficulty)
    gold_mult = float(dcfg["gold_mult"])
    luck = float(dcfg["loot_luck"])
    for e in list(gs.enemies):
        if e.alive:
            continue
        gs.enemies.remove(e)
        gs.kills += 1
        gold_gain = int(rng.randint(6, 15) * max(1, gs.floor.level) * gold_mult)
        if e.tier == "miniboss":
            gold_gain *= 5
            gs.bosses_slain += 1
        elif e.tier == "boss":
            gold_gain *= 12
            gs.bosses_slain += 1
        elif e.tier == "major_boss":
            gold_gain *= 25
            gs.bosses_slain += 1
        gs.gold += gold_gain
        _grant_xp(gs, e.xp_value)

        # Loot drops!
        if e.tier == "major_boss":
            gs.add_log(f"★★ LEGENDARY VICTORY! Slain {e.name}! (+{e.xp_value} XP, +{gold_gain}g)", (255, 225, 85))
            occ = {it.pos for it in gs.ground_items if it.pos is not None}
            # Guaranteed Mythic centerpiece + 3 Legendary/Mythic treasures + 2 potions!
            for idx_d in range(4):
                sp = find_free_adjacent(gs.floor, e.pos, occ, radius=3) or e.pos
                occ.add(sp)
                min_r = "mythic" if idx_d == 0 else "legendary"
                gs.ground_items.append(generate_item(gs.next_uid("i"), gs.floor.level + 4, rng, pos=sp, min_rarity=min_r, luck_bonus=0.35 + luck))
            for _ in range(2):
                sp = find_free_adjacent(gs.floor, e.pos, occ, radius=2) or e.pos
                occ.add(sp)
                gs.ground_items.append(generate_item(gs.next_uid("i"), gs.floor.level, rng, pos=sp, slot="potion"))
        elif e.tier == "boss":
            gs.add_log(f"★ VICTORY! Slain Floor Boss {e.name}! (+{e.xp_value} XP, +{gold_gain}g)", (255, 220, 65))
            occ = {it.pos for it in gs.ground_items if it.pos is not None}
            for _ in range(3):
                sp = find_free_adjacent(gs.floor, e.pos, occ, radius=2) or e.pos
                occ.add(sp)
                gs.ground_items.append(generate_item(gs.next_uid("i"), gs.floor.level + 2, rng, pos=sp, min_rarity="legendary", luck_bonus=0.25 + luck))
            gs.ground_items.append(generate_item(gs.next_uid("i"), gs.floor.level, rng, pos=e.pos, slot="potion"))
        elif e.tier == "miniboss":
            gs.add_log(f"◆ Slain Mini-Boss {e.name}! (+{e.xp_value} XP, +{gold_gain}g)", (255, 195, 75))
            occ = {it.pos for it in gs.ground_items if it.pos is not None}
            for _ in range(2):
                sp = find_free_adjacent(gs.floor, e.pos, occ, radius=2) or e.pos
                occ.add(sp)
                gs.ground_items.append(generate_item(gs.next_uid("i"), gs.floor.level + 1, rng, pos=sp, min_rarity="epic", luck_bonus=0.15 + luck))
        elif e.tier == "elite":
            elite_drop_chance = 0.55 if gs.difficulty == "nightmare" else (0.75 if gs.difficulty == "hard" else 1.0)
            if rng.random() < elite_drop_chance:
                min_r = "uncommon" if (gs.difficulty == "nightmare" and gs.floor.level <= 2) else "rare"
                gs.ground_items.append(generate_item(gs.next_uid("i"), gs.floor.level, rng, pos=e.pos, min_rarity=min_r, luck_bonus=luck))
        elif rng.random() < (0.28 if gs.difficulty == "nightmare" else 0.38):
            gs.ground_items.append(generate_item(gs.next_uid("i"), gs.floor.level, rng, pos=e.pos, min_rarity="common", luck_bonus=luck))

        # Trigger class on_kill passive (e.g., Necromancer Raise Dead, Barbarian Bloodlust!)
        if gs.cls.on_kill is not None:
            gs.cls.on_kill(gs, killer, e)

    # Check if Boss / Mini-Boss / Major Boss stairs should unlock!
    if gs.floor.stairs_locked:
        remaining_bosses = [e for e in gs.enemies if e.alive and e.tier in ("miniboss", "boss", "major_boss")]
        if not remaining_bosses:
            gs.floor.stairs_locked = False
            gs.add_flash(gs.floor.stairs[0], gs.floor.stairs[1], (255, 235, 85), ">", 5)
            gs.add_log("★ The stairs (>) to the next floor have UNLOCKED!", (255, 235, 85))


def _check_player_death(gs: GameState, killer_name: str) -> None:
    """Resolve player lethal damage, honoring Lich Phylactery & Plot Armor rebirth passives."""
    p = gs.player
    if p.hp > 0 or gs.game_over:
        return
    if gs.cls.class_id == "lich_lord" and not p.phylactery_used:
        p.phylactery_used = True
        p.hp = max(1, int(p.max_hp * 0.60))
        gs.add_flash(p.x, p.y, (195, 110, 255), "*", 4)
        for e in list(gs.enemies):
            if e.alive and chebyshev(p.pos, e.pos) <= 3:
                deal_ability_damage(gs, e, 30 + gs.total_stats()["spell_pwr"], (195, 110, 255), "#")
        gs.add_log("☠ PHYLACTERY REBIRTH! You cheat death at 60% HP with a necrotic blast!", (205, 125, 255))
    elif gs.cls.class_id == "anime_protagonist" and not p.phylactery_used:
        p.phylactery_used = True
        p.hp = max(1, int(p.max_hp * 0.80))
        p.buffs["rage"] = max(p.buffs.get("rage", 0), 6)
        p.buffs["shield"] = max(p.buffs.get("shield", 0), 4)
        gs.add_flash(p.x, p.y, (255, 235, 75), "!", 4)
        gs.add_log("★ PLOT ARMOR! Theme music kicks in — revived at 80% HP + Rage!", (255, 235, 75))
    else:
        gs.game_over = True
        gs.add_log(f"✗ You were slain by {killer_name} on Floor {gs.floor.level}!", (255, 75, 85))


def perform_attack(gs: GameState, attacker: Actor, defender: Actor, is_ranged: bool, rng: random.Random) -> None:
    """Resolve melee/ranged combat with crit, defense, lifesteal, Nightmare affixes, and hit FX."""
    if not attacker.alive or not defender.alive:
        return
    if attacker.faction == "player":
        gs.sync_player_stats()
    if defender.faction == "player":
        gs.sync_player_stats()

    is_crit = rng.random() < attacker.crit
    raw = int(attacker.atk * rng.uniform(0.88, 1.15) * (1.75 if is_crit else 1.0))
    eff_def = defender.defense
    if attacker.faction == "enemy":
        pen = float(get_difficulty_cfg(gs.difficulty)["enemy_armor_pen"])
        if pen > 0.0:
            eff_def = int(eff_def * (1.0 - pen))
    dmg = max(1, raw - eff_def // 2)
    defender.hp -= dmg

    fx_col: RGB = (255, 235, 75) if is_crit else ((105, 235, 255) if attacker.faction != "enemy" else (255, 85, 95))
    gs.add_flash(defender.x, defender.y, fx_col, "!" if is_crit else ("*" if is_ranged else "/"), 2)

    if attacker.lifesteal > 0:
        heal = max(1, int(dmg * attacker.lifesteal))
        attacker.hp = min(attacker.max_hp, attacker.hp + heal)

    if attacker.faction == "player":
        verb = "CRITS" if is_crit else ("blasts" if is_ranged else "hits")
        gs.add_log(f"You {verb} {defender.name} for {dmg} dmg!", fx_col)
        if gs.cls.on_hit is not None:
            gs.cls.on_hit(gs, attacker, defender, dmg)
    elif attacker.faction == "minion":
        if defender.hp <= 0 or is_crit:
            gs.add_log(f"{attacker.name} strikes {defender.name} for {dmg} dmg!", (140, 235, 195))
    else:
        if defender.faction == "player":
            extra_note = ""
            if attacker.affix == "Cursed":
                drained = min(defender.mp, 5)
                defender.mp -= drained
                for bk in ("shield", "rage"):
                    if defender.buffs.get(bk, 0) > 1:
                        defender.buffs[bk] -= 1
                extra_note = f" (-{drained} MP, Cursed!)" if drained else " (Cursed!)"
            elif attacker.affix == "Vampiric":
                extra_note = " (Vampiric drain!)"
            crit_note = " CRIT" if is_crit else ""
            gs.add_log(f"{attacker.name}{crit_note} hits you for {dmg} dmg!{extra_note}", (255, 110, 115))

    if defender.faction == "player" and defender.hp <= 0:
        _check_player_death(gs, attacker.name)

    if defender.faction == "enemy" and defender.hp <= 0:
        handle_enemy_deaths(gs, attacker, rng)


def pickup_items_at_player(gs: GameState) -> int:
    picked = 0
    at_pos = [it for it in gs.ground_items if it.pos == gs.player.pos]
    for it in at_pos:
        gs.ground_items.remove(it)
        it.pos = None
        gs.inventory.append(it)
        picked += 1
        if it.is_equipment and gs.auto_equip:
            if auto_equip_best(gs, it) == 0:
                gs.add_log(f"Picked up [{it.rarity.upper()}] {it.name} ({it.stat_summary()})", it.color)
        else:
            gs.add_log(f"Picked up [{it.rarity.upper()}] {it.name} ({it.stat_summary()})", it.color)
    return picked


def use_consumable(gs: GameState, item: Item, rng: random.Random) -> bool:
    if item not in gs.inventory:
        return False
    if item.slot == "potion":
        if item.heal_hp > 0:
            mult = 1.40 if gs.cls.class_id == "alchemist" else 1.0
            amt = int(item.heal_hp * mult)
            before = gs.player.hp
            gs.player.hp = min(gs.player.max_hp, gs.player.hp + amt)
            gs.inventory.remove(item)
            gs.add_flash(gs.player.x, gs.player.y, (95, 255, 165), "+", 3)
            gs.add_log(f"Drank {item.name} (+{gs.player.hp - before} HP)!", (95, 255, 165))
            return True
        if item.heal_mp > 0:
            before = gs.player.mp
            gs.player.mp = min(gs.player.max_mp, gs.player.mp + item.heal_mp)
            gs.inventory.remove(item)
            gs.add_flash(gs.player.x, gs.player.y, (95, 195, 255), "+", 3)
            gs.add_log(f"Drank {item.name} (+{gs.player.mp - before} MP)!", (95, 195, 255))
            return True
    elif item.slot == "scroll":
        gs.inventory.remove(item)
        if item.scroll_effect == "nova":
            foes = visible_enemies(gs, 6)
            dmg = 28 + gs.floor.level * 12
            for e in foes:
                deal_ability_damage(gs, e, dmg, (115, 225, 255), "#")
            handle_enemy_deaths(gs, gs.player, rng)
            gs.add_log(f"Scroll of Arcane Nova hits {len(foes)} foe(s) for {dmg} dmg!", (115, 225, 255))
            return True
        if item.scroll_effect == "teleport":
            teleport_actor_random(gs, gs.player, 6, 14)
            gs.add_log("Scroll of Phase Blink warps you across the dungeon!", (115, 225, 255))
            return True
        if item.scroll_effect == "summon":
            for _ in range(2):
                spawn_minion(gs, "Phantom Blade", "p", (145, 235, 255), hp=36, atk=12 + gs.floor.level * 2, ai_role="melee", ttl=22)
            gs.add_log("Scroll of Phantom Legion summons 2 spectral warriors!", (145, 235, 255))
            return True
    return False


def cast_player_ability(gs: GameState, idx: int, rng: random.Random) -> bool:
    if not (0 <= idx < len(gs.cls.abilities)):
        return False
    ab = gs.cls.abilities[idx]
    cd = gs.player.cooldowns.get(ab.key, 0)
    if cd > 0:
        gs.add_log(f"{ab.name} is on cooldown ({cd}t left).", (180, 165, 110))
        return False
    if gs.player.mp < ab.mp_cost:
        gs.add_log(f"Not enough MP for {ab.name} (need {ab.mp_cost}, have {gs.player.mp}).", (130, 175, 235))
        return False
    if ab.handler is None:
        return False
    ok = ab.handler(gs, gs.player)
    if not ok:
        gs.add_log(f"{ab.name}: no valid target in range.", (180, 180, 150))
        return False
    gs.player.mp -= ab.mp_cost
    gs.player.cooldowns[ab.key] = ab.cooldown
    handle_enemy_deaths(gs, gs.player, rng)
    return True


def descend_stairs(gs: GameState, rng: random.Random) -> bool:
    if gs.player.pos != gs.floor.stairs:
        gs.add_log("Stand on the stairs (>) to descend.", (180, 190, 210))
        return False
    if gs.floor.stairs_locked:
        gs.add_log("Stairs are SEALED! Defeat the Floor Boss / Mini-Boss first!", (255, 125, 95))
        return False
    next_lvl = gs.floor.level + 1
    dcfg = get_difficulty_cfg(gs.difficulty)
    gs.max_floor = max(gs.max_floor, next_lvl)
    gs.floor = generate_floor(next_lvl, rng)
    gs.player.x, gs.player.y = gs.floor.spawn
    gs.player.phylactery_used = False
    # Difficulty-scaled between-floor recovery
    gs.player.hp = min(gs.player.max_hp, gs.player.hp + int(gs.player.max_hp * float(dcfg["descend_hp_pct"])))
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + int(gs.player.max_mp * float(dcfg["descend_mp_pct"])))
    populate_floor(gs, rng)
    refresh_fov(gs, gs.turn)
    return True


def try_player_move_or_attack(gs: GameState, dx: int, dy: int, rng: random.Random) -> bool:
    """Move player, swap places with a minion, bump-attack an enemy, or activate a Shrine."""
    if gs.game_over:
        return False
    nx, ny = gs.player.x + dx, gs.player.y + dy
    if not gs.floor.in_bounds(nx, ny):
        return False

    # Bump-attack enemy
    for e in gs.enemies:
        if e.alive and e.x == nx and e.y == ny:
            perform_attack(gs, gs.player, e, False, rng)
            return True

    # Swap with friendly minion cleanly so minions never trap you in hallways!
    for m in gs.minions:
        if m.alive and m.x == nx and m.y == ny:
            m.x, m.y = gs.player.x, gs.player.y
            gs.player.x, gs.player.y = nx, ny
            pickup_items_at_player(gs)
            return True

    if not gs.floor.is_walkable(nx, ny):
        return False

    gs.player.x, gs.player.y = nx, ny
    pickup_items_at_player(gs)

    # Healing Shrine activation! (Cursed / diminished on Hard & Nightmare)
    if gs.floor.tiles[ny][nx] == TILE_SHRINE:
        gs.floor.tiles[ny][nx] = TILE_FLOOR
        pct = float(get_difficulty_cfg(gs.difficulty)["shrine_heal_pct"])
        hp_add = int(gs.player.max_hp * pct)
        mp_add = int(gs.player.max_mp * pct)
        gs.player.hp = min(gs.player.max_hp, gs.player.hp + hp_add)
        gs.player.mp = min(gs.player.max_mp, gs.player.mp + mp_add)
        for m in gs.minions:
            if m.alive:
                m.hp = min(m.max_hp, m.hp + int(m.max_hp * pct))
        gs.add_flash(nx, ny, (95, 255, 215), "+", 4)
        pct_i = int(round(pct * 100))
        label = "Cursed Shrine" if pct < 0.7 else "Healing Shrine"
        gs.add_log(f"✦ {label} restores {pct_i}% HP & MP for you and your minions!", (95, 255, 215))

    return True


def advance_world_turn(gs: GameState, rng: random.Random) -> None:
    """Run cooldown ticks, passive regen, autonomous Minion AI, Enemy/Boss AI, and refresh FOV."""
    if gs.game_over:
        return
    gs.turn += 1

    # Tick player cooldowns, buffs & base MP regen
    for k in list(gs.player.cooldowns.keys()):
        gs.player.cooldowns[k] = max(0, gs.player.cooldowns[k] - 1)
    for k in list(gs.player.buffs.keys()):
        gs.player.buffs[k] -= 1
        if gs.player.buffs[k] <= 0:
            del gs.player.buffs[k]
    dcfg = get_difficulty_cfg(gs.difficulty)
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + int(dcfg["mp_regen"]))
    if gs.cls.on_turn is not None:
        gs.cls.on_turn(gs)
    gs.sync_player_stats()

    # Minion AI turns + TTL decay
    occ = _occupied_set(gs)
    for m in list(gs.minions):
        if not m.alive:
            continue
        if m.ttl is not None:
            m.ttl -= 1
            if m.ttl <= 0:
                m.hp = 0
                occ.discard(m.pos)
                continue
        run_minion_ai(gs, m, occ, lambda g, a, d, r: perform_attack(g, a, d, r, rng), rng)
        handle_enemy_deaths(gs, m, rng)
    gs.minions = [m for m in gs.minions if m.alive]

    # Enemy & Boss AI turns
    occ = _occupied_set(gs)
    for e in list(gs.enemies):
        if not e.alive:
            continue
        for k in list(e.cooldowns.keys()):
            e.cooldowns[k] = max(0, e.cooldowns[k] - 1)
        for k in list(e.buffs.keys()):
            e.buffs[k] -= 1
            if e.buffs[k] <= 0:
                del e.buffs[k]
        run_enemy_ai(
            gs,
            e,
            occ,
            lambda g, a, d, r: perform_attack(g, a, d, r, rng),
            lambda g, kind, pos: spawn_enemy_on_floor(g, kind, pos, rng),
            rng,
        )
        if gs.player.hp <= 0 and not gs.game_over:
            _check_player_death(gs, e.name)
        if gs.game_over:
            break

    gs.minions = [m for m in gs.minions if m.alive]
    gs.enemies = [e for e in gs.enemies if e.alive]
    refresh_fov(gs, gs.turn)


# --- Proximity Auto-Battle AI ------------------------------------------------

def nearby_threats(gs: GameState) -> List[Actor]:
    """Return enemies currently visible in player's FOV inside the Auto-Battle proximity radius."""
    rad = gs.auto_battle_radius
    vis = gs.floor.visible
    out: List[Actor] = []
    for e in gs.enemies:
        if not e.alive:
            continue
        if vis[e.y][e.x] and chebyshev(gs.player.pos, e.pos) <= rad:
            out.append(e)
    out.sort(key=lambda e: (e.tier not in ("major_boss", "boss", "miniboss"), chebyshev(gs.player.pos, e.pos)))
    return out


def run_auto_battle_turn(gs: GameState, rng: random.Random) -> bool:
    """Execute one tactically intelligent Auto-Battle turn when enemies are within proximity radius."""
    if gs.game_over or not gs.auto_battle:
        return False
    threats = nearby_threats(gs)
    if not threats:
        gs.last_auto_reason = ""
        return False

    hp_ratio = gs.player.hp / max(1, gs.player.max_hp)
    mp_ratio = gs.player.mp / max(1, gs.player.max_mp)
    has_boss = any(e.tier in ("major_boss", "boss", "miniboss") for e in threats)
    high_stakes = has_boss or len(threats) >= 3 or any(e.tier == "elite" for e in threats)

    # 1. Score all class abilities with the tactical brain!
    best_ab = choose_best_ability(gs, threats)

    # 2. Emergency Health Potion if HP is critically low (unless an even stronger emergency heal skill beat it!)
    pot_thresh = 0.45 if has_boss else 0.36
    if hp_ratio < pot_thresh and (best_ab is None or best_ab[1] < 110.0):
        pots = [it for it in gs.inventory if it.slot == "potion" and it.heal_hp > 0]
        if pots:
            gs.last_auto_reason = "Emergency Health Potion"
            if use_consumable(gs, pots[0], rng):
                advance_world_turn(gs, rng)
                return True

    # 3. Smart Mana Elixir during Boss/Elite/Swarm fights when MP is depleted
    if mp_ratio < 0.22 and high_stakes and best_ab is None:
        mp_pots = [it for it in gs.inventory if it.slot == "potion" and it.heal_mp > 0]
        if mp_pots:
            gs.last_auto_reason = "Refill MP (Mana Elixir)"
            if use_consumable(gs, mp_pots[0], rng):
                advance_world_turn(gs, rng)
                return True

    # 4. Cast highest-utility tactical ability!
    if best_ab is not None:
        ab_idx, _sc, reason = best_ab
        if cast_player_ability(gs, ab_idx, rng):
            gs.last_auto_reason = reason
            advance_world_turn(gs, rng)
            return True

    # 5. Emergency Scroll if critically low HP and surrounded with no heals ready
    if hp_ratio < 0.30 and len(threats) >= 2:
        scrolls = [it for it in gs.inventory if it.slot == "scroll"]
        if scrolls:
            gs.last_auto_reason = f"Emergency {scrolls[0].name}"
            if use_consumable(gs, scrolls[0], rng):
                advance_world_turn(gs, rng)
                return True

    # 6. Smart Ranged Kiting: step 1 tile back if a melee enemy hugs our ranged hero
    target = threats[0]
    occ = _occupied_set(gs)
    if hp_ratio < 0.85 and rng.random() < 0.65:
        kite_pos = pick_ranged_kite_step(gs, target, occ)
        if kite_pos is not None:
            gs.last_auto_reason = f"Kite {target.name}"
            if try_player_move_or_attack(gs, kite_pos[0] - gs.player.x, kite_pos[1] - gs.player.y, rng):
                advance_world_turn(gs, rng)
                return True

    # 7. Direct Attack (melee or ranged) on highest-priority threat in range
    in_range = [
        e for e in threats
        if chebyshev(gs.player.pos, e.pos) <= gs.player.attack_range
        and (chebyshev(gs.player.pos, e.pos) <= 1 or has_line_of_sight(gs.floor, gs.player.x, gs.player.y, e.x, e.y))
    ]
    if in_range:
        # Finish low-HP enemies first, otherwise hit boss/highest priority!
        atk_tgt = min(in_range, key=lambda e: (e.hp > gs.player.atk, e.tier not in ("major_boss", "boss", "miniboss"), e.hp))
        dist = chebyshev(gs.player.pos, atk_tgt.pos)
        gs.last_auto_reason = f"{'Shoot' if dist > 1 else 'Strike'} {atk_tgt.name[:14]}"
        perform_attack(gs, gs.player, atk_tgt, dist > 1, rng)
        advance_world_turn(gs, rng)
        return True

    # 8. Step closer via A* to engage
    walk_occ = occ - {gs.player.pos, target.pos}
    for m in gs.minions:
        walk_occ.discard(m.pos)
    nxt = astar_next_step(gs.floor, gs.player.pos, target.pos, walk_occ, max_expansions=120)
    if nxt is not None:
        gs.last_auto_reason = f"Engage {target.name[:14]}"
        if try_player_move_or_attack(gs, nxt[0] - gs.player.x, nxt[1] - gs.player.y, rng):
            advance_world_turn(gs, rng)
            return True

    advance_world_turn(gs, rng)
    return True
