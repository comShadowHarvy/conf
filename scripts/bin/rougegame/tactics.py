"""Intelligent Tactical Ability & Auto-Battle AI Brain for rougegame.

Evaluates every class ability (both built-in 57 classes and custom plugins)
using live battlefield geometry, threat danger, enemy DEF/HP/stun state,
minion roster health, active buffs, MP economy, and tactical style
(`smart`, `aggressive`, `conserve`).
"""

from __future__ import annotations

from collections import deque
import random
import re
from typing import Callable, Dict, List, Optional, Set, Tuple

from .ai import DIRS_4, DIRS_8, astar_next_step, chebyshev, step_away
from .fov import has_line_of_sight
from .items import item_power_score
from .models import AbilitySpec, Actor, GameState, Pos, TILE_SHRINE

# Known skill role hints for nuanced tactical synergy (works alongside generic description parsing for custom plugins!)
_STUN_KEYS = {
    "blizz", "tfreeze", "ustop", "mgaze", "flex", "vines", "tendrils", "feed",
    "wot", "stunstr", "flance", "mock", "chair", "scirc", "mcrush", "kbarrier",
    "eeye", "knock", "dgrip", "scatter",
    "polter", "uvglaive", "pslam", "scage", "empshrap", "mbolt", "gquake",
    "styxriv", "trashlid", "delmech",
}
_SHRED_KEYS = {"exploit", "eeye", "nerf", "garnish", "hmark", "acid", "blight", "overheat", "eblast", "bwail", "arcd", "empshrap", "delmech"}
_EXECUTE_KEYS = {"reap", "sstake"}
_PULL_OR_GAP_KEYS = {"dgrip", "sstep", "finish", "wclip"}
_MINION_BUFF_KEYS = {"surge", "inspire", "dpact", "bbulwark", "graft", "overclk"}
_HYBRID_SUMMON_BUFF_KEYS = {"nakama"}
_TANK_SUMMON_KEYS = {
    "golem", "eidolon", "pitfiend", "grizzly", "igolem", "bgolem", "elem",
    "mcoon", "petboss", "shog", "einherj", "oanc", "bros",
    "abom", "bthrall", "bauto", "anubis", "fenrir", "raidpty",
}
_HP_COST_KEYS = {"bboil", "graft"}
_FULL_RESTORE_KEYS = {"omni", "rewind", "treset", "iaegis", "godm", "sform", "chmod", "loh", "rmend", "srebirth", "buff500"}
_RAGE_BUFF_KEYS = {"rage", "drink", "3am", "qshot", "caut", "eclipse", "dscales", "talisman", "bear", "cbulwark", "pvent", "ushroud", "upsyche", "dfeast"}
_SHIELD_BUFF_KEYS = {"shield", "ams", "shell", "kbarrier", "riposte", "mstance", "actually", "ncara", "wholeness", "wvalor", "sguard", "bbulwark", "cbulwark", "overclk", "pvent", "aegisw", "rimeh", "upsyche"}
_STEALTH_BUFF_KEYS = {"smoke", "eclipse", "gveil", "nintail", "ushroud", "rscatter"}
_MUTAGEN_BUFF_KEYS = {"mutagen", "tonic", "rimeh"}
_SHORT_RANGE_KEYS = {"smite", "flurry", "stunstr", "cleave", "reap", "chomp", "sstrike", "sarc", "riposte", "mstance", "kbarrier", "dnova", "scleave", "biorupt", "pslam", "gquake", "styxoar", "trashlid"}

_RANGE_RE = re.compile(r"(?:range[- ]|within |radius[- ])(\d+)", re.IGNORECASE)


def _infer_ability_range(ab: AbilitySpec) -> int:
    """Estimate effective range of any ability (built-in or custom plugin) cleanly."""
    if ab.key in _SHORT_RANGE_KEYS:
        if ab.key in ("cleave", "sarc", "riposte", "mstance", "kbarrier", "flurry"):
            return 2
        return 3
    if ab.ai_tag in ("summon", "heal", "buff", "blink"):
        return 99
    m = _RANGE_RE.search(ab.description)
    if m:
        return max(2, int(m.group(1)))
    if "every visible" in ab.description.lower() or "visible" in ab.description.lower():
        return 12
    if "adjacent" in ab.description.lower():
        return 2
    return 7


