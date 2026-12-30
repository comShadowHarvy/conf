# ♫ `sortviz` — Terminal Sorting Algorithm Visualizer & MIDI Synthesizer

A 24-bit true-color terminal visualizer for **40 sorting algorithms** with a built-in Standard MIDI File (`.mid`) parser and real-time polyphonic audio synthesizer.

Every time a sorting algorithm reads, compares, swaps, or writes an element, `sortviz` plays that value's musical tone live — and when you pass a `.mid` file, it literally **unscrambles the song** note by note until the final green verification sweep plays the sorted melody back with its real rhythm.

---

## Features

- **40 Sorting Algorithms**: From `quicksort`, `dualpivot`, `introsort`, `mergesort`, `timsort`, `smoothsort`, and `bitonic` / `batcher` sorting networks, down to `radix`, `american_flag`, `flash`, `gravity`, `pancake`, `cycle`, `stooge`, `slowsort`, `bozo`, and `bogo`.
- **Standard MIDI File (`.mid` / `.midi`) Input** *(pure Python, zero external MIDI libraries)*:
  - **Song Unscramble (`--midi-mode song`, default)**: Shuffles the melody notes and plays each bar's real MIDI pitch as the algorithm moves it back into chronological order.
  - **Pitch Sort (`--midi-mode pitch`)**: Starts in the song's natural note order and sorts notes from lowest to highest pitch.
  - **Multi-Track Inspector (`--list-tracks`)**: Shows track numbers, track names, General MIDI instruments, note counts, and pitch ranges; switch tracks live with `v`.
  - **Contiguous Melody Window (`--window contiguous`) & Rhythm Playback**: Preserves recognizable song phrases (step forward/backward live with `[` / `]`) and uses the MIDI tempo map during the final verification sweep.
  - **Built-in Demo MIDI Generator (`--make-demo-midi`)**: Creates playable `.mid` files (`tetris`, `ode`, `fur_elise`) for instant testing.
- **Low-Latency Polyphonic Tone Synth**: Streams 16-bit 44.1 kHz PCM directly to `pw-play`, `paplay`, or `aplay` with 5 switchable waveforms (`triangle`, `sine`, `bell`, `chiptune`, `saw`).
- **8× Sub-Cell True-Color Graphics**: Smooth fractional Unicode vertical bars (`▁▂▃▄▅▆▇█`) with 4 color themes (`Neon`, `Sunset`, `Aurora`, `Emerald`) and live highlight states:
  - **Gold** — Read / Compare
  - **Hot Pink** — Swap / Write
  - **Cyan** — Pivot / Marker
  - **Emerald** — Verified Sorted
- **Live 40-Algorithm Picker (`g`)**: Jump straight to any algorithm from an interactive 2-column overlay menu.

---

## Requirements

- **Python 3.10+**
- **`numpy`** *(optional, recommended for multi-waveform synth; falls back to pure-Python sine synthesis)*
- **Audio sink**: `pw-play` (PipeWire), `paplay` (PulseAudio), or `aplay` (ALSA) for sound (use `--mute` for silent mode)
- **24-bit true-color terminal** (Kitty, Alacritty, WezTerm, Ghostty, Foot, Konsole, etc.)

---

## Quick Start

```bash
# Run immediately with a pentatonic scale
sortviz

# Auto-showcase through algorithms back-to-back
sortviz --all

# Inspect tracks in a multi-track MIDI file
sortviz "song.mid" --list-tracks

# Unscramble a specific MIDI track with custom synth tone
sortviz "song.mid" --track 3 --tone bell

# Sort a MIDI file's notes from lowest to highest pitch
sortviz "song.mid" --midi-mode pitch

# Generate a demo MIDI file and run it
sortviz --make-demo-midi /tmp/tetris.mid --demo-song tetris
sortviz /tmp/tetris.mid -a bitonic --tone chiptune
```

---

## CLI Options

