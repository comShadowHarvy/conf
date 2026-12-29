#!/usr/bin/env bash
# ==============================================================================
# build-optimized-apk.sh - Parallel APK Image Optimizer, Builder & Zipaligner
# ==============================================================================
# Optimizes PNG/JPEG resources (safely skipping Android *.9.png 9-patch assets),
# rebuilds the APK with apktool, and page-aligns it with zipalign.
# ==============================================================================

set -euo pipefail

readonly PROG_NAME="${0##*/}"

# Defaults
INPUT_DIR=""
OUTPUT_APK=""
FORCE=false
SKIP_IMAGES=false
LOSSLESS=false
SKIP_ZIPALIGN=false
PNG_QUALITY="85-95"
PNG_LEVEL=2
JPG_QUALITY=90
JOBS="$(nproc 2>/dev/null || echo 4)"
INSTALL_DEPS=false
DRY_RUN=false
VERBOSE=false
QUIET=false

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

# Temp files cleaned up automatically on exit/interrupt
declare -a TEMP_FILES=()
cleanup() {
  local f
  for f in "${TEMP_FILES[@]:-}"; do
    [[ -n "$f" && -e "$f" ]] && rm -rf -- "$f" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

usage() {
  cat <<EOF
${C_BOLD}Usage:${C_RESET}
  ${PROG_NAME} [options] <apktool-directory>

${C_BOLD}Description:${C_RESET}
  Optimizes PNG and JPEG resources in parallel (automatically preserving
  Android *.9.png 9-patch assets), rebuilds the APK via apktool, and aligns
  it with zipalign.

${C_BOLD}Options:${C_RESET}
  -o, --output FILE       Output APK path (default: <dir>-optimized.apk)
  -f, --force             Overwrite existing output APK
      --skip-images       Skip PNG/JPEG optimization (fast rebuild)
      --lossless          Skip lossy pngquant (lossless optipng + metadata strip only)
      --png-quality R     pngquant quality range (default: ${PNG_QUALITY})
      --png-level N       optipng optimization level 0-7 (default: ${PNG_LEVEL})
      --jpg-quality N     jpegoptim max quality 1-100 (default: ${JPG_QUALITY})
      --skip-zipalign     Skip zipalign step
  -j, --jobs N            Parallel workers for image optimization (default: ${JOBS})
  -I, --install-deps      Install required & optional tools (apktool, zipalign,
                          optipng, pngquant, jpegoptim)
  -n, --dry-run           Preview actions without modifying images or building
  -v, --verbose           Show full tool output
  -q, --quiet             Minimal output (errors & warnings only)
  -h, --help              Show this help message

${C_BOLD}Examples:${C_RESET}
  ${PROG_NAME} --install-deps                     # Install all required/optional tools
  ${PROG_NAME} myapp-apktool/                     # Optimize, build & zipalign
  ${PROG_NAME} --skip-images -f myapp-apktool     # Fast rebuild without touching images
  ${PROG_NAME} --lossless --png-level 5 myapp-apktool -o release.apk
EOF
}

# Locate zipalign in PATH or common Android SDK build-tools directories
find_zipalign() {
  if has zipalign; then
    command -v zipalign
    return 0
  fi
  local candidate
  for root in "${ANDROID_HOME:-}" "${ANDROID_SDK_ROOT:-}" "$HOME/Android/Sdk" "/opt/android-sdk"; do
    [[ -n "$root" && -d "$root/build-tools" ]] || continue
    candidate="$(find "$root/build-tools" -maxdepth 2 -type f -name zipalign 2>/dev/null | sort -V | tail -n 1 || true)"
    if [[ -n "$candidate" && -x "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  return 1
}

human_bytes() {
  local bytes="$1"
  if (( bytes >= 1048576 )); then
    printf '%d.%d MiB' $(( bytes / 1048576 )) $(( (bytes % 1048576) * 10 / 1048576 ))
  elif (( bytes >= 1024 )); then
    printf '%d.%d KiB' $(( bytes / 1024 )) $(( (bytes % 1024) * 10 / 1024 ))
  else
    printf '%d B' "$bytes"
  fi
}

dir_bytes() {
  local d="$1"
  [[ -d "$d" ]] || { echo 0; return; }
  du -sb -- "$d" 2>/dev/null | awk '{print $1}' || echo 0
}

run_cmd() {
  if [[ "$DRY_RUN" == true ]]; then
    printf '%b  [DRY-RUN]%b' "$C_CYAN" "$C_RESET"
    printf ' %q' "$@"
    printf '\n'
    return 0
  fi
  "$@"
}

run_logged() {
  local label="$1"
  shift
  if [[ "$DRY_RUN" == true ]]; then
    run_cmd "$@"
    return 0
  fi
  if [[ "$VERBOSE" == true ]]; then
    "$@"
    return $?
  fi
  local log_file rc=0
  log_file="$(mktemp /tmp/build-apk.XXXXXX.log)"
  TEMP_FILES+=("$log_file")
  "$@" >"$log_file" 2>&1 || rc=$?
  if (( rc != 0 )); then
    local tail_out
    tail_out="$(tail -n 10 "$log_file" 2>/dev/null || true)"
    if [[ -n "$tail_out" ]]; then
      printf '%b    --- %s error (exit %d) ---%b\n' "$C_DIM" "$label" "$rc" "$C_RESET" >&2
      printf '%s\n' "$tail_out" | sed 's/^/    /' >&2
    fi
  fi
  rm -f -- "$log_file"
  return "$rc"
}

install_deps() {
  info "Checking APK build & optimization tools..."

  local need_apktool=false need_zipalign=false need_optipng=false need_pngquant=false need_jpegoptim=false
  local za_path=""
  za_path="$(find_zipalign || true)"

  has apktool    && ok "apktool: $(command -v apktool)"     || { warn "apktool: missing"; need_apktool=true; }
  [[ -n "$za_path" ]] && ok "zipalign: ${za_path}"          || { warn "zipalign: missing"; need_zipalign=true; }
  has optipng    && ok "optipng: $(command -v optipng)"     || { warn "optipng: missing"; need_optipng=true; }
  has pngquant   && ok "pngquant: $(command -v pngquant)"   || { warn "pngquant: missing"; need_pngquant=true; }
  has jpegoptim  && ok "jpegoptim: $(command -v jpegoptim)" || { warn "jpegoptim: missing"; need_jpegoptim=true; }

  if [[ "$need_apktool" == false && "$need_zipalign" == false && "$need_optipng" == false && "$need_pngquant" == false && "$need_jpegoptim" == false ]]; then
    ok "All required and optional tools are already installed!"
    return 0
  fi

  if has paru || has yay || has pacman; then
    local -a arch_pkgs=()
    [[ "$need_apktool" == true ]]   && arch_pkgs+=(android-apktool)
    [[ "$need_zipalign" == true ]]  && arch_pkgs+=(android-sdk-build-tools)
    [[ "$need_optipng" == true ]]   && arch_pkgs+=(optipng)
    [[ "$need_pngquant" == true ]]  && arch_pkgs+=(pngquant)
    [[ "$need_jpegoptim" == true ]] && arch_pkgs+=(jpegoptim)

    local helper=""
    for h in paru yay; do
      if has "$h"; then
        helper="$h"
        break
      fi
    done

    if [[ -n "$helper" ]]; then
      if [[ "$EUID" -eq 0 && "$DRY_RUN" == false ]]; then
        err "Do not run ${helper} as root — re-run as a normal user."
        return 1
      fi
      info "Installing packages via ${helper}: ${arch_pkgs[*]}"
      run_cmd "$helper" -S --needed "${arch_pkgs[@]}"
    else
      info "Installing packages via pacman: ${arch_pkgs[*]}"
      run_cmd sudo pacman -S --needed "${arch_pkgs[@]}"
    fi
  elif has apt-get; then
    local -a apt_pkgs=()
    [[ "$need_apktool" == true ]]   && apt_pkgs+=(apktool)
    [[ "$need_zipalign" == true ]]  && apt_pkgs+=(zipalign)
    [[ "$need_optipng" == true ]]   && apt_pkgs+=(optipng)
    [[ "$need_pngquant" == true ]]  && apt_pkgs+=(pngquant)
    [[ "$need_jpegoptim" == true ]] && apt_pkgs+=(jpegoptim)
    info "Installing packages via apt-get: ${apt_pkgs[*]}"
    run_cmd sudo apt-get update
    run_cmd sudo apt-get install -y "${apt_pkgs[@]}"
  elif has dnf; then
    local -a dnf_pkgs=()
    [[ "$need_apktool" == true ]]   && dnf_pkgs+=(apktool)
    [[ "$need_optipng" == true ]]   && dnf_pkgs+=(optipng)
    [[ "$need_pngquant" == true ]]  && dnf_pkgs+=(pngquant)
    [[ "$need_jpegoptim" == true ]] && dnf_pkgs+=(jpegoptim)
    if (( ${#dnf_pkgs[@]} > 0 )); then
      info "Installing packages via dnf: ${dnf_pkgs[*]}"
      run_cmd sudo dnf install -y "${dnf_pkgs[@]}"
    fi
    [[ "$need_zipalign" == true ]] && warn "Install Android SDK build-tools for zipalign on Fedora."
  elif has brew; then
    local -a brew_pkgs=()
    [[ "$need_apktool" == true ]]   && brew_pkgs+=(apktool)
    [[ "$need_optipng" == true ]]   && brew_pkgs+=(optipng)
    [[ "$need_pngquant" == true ]]  && brew_pkgs+=(pngquant)
    [[ "$need_jpegoptim" == true ]] && brew_pkgs+=(jpegoptim)
    if (( ${#brew_pkgs[@]} > 0 )); then
      info "Installing packages via Homebrew: ${brew_pkgs[*]}"
      run_cmd brew install "${brew_pkgs[@]}"
    fi
    [[ "$need_zipalign" == true ]] && warn "Install Android SDK build-tools for zipalign on macOS."
  else
    err "No supported package manager detected (paru, yay, pacman, apt-get, dnf, brew)."
    return 1
  fi

  if [[ "$DRY_RUN" == true ]]; then
    info "Dry run complete — no packages were installed."
    return 0
  fi

  has apktool && ok "Verified apktool: $(command -v apktool)" || warn "apktool still missing"
  za_path="$(find_zipalign || true)"
  [[ -n "$za_path" ]] && ok "Verified zipalign: ${za_path}" || warn "zipalign still missing (check PATH or ANDROID_HOME/build-tools)"
  has optipng   && ok "Verified optipng: $(command -v optipng)"     || warn "optipng still missing"
  has pngquant  && ok "Verified pngquant: $(command -v pngquant)"   || warn "pngquant still missing"
  has jpegoptim && ok "Verified jpegoptim: $(command -v jpegoptim)" || warn "jpegoptim still missing"
}

optimize_images() {
  local res_dir="${INPUT_DIR}/res"
  if [[ ! -d "$res_dir" ]]; then
    info "No res/ directory found — skipping image optimization."
    return 0
  fi

  local before_bytes after_bytes
  before_bytes="$(dir_bytes "$res_dir")"

  # --- PNG Optimization (safely excluding Android *.9.png 9-patch files!) ---
  local png_count ninepatch_count
  png_count="$(find "$res_dir" -type f -iname '*.png' ! -iname '*.9.png' 2>/dev/null | wc -l)"
  ninepatch_count="$(find "$res_dir" -type f -iname '*.9.png' 2>/dev/null | wc -l)"

  info "[1/3] Optimizing PNG images: ${png_count} eligible (${ninepatch_count} *.9.png 9-patch assets preserved untouched)"

  if (( png_count > 0 )); then
    local use_pq=false use_op=false
    [[ "$LOSSLESS" == false ]] && has pngquant && use_pq=true
    has optipng && use_op=true

    if [[ "$use_pq" == false && "$use_op" == false ]]; then
      warn "Neither pngquant nor optipng found — skipping PNG optimization (run '${PROG_NAME} --install-deps')."
    else
      local t0=$SECONDS
      if [[ "$use_pq" == true ]]; then
        info "  Running pngquant (quality=${PNG_QUALITY}, jobs=${JOBS})..."
        if [[ "$DRY_RUN" == true ]]; then
          run_cmd pngquant --quality="$PNG_QUALITY" --speed 3 --skip-if-larger --force --ext .png "<${png_count} PNGs>"
        else
          # Exit code 98/99 from pngquant (skipped/below quality) is normal, so swallow per-file non-fatal rc
          find "$res_dir" -type f -iname '*.png' ! -iname '*.9.png' -print0 \
            | xargs -0 -r -n 1 -P "$JOBS" bash -c 'pngquant --quality="$1" --speed 3 --skip-if-larger --force --ext .png "$2" >/dev/null 2>&1 || true' _ "$PNG_QUALITY"
        fi
      fi

      if [[ "$use_op" == true ]]; then
        info "  Running optipng (-o${PNG_LEVEL}, jobs=${JOBS})..."
        if [[ "$DRY_RUN" == true ]]; then
          run_cmd optipng -o"$PNG_LEVEL" -quiet "<${png_count} PNGs>"
        else
          find "$res_dir" -type f -iname '*.png' ! -iname '*.9.png' -print0 \
            | xargs -0 -r -n 1 -P "$JOBS" bash -c 'optipng -o"$1" -quiet "$2" >/dev/null 2>&1 || true' _ "$PNG_LEVEL"
        fi
      fi
      ok "PNG optimization finished in $(( SECONDS - t0 ))s"
    fi
  fi

  # --- JPEG Optimization ---
  local jpg_count
  jpg_count="$(find "$res_dir" -type f \( -iname '*.jpg' -o -iname '*.jpeg' \) 2>/dev/null | wc -l)"
  info "[2/3] Optimizing JPEG images: ${jpg_count} found"

  if (( jpg_count > 0 )); then
    if ! has jpegoptim; then
      warn "jpegoptim not found — skipping JPEG optimization (run '${PROG_NAME} --install-deps')."
    else
      local t0=$SECONDS
      local -a j_args=(--strip-all --quiet)
      [[ "$LOSSLESS" == false ]] && j_args+=(--max="$JPG_QUALITY")
      if [[ "$DRY_RUN" == true ]]; then
        run_cmd jpegoptim "${j_args[@]}" "<${jpg_count} JPEGs>"
      else
        find "$res_dir" -type f \( -iname '*.jpg' -o -iname '*.jpeg' \) -print0 \
          | xargs -0 -r -n 4 -P "$JOBS" jpegoptim "${j_args[@]}" >/dev/null 2>&1 || true
      fi
      ok "JPEG optimization finished in $(( SECONDS - t0 ))s"
    fi
  fi

  if [[ "$DRY_RUN" == false && "$before_bytes" -gt 0 ]]; then
    after_bytes="$(dir_bytes "$res_dir")"
    local saved=$(( before_bytes - after_bytes ))
    if (( saved > 0 )); then
      local pct=$(( saved * 100 / before_bytes ))
      ok "res/ size: $(human_bytes "$before_bytes") -> $(human_bytes "$after_bytes") (saved $(human_bytes "$saved"), ${pct}%)"
    else
      info "res/ size unchanged ($(human_bytes "$after_bytes"))."
    fi
  fi
}

build_and_align() {
  if [[ "$DRY_RUN" == false ]] && ! has apktool; then
    err "apktool is not installed. Run '${PROG_NAME} --install-deps' first."
    exit 1
  fi

  local out_parent
  out_parent="$(dirname -- "$OUTPUT_APK")"
  [[ "$DRY_RUN" == false ]] && mkdir -p -- "$out_parent"

  local unaligned_apk
  if [[ "$SKIP_ZIPALIGN" == true ]]; then
    unaligned_apk="$OUTPUT_APK"
  else
    unaligned_apk="${OUTPUT_APK}.unaligned.tmp"
    TEMP_FILES+=("$unaligned_apk")
  fi

  # Step: apktool build
  local step_label="[3/3]"
  [[ "$SKIP_IMAGES" == true ]] && step_label="[1/2]"
  info "${step_label} Building APK with apktool..."
  local t0=$SECONDS
  if ! run_logged "apktool" apktool b "$INPUT_DIR" -o "$unaligned_apk"; then
    err "apktool build failed!"
    exit 1
  fi
  ok "APK built in $(( SECONDS - t0 ))s"

  # Step: zipalign
  if [[ "$SKIP_ZIPALIGN" == true ]]; then
    warn "Skipped zipalign (--skip-zipalign)."
    return 0
  fi

  local za_bin=""
  za_bin="$(find_zipalign || true)"
  if [[ -z "$za_bin" ]]; then
    if [[ "$DRY_RUN" == true ]]; then
      za_bin="zipalign"
    else
      warn "zipalign not found (install android-sdk-build-tools or add build-tools to PATH)."
      warn "Saving unaligned APK to '${OUTPUT_APK}' (run '${PROG_NAME} --install-deps' to install zipalign)."
      mv -f -- "$unaligned_apk" "$OUTPUT_APK"
      return 0
    fi
  fi

  info "Running zipalign (-p 4)..."
  local -a za_args=(-f -p 4)
  [[ "$VERBOSE" == true ]] && za_args=(-v "${za_args[@]}")

  if ! run_logged "zipalign" "$za_bin" "${za_args[@]}" "$unaligned_apk" "$OUTPUT_APK"; then
    err "zipalign failed!"
    exit 1
  fi

  if [[ "$DRY_RUN" == false ]]; then
    rm -f -- "$unaligned_apk"
    if "$za_bin" -c -p 4 "$OUTPUT_APK" >/dev/null 2>&1; then
      ok "Zipalign verified: ${OUTPUT_APK}"
    else
      warn "Zipalign completed, but alignment check reported warnings."
    fi
  fi
}

parse_args() {
  local -a pos=()
  while (( $# > 0 )); do
    case "$1" in
      -o|--output)
        [[ $# -ge 2 ]] || { err "Option '$1' requires an output file path."; exit 2; }
        OUTPUT_APK="$2"
        shift 2
        ;;
      -f|--force)        FORCE=true; shift ;;
      --skip-images)     SKIP_IMAGES=true; shift ;;
      --lossless)        LOSSLESS=true; shift ;;
      --skip-zipalign)   SKIP_ZIPALIGN=true; shift ;;
      --png-quality)
        [[ $# -ge 2 && "$2" =~ ^[0-9]+-[0-9]+$ ]] || { err "Option '$1' expects MIN-MAX (e.g. 85-95)."; exit 2; }
        PNG_QUALITY="$2"
        shift 2
        ;;
      --png-level)
        [[ $# -ge 2 && "$2" =~ ^[0-7]$ ]] || { err "Option '$1' expects an integer 0-7."; exit 2; }
        PNG_LEVEL="$2"
        shift 2
        ;;
      --jpg-quality)
        [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ && "$2" -le 100 ]] || { err "Option '$1' expects an integer 1-100."; exit 2; }
        JPG_QUALITY="$2"
        shift 2
        ;;
      -j|--jobs)
        [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || { err "Option '$1' expects a positive integer."; exit 2; }
        JOBS="$2"
        shift 2
        ;;
      -I|--install-deps) INSTALL_DEPS=true; shift ;;
      -n|--dry-run)      DRY_RUN=true; shift ;;
      -v|--verbose)      VERBOSE=true; shift ;;
      -q|--quiet)        QUIET=true; shift ;;
      -h|--help)         usage; exit 0 ;;
      --)                shift; pos+=("$@"); break ;;
      -*)
        err "Unknown option: $1 (try '${PROG_NAME} --help')"
        exit 2
        ;;
      *)
        pos+=("$1")
        shift
        ;;
    esac
  done

  if (( ${#pos[@]} > 1 )); then
    err "Expected a single apktool directory, got ${#pos[@]} arguments."
    exit 2
  fi
  if (( ${#pos[@]} == 1 )); then
    # Strip trailing slashes cleanly (fixes tab-completed dir/ paths!)
    INPUT_DIR="${pos[0]%/}"
    if [[ -z "$INPUT_DIR" ]]; then
      INPUT_DIR="/"
    fi
  fi
}

main() {
  parse_args "$@"

  if [[ "$QUIET" == false ]]; then
    printf '%b=== APK Optimization & Build ===%b\n' "$C_BOLD$C_GREEN" "$C_RESET"
  fi

  if [[ "$INSTALL_DEPS" == true ]]; then
    install_deps
    if [[ -z "$INPUT_DIR" ]]; then
      exit 0
    fi
    printf '\n'
  fi

  if [[ -z "$INPUT_DIR" ]]; then
    err "Missing <apktool-directory>. Try '${PROG_NAME} --help'."
    exit 1
  fi

  if [[ ! -d "$INPUT_DIR" ]]; then
    err "Directory not found: ${INPUT_DIR}"
    exit 1
  fi

  if [[ ! -f "${INPUT_DIR}/apktool.yml" && ! -f "${INPUT_DIR}/AndroidManifest.xml" ]]; then
    warn "'${INPUT_DIR}' does not contain apktool.yml or AndroidManifest.xml — continuing anyway."
  fi

  if [[ -z "$OUTPUT_APK" ]]; then
    OUTPUT_APK="${INPUT_DIR}-optimized.apk"
  fi

  if [[ -e "$OUTPUT_APK" && "$FORCE" == false && "$DRY_RUN" == false ]]; then
    err "Output APK '${OUTPUT_APK}' already exists (use -f/--force to overwrite)."
    exit 1
  fi

  info "Input directory : ${INPUT_DIR}"
  info "Output APK      : ${OUTPUT_APK}"

  if [[ "$SKIP_IMAGES" == false ]]; then
    optimize_images
  else
    info "Skipping image optimization (--skip-images)."
  fi

  build_and_align

  if [[ "$QUIET" == false ]]; then
    printf '\n%b=== Build Complete ===%b\n' "$C_BOLD$C_GREEN" "$C_RESET"
    if [[ "$DRY_RUN" == true ]]; then
      info "Dry run complete — no files were modified."
    else
      local final_bytes
      final_bytes="$(stat -c%s -- "$OUTPUT_APK" 2>/dev/null || echo 0)"
      ok "Output APK : ${OUTPUT_APK} ($(human_bytes "$final_bytes"))"
      info "Next step  : sign-apk.sh \"${OUTPUT_APK}\" <password>"
    fi
  fi
}

main "$@"
