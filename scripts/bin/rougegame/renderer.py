"""24-Bit True-Color ANSI Terminal Renderer (Pathtraced Viewport, HUD, Class Picker & Inventory)."""

from __future__ import annotations

import math
import unicodedata
from typing import Dict, List, Optional, Tuple

from .classes import get_plugin_errors
from .engine import nearby_threats
from .input_io import get_term_size
from .items import item_power_score
from .models import (
    ClassSpec,
    EQUIP_SLOTS,
    GameState,
    Item,
    Pos,
    RGB,
    TILE_FLOOR,
    TILE_PILLAR,
    TILE_SHRINE,
    TILE_STAIRS,
    TILE_TORCH,
    TILE_VOID,
    TILE_WALL,
    get_difficulty_cfg,
)

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"


def fg(c: RGB) -> str:
    return f"\033[38;2;{c[0]};{c[1]};{c[2]}m"


def bg(c: RGB) -> str:
    return f"\033[48;2;{c[0]};{c[1]};{c[2]}m"


def blend(a: RGB, b: RGB, t: float) -> RGB:
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def scale_rgb(c: RGB, lrgb: RGB) -> RGB:
    return (
        min(255, int(c[0] * lrgb[0] / 190)),
        min(255, int(c[1] * lrgb[1] / 190)),
        min(255, int(c[2] * lrgb[2] / 190)),
    )


def vis_width(s: str) -> int:
    """Exact terminal display width (protects bordered panels against wide glyphs/emojis)."""
    w = 0
    for ch in s:
        if unicodedata.combining(ch):
            continue
        w += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return w


def clip_vis(s: str, max_w: int) -> Tuple[str, int]:
    out: List[str] = []
    w = 0
    for ch in s:
        if unicodedata.combining(ch):
            continue
        cw = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        if w + cw > max_w:
            break
        out.append(ch)
        w += cw
    return "".join(out), w


def bar_str(val: int, max_val: int, width: int) -> str:
    if max_val <= 0:
        return "░" * width
    fill = max(0, min(width, int(round((val / max_val) * width))))
    return "█" * fill + "░" * (width - fill)


# --- Class Selection Menu ----------------------------------------------------

