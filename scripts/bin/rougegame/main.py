"""Interactive Terminal Game Loop & CLI Entry Point for rougegame."""

from __future__ import annotations

import argparse
import os
import random
import signal
import sys
import termios
import time
import tty
from typing import List, Optional

from .classes import load_all_classes, ordered_classes
from .engine import (
    advance_world_turn,
    cast_player_ability,
    create_new_game,
    descend_stairs,
    nearby_threats,
    pickup_items_at_player,
    refresh_fov,
    run_auto_battle_turn,
    try_player_move_or_attack,
    use_consumable,
)
from .input_io import get_term_size, read_key_nonblocking
from .items import auto_equip_best, equip_item
from .models import ClassSpec, DIFFICULTY_ORDER
from .renderer import RESET, render_class_select, render_game, render_inventory
from .tactics import run_autopilot_turn


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="rouge",
        description="ROUGE — 24-bit Terminal Roguelike with Pathtraced FOV, Minions, Auto-Battle & Class Plugins.",
    )
    p.add_argument("-c", "--class", dest="class_id", default=None, help="Start directly with a specific class ID (e.g. necromancer, vampire_lord, florida_man).")
    p.add_argument("--list-classes", action="store_true", help="List all built-in + plugin character classes and exit.")
    p.add_argument("--plugin-dir", action="append", default=[], help="Additional directory to load custom class `.py` plugins from.")
    p.add_argument("--seed", type=int, default=None, help="Deterministic RNG seed.")
    p.add_argument("--no-auto-battle", action="store_true", help="Start with proximity Auto-Battle disabled (toggle anytime with 'f').")
    p.add_argument("--no-auto-equip", action="store_true", help="Start with Auto-Equip disabled (toggle anytime with 'e').")
    p.add_argument("--tactic", choices=("smart", "aggressive", "conserve"), default="smart", help="Auto-Battle tactical AI style: smart (default), aggressive, or conserve.")
    p.add_argument("--auto-radius", type=int, default=5, help="Proximity radius in tiles for Auto-Battle (default: 5).")
    p.add_argument("--difficulty", choices=DIFFICULTY_ORDER, default="normal", help="Difficulty mode: normal (default), hard, or nightmare.")
    p.add_argument("--nightmare", action="store_true", help="Enable NIGHTMARE mode (shorthand for --difficulty nightmare).")
    p.add_argument("--start-floor", type=int, default=1, help="Start on a specific dungeon floor (e.g. 50 or 100 to challenge a Major Boss).")
    p.add_argument("--autopilot", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--headless-verify", action="store_true", help=argparse.SUPPRESS)
    return p.parse_args(argv)


def run_cli(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    classes = ordered_classes(args.plugin_dir)
    reg = load_all_classes(args.plugin_dir)

    if args.list_classes:
        print(f"ROUGE Character Classes ({len(classes)} loaded):")
        cur_pack = ""
        for c in classes:
            if c.pack != cur_pack:
                cur_pack = c.pack
                print(f"\n  [{cur_pack}]")
            abs_s = ", ".join(a.name for a in c.abilities)
            print(f"    {c.class_id:<18} {c.name:<18} — {c.tagline}  (Skills: {abs_s})")
        print("\nDrop custom `.py` class plugins into: ~/.config/rouge/classes/")
        return 0

    if not classes:
        print("Error: No character classes loaded.", file=sys.stderr)
        return 1

    difficulty_pref = "nightmare" if args.nightmare else args.difficulty
    start_floor = max(1, int(args.start_floor))

    if args.headless_verify:
        chosen = reg.get(args.class_id) if args.class_id else classes[0]
        if chosen is None:
            print(f"Unknown class '{args.class_id}'", file=sys.stderr)
            return 1
        gs, rng = create_new_game(chosen, seed=args.seed or 42, difficulty=difficulty_pref, start_floor=start_floor)
        gs.auto_battle = not args.no_auto_battle
        gs.auto_equip = not args.no_auto_equip
        for _ in range(25):
            if not run_auto_battle_turn(gs, rng):
                advance_world_turn(gs, rng)
            if gs.game_over:
                break
        vis_tiles = sum(1 for row in gs.floor.visible for v in row if v)
        print(f"OK class={chosen.class_id} diff={gs.difficulty} floor={gs.floor.level} turn={gs.turn} hp={gs.player.hp}/{gs.player.max_hp} "
              f"minions={len(gs.minions)} enemies={len(gs.enemies)} kills={gs.kills} vis_tiles={vis_tiles}")
        return 0

    running = True
    resized = False

    def on_stop(_s: int, _f: object) -> None:
        nonlocal running
        running = False

    def on_winch(_s: int, _f: object) -> None:
        nonlocal resized
        resized = True

    signal.signal(signal.SIGINT, on_stop)
    signal.signal(signal.SIGTERM, on_stop)
    signal.signal(signal.SIGWINCH, on_winch)

    stdin_fd = sys.stdin.fileno() if sys.stdin.isatty() else -1
    old_termios = None
    is_tty = sys.stdout.isatty()

    auto_battle_pref = not args.no_auto_battle
    auto_equip_pref = not args.no_auto_equip
    auto_tactic_pref = args.tactic
    autopilot_pref = bool(args.autopilot)
    auto_radius = max(1, min(12, args.auto_radius))

    screen = "select"  # "select", "game", "inventory"
    pack_names: List[str] = ["ALL"]
    for c in classes:
        if c.pack not in pack_names:
            pack_names.append(c.pack)
    pack_idx = 0
    sel_idx = 0
    inv_cursor = 0
    gs = None
    rng = None

    def filtered_classes() -> List[ClassSpec]:
        pk = pack_names[pack_idx]
        if pk == "ALL":
            return classes
        return [c for c in classes if c.pack == pk]

    if args.class_id:
        if args.class_id not in reg:
            print(f"Error: Unknown class '{args.class_id}'. Run `rouge --list-classes`.", file=sys.stderr)
            return 1
        chosen_cls: ClassSpec = reg[args.class_id]
        gs, rng = create_new_game(chosen_cls, seed=args.seed, difficulty=difficulty_pref, start_floor=start_floor)
        gs.auto_battle = auto_battle_pref
        gs.auto_equip = auto_equip_pref
        gs.auto_tactic = auto_tactic_pref
        gs.autopilot = autopilot_pref
        gs.auto_battle_radius = auto_radius
        screen = "game"

    try:
        if stdin_fd >= 0:
            old_termios = termios.tcgetattr(stdin_fd)
            tty.setcbreak(stdin_fd)
        if is_tty:
            sys.stdout.write("\033[?1049h\033[?25l\033[?1l\033[2J\033[H")
            sys.stdout.flush()

        dirty = True
        tick = 0
        last_anim = time.monotonic()
        last_auto = time.monotonic()
        last_term = get_term_size()
        auto_fighting_now = False

        while running:
            cur_term = get_term_size()
            if resized or cur_term != last_term:
                resized = False
                last_term = cur_term
                dirty = True
                if is_tty:
                    sys.stdout.write("\033[2J\033[H")

            key_handled = False
            while True:
                key = read_key_nonblocking()
                if key is None:
                    break
                dirty = True
                key_handled = True

                if key == "\x03":
                    running = False
                    break

                # 1. Class Selection Screen
                if screen == "select":
                    cur_list = filtered_classes()
                    if key in ("q", "Q", "ESC"):
                        running = False
                        break
                    elif key in ("UP", "w", "W", "k", "K"):
                        sel_idx = (sel_idx - 1) % len(cur_list)
                    elif key in ("DOWN", "s", "S", "j", "J"):
                        sel_idx = (sel_idx + 1) % len(cur_list)
                    elif key in ("LEFT", "a", "A", "h", "H", "SHIFT_TAB"):
                        pack_idx = (pack_idx - 1) % len(pack_names)
                        sel_idx = 0
                    elif key in ("RIGHT", "d", "D", "l", "L", "\t"):
                        pack_idx = (pack_idx + 1) % len(pack_names)
                        sel_idx = 0
                    elif key in ("r", "R"):
                        sel_idx = random.randrange(len(cur_list))
                    elif key in ("f", "F"):
                        auto_battle_pref = not auto_battle_pref
                    elif key in ("e", "E"):
                        auto_equip_pref = not auto_equip_pref
                    elif key in ("x", "X"):
                        difficulty_pref = DIFFICULTY_ORDER[(DIFFICULTY_ORDER.index(difficulty_pref) + 1) % len(DIFFICULTY_ORDER)]
                    elif key in ("\r", "\n", " "):
                        gs, rng = create_new_game(cur_list[sel_idx], seed=args.seed, difficulty=difficulty_pref, start_floor=start_floor)
                        gs.auto_battle = auto_battle_pref
                        gs.auto_equip = auto_equip_pref
                        gs.auto_tactic = auto_tactic_pref
                        gs.autopilot = autopilot_pref
                        gs.auto_battle_radius = auto_radius
                        screen = "game"
                        if is_tty:
                            sys.stdout.write("\033[2J\033[H")
                    continue

                assert gs is not None and rng is not None

                # 2. Inventory & Equipment Screen
                if screen == "inventory":
                    if key in ("i", "I", "ESC"):
                        screen = "game"
                        if is_tty:
                            sys.stdout.write("\033[2J\033[H")
                    elif key in ("q", "Q"):
                        running = False
                        break
                    elif key in ("UP", "w", "W", "k", "K") and gs.inventory:
                        inv_cursor = (inv_cursor - 1) % len(gs.inventory)
                    elif key in ("DOWN", "s", "S", "j", "J") and gs.inventory:
                        inv_cursor = (inv_cursor + 1) % len(gs.inventory)
                    elif key in ("a", "A"):
                        up = auto_equip_best(gs)
                        if up == 0:
                            gs.add_log("Already wearing your best gear!", (160, 195, 225))
                        inv_cursor = min(inv_cursor, max(0, len(gs.inventory) - 1))
                    elif key in ("e", "E"):
                        gs.auto_equip = not gs.auto_equip
                        if gs.auto_equip:
                            auto_equip_best(gs)
                    elif key in ("\r", "\n", " ") and gs.inventory:
                        it = gs.inventory[min(inv_cursor, len(gs.inventory) - 1)]
                        if it.is_equipment:
                            equip_item(gs, it)
                        else:
                            if use_consumable(gs, it, rng):
                                advance_world_turn(gs, rng)
                        inv_cursor = min(inv_cursor, max(0, len(gs.inventory) - 1))
                    elif key in ("d", "D") and gs.inventory:
                        it = gs.inventory.pop(min(inv_cursor, len(gs.inventory) - 1))
                        it.pos = gs.player.pos
                        gs.ground_items.append(it)
                        gs.add_log(f"Dropped {it.name}.", (165, 175, 195))
                        inv_cursor = min(inv_cursor, max(0, len(gs.inventory) - 1))
                    continue

                # 3. Active Gameplay Screen
                if key in ("q", "Q"):
                    running = False
                    break
                if gs.game_over:
                    if key in ("n", "N"):
                        screen = "select"
                        if is_tty:
                            sys.stdout.write("\033[2J\033[H")
                    elif key in ("r", "R"):
                        gs, rng = create_new_game(gs.cls, difficulty=gs.difficulty, start_floor=start_floor)
                        gs.auto_battle = auto_battle_pref
                        gs.auto_equip = auto_equip_pref
                        gs.auto_tactic = auto_tactic_pref
                        gs.autopilot = autopilot_pref
                        gs.auto_battle_radius = auto_radius
                    continue

                # Movement (WASD / Arrow Keys / Vi keys)
                move_map = {
                    "UP": (0, -1), "w": (0, -1), "W": (0, -1), "k": (0, -1),
                    "DOWN": (0, 1), "s": (0, 1), "S": (0, 1), "j": (0, 1),
                    "LEFT": (-1, 0), "a": (-1, 0), "A": (-1, 0),
                    "RIGHT": (1, 0), "d": (1, 0), "D": (1, 0), "l": (1, 0),
                }
                if key in move_map:
                    dx, dy = move_map[key]
                    if try_player_move_or_attack(gs, dx, dy, rng):
                        advance_world_turn(gs, rng)
                    last_auto = time.monotonic() + 0.12  # Brief grace after manual step
                elif key in (".", " "):
                    advance_world_turn(gs, rng)
                elif key in ("1", "2", "3"):
                    if cast_player_ability(gs, int(key) - 1, rng):
                        advance_world_turn(gs, rng)
                elif key in ("f", "F"):
                    gs.auto_battle = not gs.auto_battle
                    auto_battle_pref = gs.auto_battle
                    gs.add_log(f"Proximity Auto-Battle: {'ON' if gs.auto_battle else 'OFF'} (radius {gs.auto_battle_radius}, AI: {gs.auto_tactic.upper()})", (255, 220, 85))
                elif key in ("t", "T"):
                    tactics = ("smart", "aggressive", "conserve")
                    gs.auto_tactic = tactics[(tactics.index(gs.auto_tactic) + 1) % len(tactics)]
                    auto_tactic_pref = gs.auto_tactic
                    gs.add_log(f"Auto-Battle AI Style: {gs.auto_tactic.upper()}", (95, 235, 255))
                elif key in ("\x01", "`", "~"):
                    # Hidden Smart Auto-Play AI toggle (Ctrl+A or ` / ~)
                    gs.autopilot = not gs.autopilot
                    autopilot_pref = gs.autopilot
                    if gs.autopilot:
                        gs.auto_equip = True
                        auto_equip_best(gs)
                        gs.add_log("★ Smart Auto-Play AI ENGAGED! (Press Ctrl+A or ~ to take control)", (95, 255, 210))
                    else:
                        gs.last_auto_reason = ""
                        gs.add_log("Smart Auto-Play AI disengaged — manual control restored.", (165, 195, 225))
                elif key == "[":
                    gs.auto_battle_radius = max(1, gs.auto_battle_radius - 1)
                    gs.add_log(f"Auto-Battle proximity radius: {gs.auto_battle_radius} tiles", (180, 210, 240))
                elif key == "]":
                    gs.auto_battle_radius = min(12, gs.auto_battle_radius + 1)
                    gs.add_log(f"Auto-Battle proximity radius: {gs.auto_battle_radius} tiles", (180, 210, 240))
                elif key == "e":
                    gs.auto_equip = not gs.auto_equip
                    auto_equip_pref = gs.auto_equip
                    gs.add_log(f"Auto-Equip Best Gear: {'ON' if gs.auto_equip else 'OFF'}", (110, 245, 175))
                    if gs.auto_equip:
                        auto_equip_best(gs)
                elif key == "E":
                    up = auto_equip_best(gs)
                    if up == 0:
                        gs.add_log("Already wearing your best gear!", (160, 195, 225))
                elif key in ("i", "I"):
                    screen = "inventory"
                    inv_cursor = 0
                    if is_tty:
                        sys.stdout.write("\033[2J\033[H")
                elif key in ("g", "G"):
                    if pickup_items_at_player(gs) == 0:
                        gs.add_log("Nothing to pick up here.", (140, 155, 175))
                elif key in ("h", "H"):
                    pots = [it for it in gs.inventory if it.slot == "potion" and it.heal_hp > 0]
                    if pots and use_consumable(gs, pots[0], rng):
                        advance_world_turn(gs, rng)
                    else:
                        gs.add_log("No Health Potions in inventory!", (255, 130, 130))
                elif key in ("m", "M"):
                    stances = ("aggressive", "guard", "follow")
                    gs.minion_stance = stances[(stances.index(gs.minion_stance) + 1) % len(stances)]
                    gs.add_log(f"Minion Stance switched to: {gs.minion_stance.upper()}", (145, 245, 200))
                elif key in (">", "\r", "\n"):
                    descend_stairs(gs, rng)
                elif key in ("n", "N"):
                    screen = "select"
                    if is_tty:
                        sys.stdout.write("\033[2J\033[H")

            if not running:
                break

            now = time.monotonic()

            # Real-time Hidden Smart Auto-Play AI OR Proximity Auto-Battle ticker!
            auto_fighting_now = False
            if screen == "game" and gs is not None and rng is not None and not gs.game_over:
                if gs.autopilot:
                    auto_fighting_now = bool(nearby_threats(gs))
                    tick_delay = 0.14 if auto_fighting_now else 0.085
                    if not key_handled and (now - last_auto) >= tick_delay:
                        last_auto = now
                        run_autopilot_turn(
                            gs,
                            rng,
                            run_auto_battle_turn,
                            try_player_move_or_attack,
                            cast_player_ability,
                            use_consumable,
                            descend_stairs,
                            advance_world_turn,
                        )
                        dirty = True
                elif gs.auto_battle and nearby_threats(gs):
                    auto_fighting_now = True
                    if not key_handled and (now - last_auto) >= 0.16:
                        last_auto = now
                        run_auto_battle_turn(gs, rng)
                        dirty = True

            # Torch flicker & spell FX decay
            if (now - last_anim) >= 0.12:
                last_anim = now
                tick += 1
                if screen == "game" and gs is not None:
                    if gs.flashes:
                        gs.decay_flashes()
                    refresh_fov(gs, tick)
                    dirty = True

            if is_tty and dirty:
                if screen == "select":
                    cur_list = filtered_classes()
                    sys.stdout.write(render_class_select(cur_list, sel_idx, auto_battle_pref, auto_equip_pref, pack_names[pack_idx], pack_names, len(classes), difficulty=difficulty_pref))
                elif screen == "inventory" and gs is not None:
                    sys.stdout.write(render_inventory(gs, inv_cursor))
                elif gs is not None:
                    sys.stdout.write(render_game(gs, tick, auto_active=auto_fighting_now))
                sys.stdout.flush()
                dirty = False

            time.sleep(0.014)

    finally:
        if old_termios is not None and stdin_fd >= 0:
            termios.tcsetattr(stdin_fd, termios.TCSADRAIN, old_termios)
        if is_tty:
            sys.stdout.write(f"{RESET}\033[?25h\033[?1049l")
            sys.stdout.flush()

    return 0
