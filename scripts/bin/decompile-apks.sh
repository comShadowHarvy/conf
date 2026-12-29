#!/usr/bin/env bash
# ==============================================================================
# decompile-apks.sh - Batch Android APK Decompiler & Inspector
# ==============================================================================
# Runs apktool (resources/smali/manifest), jadx (Java source, with automatic
# minimal fallback), and DEX extraction across one or more APK files.
# ==============================================================================

set -euo pipefail

readonly PROG_NAME="${0##*/}"

# Defaults
OUTPUT_DIR=""
FORCE=false
RUN_APKTOOL=true
RUN_JADX=true
RUN_DEX=true
JADX_DEOBF=true
JADX_TIMEOUT=300
JADX_JOBS="$(nproc 2>/dev/null || echo 4)"
DRY_RUN=false
VERBOSE=false
QUIET=false
GROUPED=false
INSTALL_DEPS=false

# Colors (TTY-aware, respects NO_COLOR)
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
  C_RESET=$'\033[0m'
  C_BOLD=$'\033[1m'
  C_DIM=$'\033[2m'
  C_RED=$'\033[31m'
  C_GREEN=$'\033[32m'
  C_YELLOW=$'\033[33m'
  C_BLUE=$'\033[34m'
  C_CYAN=$'\033[36m'
else
  C_RESET="" C_BOLD="" C_DIM="" C_RED="" C_GREEN="" C_YELLOW="" C_BLUE="" C_CYAN=""
fi

info() { [[ "$QUIET" == true ]] && return 0; printf '%b[INFO]%b %s\n'  "$C_BLUE"   "$C_RESET" "$*"; }
ok()   { [[ "$QUIET" == true ]] && return 0; printf '%b  ✓%b %s\n'     "$C_GREEN"  "$C_RESET" "$*"; }
warn() { printf '%b  ⚠%b %s\n'     "$C_YELLOW" "$C_RESET" "$*" >&2; }
err()  { printf '%b  ✗%b %s\n'     "$C_RED"    "$C_RESET" "$*" >&2; }

has() { command -v "$1" >/dev/null 2>&1; }

usage() {
  cat <<EOF
${C_BOLD}Usage:${C_RESET}
  ${PROG_NAME} [options] [file.apk | directory ...]

${C_BOLD}Description:${C_RESET}
  Decompiles specified APK file(s) or all *.apk files in given directories
  (defaults to the current directory if no paths are given).

${C_BOLD}Steps (all enabled by default):${C_RESET}
  1. apktool  - Decoded AndroidManifest.xml, resources, and smali
  2. jadx     - Decompiled Java source (falls back to minimal flags on timeout/error)
  3. dex      - Raw classes*.dex files extracted via unzip

${C_BOLD}Options:${C_RESET}
  -o, --output DIR       Write output folders into DIR (default: next to each APK)
  -g, --grouped          Group outputs under <name>/{apktool,jadx,dex} instead of <name>-*
  -f, --force            Overwrite existing output directories instead of skipping
      --skip-apktool     Skip the apktool step
      --skip-jadx        Skip the jadx step
      --skip-dex         Skip raw DEX extraction
      --only STEP        Run only one step: apktool, jadx, or dex
      --no-deobf         Disable jadx --deobf (faster, keeps original short names)
  -t, --timeout SEC      Timeout per jadx pass in seconds (default: ${JADX_TIMEOUT})
  -j, --jobs N           Thread count for jadx (default: ${JADX_JOBS})
  -n, --dry-run          Preview APKs, target folders, and commands without running
  -I, --install-deps     Install required tools (java, unzip, apktool, jadx) and exit
                         (or continue decompiling if APK paths are also supplied)
  -v, --verbose          Show full tool output (instead of hiding behind logs)
  -q, --quiet            Minimal output (errors & warnings only)
  -h, --help             Show this help message

${C_BOLD}Examples:${C_RESET}
  ${PROG_NAME} --install-deps               # Install java, unzip, apktool, and jadx
  ${PROG_NAME}                              # Decompile all *.apk in current directory
  ${PROG_NAME} app.apk -o ./out --grouped   # Neat ./out/app/{apktool,jadx,dex}
  ${PROG_NAME} --only jadx --no-deobf *.apk # Fast Java source only
  ${PROG_NAME} -f -t 600 ./apks/            # Force re-decompile a folder with 10m timeout
EOF
}

