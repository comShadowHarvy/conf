"""2D Raytraced / Pathtraced Visibility & Multi-Bounce Dynamic Lighting Engine.

Combines:
1. Exact 8-octant recursive shadowcasting for crisp, gap-free symmetric FOV.
2. Fine angular 2D pathtracing rays (with wall-hit diffuse bounce & multi-source
   torch/spell/player irradiance accumulation) so every visible tile has smooth
   physically-inspired colored lighting and realistic occlusion shadows!
"""

from __future__ import annotations

import math
from typing import List, Tuple

from .models import FloorMap, LightSource, RGB, TILE_FLOOR, TILE_WALL

# Octant multipliers for symmetric recursive shadowcasting
_MULT = (
    (1,  0,  0, -1, -1,  0,  0,  1),
    (0,  1, -1,  0,  0, -1,  1,  0),
    (0,  1,  1,  0,  0, -1, -1,  0),
    (1,  0,  0,  1, -1,  0,  0, -1),
)


def has_line_of_sight(fmap: FloorMap, x0: int, y0: int, x1: int, y1: int) -> bool:
    """Bresenham supercover-safe LOS check between two grid cells."""
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    cx, cy = x0, y0
    while True:
        if cx == x1 and cy == y1:
            return True
        if (cx != x0 or cy != y0) and fmap.is_opaque(cx, cy):
            return False
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            cx += sx
        if e2 < dx:
            err += dx
            cy += sy


def _cast_octant(
    fmap: FloorMap,
    ox: int,
    oy: int,
    row: int,
    start_slope: float,
    end_slope: float,
    radius: int,
    xx: int,
    xy: int,
    yx: int,
    yy: int,
    vis: List[List[bool]],
) -> None:
    if start_slope < end_slope:
        return
    r2 = radius * radius
    next_start = start_slope
    for j in range(row, radius + 1):
        dx = -j - 1
        dy = -j
        blocked = False
        while dx <= 0:
            dx += 1
            mx = ox + dx * xx + dy * xy
            my = oy + dx * yx + dy * yy
            l_slope = (dx - 0.5) / (dy + 0.5)
            r_slope = (dx + 0.5) / (dy - 0.5)
            if start_slope < r_slope:
                continue
            if end_slope > l_slope:
                break
            if dx * dx + dy * dy <= r2 and fmap.in_bounds(mx, my):
                vis[my][mx] = True
            if blocked:
                if fmap.is_opaque(mx, my):
                    next_start = r_slope
                    continue
                blocked = False
                start_slope = next_start
            else:
                if fmap.is_opaque(mx, my) and j < radius:
                    blocked = True
                    _cast_octant(fmap, ox, oy, j + 1, start_slope, l_slope, radius, xx, xy, yx, yy, vis)
                    next_start = r_slope
        if blocked:
            break


def _trace_light_rays(
    fmap: FloorMap,
    src: LightSource,
    accum_r: List[List[float]],
    accum_g: List[List[float]],
    accum_b: List[List[float]],
    tick: int,
    only_visible: bool = False,
) -> None:
    """2D pathtracing emitter with soft 1-bounce wall scatter for warm atmospheric lighting."""
    w, h = fmap.width, fmap.height
    rad = max(2.0, src.radius)
    flick = 1.0 + (0.09 * math.sin(tick * 0.65 + src.x * 1.7 + src.y * 2.3) if src.flicker else 0.0)
    inten = src.intensity * flick
    sr, sg, sb = src.color[0] * inten / 255.0, src.color[1] * inten / 255.0, src.color[2] * inten / 255.0

    # Stamp origin tile
    if fmap.in_bounds(src.x, src.y):
        accum_r[src.y][src.x] += sr
        accum_g[src.y][src.x] += sg
        accum_b[src.y][src.x] += sb

    # Emit rays around 360 degrees (density proportional to circumference for zero gaps)
    n_rays = max(48, int(rad * 12))
    step_sz = 0.45
    visited_stamp: set[Tuple[int, int]] = {(src.x, src.y)}
    vis_grid = fmap.visible

    for i in range(n_rays):
        ang = (2.0 * math.pi * i) / n_rays
        dx = math.cos(ang) * step_sz
        dy = math.sin(ang) * step_sz
        rx = src.x + 0.5
        ry = src.y + 0.5
        dist = 0.0
        bounced = False
        energy = 1.0

        while dist < rad and energy > 0.04:
            rx += dx
            ry += dy
            dist += step_sz
            ix, iy = int(rx), int(ry)
            if not (0 <= ix < w and 0 <= iy < h):
                break
            att = max(0.0, 1.0 - (dist / rad)) ** 1.45 * energy
            if (ix, iy) not in visited_stamp:
                visited_stamp.add((ix, iy))
                if not only_visible or vis_grid[iy][ix]:
                    accum_r[iy][ix] += sr * att
                    accum_g[iy][ix] += sg * att
                    accum_b[iy][ix] += sb * att

            if fmap.is_opaque(ix, iy):
                if bounced:
                    break
                # 1-bounce diffuse radiosity off lit wall back onto immediate neighbor floor!
                bounced = True
                energy *= 0.34
                # Reflect approximately back toward corridor
                px, py = int(rx - dx), int(ry - dy)
                if px != ix:
                    dx = -dx
                if py != iy:
                    dy = -dy
                rx += dx * 0.6
                ry += dy * 0.6