def render_class_select(
    classes: List[ClassSpec],
    selected: int,
    auto_battle: bool,
    auto_equip: bool,
    active_pack: str = "ALL",
    packs: Optional[List[str]] = None,
    total_loaded: Optional[int] = None,
    difficulty: str = "normal",
) -> str:
    cols, rows = get_term_size()
    tot_n = total_loaded if total_loaded is not None else len(classes)
    dcfg = get_difficulty_cfg(difficulty)
    d_lbl = str(dcfg["label"])
    d_col: RGB = dcfg["color"]
    out: List[str] = ["\033[H\033[2J"]
    hdr = f" ✦ ROUGE — PLUGIN ROGUELIKE ({tot_n} Classes)"
    diff_chunk = f" [x] Mode:{d_lbl}"
    rest_ctrl = f"  [↑↓] Pick  [←→/Tab] Pack  [r] Rand  [Enter] Play  [f] Auto:{'ON' if auto_battle else 'OFF'}  [e] Eq:{'ON' if auto_equip else 'OFF'}  [q] Quit"
    full_plain, hw = clip_vis(hdr + diff_chunk + rest_ctrl, cols)
    h_bg = bg((45, 12, 20)) if difficulty == "nightmare" else bg((14, 18, 32))
    rest_visible = full_plain[len(hdr) + len(diff_chunk):] if len(full_plain) > len(hdr) + len(diff_chunk) else ""
    diff_visible = full_plain[len(hdr): len(hdr) + len(diff_chunk)] if len(full_plain) > len(hdr) else ""
    out.append(
        f"{h_bg}{BOLD}{fg((255, 95, 115) if difficulty == 'nightmare' else (85, 245, 255))}{full_plain[:len(hdr)]}{RESET}"
        f"{h_bg}{BOLD}{fg(d_col)}{diff_visible}{RESET}"
        f"{h_bg}{fg((150, 175, 210))}{rest_visible}{' ' * max(0, cols - hw)}{RESET}\n"
    )

    # Horizontally scrollable Pack filter bar (keeps active_pack centered & visible even with 16+ packs!)
    pack_list = packs or ["ALL"]
    active_i = pack_list.index(active_pack) if active_pack in pack_list else 0
    # Greedily expand window around active_i until we fill terminal width
    lo = hi = active_i
    used_w = len(pack_list[active_i]) + 3 + 6  # reserve space for ◀ / ▶ indicators
    while True:
        grew = False
        if lo > 0 and used_w + len(pack_list[lo - 1]) + 3 < cols:
            lo -= 1
            used_w += len(pack_list[lo]) + 3
            grew = True
        if hi + 1 < len(pack_list) and used_w + len(pack_list[hi + 1]) + 3 < cols:
            hi += 1
            used_w += len(pack_list[hi]) + 3
            grew = True
        if not grew:
            break
    tab_parts: List[str] = [" "]
    if lo > 0:
        tab_parts.append(f"{fg((135, 195, 245))}◀ {RESET}")
    for pk in pack_list[lo: hi + 1]:
        tag = f" {pk} "
        if pk == active_pack:
            tab_parts.append(f"{bg((40, 95, 145))}{BOLD}{fg((255, 255, 255))}{tag}{RESET} ")
        else:
            tab_parts.append(f"{bg((18, 24, 38))}{fg((140, 165, 200))}{tag}{RESET} ")
    if hi + 1 < len(pack_list):
        tab_parts.append(f"{fg((135, 195, 245))}▶{RESET}")
    out.append("".join(tab_parts) + "\033[K\n")
    out.append(f"{fg((65, 95, 150))}{'─' * cols}{RESET}\n")

    list_w = max(38, min(48, cols // 2 - 2))
    detail_w = max(34, cols - list_w - 3)
    body_h = max(13, rows - 6)

    # Scrollable class list on the left
    selected = max(0, min(selected, max(0, len(classes) - 1)))
    win_start = max(0, min(max(0, len(classes) - body_h), selected - body_h // 2))
    left_lines: List[str] = []
    for idx in range(win_start, min(len(classes), win_start + body_h)):
        c = classes[idx]
        pack_tag = f"[{c.pack[:10]}]"
        label = f" {idx + 1:>3}. {c.name:<19} {pack_tag}"
        clipped, vw = clip_vis(label, list_w - 3)
        pad = " " * max(0, (list_w - 3) - vw)
        if idx == selected:
            left_lines.append(f"{bg((32, 74, 118))}{BOLD}{fg((255, 255, 255))} ▶{clipped}{pad} {RESET}")
        else:
            left_lines.append(f"{bg((12, 16, 26))}  {fg(c.color)}{clipped}{pad} {RESET}")
    while len(left_lines) < body_h:
        left_lines.append(f"{bg((12, 16, 26))}{' ' * list_w}{RESET}")

    # Rich class card on the right
    cur = classes[selected]
    inner_w = detail_w - 2
    right_lines: List[str] = [f"{fg((70, 105, 165))}╭{'─' * inner_w}╮{RESET}"]

    def r_row(content: str, vis_len: int) -> None:
        pad = " " * max(0, inner_w - vis_len)
        right_lines.append(f"{fg((70, 105, 165))}│{RESET}{bg((14, 18, 30))}{content}{pad}{RESET}{fg((70, 105, 165))}│{RESET}")

    t_s, t_w = clip_vis(f" {cur.name}  [{cur.pack}]  ({selected + 1}/{len(classes)})", inner_w)
    r_row(f"{BOLD}{fg(cur.color)}{t_s}{RESET}", t_w)
    tg, tg_w = clip_vis(f" {cur.tagline}", inner_w)
    r_row(f"{fg((205, 220, 240))}{tg}", tg_w)
    r_row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)

    st1, w1 = clip_vis(f" HP: {cur.base_hp:<4}  MP: {cur.base_mp:<4}  ATK: {cur.base_atk:<3}  DEF: {cur.base_def:<3}  SP: {cur.base_spell_pwr}", inner_w)
    st2, w2 = clip_vis(f" Crit: {int(cur.base_crit*100)}%  LS: {int(cur.base_lifesteal*100)}%  Range: {cur.attack_range}  MinionCap: {cur.base_minion_cap}  Vis: {cur.base_vision}", inner_w)
    r_row(f"{BOLD}{fg((110, 245, 175))}{st1}{RESET}", w1)
    r_row(f"{fg((175, 210, 245))}{st2}", w2)
    r_row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)

    p_hdr, pw = clip_vis(f" PASSIVE: {cur.passive_name}", inner_w)
    r_row(f"{BOLD}{fg((255, 220, 85))}{p_hdr}{RESET}", pw)
    p_desc, pdw = clip_vis(f"   {cur.passive_desc}", inner_w)
    r_row(f"{fg((205, 220, 240))}{p_desc}", pdw)
    r_row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)
    r_row(f"{BOLD}{fg((95, 235, 255))} SPECIAL ABILITIES [1] [2] [3]{RESET}", 30)
    for i, ab in enumerate(cur.abilities, 1):
        a1, aw1 = clip_vis(f" [{i}] {ab.name} ({ab.mp_cost} MP, {ab.cooldown}t CD)", inner_w)
        a2, aw2 = clip_vis(f"     {ab.description}", inner_w)
        r_row(f"{BOLD}{fg((145, 245, 215))}{a1}{RESET}", aw1)
        r_row(f"{fg((175, 195, 225))}{a2}", aw2)

    r_row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)
    if difficulty == "nightmare":
        nm_s, nm_w = clip_vis(" NIGHTMARE: 2.25x HP · 2.15x ATK · 35% Pen · Affixes · -2 Vis!", inner_w)
        r_row(f"{BOLD}{fg((255, 75, 95))}{nm_s}{RESET}", nm_w)
    elif difficulty == "hard":
        hd_s, hd_w = clip_vis(" HARD MODE: 1.45x HP · 1.45x ATK · 15% Pen · Affixes · -1 Vis", inner_w)
        r_row(f"{BOLD}{fg((255, 195, 65))}{hd_s}{RESET}", hd_w)
    plug_note, pnw = clip_vis(" Plugin Folder: ~/.config/rouge/classes/*.py (auto-loaded!)", inner_w)
    r_row(f"{fg((130, 160, 200))}{plug_note}", pnw)
    errs = get_plugin_errors()
    if errs:
        em, ew = clip_vis(f" Plugin warnings: {errs[0]}", inner_w)
        r_row(f"{fg((255, 110, 110))}{em}", ew)

    while len(right_lines) < body_h - 1:
        r_row("", 0)
    right_lines = right_lines[: body_h - 1]
    right_lines.append(f"{fg((70, 105, 165))}╰{'─' * inner_w}╯{RESET}")

    for y in range(body_h):
        out.append(f" {left_lines[y]} {right_lines[y]}\033[K\n")

    foot = " Features: Pathtraced Lighting • Minion & Enemy AI • Auto-Battle [f] • Auto-Equip [e] • Mini-Boss F5 / Boss F10 / Major Boss F50"
    fc, _ = clip_vis(foot, cols)
    out.append(f"{bg((14, 18, 32))}{fg((145, 185, 225))}{fc:<{cols}}{RESET}")
    return "".join(out)