| Flag | Description |
|---|---|
| `midi_file` | Optional `.mid` / `.midi` file whose notes are sorted and played |
| `-a, --algo NAME` | Starting algorithm (default: `quicksort`; see `--list-algos`) |
| `--all` | Showcase mode: automatically cycles through 36 algorithms (skips `stooge`, `slowsort`, `bozo`, `bogo`) |
| `-n, --size N` | Number of bars (default: auto-fit terminal width) |
| `--speed OPS` | Operations per second (default: `65`) |
| `--midi-mode {song,pitch}` | `song` unscrambles into original order (default); `pitch` sorts low → high |
| `--track N` | Load a specific MIDI track index (default: all melodic tracks merged, drums skipped) |
| `--list-tracks` | List all melodic tracks in the MIDI file with GM instrument & pitch range, then exit |
| `--window {contiguous,span}` | `contiguous` slices a recognizable phrase (default); `span` samples evenly across the whole file |
| `--offset N` | Starting note offset for `--window contiguous` (default: `0`) |
| `--scale NAME` | Musical scale when no MIDI is given: `pentatonic`, `major`, `minor`, `chromatic`, `continuous` |
| `--dist NAME` | Initial distribution: `random`, `reversed`, `nearly_sorted`, `few_unique`, `sawtooth` |
| `--tone NAME` | Synth waveform: `triangle`, `sine`, `bell`, `chiptune`, `saw` |
| `--volume FLOAT` | Audio gain `0.05`–`0.8` (default: `0.28`) |
| `--mute`, `--no-audio` | Run silently without audio |
| `--make-demo-midi FILE` | Generate a playable demo MIDI file and exit |
| `--demo-song NAME` | Song for `--make-demo-midi`: `tetris`, `ode`, `fur_elise` |
| `--list-algos` | Print all 40 sorting algorithms and exit |

---

## Live Keyboard Controls

| Key | Action |
|---|---|
| `g` | Open interactive 40-algorithm picker overlay (`↑↓←→` / `hjkl` + `Enter`) |
| `a` / `←` `→` | Cycle previous / next sorting algorithm |
| `Space` | Pause / Resume |
| `n` | Single-step one operation while paused |
| `r` | Reshuffle / Restart current algorithm |
| `+` / `-` or `↑` / `↓` | Increase / decrease speed (`ops/s`) |
| `t` | Cycle synth waveform (`triangle` → `sine` → `bell` → `chiptune` → `saw`) |
| `k` | Toggle MIDI mode (`Song` ↔ `Pitch`) or cycle scale |
| `v` | Cycle MIDI track live (`All` → `T1` → `T2` → …) |
| `[` / `]` | Jump to previous / next MIDI melody phrase (`offset`) |
| `w` | Toggle MIDI window (`contiguous` ↔ `span`) |
| `d` | Cycle initial array distribution |
| `c` | Cycle color theme (`Neon` / `Sunset` / `Aurora` / `Emerald`) |
| `m` | Mute / Unmute audio |
| `q` / `Esc` | Quit cleanly |

---

## Included Sorting Algorithms (40)

- **Comparison `O(n log n)`**: `quicksort`, `dualpivot`, `introsort`, `mergesort`, `bottomup_merge`, `timsort`, `heapsort`, `ternary_heap`, `smoothsort`, `tournament`, `patience`, `tree`
- **Networks & Sub-Quadratic**: `shellsort`, `bitonic`, `batcher`, `circle`, `comb`
- **Non-Comparison / Distribution**: `radix` (LSD), `radix_msd` (MSD), `american_flag`, `flash`, `counting`, `pigeonhole`, `bucket`, `gravity` (Bead Sort)
- **Classic Quadratic `O(n²)`**: `binary_ins`, `insertion`, `cocktail`, `oddeven`, `double_sel`, `selection`, `cycle`, `pancake`, `strand`, `bubble`, `gnome`
- **Novelty / Esoteric**: `stooge`, `slowsort`, `bozo`, `bogo`
