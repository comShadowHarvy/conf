"""Tactical A* Pathfinding & AI Controllers for Enemies, Bosses, and Minions."""

from __future__ import annotations

import heapq
import random
from typing import Callable, Dict, List, Optional, Set, Tuple

from .fov import has_line_of_sight
from .models import Actor, FloorMap, GameState, Pos, get_difficulty_cfg

DIRS_8: Tuple[Pos, ...] = (
    (0, -1), (0, 1), (-1, 0), (1, 0),
    (-1, -1), (1, -1), (-1, 1), (1, 1),
)
DIRS_4: Tuple[Pos, ...] = ((0, -1), (0, 1), (-1, 0), (1, 0))


def chebyshev(a: Pos, b: Pos) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def manhattan(a: Pos, b: Pos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar_next_step(
    fmap: FloorMap,
    start: Pos,
    goal: Pos,
    blocked: Set[Pos],
    max_expansions: int = 180,
) -> Optional[Pos]:
    """Bounded A* returning the next walkable step from start toward goal."""
    if start == goal:
        return None
    pq: List[Tuple[int, int, int, Pos]] = [(chebyshev(start, goal), 0, 0, start)]
    g_score: Dict[Pos, int] = {start: 0}
    parent: Dict[Pos, Optional[Pos]] = {start: None}
    closed: Set[Pos] = set()
    tie = 0
    best_node = start
    best_h = chebyshev(start, goal)
    exp = 0

    while pq and exp < max_expansions:
        _, _, gc, cur = heapq.heappop(pq)
        if cur in closed:
            continue
        closed.add(cur)
        exp += 1
        hc = chebyshev(cur, goal)
        if hc < best_h:
            best_h = hc
            best_node = cur
        if cur == goal or hc == 1 and goal in blocked:
            best_node = cur
            break

        cx, cy = cur
        for dx, dy in DIRS_8:
            nx, ny = cx + dx, cy + dy
            np = (nx, ny)
            if np in closed:
                continue
            if not fmap.is_walkable(nx, ny):
                continue
            if np != goal and np in blocked:
                continue
            # Avoid squeezing diagonally through two solid wall corners
            if dx != 0 and dy != 0:
                if not fmap.is_walkable(cx + dx, cy) and not fmap.is_walkable(cx, cy + dy):
                    continue
            ng = gc + 1
            if ng < g_score.get(np, 10**9):
                g_score[np] = ng
                parent[np] = cur
                tie += 1
                heapq.heappush(pq, (ng + chebyshev(np, goal), tie, ng, np))

    if best_node == start:
        return None
    step = best_node
    while parent.get(step) is not None and parent[step] != start:
        step = parent[step]  # type: ignore[assignment]
    if step != start and step not in blocked and fmap.is_walkable(step[0], step[1]):
        return step
    return None


def find_free_adjacent(fmap: FloorMap, origin: Pos, blocked: Set[Pos], radius: int = 2) -> Optional[Pos]:
    ox, oy = origin
    for r in range(1, radius + 1):
        cands: List[Pos] = []
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if max(abs(dx), abs(dy)) != r:
                    continue
                nx, ny = ox + dx, oy + dy
                if fmap.is_walkable(nx, ny) and (nx, ny) not in blocked:
                    cands.append((nx, ny))
        if cands:
            return cands[0]
    return None


def step_away(fmap: FloorMap, actor: Actor, threat: Pos, blocked: Set[Pos]) -> Optional[Pos]:
    best: Optional[Pos] = None
    best_d = chebyshev(actor.pos, threat)
    for dx, dy in DIRS_8:
        nx, ny = actor.x + dx, actor.y + dy
        if fmap.is_walkable(nx, ny) and (nx, ny) not in blocked:
            d = chebyshev((nx, ny), threat)
            if d > best_d:
                best_d = d
                best = (nx, ny)
    return best


def run_minion_ai(
    gs: GameState,
    minion: Actor,
    occupied: Set[Pos],
    attack_fn: Callable[[GameState, Actor, Actor, bool], None],
    rng: random.Random,
) -> None:
    """Autonomous tactical AI for player minions (hunt, tank, kite, heal, bomb, guard, follow)."""
    if not minion.alive:
        return
    if minion.buffs.get("stun", 0) > 0:
        return

    fmap = gs.floor
    living_enemies = [e for e in gs.enemies if e.alive]

    # Healer minions prioritize healing wounded player or allies!
    if minion.ai_role == "healer":
        allies = [gs.player] + [m for m in gs.minions if m.alive and m is not minion]
        wounded = [a for a in allies if a.hp < int(a.max_hp * 0.80)]
        if wounded:
            target_ally = min(wounded, key=lambda a: a.hp / max(1, a.max_hp))
            if chebyshev(minion.pos, target_ally.pos) <= 4:
                heal_amt = max(6, minion.atk + gs.total_stats()["minion_pwr"] // 2)
                target_ally.hp = min(target_ally.max_hp, target_ally.hp + heal_amt)
                gs.add_flash(target_ally.x, target_ally.y, (85, 255, 165), "+", 2)
                gs.add_log(f"{minion.name} heals {target_ally.name} for +{heal_amt} HP!", (95, 245, 175))
                return

    # Determine valid target enemies based on Minion Stance
    aggro_range = 12 if gs.minion_stance == "aggressive" else (6 if gs.minion_stance == "guard" else 2)
    visible_targets: List[Actor] = []
    for e in living_enemies:
        d_p = chebyshev(gs.player.pos, e.pos)
        d_m = chebyshev(minion.pos, e.pos)
        if gs.minion_stance == "follow" and d_m > 2:
            continue
        if (d_m <= aggro_range or d_p <= aggro_range) and (
            fmap.visible[e.y][e.x] or has_line_of_sight(fmap, minion.x, minion.y, e.x, e.y)
        ):
            visible_targets.append(e)

    # Bomber minion explodes when adjacent to an enemy!
    if minion.ai_role == "bomber" and visible_targets:
        near = min(visible_targets, key=lambda e: chebyshev(minion.pos, e.pos))
        if chebyshev(minion.pos, near.pos) <= 1:
            gs.add_log(f"{minion.name} detonates in a fiery blast!", (255, 130, 55))
            for e in living_enemies:
                if chebyshev(minion.pos, e.pos) <= 2:
                    dmg = max(8, int(minion.atk * 2.1))
                    e.hp -= dmg
                    gs.add_flash(e.x, e.y, (255, 120, 45), "*", 3)
            minion.hp = 0
            return

    if visible_targets:
        # Tank prefers enemies closest to player; others pick nearest enemy
        if minion.ai_role == "tank":
            target = min(visible_targets, key=lambda e: (chebyshev(gs.player.pos, e.pos), chebyshev(minion.pos, e.pos)))
        else:
            target = min(visible_targets, key=lambda e: chebyshev(minion.pos, e.pos))

        dist = chebyshev(minion.pos, target.pos)
        if dist <= minion.attack_range and (dist <= 1 or has_line_of_sight(fmap, minion.x, minion.y, target.x, target.y)):
            # Ranged minions kite backward if enemy is hugging them and space exists
            if minion.ai_role == "ranged" and dist <= 1 and rng.random() < 0.45:
                ret = step_away(fmap, minion, target.pos, occupied)
                if ret is not None:
                    occupied.discard(minion.pos)
                    minion.x, minion.y = ret
                    occupied.add(minion.pos)
                    return
            attack_fn(gs, minion, target, dist > 1)
            return

        # Move toward target via A*
        nxt = astar_next_step(fmap, minion.pos, target.pos, occupied - {minion.pos})
        if nxt is not None:
            occupied.discard(minion.pos)
            minion.x, minion.y = nxt
            occupied.add(minion.pos)
            return

    # No enemy in combat range -> regroup smoothly near player!
    d_player = chebyshev(minion.pos, gs.player.pos)
    if d_player > 12:
        # Warp stray minion back beside player if separated across dungeon
        spot = find_free_adjacent(fmap, gs.player.pos, occupied, radius=2)
        if spot is not None:
            occupied.discard(minion.pos)
            minion.x, minion.y = spot
            occupied.add(minion.pos)
            return
    elif d_player > 2:
        nxt = astar_next_step(fmap, minion.pos, gs.player.pos, occupied - {minion.pos})
        if nxt is not None:
            occupied.discard(minion.pos)
            minion.x, minion.y = nxt
            occupied.add(minion.pos)


def run_enemy_ai(
    gs: GameState,
    enemy: Actor,
    occupied: Set[Pos],
    attack_fn: Callable[[GameState, Actor, Actor, bool], None],
    spawn_enemy_fn: Callable[[GameState, str, Pos], Optional[Actor]],
    rng: random.Random,
) -> None:
    """Tactical AI for normal enemies, elites, 5th-floor Mini-Bosses, and 10th-floor Bosses."""
    if not enemy.alive:
        return
    if enemy.buffs.get("stun", 0) > 0:
        return

    fmap = gs.floor
    dcfg = get_difficulty_cfg(gs.difficulty)
    # Potential targets: player (unless stealthed far away) + living minions
    allies: List[Actor] = [m for m in gs.minions if m.alive]
    if gs.player.alive and (gs.player.buffs.get("stealth", 0) <= 0 or chebyshev(enemy.pos, gs.player.pos) <= 1):
        allies.append(gs.player)
    if not allies:
        return

    base_sense = 18 if enemy.tier == "major_boss" else (14 if enemy.tier in ("miniboss", "boss") else 10)
    sense_range = base_sense + int(dcfg["sense_bonus"])
    seen_allies: List[Actor] = []
    for a in allies:
        d = chebyshev(enemy.pos, a.pos)
        if d <= sense_range and has_line_of_sight(fmap, enemy.x, enemy.y, a.x, a.y):
            seen_allies.append(a)

    target: Optional[Actor] = None
    if seen_allies:
        # Prefer tank minions if adjacent/closer, otherwise nearest target
        target = min(
            seen_allies,
            key=lambda a: (chebyshev(enemy.pos, a.pos) - (1 if a.ai_role == "tank" else 0)),
        )
        enemy.last_seen_target = target.pos
        enemy.aggro_timer = max(14, int(dcfg["aggro_turns"])) if enemy.tier == "major_boss" else int(dcfg["aggro_turns"])

    # Major Boss (every 50th floor), Floor Boss & Mini-Boss special abilities & phases!
    if target is not None and enemy.tier == "major_boss":
        enc = max(1, enemy.encounter_tier or (gs.floor.level // 50))
        p2_ratio = min(0.74, float(dcfg["boss_p2_hp_ratio"]) + 0.08)
        p2_mult = float(dcfg["boss_p2_atk_mult"])
        # Phase 2 Enrage + Escalating Minion Reinforcement Surge!
        if not enemy.phase2 and enemy.hp <= int(enemy.max_hp * p2_ratio):
            enemy.phase2 = True
            enemy.atk = int(enemy.atk * p2_mult)
            surge_n = min(6, 1 + enc)
            spawned = 0
            for _ in range(surge_n):
                sp = find_free_adjacent(fmap, enemy.pos, occupied, radius=3)
                if sp is not None:
                    m_add = spawn_enemy_fn(gs, "major_minion", sp)
                    if m_add is not None:
                        occupied.add(sp)
                        spawned += 1
            gs.add_flash(enemy.x, enemy.y, (255, 65, 145), "!", 4)
            pct_gain = int(round((p2_mult - 1.0) * 100))
            gs.add_log(f"★★ {enemy.name} enters PHASE 2 (+{pct_gain}% ATK) & rallies {spawned} minion(s)!", (255, 75, 145))
            return

        # Phase 3 Cataclysm (Major Boss exclusive at <= 25% HP!)
        if enemy.phase2 and not enemy.phase3 and enemy.hp <= max(1, enemy.max_hp // 4):
            enemy.phase3 = True
            enemy.atk = int(enemy.atk * 1.25)
            cat_n = min(7, 2 + enc)
            spawned = 0
            for _ in range(cat_n):
                sp = find_free_adjacent(fmap, enemy.pos, occupied, radius=3)
                if sp is not None:
                    m_add = spawn_enemy_fn(gs, "major_minion", sp)
                    if m_add is not None:
                        occupied.add(sp)
                        spawned += 1
            sw_mult = float(dcfg["boss_shockwave_mult"]) + 0.15
            for a in allies:
                if chebyshev(enemy.pos, a.pos) <= 3:
                    dmg = max(6, int(enemy.atk * sw_mult) - a.defense // 2)
                    a.hp -= dmg
                    gs.add_flash(a.x, a.y, (255, 55, 125), "#", 4)
            gs.add_flash(enemy.x, enemy.y, (255, 225, 85), "*", 4)
            gs.add_log(f"★★ {enemy.name} unleashes PHASE 3 CATACLYSM (+25% ATK, {spawned} minions)!", (255, 65, 95))
            return

        cd_sp = enemy.cooldowns.get("boss_skill", 0)
        if cd_sp <= 0:
            dist_t = chebyshev(enemy.pos, target.pos)
            living_cnt = len([e for e in gs.enemies if e.alive])
            # Escalating wave size & cap — more minions each time you encounter a Major Boss!
            wave_cap = min(34, 10 + 4 * enc + (3 if gs.difficulty == "nightmare" else 0))
            wave_size = min(8, 2 + enc + (1 if gs.difficulty == "nightmare" else 0))
            if living_cnt < wave_cap and (dist_t > 3 or rng.random() < 0.58):
                spawned = 0
                for _ in range(wave_size):
                    sp = find_free_adjacent(fmap, enemy.pos, occupied, radius=3)
                    if sp is not None:
                        m_add = spawn_enemy_fn(gs, "major_minion", sp)
                        if m_add is not None:
                            occupied.add(sp)
                            spawned += 1
                if spawned > 0:
                    enemy.cooldowns["boss_skill"] = max(3, int(dcfg["boss_skill_cd"]) + 1)
                    gs.add_flash(enemy.x, enemy.y, (225, 85, 255), "*", 4)
                    gs.add_log(f"★★ {enemy.name} summons a wave of {spawned} minions!", (235, 105, 255))
                    return
            elif dist_t <= 4:
                hit_any = False
                sw_mult = float(dcfg["boss_shockwave_mult"]) + 0.15
                for a in allies:
                    if chebyshev(enemy.pos, a.pos) <= 3:
                        dmg = max(6, int(enemy.atk * sw_mult) - a.defense // 2)
                        a.hp -= dmg
                        gs.add_flash(a.x, a.y, (255, 65, 105), "#", 3)
                        hit_any = True
                if hit_any:
                    enemy.cooldowns["boss_skill"] = max(2, int(dcfg["boss_skill_cd"]))
                    gs.add_log(f"★★ {enemy.name} unleashes a Cataclysmic Shockwave!", (255, 85, 115))
                    return

    elif target is not None and enemy.tier in ("miniboss", "boss"):
        p2_ratio = float(dcfg["boss_p2_hp_ratio"])
        p2_mult = float(dcfg["boss_p2_atk_mult"])
        if enemy.tier == "boss" and not enemy.phase2 and enemy.hp <= int(enemy.max_hp * p2_ratio):
            enemy.phase2 = True
            enemy.atk = int(enemy.atk * p2_mult)
            gs.add_flash(enemy.x, enemy.y, (255, 65, 95), "!", 4)
            pct_gain = int(round((p2_mult - 1.0) * 100))
            gs.add_log(f"★ {enemy.name} enters ENRAGED PHASE 2! (+{pct_gain}% ATK!)", (255, 75, 105))

        cd_sp = enemy.cooldowns.get("boss_skill", 0)
        if cd_sp <= 0:
            dist_t = chebyshev(enemy.pos, target.pos)
            max_adds_cap = 8 if gs.difficulty == "nightmare" else 6
            if enemy.tier == "boss" and len([e for e in gs.enemies if e.alive]) < max_adds_cap and rng.random() < 0.45:
                # Summon boss adds!
                spawned = 0
                for _ in range(int(dcfg["boss_summon_count"])):
                    sp = find_free_adjacent(fmap, enemy.pos, occupied, radius=2)
                    if sp is not None:
                        add = spawn_enemy_fn(gs, "add", sp)
                        if add is not None:
                            occupied.add(sp)
                            spawned += 1
                if spawned > 0:
                    enemy.cooldowns["boss_skill"] = max(3, int(dcfg["boss_skill_cd"]) + 1)
                    gs.add_flash(enemy.x, enemy.y, (210, 90, 255), "*", 3)
                    gs.add_log(f"{enemy.name} summons {spawned} Abyssal Guard(s)!", (220, 110, 255))
                    return
            elif dist_t <= 3:
                # Boss / Mini-Boss Shockwave AOE!
                hit_any = False
                sw_mult = float(dcfg["boss_shockwave_mult"])
                for a in allies:
                    if chebyshev(enemy.pos, a.pos) <= 2:
                        dmg = max(4, int(enemy.atk * sw_mult) - a.defense // 2)
                        a.hp -= dmg
                        gs.add_flash(a.x, a.y, (255, 80, 95), "#", 3)
                        hit_any = True
                if hit_any:
                    enemy.cooldowns["boss_skill"] = int(dcfg["miniboss_skill_cd"]) if enemy.tier == "miniboss" else int(dcfg["boss_skill_cd"])
                    gs.add_log(f"{enemy.name} unleashes a devastating Shockwave!", (255, 95, 115))
                    return

    # Summoner enemy occasionally raises a skeleton/imp
    if target is not None and enemy.ai_role == "summoner" and enemy.cooldowns.get("summon", 0) <= 0:
        if len([e for e in gs.enemies if e.alive]) < 16:
            sp = find_free_adjacent(fmap, enemy.pos, occupied, radius=2)
            if sp is not None:
                add = spawn_enemy_fn(gs, "add", sp)
                if add is not None:
                    occupied.add(sp)
                    enemy.cooldowns["summon"] = 7
                    gs.add_log(f"{enemy.name} conjures {add.name}!", (195, 125, 255))
                    return

    if target is not None:
        dist = chebyshev(enemy.pos, target.pos)
        if dist <= enemy.attack_range and (dist <= 1 or has_line_of_sight(fmap, enemy.x, enemy.y, target.x, target.y)):
            if enemy.ai_role == "ranged" and dist <= 1 and rng.random() < 0.45:
                ret = step_away(fmap, enemy, target.pos, occupied)
                if ret is not None:
                    occupied.discard(enemy.pos)
                    enemy.x, enemy.y = ret
                    occupied.add(enemy.pos)
                    return
            attack_fn(gs, enemy, target, dist > 1)
            return

        nxt = astar_next_step(fmap, enemy.pos, target.pos, occupied - {enemy.pos})
        if nxt is not None:
            occupied.discard(enemy.pos)
            enemy.x, enemy.y = nxt
            occupied.add(enemy.pos)
            # Fast or Frenzied enemies get a chance to take a bonus pursuit step
            if (enemy.ai_role == "fast" or enemy.affix == "Frenzied") and chebyshev(enemy.pos, target.pos) > 1 and rng.random() < float(dcfg["fast_step_chance"]):
                nxt2 = astar_next_step(fmap, enemy.pos, target.pos, occupied - {enemy.pos}, max_expansions=60)
                if nxt2 is not None:
                    occupied.discard(enemy.pos)
                    enemy.x, enemy.y = nxt2
                    occupied.add(enemy.pos)
        return

    # Follow remembered last_seen_target briefly if aggroed
    if enemy.aggro_timer > 0 and enemy.last_seen_target is not None:
        enemy.aggro_timer -= 1
        if enemy.pos == enemy.last_seen_target:
            enemy.last_seen_target = None
        else:
            nxt = astar_next_step(fmap, enemy.pos, enemy.last_seen_target, occupied - {enemy.pos}, max_expansions=90)
            if nxt is not None:
                occupied.discard(enemy.pos)
                enemy.x, enemy.y = nxt
                occupied.add(enemy.pos)
                return

    # Idle wander (only occasionally so dungeon feels alive)
    if enemy.tier == "normal" and rng.random() < 0.25:
        dx, dy = rng.choice(DIRS_4)
        nx, ny = enemy.x + dx, enemy.y + dy
        if fmap.is_walkable(nx, ny) and (nx, ny) not in occupied:
            occupied.discard(enemy.pos)
            enemy.x, enemy.y = nx, ny
            occupied.add(enemy.pos)
