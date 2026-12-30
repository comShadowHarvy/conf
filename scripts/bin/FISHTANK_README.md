# 🐠 `fishtank` — Real-Time Terminal Aquarium & Ecosystem Simulator

A 24-bit true-color terminal aquarium simulator with a living coral reef ecosystem, **8 tropical reef fish species**, **5 active hunting predators**, friendly sea creatures (manta ray, sea turtle, octopus with ink cloud, seahorses, jellyfish, pearl clams, starfish, and crabs), a spotlight mini-submarine, interactive feeding & glass-tapping, live ocean currents, 4 lighting moods, and procedural underwater audio.

---

## Features

- **8 Tropical Reef Fish Species + Schooling Neon Tetras**:
  - Clownfish, Angelfish, Blue/Yellow Tang, Butterflyfish/Koi, Pufferfish (inflates defensively into a spiky ball when startled or threatened), Lionfish (venomous — predators steer clear!), Moorish Idol, and Lanternfish — plus a cohesive schooling swarm of Neon Tetras that parts dynamically around predators.
  - Natural schooling, darting toward dropped food pellets, fleeing from predators, and automatic reef restocking so the ecosystem stays lively.
- **5 Active Predators (`--predators normal|apex|peaceful`, or live `r`)**:
  - **Reef Shark**, **Barracuda**, **Swordfish**, **Moray Eel**, and **Deep-Sea Anglerfish**.
  - Predators actively stalk, lunge, and eat reef fish with scale-burst chomp animations and a live HUD hunt counter (`Eaten:`). Switch to `peaceful` anytime for a relaxing tank!
- **Rich Marine Life & Reef Scenery**:
  - Drifting jellyfish (`j`), gliding manta ray, sea turtle, octopus (releases an ink cloud when spooked), seahorses, seabed crabs, starfish, opening pearl clams, swaying kelp forests, coral formations, sunken treasure/decor (`c`), volumetric caustic sunbeams, and rising bubble streams (`b`).
- **Spotlight Mini-Submarine (`--sub` or `u`)**:
  - Patrols the tank casting a volumetric underwater headlight beam that illuminates dark `abyss` and `twilight` depths.
- **4 Lighting Moods (`t`)**: `reef` (bright tropical daylight), `twilight` (sunset dusk glow), `abyss` (deep bioluminescent dark ocean), and `koi` (warm serene pond palette).
- **Procedural Underwater Audio (`--sound` or `s`)**: Ambient water current and rising bubble pops streamed live via `pw-play`, `paplay`, or `aplay`.

*(Named `fishtank` rather than `fish` so it never shadows `/usr/bin/fish` in `$PATH`.)*

---

## Requirements

- **Python 3.10+** (standard library only — zero pip dependencies!)
- **24-bit true-color terminal** (Kitty, Alacritty, WezTerm, Ghostty, Foot, Konsole, etc.)
- **Optional audio**: `pw-play` (PipeWire), `paplay` (PulseAudio), or `aplay` (ALSA)

---

## Quick Start

```bash
# Default lively tropical reef
fishtank

# Deep bioluminescent abyss with spotlight mini-sub & all 5 apex predators
fishtank --theme abyss --predators apex --sub --sound

# Calm, peaceful koi pond (no predators)
fishtank --theme koi --predators peaceful --fish 20

# Reproducible reef layout with hidden HUD
fishtank --seed 7 --no-hud
```

---

## CLI Options

| Flag | Description |
|---|---|
| `--fish N` | Starting number of tropical reef fish |
| `--theme NAME` | Lighting mood: `reef`, `twilight`, `abyss`, `koi` (default: `reef`) |
| `--fps N` | Target frames per second (default: `24`, clamped `5`–`60`) |
| `--predators MODE` | Predator level: `normal`, `apex` (all 5 active), `peaceful` (none) |
| `--no-shark` | Alias for `--predators peaceful` |
| `--sub` | Start with the spotlight mini-submarine active |
| `--seed INT` | Random seed for reproducible seabed, coral, and kelp |
| `--no-hud` | Start with the bottom status bar hidden |
| `--sound` | Enable procedural underwater bubble & current audio |
| `--frames N` | Render a fixed number of frames and exit |

---

## Live Keyboard Controls

| Key | Action |
|---|---|
| `Space` or `f` | Drop a pinch of fish food (8 pellets) |
| `F` *(Shift+F)* | Feeding frenzy! Drop 20 pellets |
| `k` | Tap the aquarium glass (startles fish, puffs pufferfish, triggers octopus ink!) |
| `←` / `→` | Adjust ocean current flow left / right |
| `r` | Cycle predator mode (`normal` → `apex` → `peaceful`) |
| `u` | Toggle spotlight mini-submarine on / off |
| `b` | Release a burst of rising bubbles |
| `a` or `+` / `=` | Add a reef fish |
| `x` or `-` / `_` | Remove a reef fish |
| `j` | Toggle jellyfish |
| `c` | Toggle reef decor / props |
| `t` | Cycle lighting theme (`reef` → `twilight` → `abyss` → `koi`) |
| `g` | Regenerate reef seabed, coral, and kelp |
| `s` | Toggle procedural underwater audio on / off |
| `h` | Show / hide bottom HUD bar |
| `p` | Pause / Resume simulation |
| `q` | Quit cleanly |