def _is_aoe_radius_around_player(ab: AbilitySpec) -> Optional[int]:
    dl = ab.description.lower()
    if "nearby" in dl or "around you" in dl or ab.key in ("dnova", "cleave", "sarc", "flex", "tether", "sguard", "riposte", "mstance", "kbarrier", "zoomies", "ggoo", "spill", "dbreath"):
        m = re.search(r"radius[- ](\d+)", dl)
        if m:
            return int(m.group(1))
        return 2 if ab.key in ("cleave", "sarc", "riposte", "mstance", "kbarrier") else 3
    return None


def _is_pure_heal(ab: AbilitySpec) -> bool:
    dl = ab.description.lower()
    if ab.key in _FULL_RESTORE_KEYS or "full hp" in dl:
        return True
    if ab.ai_tag == "heal" and not any(w in dl for w in ("drain", "lifesteal", "blast", "dmg", "smite", "claw", "bite", "nuke")):
        return True
    return False


def _is_drain_ability(ab: AbilitySpec) -> bool:
    dl = ab.description.lower()
    return ("drain" in dl or "lifesteal" in dl or ab.key in ("harvest", "feast", "sdrain", "tether", "chomp", "dsan", "hexdet", "ggoo"))


def score_ability(
    gs: GameState,
    ab: AbilitySpec,
    threats: List[Actor],
) -> Tuple[float, str]:
    """Return (utility_score, short_reason) for casting `ab` right now. Score <= 0 means skip."""
    if ab.handler is None:
        return -1.0, ""
    if gs.player.cooldowns.get(ab.key, 0) > 0:
        return -1.0, ""
    if gs.player.mp < ab.mp_cost:
        return -1.0, ""

    st = gs.total_stats()
    hp_ratio = gs.player.hp / max(1, gs.player.max_hp)
    mp_ratio = gs.player.mp / max(1, gs.player.max_mp)
    tactic = gs.auto_tactic  # "smart", "aggressive", "conserve"

    # Never pay HP for Blood Boil if already dangerously low!
    if ab.key in _HP_COST_KEYS and hp_ratio < 0.32:
        return -1.0, ""

    nearest = threats[0]
    nearest_d = chebyshev(gs.player.pos, nearest.pos)
    eff_range = _infer_ability_range(ab)
    in_range_foes = [e for e in threats if chebyshev(gs.player.pos, e.pos) <= eff_range]

    has_boss = any(e.tier in ("major_boss", "boss", "miniboss") for e in threats)
    has_elite = any(e.tier == "elite" for e in threats)
    high_stakes = has_boss or has_elite or len(threats) >= 3

    # Estimate whether a single free basic attack already finishes the sole threat
    est_basic_dmg = max(1, int(st["atk"] * 0.95) - nearest.defense // 2)
    trivial_fight = (
        len(threats) == 1
        and nearest.tier == "normal"
        and nearest.hp <= est_basic_dmg
        and hp_ratio > 0.75
    )

    # Check if an offensive ability actually has targets in its effective range!
    if ab.ai_tag in ("damage", "aoe"):
        if not in_range_foes:
            return -1.0, ""
        p_rad = _is_aoe_radius_around_player(ab)
        if p_rad is not None and not any(chebyshev(gs.player.pos, e.pos) <= p_rad for e in threats):
            return -1.0, ""

    # MP conservation multiplier based on tactical style
    if tactic == "conserve" and not high_stakes and hp_ratio > 0.50 and mp_ratio < 0.55 and ab.mp_cost > 0:
        return -1.0, ""

    score = 0.0
    reason = ab.name

    # --- 1. HEAL / SURVIVAL ---
    if _is_pure_heal(ab):
        if hp_ratio >= 0.80:
            return -1.0, ""
        if hp_ratio < 0.35:
            score += 125.0
            reason = f"Emergency heal ({ab.name})"
        elif hp_ratio < 0.55:
            score += 88.0 + (18.0 if has_boss else 0.0)
            reason = f"Stabilize HP ({ab.name})"
        elif hp_ratio < 0.72 and high_stakes:
            score += 52.0
            reason = f"Sustain vs threat ({ab.name})"
        else:
            return -1.0, ""
        # Full-restore skills that also refill MP gain bonus when MP is low
        if ab.key in ("omni", "treset", "godm", "chmod", "qshot", "3am") and mp_ratio < 0.30 and high_stakes:
            score += 24.0
        return score, reason

    # --- 2. BLINK / ESCAPE (for ranged classes or low HP) ---
    if ab.ai_tag == "blink":
        if hp_ratio < 0.36 and nearest_d <= 2:
            return 108.0, f"Emergency escape ({ab.name})"
        if gs.player.attack_range >= 4 and nearest_d <= 1 and hp_ratio < 0.68:
            return 74.0, f"Kite blink ({ab.name})"
        return -1.0, ""

    # --- 3. SUMMONS ---
    if ab.ai_tag == "summon":
        living = [m for m in gs.minions if m.alive]
        cap = max(1, st["minion_cap"])
        has_tank = any(m.ai_role == "tank" and m.hp > m.max_hp * 0.3 for m in living)
        is_tank_sum = ab.key in _TANK_SUMMON_KEYS or "tank" in ab.description.lower()
        if len(living) >= cap:
            # Only replace if a tank minion is missing in a boss fight and we can summon a tank
            if has_boss and is_tank_sum and not has_tank:
                score += 65.0
                reason = f"Replace frontline tank ({ab.name})"
            else:
                return -1.0, ""
        else:
            if trivial_fight and len(living) >= 1:
                return -1.0, ""
            if len(living) == 0:
                score += 82.0 + (22.0 if has_boss else 0.0)
                reason = f"Deploy frontline ({ab.name})"
            else:
                tank_need = 14.0 if (is_tank_sum and not has_tank) else 0.0
                score += 36.0 + (14.0 if high_stakes else 0.0) + tank_need
                reason = f"Reinforce army ({ab.name})"
            # Hybrid summon+buff (e.g. Power of Friendship!) scores even higher when minions are wounded
            if ab.key in _HYBRID_SUMMON_BUFF_KEYS and living:
                score += 30.0
        return score, reason

    # --- 4. MINION BUFFS (Evolution Surge, Bardic Anthem, Demonic Pact) ---
    if ab.key in _MINION_BUFF_KEYS or ("surge" in ab.description.lower() and ab.ai_tag == "buff"):
        living = [m for m in gs.minions if m.alive]
        if not living:
            # Wait until a minion is summoned first!
            return -1.0, ""
        wounded_m = sum(1 for m in living if m.hp < int(m.max_hp * 0.65))
        if gs.player.buffs.get("surge", 0) >= 2 and wounded_m == 0:
            return -1.0, ""
        score += 48.0 + len(living) * 10.0 + wounded_m * 16.0 + (15.0 if has_boss else 0.0)
        return score, f"Supercharge {len(living)} minion(s) ({ab.name})"

    # --- 5. SELF BUFFS (Rage, Shield, Mutagen, Stealth) ---
    if ab.ai_tag == "buff":
        if trivial_fight:
            return -1.0, ""
        dl_b = ab.description.lower()
        is_stealth = ab.key in _STEALTH_BUFF_KEYS or "stealth" in dl_b
        is_muta = ab.key in _MUTAGEN_BUFF_KEYS or "mutagen" in dl_b
        is_rage = ab.key in _RAGE_BUFF_KEYS or "rage" in dl_b
        is_shield = ab.key in _SHIELD_BUFF_KEYS or "shield" in dl_b
        # Don't waste overlapping active buffs!
        if is_stealth and gs.player.buffs.get("stealth", 0) >= 2:
            return -1.0, ""
        if is_muta and gs.player.buffs.get("mutagen", 0) >= 2:
            return -1.0, ""
        if is_rage and not is_shield and gs.player.buffs.get("rage", 0) >= 2:
            return -1.0, ""
        if is_shield and not is_rage and gs.player.buffs.get("shield", 0) >= 2:
            return -1.0, ""

        if is_shield and (hp_ratio < 0.72 or high_stakes):
            score += 64.0 + (22.0 if hp_ratio < 0.50 else 0.0) + (14.0 if has_boss else 0.0)
            reason = f"Defensive ward ({ab.name})"
        elif is_rage or is_muta:
            if high_stakes or nearest.hp > est_basic_dmg * 2:
                score += 62.0 + (20.0 if has_boss else 0.0)
                reason = f"Power burst ({ab.name})"
            else:
                return -1.0, ""
        elif is_stealth:
            if hp_ratio < 0.55 or len(threats) >= 3:
                score += 68.0
                reason = f"Break aggro ({ab.name})"
            else:
                return -1.0, ""
        else:
            score += 50.0 if high_stakes else 20.0
        return score, reason

    # --- 6. OFFENSIVE SKILLS (AOE, Drain, Debuff, Execute, Stun, Nuke) ---
    if trivial_fight and tactic != "aggressive":
        # Save MP when a single basic attack already kills the enemy!
        return -1.0, ""

    # Compute real hit count for AOE abilities
    hit_count = 1
    if ab.ai_tag == "aoe":
        p_rad = _is_aoe_radius_around_player(ab)
        if p_rad is not None:
            hit_count = sum(1 for e in threats if chebyshev(gs.player.pos, e.pos) <= p_rad)
        elif "every visible" in ab.description.lower() or "all " in ab.description.lower() or "up to" in ab.description.lower():
            hit_count = len(in_range_foes)
        else:
            # Radius-2/3 splash centered on nearest enemy
            hit_count = sum(1 for e in threats if chebyshev(nearest.pos, e.pos) <= 2)
        score += 34.0 + hit_count * 19.0
        if hit_count == 1 and not has_boss and not has_elite and tactic == "smart" and ab.mp_cost >= 14:
            score -= 22.0
        reason = f"AOE x{hit_count} ({ab.name})"
    else:
        score += 42.0 + (12.0 if has_elite else 0.0)
        if "true" in ab.description.lower() and nearest.defense >= 6:
            score += 10.0
            reason = f"Armor-pierce ({ab.name})"
        else:
            reason = f"Focus strike ({ab.name})"

    # Drain / Lifesteal bonus when hurt!
    if _is_drain_ability(ab):
        if hp_ratio < 0.45:
            score += 46.0
            reason = f"Emergency drain ({ab.name})"
        elif hp_ratio < 0.78:
            score += 24.0
            reason = f"Lifesteal sustain ({ab.name})"

    # Stun / Crowd-Control bonus ONLY on unstunned threats!
    dl_off = ab.description.lower()
    if ab.key in _STUN_KEYS or "stun" in dl_off or "freeze" in dl_off:
        unstunned = [e for e in in_range_foes if e.buffs.get("stun", 0) <= 0]
        if not unstunned:
            # Don't chain-waste stuns on already frozen enemies!
            score -= 38.0
        else:
            boss_unstunned = any(e.tier in ("major_boss", "boss", "miniboss") for e in unstunned)
            score += 24.0 + len(unstunned) * 7.0 + (26.0 if boss_unstunned else 0.0)
            if boss_unstunned:
                reason = f"Lock down boss ({ab.name})"

    # Armor-Shred / Debuff opener against high-DEF or Boss targets!
    if ab.key in _SHRED_KEYS or "def" in dl_off and ("-" in dl_off or "shred" in dl_off or "0 def" in dl_off):
        armored = [e for e in in_range_foes if e.defense >= 4 or e.tier in ("major_boss", "boss", "miniboss", "elite")]
        if armored:
            score += 28.0 + (22.0 if has_boss else 0.0)
            reason = f"Shred armor ({ab.name})"

    # Execute bonus (e.g. Soul Reaper's 3.8x Scythe Execute under 50% HP!)
    if ab.key in _EXECUTE_KEYS or "execute" in dl_off:
        if any(e.hp <= e.max_hp // 2 for e in in_range_foes):
            score += 54.0
            reason = f"EXECUTE target ({ab.name})"
        elif not has_boss:
            score -= 18.0

    # Gap-closer / Pull intelligence (best when enemy is 3+ tiles away!)
    if ab.key in _PULL_OR_GAP_KEYS:
        if nearest_d >= 3:
            score += 30.0
            reason = f"Gap-close ({ab.name})"
        elif ab.key == "dgrip" and nearest_d <= 1 and len(threats) == 1:
            score -= 28.0

    # Boss nuke priority
    if has_boss:
        score += 18.0

    # Aggressive mode boosts skill eagerness; Smart mode penalizes low-MP waste on non-bosses
    if tactic == "aggressive":
        score += 18.0
    elif mp_ratio < 0.30 and not high_stakes and hp_ratio > 0.55 and ab.mp_cost > 0:
        score -= 28.0

    return score, reason


def choose_best_ability(
    gs: GameState,
    threats: List[Actor],
) -> Optional[Tuple[int, float, str]]:
    """Evaluate all class abilities and return (index, score, reason) of the smartest cast, if any."""
    best: Optional[Tuple[int, float, str]] = None
    min_threshold = 22.0 if gs.auto_tactic == "aggressive" else (48.0 if gs.auto_tactic == "conserve" else 34.0)

    for idx, ab in enumerate(gs.cls.abilities):
        sc, reason = score_ability(gs, ab, threats)
        if sc >= min_threshold and (best is None or sc > best[1]):
            best = (idx, sc, reason)
    return best


def pick_ranged_kite_step(
    gs: GameState,
    nearest: Actor,
    occupied: Set[Pos],
) -> Optional[Pos]:
    """For ranged heroes hugged by a melee threat, pick a safe step back that preserves LOS."""
    if gs.player.attack_range < 4:
        return None
    if chebyshev(gs.player.pos, nearest.pos) > 1:
        return None
    if nearest.buffs.get("stun", 0) > 0:
        return None
    # Prefer retreating to a tile 2 tiles away with clear LOS so we can shoot next turn!
    ret = step_away(gs.floor, gs.player, nearest.pos, occupied - {gs.player.pos})
    if ret is not None and has_line_of_sight(gs.floor, ret[0], ret[1], nearest.x, nearest.y):
        return ret
    return None


# --- Hidden Smart Auto-Play AI (Full Autonomous Dungeon Runner) --------------

def _bfs_next_step_to_predicate(
    gs: GameState,
    predicate: Callable[[Pos], bool],
    blocked: Set[Pos],
) -> Optional[Tuple[Pos, Pos]]:
    """BFS over explored walkable tiles; returns (first_step, target_pos) for nearest matching tile."""
    fmap = gs.floor
    start = gs.player.pos
    if predicate(start):
        return (start, start)

    q: deque[Pos] = deque([start])
    parent: Dict[Pos, Optional[Pos]] = {start: None}
    exp = fmap.explored

    while q:
        cur = q.popleft()
        cx, cy = cur
        for dx, dy in DIRS_8:
            nx, ny = cx + dx, cy + dy
            np = (nx, ny)
            if np in parent or not fmap.is_walkable(nx, ny):
                continue
            if not exp[ny][nx]:
                continue
            if np in blocked and not predicate(np):
                continue
            if dx != 0 and dy != 0:
                if not fmap.is_walkable(cx + dx, cy) and not fmap.is_walkable(cx, cy + dy):
                    continue
            parent[np] = cur
            if predicate(np):
                # Reconstruct first step from start
                step = np
                while parent.get(step) is not None and parent[step] != start:
                    step = parent[step]  # type: ignore[assignment]
                return (step, np)
            q.append(np)
    return None


def _is_frontier_tile(gs: GameState, p: Pos) -> bool:
    """Strictly fog-of-war honest: explored walkable tile with an unexplored orthogonal neighbor (never peeks at unseen tile types!)."""
    fmap = gs.floor
    px, py = p
    if not fmap.explored[py][px] or not fmap.is_walkable(px, py):
        return False
    for dx, dy in DIRS_4:
        nx, ny = px + dx, py + dy
        if fmap.in_bounds(nx, ny) and not fmap.explored[ny][nx]:
            return True
    return False


def _bfs_next_step_to_pos(gs: GameState, target: Pos, blocked: Set[Pos]) -> Optional[Pos]:
    """Pathfind strictly through explored walkable tiles to a known explored target."""
    res = _bfs_next_step_to_predicate(gs, lambda p: p == target, blocked)
    return res[0] if res is not None else None


def run_autopilot_turn(
    gs: GameState,
    rng: random.Random,
    run_battle_fn: Callable[[GameState, random.Random], bool],
    move_fn: Callable[[GameState, int, int, random.Random], bool],
    cast_fn: Callable[[GameState, int, random.Random], bool],
    use_item_fn: Callable[[GameState, object, random.Random], bool],
    descend_fn: Callable[[GameState, random.Random], bool],
    advance_fn: Callable[[GameState, random.Random], None],
) -> bool:
    """Execute one fog-of-war honest autonomous Auto-Play turn using ONLY what the player has seen."""
    if gs.game_over or not gs.autopilot:
        return False

    fmap = gs.floor
    vis = fmap.visible
    exp = fmap.explored
    hp_ratio = gs.player.hp / max(1, gs.player.max_hp)
    mp_ratio = gs.player.mp / max(1, gs.player.max_mp)

    # 1. Tactical Combat: engage ONLY enemies currently visible in player's FOV!
    vis_foes = [e for e in gs.enemies if e.alive and vis[e.y][e.x]]
    if vis_foes:
        old_ab = gs.auto_battle
        old_rad = gs.auto_battle_radius
        gs.auto_battle = True
        gs.auto_battle_radius = max(old_rad, gs.total_stats()["vision"])
        did_fight = run_battle_fn(gs, rng)
        gs.auto_battle = old_ab
        gs.auto_battle_radius = old_rad
        if did_fight:
            return True

    # Only treat CURRENTLY VISIBLE enemies as obstacles (never peek at unseen enemies!)
    vis_enemy_occ: Set[Pos] = {e.pos for e in vis_foes}

    # 2. Out-of-Combat Prep: pre-summon frontline minion if 0 minions and plenty of MP
    st = gs.total_stats()
    living_m = [m for m in gs.minions if m.alive]
    if len(living_m) == 0 and st["minion_cap"] > 0 and mp_ratio >= 0.45:
        for idx, ab in enumerate(gs.cls.abilities):
            if ab.ai_tag == "summon" and gs.player.cooldowns.get(ab.key, 0) <= 0 and gs.player.mp >= ab.mp_cost:
                gs.last_auto_reason = f"Pre-summon ({ab.name})"
                if cast_fn(gs, idx, rng):
                    advance_fn(gs, rng)
                    return True

    # 3. Healing Shrine priority (ONLY shrines already explored on the map!)
    stairs_seen = exp[fmap.stairs[1]][fmap.stairs[0]]
    knows_boss_lock = stairs_seen and fmap.stairs_locked
    shrine_thresh = 0.85 if knows_boss_lock else 0.65
    if hp_ratio < shrine_thresh:
        res = _bfs_next_step_to_predicate(
            gs,
            lambda p: exp[p[1]][p[0]] and fmap.tiles[p[1]][p[0]] == TILE_SHRINE,
            vis_enemy_occ,
        )
        if res is not None:
            step, _ = res
            gs.last_auto_reason = "Seek Seen Shrine"
            if step != gs.player.pos and move_fn(gs, step[0] - gs.player.x, step[1] - gs.player.y, rng):
                advance_fn(gs, rng)
                return True

    # Drink Health Potion out of combat if critically low (< 42% HP)
    if hp_ratio < 0.42:
        pots = [it for it in gs.inventory if it.slot == "potion" and it.heal_hp > 0]
        if pots and use_item_fn(gs, pots[0], rng):
            gs.last_auto_reason = "Recover HP (Potion)"
            advance_fn(gs, rng)
            return True

    # 4. Smart Loot Pickup: ONLY items the player has actually seen in FOV!
    valuable_positions: Set[Pos] = set()
    for it in gs.ground_items:
        if it.pos is None or it.uid not in gs.seen_item_uids:
            continue
        if it.slot in ("potion", "scroll"):
            valuable_positions.add(it.pos)
        elif it.is_equipment:
            cur_eq = gs.equipped.get(it.slot)
            if item_power_score(it, gs.cls) > item_power_score(cur_eq, gs.cls) + 0.05:
                valuable_positions.add(it.pos)

    if valuable_positions:
        res = _bfs_next_step_to_predicate(gs, lambda p: p in valuable_positions, vis_enemy_occ)
        if res is not None:
            step, _ = res
            gs.last_auto_reason = "Collect Seen Loot"
            if step != gs.player.pos and move_fn(gs, step[0] - gs.player.x, step[1] - gs.player.y, rng):
                advance_fn(gs, rng)
                return True

    # 5. Investigate last-seen enemy positions (enemies that ducked behind a corner/pillar!)
    if gs.known_enemy_spots:
        remembered = set(gs.known_enemy_spots.values())
        res = _bfs_next_step_to_predicate(gs, lambda p: p in remembered, vis_enemy_occ)
        if res is not None:
            step, _ = res
            gs.last_auto_reason = "Investigate Last Seen"
            if step != gs.player.pos and move_fn(gs, step[0] - gs.player.x, step[1] - gs.player.y, rng):
                advance_fn(gs, rng)
                return True

    # 6. Frontier Exploration: BFS strictly over explored tiles to nearest unexplored edge!
    frontier_res = _bfs_next_step_to_predicate(gs, lambda p: _is_frontier_tile(gs, p), vis_enemy_occ)
    if frontier_res is not None:
        step, _ = frontier_res
        gs.last_auto_reason = "Explore Unknown"
        if step != gs.player.pos and move_fn(gs, step[0] - gs.player.x, step[1] - gs.player.y, rng):
            advance_fn(gs, rng)
            return True

    # 7. All reachable frontier explored! If we have seen unlocked stairs, descend via explored tiles!
    if stairs_seen and not fmap.stairs_locked:
        if gs.player.pos == fmap.stairs:
            gs.last_auto_reason = f"Descend -> F{fmap.level + 1}"
            if descend_fn(gs, rng):
                return True
        else:
            step = _bfs_next_step_to_pos(gs, fmap.stairs, vis_enemy_occ)
            if step is not None and step != gs.player.pos:
                gs.last_auto_reason = "Head to Stairs (>)"
                if move_fn(gs, step[0] - gs.player.x, step[1] - gs.player.y, rng):
                    advance_fn(gs, rng)
                    return True

    # 8. No frontier left, yet stairs are still locked (e.g. Boss wandered into an already-explored room out of sight):
    #    Patrol to the stalest explored tile (oldest tile_last_seen) to sweep for the missing boss!
    if gs.tile_last_seen:
        stale_cands = [
            (t_seen, pos)
            for pos, t_seen in gs.tile_last_seen.items()
            if pos != gs.player.pos and fmap.is_walkable(pos[0], pos[1]) and not vis[pos[1]][pos[0]]
        ]
        if stale_cands:
            stale_cands.sort(key=lambda pair: pair[0])
            patrol_target = stale_cands[0][1]
            step = _bfs_next_step_to_pos(gs, patrol_target, vis_enemy_occ)
            if step is not None and step != gs.player.pos:
                gs.last_auto_reason = "Patrol Explored Rooms"
                if move_fn(gs, step[0] - gs.player.x, step[1] - gs.player.y, rng):
                    advance_fn(gs, rng)
                    return True

    advance_fn(gs, rng)
    return True