human_size() {
  local f="$1" bytes
  bytes="$(stat -c%s -- "$f" 2>/dev/null || echo 0)"
  if (( bytes >= 1048576 )); then
    printf '%d.%d MiB' $(( bytes / 1048576 )) $(( (bytes % 1048576) * 10 / 1048576 ))
  elif (( bytes >= 1024 )); then
    printf '%d KiB' $(( bytes / 1024 ))
  else
    printf '%d B' "$bytes"
  fi
}

# Run a command, capturing output to a temp log unless --verbose is set.
# Prints the last few lines of stderr/stdout on failure so errors are never silent.
run_logged() {
  local label="$1"
  shift
  if [[ "$DRY_RUN" == true ]]; then
    printf '%b  [DRY-RUN]%b' "$C_CYAN" "$C_RESET"
    printf ' %q' "$@"
    printf '\n'
    return 0
  fi

  if [[ "$VERBOSE" == true ]]; then
    "$@"
    return $?
  fi

  local log_file rc=0
  log_file="$(mktemp /tmp/decompile-apks.XXXXXX.log)"
  "$@" >"$log_file" 2>&1 || rc=$?

  if (( rc != 0 )); then
    local tail_out
    tail_out="$(tail -n 6 "$log_file" 2>/dev/null || true)"
    if [[ -n "$tail_out" ]]; then
      printf '%b    --- %s error (exit %d) ---%b\n' "$C_DIM" "$label" "$rc" "$C_RESET" >&2
      printf '%s\n' "$tail_out" | sed 's/^/    /' >&2
    fi
  fi
  rm -f -- "$log_file"
  return "$rc"
}

check_tools() {
  local any_enabled=false
  local missing_any=false

  if [[ "$RUN_APKTOOL" == true ]]; then
    if ! has apktool; then
      warn "apktool not found in PATH — skipping apktool step."
      RUN_APKTOOL=false
      missing_any=true
    else
      any_enabled=true
    fi
  fi

  if [[ "$RUN_JADX" == true ]]; then
    if ! has jadx; then
      warn "jadx not found in PATH — skipping jadx step."
      RUN_JADX=false
      missing_any=true
    else
      any_enabled=true
    fi
  fi

  if [[ "$RUN_DEX" == true ]]; then
    if ! has unzip; then
      warn "unzip not found in PATH — skipping DEX extraction step."
      RUN_DEX=false
      missing_any=true
    else
      any_enabled=true
    fi
  fi

  if [[ "$missing_any" == true ]]; then
    info "Tip: run '${PROG_NAME} --install-deps' to install missing tools automatically."
  fi

  if [[ "$any_enabled" == false ]]; then
    err "No usable decompilation tools available for the selected steps."
    exit 1
  fi
}

run_install_cmd() {
  if [[ "$DRY_RUN" == true ]]; then
    printf '%b  [DRY-RUN]%b' "$C_CYAN" "$C_RESET"
    printf ' %q' "$@"
    printf '\n'
    return 0
  fi
  "$@"
}