def compute_pathtraced_fov(
    fmap: FloorMap,
    px: int,
    py: int,
    vision_radius: int,
    player_light_color: RGB = (185, 225, 255),
    extra_lights: List[LightSource] | None = None,
    tick: int = 0,
    ambient: float = 0.24,
) -> None:
    """Update fmap.visible, fmap.explored, and per-tile RGB irradiance fmap.light_rgb."""
    w, h = fmap.width, fmap.height
    vis = [[False] * w for _ in range(h)]
    if fmap.in_bounds(px, py):
        vis[py][px] = True

    # 1. Exact symmetric shadowcasting for airtight visibility
    for octant in range(8):
        _cast_octant(
            fmap, px, py, 1, 1.0, 0.0, vision_radius,
            _MULT[0][octant], _MULT[1][octant], _MULT[2][octant], _MULT[3][octant],
            vis,
        )

    fmap.visible = vis
    exp = fmap.explored
    for y in range(h):
        vrow = vis[y]
        erow = exp[y]
        for x in range(w):
            if vrow[x]:
                erow[x] = True

    # 2. 2D Pathtraced Multi-Source Light Transport
    ar = [[0.0] * w for _ in range(h)]
    ag = [[0.0] * w for _ in range(h)]
    ab = [[0.0] * w for _ in range(h)]

    # Player lantern / arcane aura (dimmer, more oppressive shadows in Nightmare!)
    lantern_inten = 0.78 if ambient <= 0.14 else (0.86 if ambient <= 0.19 else 0.95)
    _trace_light_rays(
        fmap,
        LightSource(px, py, float(vision_radius) + 0.6, player_light_color, intensity=lantern_inten, flicker=False),
        ar, ag, ab, tick, only_visible=True,
    )

    # Dungeon torches & braziers within influence range of player
    max_torch_dist2 = (vision_radius + 8) ** 2
    for ls in fmap.lights:
        if (ls.x - px) ** 2 + (ls.y - py) ** 2 <= max_torch_dist2:
            _trace_light_rays(fmap, ls, ar, ag, ab, tick, only_visible=True)

    if extra_lights:
        for ls in extra_lights:
            if (ls.x - px) ** 2 + (ls.y - py) ** 2 <= max_torch_dist2:
                _trace_light_rays(fmap, ls, ar, ag, ab, tick, only_visible=True)

    # Combine with difficulty-scaled minimum visible ambient light
    amb = max(0.06, min(0.32, ambient))
    lrgb: List[List[RGB]] = [[(0, 0, 0)] * w for _ in range(h)]
    for y in range(h):
        vrow = vis[y]
        arow, grow, brow = ar[y], ag[y], ab[y]
        lrow = lrgb[y]
        for x in range(w):
            if vrow[x]:
                r = min(1.35, amb + arow[x])
                g = min(1.35, amb + grow[x])
                b = min(1.35, amb + 0.02 + brow[x])
                lrow[x] = (int(min(255, r * 215)), int(min(255, g * 215)), int(min(255, b * 215)))
    fmap.light_rgb = lrgb