# --- Inventory & Equipment Overlay -------------------------------------------

def render_inventory(gs: GameState, cursor: int) -> str:
    cols, rows = get_term_size()
    out: List[str] = ["\033[H\033[2J"]
    hdr = f" ✦ INVENTORY & EQUIPMENT — {gs.player.name} (Lvl {gs.player.level} · {gs.gold}g)"
    out.append(f"{bg((14, 18, 32))}{BOLD}{fg((255, 220, 75))}{hdr:<{cols}}{RESET}\n")
    out.append(f"{fg((70, 105, 165))}{'─' * cols}{RESET}\n")

    # Equipped slots summary at top
    out.append(f" {BOLD}{fg((95, 235, 255))}EQUIPPED GEAR{RESET}  {fg((140, 175, 210))}[a] Auto-Equip Best Now  [e] Auto-Equip: {'ON' if gs.auto_equip else 'OFF'}{RESET}\n")
    for slot in EQUIP_SLOTS:
        it = gs.equipped.get(slot)
        if it:
            sc = item_power_score(it, gs.cls)
            line, _ = clip_vis(f"  {slot.upper():<7}: [{it.rarity.upper():<9}] {it.name:<28} {it.stat_summary()} (PWR {sc:.0f})", cols - 2)
            out.append(f"{fg(it.color)}{line}{RESET}\033[K\n")
        else:
            out.append(f"{fg((95, 110, 135))}  {slot.upper():<7}: (empty){RESET}\033[K\n")

    out.append(f"{fg((55, 75, 115))}{'─' * cols}{RESET}\n")
    out.append(f" {BOLD}{fg((110, 245, 175))}BACKPACK ({len(gs.inventory)} item(s)){RESET}  {fg((140, 175, 210))}[↑↓] Select  [Enter] Equip/Use  [d] Drop  [Esc/i] Back{RESET}\n")

    avail_h = max(4, rows - 13)
    if not gs.inventory:
        out.append(f"  {fg((120, 135, 160))}(Your backpack is empty — slay enemies & explore rooms for loot!){RESET}\033[K\n")
    else:
        cursor = max(0, min(cursor, len(gs.inventory) - 1))
        w_start = max(0, min(len(gs.inventory) - avail_h, cursor - avail_h // 2))
        for idx in range(w_start, min(len(gs.inventory), w_start + avail_h)):
            it = gs.inventory[idx]
            delta_s = ""
            if it.is_equipment:
                cur_eq = gs.equipped.get(it.slot)
                d_pwr = item_power_score(it, gs.cls) - (item_power_score(cur_eq, gs.cls) if cur_eq else 0.0)
                delta_s = f" [{'+' if d_pwr >= 0 else ''}{d_pwr:.0f} PWR]"
            txt = f" [{it.slot[:6].upper():<6}] {it.name:<28} {it.stat_summary()}{delta_s}"
            clipped, _ = clip_vis(txt, cols - 4)
            if idx == cursor:
                out.append(f" {bg((34, 78, 122))}{BOLD}{fg((255, 255, 255))}▶{clipped:<{cols - 3}}{RESET}\033[K\n")
            else:
                out.append(f"  {fg(it.color)}{clipped}{RESET}\033[K\n")

    return "".join(out)


# --- Live Dungeon + HUD Renderer ---------------------------------------------

def render_game(gs: GameState, tick: int, auto_active: bool = False) -> str:
    cols, rows = get_term_size()
    fmap = gs.floor
    st = gs.total_stats()

    # Reserve right-hand HUD sidebar
    sb_w = 42 if cols >= 102 else (34 if cols >= 78 else 0)
    map_cols = max(16, (cols - (sb_w + 1 if sb_w else 0)) // 2)  # 2 terminal chars per tile!
    map_rows = max(10, rows - 2)

    # Smooth viewport camera centered on player
    cam_x = max(0, min(max(0, fmap.width - map_cols), gs.player.x - map_cols // 2))
    cam_y = max(0, min(max(0, fmap.height - map_rows), gs.player.y - map_rows // 2))

    # Header bar
    dcfg = get_difficulty_cfg(gs.difficulty)
    diff_tag = f" [{dcfg['label']}]" if gs.difficulty != "normal" else ""
    if fmap.is_major_boss_floor:
        boss_tag = f" [★★ MAJOR BOSS #{max(1, fmap.level // 50)}]"
    elif fmap.is_boss_floor:
        boss_tag = " [★ BOSS SANCTUM]"
    elif fmap.is_miniboss_floor:
        boss_tag = " [◆ MINI-BOSS]"
    else:
        boss_tag = ""
    tac_s = gs.auto_tactic[:3].upper()
    if gs.autopilot:
        ab_tag = f" [★ AUTOPILOT:{tac_s}]"
    elif auto_active:
        ab_tag = f" [AUTO-AI:{tac_s}]"
    else:
        ab_tag = f" [AUTO:{tac_s if gs.auto_battle else 'OFF'} r={gs.auto_battle_radius}]"
    hdr_l_pre = f" ✦ ROUGE"
    hdr_l_post = f" │ F{fmap.level} {fmap.biome.name}{boss_tag} │ {gs.player.name} Lv.{gs.player.level}"
    hdr_r = f"{ab_tag} │ AutoEq:{'ON' if gs.auto_equip else 'OFF'} │ Turn:{gs.turn} "
    gap = max(1, cols - vis_width(hdr_l_pre) - vis_width(diff_tag) - vis_width(hdr_l_post) - vis_width(hdr_r))
    h_bg = bg((42, 12, 20)) if gs.difficulty == "nightmare" else bg((14, 18, 32))
    diff_render = f"{bg((110, 18, 32)) if gs.difficulty == 'nightmare' else h_bg}{BOLD}{fg(dcfg['color'])}{diff_tag}{RESET}" if diff_tag else ""
    header = (
        f"{h_bg}{BOLD}{fg(fmap.biome.accent)}{hdr_l_pre}{RESET}"
        f"{diff_render}"
        f"{h_bg}{BOLD}{fg(fmap.biome.accent)}{hdr_l_post}{RESET}"
        f"{h_bg}{' ' * gap}"
        f"{BOLD}{fg((95, 255, 210) if gs.autopilot else ((255, 220, 75) if auto_active else (145, 195, 230)))}{hdr_r}{RESET}"
    )

    # Lookup maps for fast O(1) rendering
    item_at: Dict[Pos, Item] = {}
    for it in gs.ground_items:
        if it.pos is not None:
            item_at[it.pos] = it
    minion_at: Dict[Pos, Tuple[str, RGB]] = {m.pos: (m.glyph, m.color) for m in gs.minions if m.alive}
    enemy_at: Dict[Pos, Tuple[str, RGB, str]] = {e.pos: (e.glyph, e.color, e.tier) for e in gs.enemies if e.alive}
    flash_at: Dict[Pos, Tuple[str, RGB]] = {(f.x, f.y): (f.glyph, f.color) for f in gs.flashes}

    # Build right-hand HUD panel lines
    panel_lines: List[str] = []
    if sb_w >= 34:
        panel_lines = _build_hud_panel(gs, st, sb_w, map_rows, auto_active)

    out: List[str] = ["\033[H", header, "\033[K\n"]
    pulse = 0.5 + 0.5 * math.sin(tick * 0.4)
    bio = fmap.biome

    for vy in range(map_rows):
        my = cam_y + vy
        parts: List[str] = []
        prev_fg: Optional[RGB] = None
        prev_bg: Optional[RGB] = None

        for vx in range(map_cols):
            mx = cam_x + vx
            c_bg: RGB = (6, 8, 14)
            c_fg: RGB = (40, 50, 68)
            glyph = "  "

            if fmap.in_bounds(mx, my):
                vis = fmap.visible[my][mx]
                exp = fmap.explored[my][mx]
                tile = fmap.tiles[my][mx]

                if vis:
                    lrgb = fmap.light_rgb[my][mx]
                    if tile == TILE_WALL:
                        c_bg = scale_rgb(bio.wall_lit, lrgb)
                        c_fg = c_bg
                        glyph = "  "
                    elif tile == TILE_PILLAR:
                        c_bg = scale_rgb(bio.floor_lit, lrgb)
                        c_fg = scale_rgb(bio.wall_lit, lrgb)
                        glyph = "▪ "
                    elif tile == TILE_TORCH:
                        c_bg = scale_rgb(bio.floor_lit, lrgb)
                        c_fg = blend((255, 160, 45), (255, 240, 145), pulse)
                        glyph = "† "
                    elif tile == TILE_SHRINE:
                        c_bg = scale_rgb(bio.floor_lit, lrgb)
                        c_fg = blend((85, 245, 215), (195, 255, 240), pulse)
                        glyph = "✦ "
                    elif tile == TILE_STAIRS:
                        c_bg = scale_rgb(bio.floor_lit, lrgb)
                        c_fg = (255, 85, 95) if fmap.stairs_locked else blend((255, 200, 45), (255, 250, 170), pulse)
                        glyph = "× " if fmap.stairs_locked else "> "
                    elif tile == TILE_FLOOR:
                        c_bg = scale_rgb(bio.floor_lit, lrgb)
                        c_fg = blend(c_bg, (165, 185, 215), 0.25)
                        glyph = "· "

                    pos = (mx, my)
                    if pos in item_at:
                        it = item_at[pos]
                        c_fg = it.color
                        glyph = f"{it.glyph} "
                    if pos in minion_at:
                        mg, mc = minion_at[pos]
                        c_fg = mc
                        glyph = f"{mg} "
                    if pos in enemy_at:
                        eg, ec, etier = enemy_at[pos]
                        if etier == "major_boss":
                            c_bg = blend(c_bg, (165, 18, 95), 0.78)
                        elif etier in ("boss", "miniboss"):
                            c_bg = blend(c_bg, (120, 22, 38), 0.65)
                        c_fg = ec
                        glyph = f"{eg} "
                    if pos == gs.player.pos:
                        c_bg = blend(c_bg, gs.cls.color, 0.28)
                        c_fg = (255, 255, 255) if auto_active else gs.cls.color
                        glyph = f"{gs.player.glyph} "
                    if pos in flash_at:
                        fg_g, fc = flash_at[pos]
                        c_bg = blend(c_bg, fc, 0.55)
                        c_fg = (255, 255, 255)
                        glyph = f"{fg_g} "

                elif exp:
                    # Fog-of-war explored memory (dim slate, hidden enemies/items concealed)
                    if tile == TILE_WALL:
                        c_bg = bio.wall_dark
                        c_fg = c_bg
                        glyph = "  "
                    elif tile == TILE_PILLAR:
                        c_bg = bio.floor_dark
                        c_fg = bio.wall_dark
                        glyph = "▪ "
                    elif tile == TILE_STAIRS:
                        c_bg = bio.floor_dark
                        c_fg = (135, 115, 65)
                        glyph = "> "
                    elif tile == TILE_SHRINE:
                        c_bg = bio.floor_dark
                        c_fg = (65, 125, 115)
                        glyph = "✦ "
                    elif tile in (TILE_FLOOR, TILE_TORCH):
                        c_bg = bio.floor_dark
                        c_fg = (42, 52, 68)
                        glyph = "· "

            if c_bg != prev_bg:
                parts.append(bg(c_bg))
                prev_bg = c_bg
            if c_fg != prev_fg:
                parts.append(fg(c_fg))
                prev_fg = c_fg
            parts.append(glyph)

        parts.append(RESET)
        line = "".join(parts)
        if panel_lines and vy < len(panel_lines):
            line += " " + panel_lines[vy]
        out.append(line + "\033[K\n")

    if gs.game_over:
        d_lbl = str(get_difficulty_cfg(gs.difficulty)["label"])
        foot = f" GAME OVER [{d_lbl} · F{fmap.level} · {gs.kills} Kills]! [n] New Run   [r] Restart Same Class   [q] Quit"
        fcol: RGB = (255, 110, 115)
    else:
        foot = f" [WASD] Move [1-3] Skills [f] Auto [t] AI:{gs.auto_tactic.upper()} [e] AutoEq [i] Inv [h] Pot [m] Min:{gs.minion_stance[:3].upper()} [>] Stairs [q] Quit"
        fcol = (155, 185, 220)
    fc_s, _ = clip_vis(foot, cols)
    out.append(f"{bg((14, 18, 32))}{fg(fcol)}{fc_s:<{cols}}{RESET}")
    return "".join(out)


def _build_hud_panel(gs: GameState, st: Dict[str, int | float], panel_w: int, panel_h: int, auto_active: bool) -> List[str]:
    inner_w = panel_w - 2
    bc: RGB = (185, 55, 75) if gs.difficulty == "nightmare" else ((185, 140, 55) if gs.difficulty == "hard" else (70, 105, 165))
    pbg: RGB = (12, 16, 28)
    lines: List[str] = [f"{fg(bc)}╭{'─' * inner_w}╮{RESET}"]

    def row(content: str, vis_len: int) -> None:
        pad = " " * max(0, inner_w - vis_len)
        lines.append(f"{fg(bc)}│{RESET}{bg(pbg)}{content}{pad}{RESET}{fg(bc)}│{RESET}")

    def text_row(plain: str, color: RGB, bold: bool = False) -> None:
        cl, vw = clip_vis(plain, inner_w)
        st_b = BOLD if bold else ""
        row(f"{st_b}{fg(color)}{cl}{RESET}", vw)

    # 1. Hero & Vitals
    d_suffix = f" [{gs.difficulty.upper()}]" if gs.difficulty != "normal" else ""
    text_row(f" {gs.player.name} [{gs.cls.pack}] Lv.{gs.player.level}{d_suffix}", gs.cls.color, bold=True)
    bw = max(8, inner_w - 19)
    hp_bar = bar_str(gs.player.hp, gs.player.max_hp, bw)
    hp_txt = f" HP {gs.player.hp:>4}/{gs.player.max_hp:<4} "
    hp_col: RGB = (85, 245, 145) if gs.player.hp > gs.player.max_hp * 0.45 else ((255, 210, 65) if gs.player.hp > gs.player.max_hp * 0.22 else (255, 75, 95))
    row(f"{fg((220, 232, 245))}{hp_txt}{fg(hp_col)}{hp_bar}{RESET}", len(hp_txt) + bw)

    mp_bar = bar_str(gs.player.mp, gs.player.max_mp, bw)
    mp_txt = f" MP {gs.player.mp:>4}/{gs.player.max_mp:<4} "
    row(f"{fg((185, 215, 245))}{mp_txt}{fg((85, 185, 255))}{mp_bar}{RESET}", len(mp_txt) + bw)

    xp_bar = bar_str(gs.xp, gs.xp_to_next, bw)
    xp_txt = f" XP {gs.xp:>4}/{gs.xp_to_next:<4} "
    row(f"{fg((225, 210, 155))}{xp_txt}{fg((255, 215, 75))}{xp_bar}{RESET}", len(xp_txt) + bw)

    text_row(f" ATK:{st['atk']} DEF:{st['defense']} SP:{st['spell_pwr']} CRT:{int(st['crit']*100)}% LS:{int(st['lifesteal']*100)}%", (205, 222, 242))
    text_row(f" Kills:{gs.kills} Boss:{gs.bosses_slain} Gold:{gs.gold}g Pot:{sum(1 for it in gs.inventory if it.slot=='potion')}", (165, 195, 225))

    # Active Buffs
    if gs.player.buffs:
        b_s = " Buffs: " + " ".join(f"{k.upper()}({v}t)" for k, v in gs.player.buffs.items())
        text_row(b_s, (255, 225, 95), bold=True)

    # 2. Abilities [1][2][3]
    row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)
    text_row(" ABILITIES [1] [2] [3]", (95, 235, 255), bold=True)
    for idx, ab in enumerate(gs.cls.abilities, 1):
        cd = gs.player.cooldowns.get(ab.key, 0)
        if cd > 0:
            text_row(f" [{idx}] {ab.name:<16} CD:{cd}t", (135, 130, 150))
        elif gs.player.mp < ab.mp_cost:
            text_row(f" [{idx}] {ab.name:<16} {ab.mp_cost}MP!", (155, 125, 135))
        else:
            text_row(f" [{idx}] {ab.name:<16} {ab.mp_cost}MP RDY", (110, 245, 175))

    # 3. Boss / Nearby Threat Bar
    threats = nearby_threats(gs)
    boss_vis = [e for e in gs.enemies if e.alive and e.tier in ("major_boss", "boss", "miniboss") and gs.floor.visible[e.y][e.x]]
    boss_vis.sort(key=lambda e: (e.tier != "major_boss", e.tier != "boss"))
    focus_foe = boss_vis[0] if boss_vis else (threats[0] if threats else None)
    if focus_foe is not None and len(lines) < panel_h - 6:
        row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)
        tag = f"AI:{gs.auto_tactic[:3].upper()}" if auto_active else "TARGET"
        text_row(f" {tag}: {focus_foe.name}", (255, 115, 125), bold=True)
        ebw = max(8, inner_w - 16)
        eb = bar_str(focus_foe.hp, focus_foe.max_hp, ebw)
        et = f" {focus_foe.hp:>4}/{focus_foe.max_hp:<4} "
        row(f"{fg((255, 155, 160))}{et}{fg((255, 75, 95))}{eb}{RESET}", len(et) + ebw)
        if (auto_active or gs.autopilot) and gs.last_auto_reason and len(lines) < panel_h - 5:
            text_row(f" Plan: {gs.last_auto_reason}", (255, 225, 95))
    elif gs.autopilot and gs.last_auto_reason and len(lines) < panel_h - 6:
        row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)
        text_row(f" AUTOPILOT: {gs.last_auto_reason}", (95, 255, 210), bold=True)

    # 4. Minion Roster
    living_m = [m for m in gs.minions if m.alive]
    if len(lines) < panel_h - 5:
        row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)
        text_row(f" MINIONS ({len(living_m)}/{st['minion_cap']}) [{gs.minion_stance.upper()}]", (145, 245, 200), bold=True)
        for m in living_m[:4]:
            if len(lines) >= panel_h - 4:
                break
            ttl_s = f" {m.ttl}t" if m.ttl is not None else ""
            text_row(f"  {m.glyph} {m.name[:14]:<14} {m.hp}/{m.max_hp}HP{ttl_s}", m.color)
        if not living_m and len(lines) < panel_h - 4:
            text_row("  (None — cast summon skill!)", (105, 120, 145))

    # 5. Combat & Loot Log
    if len(lines) < panel_h - 2:
        row(f"{fg((50, 70, 105))}{'─' * inner_w}{RESET}", inner_w)
        log_slots = max(1, (panel_h - 1) - len(lines))
        for msg, col in gs.log[-log_slots:]:
            text_row(f" {msg}", col)

    while len(lines) < panel_h - 1:
        row("", 0)
    lines = lines[: panel_h - 1]
    lines.append(f"{fg(bc)}╰{'─' * inner_w}╯{RESET}")
    return lines
