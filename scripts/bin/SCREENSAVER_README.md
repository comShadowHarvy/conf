# ✦ `screensaver` — True-Color Terminal Screensaver Suite

A 24-bit true-color terminal screensaver anthology featuring **60 distinct scenes** that automatically rotate every **10 minutes** by default (10 full hours of unique visuals), built in **pure Python 3 standard library** with zero external dependencies.

Most scenes render on a custom Unicode half-block pixel canvas (`▀`) for **2× vertical true-color resolution**, smoothly adapting to any terminal size and live window resizes (`SIGWINCH`).

---

## Features

- **60 Distinct Scenes**: Spanning classic 90s screensavers (`pipes`, `logos`, `toasters`, `mystify`), autonomous AI arcade games (`pong`, `breakout`, `tetris`, `pacman`, `invaders`, `snake`), demoscene shaders & fractals (`plasma`, `tunnel`, `mandelbrot`, `julia`, `kaleidoscope`, `voronoi`, `wave3d`), physics & chaos simulations (`fire`, `lava`, `sand`, `pendulum`, `attractor`, `ripples`, `boids`, `newton`), space spectacles (`blackhole`, `galaxy`, `planets`, `nebula`, `warp`), and cozy nature scenes (`aurora`, `ocean`, `sakura`, `campfire`, `snow`, `lightning`, `aquarium`, `sunset`, `fireflies`).
- **Auto-Switching Every 10 Minutes**: Defaults to `-i 10m` (`600s`) with sequential cycling (`--order cycle`) or non-repeating shuffle (`--order random`), configurable down to seconds (`30s`) or disabled (`0`).
- **Interactive Live Scene Picker (`g`)**: Responsive 1–4 column overlay menu with automatic scrolling on smaller terminals and live scene descriptions.
- **Classic Screensaver Mode (`--exit-on-key`)**: Exits cleanly on the very first keypress, ideal for idle-hook launchers (`swayidle`, `hypridle`, `tmux`).
- **Optional HUD & Corner Clock**: Minimal zero-clutter full-screen view by default, with live toggles for a bottom status bar (`h`) and floating corner clock (`c`).
- **Zero Dependencies**: Pure Python 3 standard library — no `pip` packages, no `curses` quirks, cleanly restores terminal state & cursor on exit.

---

## Requirements

- **Python 3.8+** (standard library only)
- **24-bit true-color terminal** (Kitty, Alacritty, WezTerm, Ghostty, Foot, Konsole, etc.)

---

## Quick Start

```bash
# Start immediately (begins on 3D Pipes, switches every 10 minutes)
screensaver

# Shuffle all 60 scenes randomly every 10 minutes
screensaver -s random --order random

# Jump directly to a specific scene
screensaver -s blackhole
screensaver -s synthwave
screensaver -s toasters

# Switch scenes every 2 minutes with a floating corner clock
screensaver -i 2m --order random --clock

# Flying Logos with custom label text
screensaver -s logos --text "ARCH LINUX"

# Classic lock/idle screensaver mode (exit on any keypress)
screensaver -s random --order random --exit-on-key

# Print all 60 scenes with their keys and descriptions
screensaver --list
```

---

## CLI Options

| Flag | Description |
|---|---|
| `-s, --scene NAME` | Starting scene key or `random` (default: `pipes`; see `--list`) |
| `-i, --interval DUR` | Auto-switch interval: e.g. `10m` (default), `5m`, `30s`, `1h`, `600`, or `0` / `off` to stay on one scene |
| `--order {cycle,random}` | Scene transition order: `cycle` sequentially (default) or `random` (never repeats back-to-back) |
| `--text STRING` | Custom label text displayed in the bouncing `logos` scene |
| `--fps N` | Target frame rate, range `5`–`60` (default: `24`) |
| `--hud` | Start with the bottom status bar visible (toggle live with `h`) |
| `--clock` | Start with the floating top-right clock badge visible (toggle live with `c`) |
| `--exit-on-key` | Classic screensaver mode: exit immediately on any keypress |
| `--list` | List all 60 available scenes and exit |
| `--frames N` | Render a fixed number of frames and exit (useful for benchmarking/scripting) |

---

## Live Keyboard Controls

| Key | Action |
|---|---|
| `g` | Open / close the interactive **60-scene picker** |
| `Space` / `n` / `→` | Switch to the next scene immediately |
| `p` / `←` | Switch to the previous scene |
| `1`–`9`, `0` | Jump directly to scenes `1`–`10` |
| `a` | Toggle automatic scene switching on / off |
| `c` | Toggle the floating top-right clock badge |
| `h` | Toggle the bottom HUD status bar |
| `r` | Reset / re-seed the current scene |
| `q` / `Esc` / `Ctrl+C` | Quit cleanly and restore the terminal |