install_deps() {
  info "Checking required APK decompilation tools (java, unzip, apktool, jadx)..."

  local need_java=false need_unzip=false need_apktool=false need_jadx=false
  has java    && ok "java: $(command -v java)"       || { warn "java: missing"; need_java=true; }
  has unzip   && ok "unzip: $(command -v unzip)"     || { warn "unzip: missing"; need_unzip=true; }
  has apktool && ok "apktool: $(command -v apktool)" || { warn "apktool: missing"; need_apktool=true; }
  has jadx    && ok "jadx: $(command -v jadx)"       || { warn "jadx: missing"; need_jadx=true; }

  if [[ "$need_java" == false && "$need_unzip" == false && "$need_apktool" == false && "$need_jadx" == false ]]; then
    ok "All required tools are already installed!"
    return 0
  fi

  if has paru || has yay || has pacman; then
    local -a arch_pkgs=()
    [[ "$need_java" == true ]]    && arch_pkgs+=(jdk-openjdk)
    [[ "$need_unzip" == true ]]   && arch_pkgs+=(unzip)
    [[ "$need_apktool" == true ]] && arch_pkgs+=(android-apktool)
    [[ "$need_jadx" == true ]]    && arch_pkgs+=(jadx)

    local helper=""
    for h in paru yay; do
      if has "$h"; then
        helper="$h"
        break
      fi
    done

    if [[ -n "$helper" ]]; then
      if [[ "$EUID" -eq 0 && "$DRY_RUN" == false ]]; then
        err "Do not run ${helper} as root — re-run as a normal user (sudo will be prompted)."
        return 1
      fi
      info "Installing packages via ${helper}: ${arch_pkgs[*]}"
      run_install_cmd "$helper" -S --needed "${arch_pkgs[@]}"
    else
      info "Installing packages via pacman: ${arch_pkgs[*]}"
      run_install_cmd sudo pacman -S --needed "${arch_pkgs[@]}"
    fi
  elif has apt-get; then
    local -a apt_pkgs=()
    [[ "$need_java" == true ]]    && apt_pkgs+=(default-jre-headless)
    [[ "$need_unzip" == true ]]   && apt_pkgs+=(unzip)
    [[ "$need_apktool" == true ]] && apt_pkgs+=(apktool)
    if (( ${#apt_pkgs[@]} > 0 )); then
      info "Installing packages via apt-get: ${apt_pkgs[*]}"
      run_install_cmd sudo apt-get update
      run_install_cmd sudo apt-get install -y "${apt_pkgs[@]}"
    fi
    if [[ "$need_jadx" == true ]]; then
      warn "jadx may not be in default apt repos — download from https://github.com/skylot/jadx/releases if unavailable."
    fi
  elif has dnf; then
    local -a dnf_pkgs=()
    [[ "$need_java" == true ]]    && dnf_pkgs+=(java-latest-openjdk-headless)
    [[ "$need_unzip" == true ]]   && dnf_pkgs+=(unzip)
    [[ "$need_apktool" == true ]] && dnf_pkgs+=(apktool)
    if (( ${#dnf_pkgs[@]} > 0 )); then
      info "Installing packages via dnf: ${dnf_pkgs[*]}"
      run_install_cmd sudo dnf install -y "${dnf_pkgs[@]}"
    fi
    if [[ "$need_jadx" == true ]]; then
      warn "jadx is not in default Fedora repos — download from https://github.com/skylot/jadx/releases."
    fi
  elif has brew; then
    local -a brew_pkgs=()
    [[ "$need_java" == true ]]    && brew_pkgs+=(openjdk)
    [[ "$need_apktool" == true ]] && brew_pkgs+=(apktool)
    [[ "$need_jadx" == true ]]    && brew_pkgs+=(jadx)
    if (( ${#brew_pkgs[@]} > 0 )); then
      info "Installing packages via Homebrew: ${brew_pkgs[*]}"
      run_install_cmd brew install "${brew_pkgs[@]}"
    fi
  else
    err "No supported package manager (paru, yay, pacman, apt-get, dnf, brew) detected."
    info "Install manually: java (OpenJDK), unzip, apktool, and jadx (https://github.com/skylot/jadx)."
    return 1
  fi

  if [[ "$DRY_RUN" == true ]]; then
    info "Dry run complete — no packages were installed."
    return 0
  fi

  local missing_after=0
  for tool in java unzip apktool jadx; do
    if has "$tool"; then
      ok "Verified ${tool}: $(command -v "$tool")"
    else
      err "Still missing after install: ${tool}"
      missing_after=$(( missing_after + 1 ))
    fi
  done
  (( missing_after == 0 ))
}

# Resolve target output path for a step
step_dir_for() {
  local parent="$1" base="$2" step="$3"
  if [[ "$GROUPED" == true ]]; then
    printf '%s/%s/%s' "$parent" "$base" "$step"
  else
    printf '%s/%s-%s' "$parent" "$base" "$step"
  fi
}

process_apk() {
  local apk="$1"
  local apk_dir apk_file base parent_dir size_str
  apk_dir="$(dirname -- "$apk")"
  apk_file="${apk##*/}"
  # Strip .apk case-insensitively
  base="${apk_file%.[aA][pP][kK]}"
  parent_dir="${OUTPUT_DIR:-$apk_dir}"
  size_str="$(human_size "$apk")"

  if [[ "$QUIET" == false ]]; then
    printf '\n%b==> %s%b %b(%s)%b\n' "$C_BOLD$C_YELLOW" "$apk" "$C_RESET" "$C_DIM" "$size_str" "$C_RESET"
  fi

  if [[ "$DRY_RUN" == false ]]; then
    mkdir -p -- "$parent_dir"
  fi

  # Count active steps for clean [i/N] progress labels
  local total_steps=0 cur_step=0 step_failures=0
  [[ "$RUN_APKTOOL" == true ]] && total_steps=$(( total_steps + 1 ))
  [[ "$RUN_JADX" == true ]]    && total_steps=$(( total_steps + 1 ))
  [[ "$RUN_DEX" == true ]]     && total_steps=$(( total_steps + 1 ))

  local apktool_dir jadx_dir dex_dir
  apktool_dir="$(step_dir_for "$parent_dir" "$base" "apktool")"
  jadx_dir="$(step_dir_for "$parent_dir" "$base" "jadx")"
  dex_dir="$(step_dir_for "$parent_dir" "$base" "dex")"

  # --- Step: apktool ---
  if [[ "$RUN_APKTOOL" == true ]]; then
    cur_step=$(( cur_step + 1 ))
    info "[${cur_step}/${total_steps}] Running apktool -> ${apktool_dir}"
    if [[ -d "$apktool_dir" && "$FORCE" == false ]]; then
      warn "${apktool_dir} already exists (use -f/--force to overwrite), skipping"
    else
      local t0=$SECONDS
      local -a cmd=(apktool d)
      [[ "$FORCE" == true ]] && cmd+=(-f)
      cmd+=("$apk" -o "$apktool_dir")
      if run_logged "apktool" "${cmd[@]}"; then
        ok "apktool completed in $(( SECONDS - t0 ))s: ${apktool_dir}"
      else
        err "apktool failed for ${apk}"
        step_failures=$(( step_failures + 1 ))
      fi
    fi
  fi

  # --- Step: jadx ---
  if [[ "$RUN_JADX" == true ]]; then
    cur_step=$(( cur_step + 1 ))
    info "[${cur_step}/${total_steps}] Running jadx (jobs=${JADX_JOBS}, timeout=${JADX_TIMEOUT}s) -> ${jadx_dir}"
    if [[ -d "$jadx_dir" && "$FORCE" == false ]]; then
      warn "${jadx_dir} already exists (use -f/--force to overwrite), skipping"
    else
      if [[ "$DRY_RUN" == false && "$FORCE" == true && -d "$jadx_dir" ]]; then
        rm -rf -- "$jadx_dir"
      fi
      local t0=$SECONDS
      local -a jadx_full=(jadx "$apk" -d "$jadx_dir" --show-bad-code -j "$JADX_JOBS")
      [[ "$JADX_DEOBF" == true ]] && jadx_full+=(--deobf)

      local -a full_cmd=("${jadx_full[@]}")
      has timeout && full_cmd=(timeout "$JADX_TIMEOUT" "${jadx_full[@]}")

      if run_logged "jadx" "${full_cmd[@]}"; then
        ok "jadx completed in $(( SECONDS - t0 ))s: ${jadx_dir}"
      else
        warn "Full jadx pass failed or timed out — retrying with minimal options..."
        if [[ "$DRY_RUN" == false ]]; then
          rm -rf -- "$jadx_dir"
        fi
        local -a jadx_min=(jadx "$apk" -d "$jadx_dir" --no-res --no-debug-info --no-imports --no-inline-anonymous -j "$JADX_JOBS")
        local -a min_cmd=("${jadx_min[@]}")
        has timeout && min_cmd=(timeout "$JADX_TIMEOUT" "${jadx_min[@]}")

        if run_logged "jadx (minimal)" "${min_cmd[@]}"; then
          ok "jadx (minimal) completed in $(( SECONDS - t0 ))s: ${jadx_dir}"
        else
          if [[ -d "$jadx_dir" ]] && [[ -n "$(find "$jadx_dir" -mindepth 1 -maxdepth 1 2>/dev/null | head -n 1)" ]]; then
            warn "jadx exited with errors, but partial output exists in ${jadx_dir}"
          else
            err "jadx failed with no output for ${apk}"
            [[ "$DRY_RUN" == false ]] && rm -rf -- "$jadx_dir" 2>/dev/null || true
          fi
          step_failures=$(( step_failures + 1 ))
        fi
      fi
    fi
  fi

  # --- Step: raw DEX extraction ---
  if [[ "$RUN_DEX" == true ]]; then
    cur_step=$(( cur_step + 1 ))
    info "[${cur_step}/${total_steps}] Extracting DEX files -> ${dex_dir}"
    if [[ -d "$dex_dir" && "$FORCE" == false ]]; then
      warn "${dex_dir} already exists (use -f/--force to overwrite), skipping"
    else
      if [[ "$DRY_RUN" == true ]]; then
        run_logged "unzip" unzip -q -o "$apk" '*.dex' -d "$dex_dir"
      else
        [[ "$FORCE" == true ]] && rm -rf -- "$dex_dir"
        mkdir -p -- "$dex_dir"
        if run_logged "unzip" unzip -q -o "$apk" '*.dex' -d "$dex_dir"; then
          local dex_count
          dex_count="$(find "$dex_dir" -type f -name '*.dex' | wc -l)"
          ok "Extracted ${dex_count} DEX file(s): ${dex_dir}"
        else
          rm -rf -- "$dex_dir" 2>/dev/null || true
          warn "No DEX files found in ${apk}"
        fi
      fi
    fi
  fi

  (( step_failures == 0 ))
}

collect_apks() {
  local -a inputs=("$@")
  APK_FILES=()

  if (( ${#inputs[@]} == 0 )); then
    inputs=(".")
  fi

  local item found
  for item in "${inputs[@]}"; do
    if [[ -d "$item" ]]; then
      while IFS= read -r -d '' found; do
        APK_FILES+=("$found")
      done < <(find "$item" -maxdepth 1 -type f -iname '*.apk' -print0 | sort -z)
    elif [[ -f "$item" ]]; then
      APK_FILES+=("$item")
    else
      err "Path not found: ${item}"
      exit 1
    fi
  done
}

parse_args() {
  INPUT_PATHS=()
  while (( $# > 0 )); do
    case "$1" in
      -o|--output)
        [[ $# -ge 2 ]] || { err "Option '$1' requires a directory."; exit 2; }
        OUTPUT_DIR="$2"
        shift 2
        ;;
      -g|--grouped)      GROUPED=true; shift ;;
      -f|--force)        FORCE=true; shift ;;
      --skip-apktool)    RUN_APKTOOL=false; shift ;;
      --skip-jadx)       RUN_JADX=false; shift ;;
      --skip-dex)        RUN_DEX=false; shift ;;
      --only)
        [[ $# -ge 2 ]] || { err "Option '--only' requires one of: apktool, jadx, dex."; exit 2; }
        RUN_APKTOOL=false; RUN_JADX=false; RUN_DEX=false
        case "$2" in
          apktool) RUN_APKTOOL=true ;;
          jadx)    RUN_JADX=true ;;
          dex)     RUN_DEX=true ;;
          *)       err "Invalid --only step '$2' (expected: apktool, jadx, or dex)."; exit 2 ;;
        esac
        shift 2
        ;;
      --no-deobf)        JADX_DEOBF=false; shift ;;
      -t|--timeout)
        [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || { err "Option '$1' requires a positive integer (seconds)."; exit 2; }
        JADX_TIMEOUT="$2"
        shift 2
        ;;
      -j|--jobs)
        [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || { err "Option '$1' requires a positive integer."; exit 2; }
        JADX_JOBS="$2"
        shift 2
        ;;
      -n|--dry-run)      DRY_RUN=true; shift ;;
      -I|--install-deps) INSTALL_DEPS=true; shift ;;
      -v|--verbose)      VERBOSE=true; shift ;;
      -q|--quiet)        QUIET=true; shift ;;
      -h|--help)         usage; exit 0 ;;
      --)                shift; INPUT_PATHS+=("$@"); break ;;
      -*)
        err "Unknown option: $1 (try '${PROG_NAME} --help')"
        exit 2
        ;;
      *)
        INPUT_PATHS+=("$1")
        shift
        ;;
    esac
  done
}

