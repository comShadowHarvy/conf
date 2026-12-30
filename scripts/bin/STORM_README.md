# ⛈️ `storm` — Real-Time Terminal Storm & Extreme Weather Simulator

A 24-bit true-color terminal weather and landscape simulator featuring sculpted mountains, rolling hills, pine forests, a cozy hillside cabin with chimney smoke, downhill runoff streams, valley pools, dynamic clouds, wind gusts, rain, lightning & thunder, winter blizzards with snow accumulation/melt, **8 extreme weather modes**, and procedural audio.

---

## Features

- **Dynamic Terrain & Hydrology**:
  - Procedurally generated mountain silhouettes, rolling hills, pine trees, and a lit hillside cabin (`--seed` for reproducible worlds, `--flat` for flat ground).
  - Rainwater runs downhill along slopes, collects into valley pools, ripples with raindrop impacts, and slowly drains or overflows.
- **Rain, Wind, Clouds & Lightning**:
  - Multi-layer drifting storm clouds, angled wind-driven rain streaks, atmospheric haze, branched forked lightning bolts with sky illumination flashes, and realistic delayed thunder.
  - Auto-cycling weather intensity by default, or lock intensity and wind bias manually.
- **Live Winter / Blizzard Mode (`--winter` or `w`)**:
  - Smoothly transitions between rainstorms and winter blizzards with drifting snowflakes, accumulating snowpack on hills/rooftops, frost highlights, and gradual snowmelt back into runoff streams when toggled off.
- **8 Extreme Weather Events (`0`–`8` or `e`)**:
  - `1` **`tornado`** — Sweeping funnel cloud / waterspout with swirling debris
  - `2` **`hail`** — Heavy bouncing ice hailstones with ground impacts
  - `3` **`hurricane`** — Intense sustained cyclonic gale, horizontal rain sheets, and eye/wall gusts
  - `4` **`volcanic`** — Volcanic ashfall, glowing embers, and fiery dirty-thunderstorm lightning
  - `5` **`meteor`** — Blazing meteor shower streaking across the night sky
  - `6` **`aurora`** — Shimmering multi-band polar aurora ribbons dancing overhead
  - `7` **`sandstorm`** — Sweeping golden dust/sand walls rolling across the terrain
  - `8` **`tsunami`** — Massive surging wave wall crashing across the landscape
  - `0` **`none`** — Return to standard storm / winter cycle
- **4 Lighting Themes (`t`)**: `night`, `dusk`, `dawn`, `neon`.
- **Procedural Audio (`--sound` or `s`)**: Real-time synthesized rain patter, howling wind, and rolling thunder streamed directly to `pw-play`, `paplay`, or `aplay` (zero audio files required).

---

## Requirements

- **Python 3.10+** (standard library only — zero pip dependencies!)
- **24-bit true-color terminal** (Kitty, Alacritty, WezTerm, Ghostty, Foot, Konsole, etc.)
- **Optional audio**: `pw-play` (PipeWire), `paplay` (PulseAudio), or `aplay` (ALSA)

---

## Quick Start

```bash
# Default auto-cycling night storm with rolling hills & cabin
storm

# Enable procedural rain, wind & thunder sound
storm --sound

# Start in winter blizzard mode under dusk lighting
storm --winter --theme dusk --sound

# Launch straight into an extreme weather event
storm --extreme tornado --sound
storm --extreme aurora --theme night
storm --extreme volcanic --intensity 0.9

# Reproducible seed, clean cinema view (no HUD)
storm --seed 42 --no-hud
```

---

## CLI Options

| Flag | Description |
|---|---|
| `--intensity FLOAT` | Lock starting storm intensity (`0.05`–`1.0`); omit for auto-cycling weather |
| `--wind FLOAT` | Initial prevailing wind (`-1.0` left to `+1.0` right) |
| `--fps N` | Target frames per second (default: `24`, clamped `5`–`60`) |
| `--theme NAME` | Color theme: `night`, `dusk`, `dawn`, `neon` (default: `night`) |
| `--winter` | Start in winter blizzard mode |
| `--extreme MODE` | Start in an extreme event: `none`, `tornado`, `hail`, `hurricane`, `volcanic`, `meteor`, `aurora`, `sandstorm`, `tsunami` |
| `--seed INT` | Random seed for reproducible hills, trees, and cabin placement |
| `--flat` | Use a flat floor instead of rolling hills and valleys |
| `--no-cabin` | Start with the hillside cabin hidden |
| `--no-hud` | Start with the bottom status bar hidden |
| `--sound` | Enable procedural rain, wind, and thunder audio |
| `--frames N` | Render a fixed number of frames and exit (useful for testing/recording) |

---

## Live Keyboard Controls

| Key | Action |
|---|---|
| `↑` / `↓` or `+` / `-` | Increase / decrease storm intensity (disables auto-cycle) |
| `←` / `→` | Shift wind direction left / right |
| `Space` or `l` | Trigger a lightning bolt & thunder strike |
| `w` | Toggle **Winter Blizzard** ↔ **Rainstorm** (with snowmelt!) |
| `0`–`8` | Jump directly to an extreme weather mode (`0` = normal, `1`–`8` = events) |
| `e` | Cycle through extreme weather modes |
| `a` | Toggle automatic weather intensity cycling |
| `t` | Cycle color theme (`night` → `dusk` → `dawn` → `neon`) |
| `g` | Regenerate landscape (new hills, trees, and cabin) |
| `c` | Show / hide hillside cabin |
| `d` | Drain / clear pooled water |
| `s` | Toggle procedural storm audio on / off |
| `h` | Show / hide bottom HUD bar |
| `p` | Pause / Resume simulation |
| `q` | Quit cleanly |