### Inside the `g` Scene Picker

| Key | Action |
|---|---|
| `↑` / `↓` or `k` / `j` | Move selection up / down (wraps around) |
| `←` / `→` or `h` / `l` | Jump between columns |
| `Enter` / `Space` | Launch the highlighted scene |
| `Esc` / `g` | Cancel and return to the current scene |
| `q` / `Ctrl+C` | Quit `screensaver` |

---

## All 60 Scenes

### Classic & Retro Screensavers
| # | Key | Title | Description |
|---:|---|---|---|
| 1 | `pipes` | **3D Pipes** | Classic colorful 3D-shaded snaking pipes with glowing joints |
| 2 | `logos` | **Flying Logos** | Bouncing neon logos with color shifts, trails & corner-hit celebrations |
| 4 | `matrix` | **Matrix Rain** | Cascading glowing phosphor digital code rain |
| 7 | `fireworks` | **Fireworks** | Launching rockets bursting into colorful gravity-driven explosions |
| 8 | `mystify` | **Mystify** | Classic bouncing neon polygon ribbons with echoing trails |
| 15 | `maze` | **Neon Maze** | Carves a neon labyrinth in real time, then races to solve it |
| 16 | `clock` | **Neon Clock** | Giant glowing retro LED digital clock with drifting fireflies |
| 22 | `synthwave` | **Synthwave Grid** | 80s outrun neon sunset sun & scrolling perspective wireframe grid |
| 24 | `radar` | **Phosphor Radar** | Rotating emerald sonar/air-traffic sweep with glowing fading blips |
| 35 | `city` | **Cyber Skyline** | Parallax cyberpunk city skyline with neon signs, lit windows & flying cars |
| 41 | `waveform` | **Audio Spectrum** | Pulsing 24-bit stereo equalizer bars with peak caps & neon oscilloscope |
| 46 | `toasters` | **Flying Toasters** | Classic 90s flapping chrome toasters & golden toast drifting across space |

### Autonomous AI Arcade
| # | Key | Title | Description |
|---:|---|---|---|
| 32 | `pong` | **AI Neon Pong** | Glowing cyberpunk AI-vs-AI arcade Pong with trails, sparks & scoreboard |
| 40 | `snake` | **AI Neon Snake** | Autonomous pathfinding neon rainbow snake hunting pulsing apples |
| 42 | `breakout` | **AI Breakout** | Autonomous neon arcade brick-breaker with comet trail & shattering shards |
| 43 | `tetris` | **AI Neon Tetris** | Autonomous lookahead-AI Tetris stacking neon blocks & clearing lines |
| 44 | `pacman` | **Chomp Maze** | Retro neon arcade maze with chomping hero, power pellets & chasing ghosts |
| 45 | `invaders` | **Space Invaders** | Marching pixel-art alien waves battling an autonomous neon laser turret |

### Demoscene, Fractals & Geometry
| # | Key | Title | Description |
|---:|---|---|---|
| 6 | `plasma` | **Neon Plasma** | Full-screen 24-bit demoscene sinusoidal plasma interference |
| 10 | `donut` | **3D Donut** | True-color rotating 3D torus with Lambertian lighting & stardust |
| 11 | `tunnel` | **3D Tunnel** | Demoscene 3D cylindrical neon hyperspace tunnel |
| 17 | `tesseract` | **4D Tesseract** | True 4D rotating hypercube projected through 3D into glowing neon lines |
| 21 | `lissajous` | **CRT Lissajous** | Glowing phosphor oscilloscope harmonic curves with persistence trails |
| 25 | `dna` | **DNA Helix** | Rotating 3D double helix with glowing color-coded base-pair rungs |
| 26 | `mandelbrot` | **Fractal Zoom** | Continuous 24-bit zoom into iconic Mandelbrot Set boundary spirals |
| 39 | `kaleidoscope` | **Kaleidoscope** | 8-fold radial stained-glass crystal mandala with morphing symmetry |
| 47 | `cube` | **3D Polyhedra** | Nested glowing 3D wireframe Platonic solids orbiting in true-color depth |
| 48 | `spirograph` | **Spirograph** | Precision neon hypotrochoid rose-curves traced with glowing phosphor pens |
| 49 | `voronoi` | **Neon Voronoi** | Drifting crystal Voronoi tessellation with glowing cell borders |
| 50 | `julia` | **Julia Morph** | Continuously morphing 24-bit Julia Set blooming into neon spirals |
| 51 | `wave3d` | **3D Mesh Wave** | Perspective 3D wireframe terrain riding glowing neon traveling ripples |
| 52 | `hexgrid` | **Hex Pulse** | Futuristic glowing honeycomb hex grid with expanding energy shockwaves |