main() {
  parse_args "$@"

  if [[ "$QUIET" == false ]]; then
    printf '%b=== APK Decompiler ===%b\n' "$C_BOLD$C_GREEN" "$C_RESET"
  fi

  if [[ "$INSTALL_DEPS" == true ]]; then
    install_deps
    # If user ran `--install-deps` with no APK paths, exit cleanly after installing
    if (( ${#INPUT_PATHS[@]} == 0 )); then
      exit 0
    fi
    printf '\n'
  fi

  collect_apks "${INPUT_PATHS[@]}"

  if (( ${#APK_FILES[@]} == 0 )); then
    err "No APK files found."
    exit 1
  fi

  if [[ "$DRY_RUN" == false ]]; then
    check_tools
  fi

  info "Found ${#APK_FILES[@]} APK file(s)"

  local ok_apks=0 failed_apks=0 apk
  for apk in "${APK_FILES[@]}"; do
    if process_apk "$apk"; then
      ok_apks=$(( ok_apks + 1 ))
    else
      failed_apks=$(( failed_apks + 1 ))
    fi
  done

  if [[ "$QUIET" == false ]]; then
    printf '\n%b=== Complete: %d/%d APK(s) succeeded ===%b\n' \
      "$C_BOLD$C_GREEN" "$ok_apks" "${#APK_FILES[@]}" "$C_RESET"
  fi

  (( failed_apks == 0 ))
}

main "$@"