### Physics, Chaos & Cellular Automata
| # | Key | Title | Description |
|---:|---|---|---|
| 5 | `fire` | **Retro Fire** | Smooth 24-bit half-block cellular Doom campfire flames |
| 9 | `life` | **Neon Life** | Conway's Game of Life with age-colored cells & fading afterglow |
| 12 | `lava` | **Lava Lamp** | Warm rising & sinking 24-bit glowing metaball wax blobs |
| 13 | `boids` | **Flocking Boids** | Emergent murmuration swarm following separation, alignment & cohesion |
| 23 | `ants` | **Langton's Ants** | Four colorful Langton's ants building fractals & infinite highways |
| 27 | `sand` | **Falling Sand** | Layered colorful falling-sand physics building dunes & hourglass avalanches |
| 29 | `globe` | **Plasma Globe** | Glass plasma orb shooting crackling violet & cyan lightning tendrils |
| 30 | `pendulum` | **Double Pendulum** | Twin chaotic double pendulums diverging with glowing neon trails |
| 36 | `ripples` | **Zen Pond** | Real 2D wave-equation pond with interfering raindrop water ripples |
| 37 | `attractor` | **Lorenz Chaos** | Orbiting 3D Lorenz strange attractor painting glowing neon butterfly wings |
| 60 | `newton` | **Newton's Cradle** | Gleaming chrome Newton's Cradle swinging with elastic momentum transfer |

### Space & Sci-Fi
| # | Key | Title | Description |
|---:|---|---|---|
| 3 | `starfield` | **3D Starfield** | Deep-space 3D warp starfield with parallax velocity streaks |
| 20 | `galaxy` | **Spiral Galaxy** | Hundreds of stars orbiting a golden core along glowing spiral arms |
| 28 | `blackhole` | **Black Hole** | Relativistic black hole with glowing photon ring & lensed accretion disk |
| 33 | `planets` | **Solar System** | Tilted 3D solar system orrery with glowing Sun, 8 planets & Saturn's rings |
| 58 | `warp` | **Hyperspace Jump** | Sci-fi light-speed hyperspace jump cycling between cruise & warp streaks |
| 59 | `nebula` | **Cosmic Nebula** | Billowing deep-space violet, teal & gold gas clouds with bright stars |

### Nature, Weather & Cozy Scenes
| # | Key | Title | Description |
|---:|---|---|---|
| 14 | `rain` | **Neon Rain** | Slanted cyberpunk rain streaks with shimmering puddle ripples |
| 18 | `aurora` | **Aurora Borealis** | Shimmering emerald & violet Northern Lights dancing over a pine ridge |
| 19 | `ocean` | **Moonlit Ocean** | Rolling twilight ocean swells with shimmering moonlight reflection |
| 31 | `sakura` | **Sakura Breeze** | Moonlit cherry-blossom branches shedding fluttering pink petals over a pond |
| 34 | `jellyfish` | **Neon Jellyfish** | Bioluminescent deep-sea jellyfish pulsing upward with flowing tentacles |
| 38 | `campfire` | **Starry Campfire** | Cozy midnight pine clearing with crackling campfire, embers & shooting stars |
| 53 | `snow` | **Winter Snowfall** | Peaceful snowy midnight forest with cozy glowing cabin & chimney smoke |
| 54 | `lightning` | **Thunderstorm** | Dramatic midnight storm clouds, slanted rain & branching forked lightning |
| 55 | `aquarium` | **Pixel Reef** | Sun-dappled turquoise coral reef with swaying kelp, bubbles & tropical fish |
| 56 | `sunset` | **Tropical Sunset** | Glowing tropical horizon with swaying silhouetted palms, waves & seabirds |
| 57 | `fireflies` | **Firefly Meadow** | Summer twilight meadow with swaying tall grass & blinking golden fireflies |

---

## Tips

- **Smooth Performance**: Every scene is tuned to render in a few milliseconds per frame; for ultra-large 4K terminal windows, `--fps 20` or `--fps 18` keeps CPU usage near idle while staying smooth.
- **Custom Corner Logo**: Pass `--text "YOUR NAME"` when running `screensaver -s logos` (or while rotating through all scenes) to bounce your custom text alongside the built-in logos.
- **tmux Idle Screensaver**: You can hook `screensaver` into `tmux`'s `lock-command` with `set -g lock-command "screensaver -s random --order random --exit-on-key"`.
