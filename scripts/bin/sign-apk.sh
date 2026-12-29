#!/usr/bin/env bash
# ===----------------------------------------===
#            sign-apk.sh Utility v2.0
# ===----------------------------------------===
# SCRIPT: sign-apk.sh — Align, sign (v1/v2/v3 via apksigner), and verify APKs
# DESCRIPTION: Prefers Android's `apksigner` (v1+v2+v3 schemes required by
#              Android 11+) with proper zipalign -> sign -> verify ordering,
#              falls back safely to `jarsigner` (sign -> zipalign -> verify),
#              avoids leaking passwords via CLI args, auto-discovers Android SDK
#              build-tools, and supports --debug, --gen-key, --verify-only,
#              --install, and multi-APK batch signing.
# AUTHOR: ShadowHarvy

set -euo pipefail

PROG="${0##*/}"

# --- Real ANSI-C Colors (TTY-aware) ---
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
  C_RED=$'\033[0;31m';  C_BRED=$'\033[1;31m'
  C_GRN=$'\033[0;32m';  C_YEL=$'\033[1;33m'
  C_CYA=$'\033[0;36m';  C_BLU=$'\033[0;34m'
  C_DIM=$'\033[2m';     C_B=$'\033[1m'; C_0=$'\033[0m'
else
  C_RED=''; C_BRED=''; C_GRN=''; C_YEL=''; C_CYA=''; C_BLU=''; C_DIM=''; C_B=''; C_0=''
fi

info() { printf '%s==>%s %s\n' "$C_CYA" "$C_0" "$*"; }
ok()   { printf '%s ✓ %s%s\n' "$C_GRN" "$*" "$C_0"; }
warn() { printf '%s ! %s%s\n' "$C_YEL" "$*" "$C_0" >&2; }
die()  { printf '%s ✗ %s%s\n' "$C_BRED" "$1" "$C_0" >&2; exit "${2:-1}"; }

# --- Globals & Cleanup ---
KEYSTORE="${APK_KEYSTORE:-my-release-key.keystore}"
KEY_ALIAS="${APK_KEY_ALIAS:-my-key-alias}"
PASS_ENV=""
PASS_FILE=""
KEY_PASS_ENV=""
LEGACY_PASS=""
OUTPUT_APK=""
DEBUG_MODE=0
GEN_KEY_PATH=""
VERIFY_ONLY=0
DO_INSTALL=0
NO_ALIGN=0
PAGE_ALIGN=""
FORCE_OVERWRITE=0
USE_JARSIGNER=0
CHECK_TOOLS=0
INSTALL_DEPS=0
VERBOSE=0
APKS=()

TEMP_DIR=""
cleanup() {
  if [[ -n "${TEMP_DIR:-}" && -d "$TEMP_DIR" ]]; then
    rm -rf "$TEMP_DIR"
  fi
}
trap cleanup EXIT INT TERM

usage() {
  cat <<EOF
${C_B}${PROG} v2.0${C_0} — Align, sign (v1/v2/v3), and verify Android APK files.

${C_B}Usage:${C_0}
  ${PROG} [options] <input.apk> [more.apk ...]
  ${PROG} <input.apk> <password>         (legacy 2-arg form; prefer prompt/--pass-env)

${C_B}Signing Options:${C_0}
  -k, --keystore FILE     Keystore path (default: \$APK_KEYSTORE or my-release-key.keystore)
  -a, --alias NAME        Key alias (default: \$APK_KEY_ALIAS or my-key-alias)
      --pass-env VAR      Read keystore password safely from environment variable VAR
      --pass-file FILE    Read keystore password from first line of FILE
      --key-pass-env VAR  Read separate key password from env var VAR (if different)
      --debug             Sign with ~/.android/debug.keystore (auto-created if missing)
  -o, --output FILE       Custom output APK path (single APK only)
  -f, --force             Overwrite existing output APK
      --page-align 16     Enable 16 KiB native-lib alignment (Android 15+, if supported)
      --no-align          Skip zipalign step
      --use-jarsigner     Force jarsigner fallback (v1 only) instead of apksigner

${C_B}Utility Modes:${C_0}
  -V, --verify-only       Verify APK signature & alignment only (do not sign)
      --gen-key [FILE]    Generate a new RSA-4096 PKCS12 keystore via keytool
      --install           Install signed APK to connected device via 'adb install -r'
      --check-tools       Check apksigner, zipalign, jarsigner, keytool, adb availability
      --install-deps      Install missing Android signing tools (Arch pacman + AUR)
  -v, --verbose           Show verbose signer/verifier output
  -h, --help              Show this help message

${C_B}Examples:${C_0}
  ${PROG} app.apk                            # Secure hidden password prompt
  ${PROG} --debug app.apk                    # Quick sideload sign with debug keystore
  ${PROG} -k release.jks -a prod app.apk     # Sign with custom keystore & alias
  APK_PASS=secret ${PROG} --pass-env APK_PASS *.apk   # Batch sign multiple APKs
  ${PROG} --gen-key release.jks -a prod      # Generate a new release keystore
  ${PROG} -V app-signed.apk                  # Verify signature & alignment
EOF
}

# --- Android SDK Tool Discovery ---

find_sdk_tool() {
  local tool="$1"
  if command -v "$tool" >/dev/null 2>&1; then
    command -v "$tool"
    return 0
  fi

  local base_dirs=(
    "${ANDROID_HOME:-}"
    "${ANDROID_SDK_ROOT:-}"
    "${HOME}/Android/Sdk"
    "/opt/android-sdk"
    "/usr/lib/android-sdk"
  )
  local base dir candidate
  for base in "${base_dirs[@]}"; do
    [[ -n "$base" && -d "$base/build-tools" ]] || continue
    while IFS= read -r dir; do
      candidate="${dir}/${tool}"
      if [[ -x "$candidate" ]]; then
        printf '%s' "$candidate"
        return 0
      fi
    done < <(find "$base/build-tools" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort -Vr)
  done
  return 1
}

APKSIGNER_BIN=""
ZIPALIGN_BIN=""
JARSIGNER_BIN=""
KEYTOOL_BIN=""
ADB_BIN=""

discover_tools() {
  APKSIGNER_BIN="$(find_sdk_tool apksigner || true)"
  ZIPALIGN_BIN="$(find_sdk_tool zipalign || true)"
  JARSIGNER_BIN="$(command -v jarsigner 2>/dev/null || true)"
  KEYTOOL_BIN="$(command -v keytool 2>/dev/null || true)"
  ADB_BIN="$(command -v adb 2>/dev/null || true)"
}

print_tool_status() {
  discover_tools
  printf '%sAPK Signing Tool Check%s\n' "$C_B" "$C_0"
  local rows=(
    "apksigner:${APKSIGNER_BIN}:recommended — v1/v2/v3 signing (android-sdk-build-tools)"
    "zipalign:${ZIPALIGN_BIN}:recommended — 4-byte/16K alignment (android-sdk-build-tools)"
    "jarsigner:${JARSIGNER_BIN}:fallback — v1-only signing (jdk-openjdk)"
    "keytool:${KEYTOOL_BIN}:keystore generation (jdk-openjdk)"
    "adb:${ADB_BIN}:optional — --install (android-tools)"
  )
  local item name path note
  for item in "${rows[@]}"; do
    name="${item%%:*}"
    local rest="${item#*:}"
    path="${rest%%:*}"
    note="${rest#*:}"
    if [[ -n "$path" ]]; then
      printf '  %s✓%s %-11s %s%s%s\n' "$C_GRN" "$C_0" "$name" "$C_DIM" "$path" "$C_0"
    else
      printf '  %s✗%s %-11s %smissing — %s%s\n' "$C_YEL" "$C_0" "$name" "$C_YEL" "$note" "$C_0"
    fi
  done
}

install_dependencies() {
  discover_tools
  local pac_pkgs=()
  [[ -z "$JARSIGNER_BIN" || -z "$KEYTOOL_BIN" ]] && pac_pkgs+=(jdk-openjdk)
  [[ -z "$ADB_BIN" ]] && pac_pkgs+=(android-tools)

  if [[ ${#pac_pkgs[@]} -gt 0 ]] && command -v pacman >/dev/null 2>&1; then
    info "Installing repo packages via pacman: ${pac_pkgs[*]}"
    sudo pacman -S --needed "${pac_pkgs[@]}"
  fi

  if [[ -z "$APKSIGNER_BIN" || -z "$ZIPALIGN_BIN" ]]; then
    local aur_helper=""
    for h in paru yay; do
      command -v "$h" >/dev/null 2>&1 && { aur_helper="$h"; break; }
    done
    if [[ -n "$aur_helper" ]]; then
      info "Installing android-sdk-build-tools (provides apksigner + zipalign) via $aur_helper..."
      "$aur_helper" -S --needed android-sdk-build-tools
    else
      warn "No AUR helper (paru/yay) found for android-sdk-build-tools."
      printf '  Install manually via AUR (android-sdk-build-tools) or Android Studio SDK Manager.\n'
    fi
  fi
  print_tool_status
}

# --- Keystore Generation ---

generate_keystore() {
  local target="$1"
  [[ -n "$KEYTOOL_BIN" ]] || die "'keytool' is not installed (install jdk-openjdk)."
  if [[ -e "$target" && "$FORCE_OVERWRITE" -eq 0 ]]; then
    die "Keystore '$target' already exists (pass -f/--force to overwrite)."
  fi
  [[ -e "$target" ]] && rm -f "$target"
  mkdir -p "$(dirname "$target")"

  info "Generating RSA-4096 PKCS12 keystore at '$target' (alias: '$KEY_ALIAS')..."
  if [[ -n "$PASS_ENV" ]]; then
    [[ -n "${!PASS_ENV:-}" ]] || die "Environment variable '$PASS_ENV' is empty."
    "$KEYTOOL_BIN" -genkeypair -v \
      -storetype PKCS12 \
      -keystore "$target" \
      -alias "$KEY_ALIAS" \
      -keyalg RSA -keysize 4096 -validity 10000 \
      -storepass:env "$PASS_ENV" \
      -dname "CN=${USER:-Developer}, OU=Dev, O=Local, L=Unknown, ST=Unknown, C=CA"
  else
    "$KEYTOOL_BIN" -genkeypair -v \
      -storetype PKCS12 \
      -keystore "$target" \
      -alias "$KEY_ALIAS" \
      -keyalg RSA -keysize 4096 -validity 10000
  fi
  chmod 600 "$target" 2>/dev/null || true
  ok "Keystore created: $target (mode 600)"
}

ensure_debug_keystore() {
  local dbg="${HOME}/.android/debug.keystore"
  KEYSTORE="$dbg"
  KEY_ALIAS="androiddebugkey"
  export _SIGN_APK_PASS="android"
  PASS_ENV="_SIGN_APK_PASS"

  if [[ ! -f "$dbg" ]]; then
    [[ -n "$KEYTOOL_BIN" ]] || die "'keytool' is required to auto-create $dbg."
    info "Creating standard Android debug keystore at $dbg..."
    mkdir -p "$(dirname "$dbg")"
    "$KEYTOOL_BIN" -genkeypair \
      -storetype PKCS12 \
      -keystore "$dbg" \
      -storepass:env _SIGN_APK_PASS \
      -alias androiddebugkey \
      -keyalg RSA -keysize 2048 -validity 10000 \
      -dname "CN=Android Debug,O=Android,C=US" >/dev/null 2>&1
    chmod 600 "$dbg" 2>/dev/null || true
    ok "Debug keystore created at $dbg"
  fi
}

# --- Password Resolution (kept in env var, never on CLI) ---

resolve_password_env() {
  if [[ -n "$PASS_FILE" ]]; then
    [[ -f "$PASS_FILE" ]] || die "Password file not found: $PASS_FILE"
    return 0
  fi
  if [[ -n "$PASS_ENV" ]]; then
    [[ -n "${!PASS_ENV:-}" ]] || die "Password env var '$PASS_ENV' is unset or empty."
    return 0
  fi
  if [[ -n "$LEGACY_PASS" ]]; then
    warn "Password passed as CLI argument (visible in shell history/ps). Prefer interactive prompt or --pass-env."
    export _SIGN_APK_PASS="$LEGACY_PASS"
    PASS_ENV="_SIGN_APK_PASS"
    return 0
  fi
  if [[ -t 0 ]]; then
    local pw=""
    read -r -s -p "Enter keystore password for '${KEYSTORE}': " pw
    printf '\n'
    [[ -n "$pw" ]] || die "Empty password provided."
    export _SIGN_APK_PASS="$pw"
    PASS_ENV="_SIGN_APK_PASS"
    return 0
  fi
  die "No password source provided in non-interactive mode (use --pass-env VAR, --pass-file FILE, or --debug)."
}

# --- Verify APK ---

verify_apk() {
  local apk="$1"
  [[ -f "$apk" ]] || die "APK not found: $apk"
  local failed=0

  info "Verifying $apk..."
  if [[ -n "$ZIPALIGN_BIN" ]]; then
    local align_args=(-c -p 4)
    [[ "$PAGE_ALIGN" == "16" ]] && "$ZIPALIGN_BIN" 2>&1 | grep -q -- "-P" && align_args=(-c -P 16 -p 4)
    if "$ZIPALIGN_BIN" "${align_args[@]}" "$apk" >/dev/null 2>&1; then
      ok "zipalign check passed (${align_args[*]})"
    else
      warn "zipalign check FAILED on $apk"
      failed=1
    fi
  fi

  if [[ -n "$APKSIGNER_BIN" ]]; then
    local out
    if out="$("$APKSIGNER_BIN" verify --verbose --print-certs "$apk" 2>&1)"; then
      ok "apksigner signature verified!"
      if [[ "$VERBOSE" -eq 1 ]]; then
        printf '%s\n' "$out"
      else
        printf '%s\n' "$out" | grep -E "Verified using v[1-4]|Signer #1 certificate DN|Signer #1 certificate SHA-256" | sed 's/^/   /'
      fi
    else
      warn "apksigner verification FAILED:"
      printf '%s\n' "$out" >&2
      failed=1
    fi
  elif [[ -n "$JARSIGNER_BIN" ]]; then
    local out
    if out="$("$JARSIGNER_BIN" -verify -certs "$apk" 2>&1)"; then
      ok "jarsigner (v1) signature verified!"
      [[ "$VERBOSE" -eq 1 ]] && printf '%s\n' "$out"
    else
      warn "jarsigner verification FAILED:"
      printf '%s\n' "$out" >&2
      failed=1
    fi
  else
    die "Neither 'apksigner' nor 'jarsigner' is available to verify $apk."
  fi

  return "$failed"
}

# --- Zipalign Helper ---

run_zipalign() {
  local src="$1" dst="$2"
  local args=(-f -p 4)
  if [[ "$PAGE_ALIGN" == "16" ]]; then
    if "$ZIPALIGN_BIN" 2>&1 | grep -q -- "-P"; then
      args=(-f -P 16 -p 4)
    else
      warn "Installed zipalign does not support -P 16; falling back to -p 4."
    fi
  fi
  [[ "$VERBOSE" -eq 1 ]] && args=(-v "${args[@]}")
  "$ZIPALIGN_BIN" "${args[@]}" "$src" "$dst"
}

# --- Sign Single APK ---

sign_single_apk() {
  local input_apk="$1"
  [[ -f "$input_apk" ]] || die "APK file not found: $input_apk"

  local out_apk="$OUTPUT_APK"
  if [[ -z "$out_apk" ]]; then
    local base="${input_apk%.apk}"
    out_apk="${base}-signed.apk"
  fi

  if [[ -e "$out_apk" && "$FORCE_OVERWRITE" -eq 0 ]]; then
    die "Output APK '$out_apk' already exists (pass -f/--force to overwrite)."
  fi

  local work_in="$TEMP_DIR/in.apk"
  local work_mid="$TEMP_DIR/mid.apk"
  local work_out="$TEMP_DIR/out.apk"
  cp -- "$input_apk" "$work_in"

  local use_apksigner=0
  if [[ "$USE_JARSIGNER" -eq 0 && -n "$APKSIGNER_BIN" ]]; then
    use_apksigner=1
  fi

  info "Signing: ${C_B}${input_apk}${C_0} -> ${C_GRN}${out_apk}${C_0}"

  if [[ "$use_apksigner" -eq 1 ]]; then
    # Proper Android 11+ order: zipalign BEFORE apksigner (v1 + v2 + v3)
    if [[ "$NO_ALIGN" -eq 0 && -n "$ZIPALIGN_BIN" ]]; then
      info "Step 1/3: Running zipalign..."
      run_zipalign "$work_in" "$work_mid"
    else
      [[ "$NO_ALIGN" -eq 0 ]] && warn "zipalign not found — skipping alignment (install android-sdk-build-tools)."
      cp -- "$work_in" "$work_mid"
    fi

    info "Step 2/3: Signing with apksigner (v1 + v2 + v3)..."
    local sign_cmd=(
      "$APKSIGNER_BIN" sign
      --ks "$KEYSTORE"
      --ks-key-alias "$KEY_ALIAS"
      --out "$work_out"
    )
    if [[ -n "$PASS_FILE" ]]; then
      sign_cmd+=(--ks-pass "file:${PASS_FILE}")
    else
      sign_cmd+=(--ks-pass "env:${PASS_ENV}")
    fi
    [[ -n "$KEY_PASS_ENV" ]] && sign_cmd+=(--key-pass "env:${KEY_PASS_ENV}")
    [[ "$VERBOSE" -eq 1 ]] && sign_cmd+=(--verbose)
    sign_cmd+=("$work_mid")

    "${sign_cmd[@]}"
  else
    [[ -n "$JARSIGNER_BIN" ]] || die "Neither 'apksigner' nor 'jarsigner' is installed (run --install-deps)."
    warn "Using jarsigner fallback (APK Signature Scheme v1 only — Android 11+ requires apksigner v2/v3)."

    # Proper jarsigner order: sign FIRST, then zipalign AFTER so alignment isn't broken!
    info "Step 1/3: Signing with jarsigner (SHA256withRSA)..."
    local js_cmd=(
      "$JARSIGNER_BIN"
      -sigalg SHA256withRSA
      -digestalg SHA-256
      -keystore "$KEYSTORE"
      -signedjar "$work_mid"
    )
    if [[ -n "$PASS_FILE" ]]; then
      js_cmd+=(-storepass:file "$PASS_FILE")
    else
      js_cmd+=(-storepass:env "$PASS_ENV")
    fi
    if [[ -n "$KEY_PASS_ENV" ]]; then
      js_cmd+=(-keypass:env "$KEY_PASS_ENV")
    fi
    [[ "$VERBOSE" -eq 1 ]] && js_cmd+=(-verbose)
    js_cmd+=("$work_in" "$KEY_ALIAS")

    "${js_cmd[@]}"

    if [[ "$NO_ALIGN" -eq 0 && -n "$ZIPALIGN_BIN" ]]; then
      info "Step 2/3: Running zipalign (post-jarsigner)..."
      run_zipalign "$work_mid" "$work_out"
    else
      [[ "$NO_ALIGN" -eq 0 ]] && warn "zipalign not found — skipping alignment (install android-sdk-build-tools)."
      cp -- "$work_mid" "$work_out"
    fi
  fi

  mkdir -p "$(dirname "$out_apk")"
  mv -f -- "$work_out" "$out_apk"
  rm -f -- "$work_in" "$work_mid"

  info "Step 3/3: Verifying signed APK..."
  verify_apk "$out_apk" || die "Signature verification failed for '$out_apk'!"

  local sz
  sz="$(du -h "$out_apk" | awk '{print $1}')"
  ok "Ready: $out_apk ($sz)"

  if [[ "$DO_INSTALL" -eq 1 ]]; then
    [[ -n "$ADB_BIN" ]] || die "--install requires 'adb' (install android-tools)."
    info "Installing $out_apk via adb..."
    "$ADB_BIN" install -r "$out_apk"
    ok "Installed onto device!"
  fi
}

# --- Argument Parsing ---

while [[ $# -gt 0 ]]; do
  case "$1" in
    -k|--keystore)     [[ $# -ge 2 ]] || die "$1 requires a path."; KEYSTORE="$2"; shift 2 ;;
    -a|--alias)        [[ $# -ge 2 ]] || die "$1 requires an alias."; KEY_ALIAS="$2"; shift 2 ;;
    --pass-env)        [[ $# -ge 2 ]] || die "$1 requires an env var name."; PASS_ENV="$2"; shift 2 ;;
    --pass-file)       [[ $# -ge 2 ]] || die "$1 requires a file path."; PASS_FILE="$2"; shift 2 ;;
    --key-pass-env)    [[ $# -ge 2 ]] || die "$1 requires an env var name."; KEY_PASS_ENV="$2"; shift 2 ;;
    -o|--output)       [[ $# -ge 2 ]] || die "$1 requires an output path."; OUTPUT_APK="$2"; shift 2 ;;
    --page-align)      [[ $# -ge 2 ]] || die "$1 requires 16."; PAGE_ALIGN="$2"; shift 2 ;;
    --debug)           DEBUG_MODE=1; shift ;;
    --gen-key)
      if [[ $# -ge 2 && "$2" != -* ]]; then
        GEN_KEY_PATH="$2"; shift 2
      else
        GEN_KEY_PATH="$KEYSTORE"; shift
      fi ;;
    -V|--verify-only)  VERIFY_ONLY=1; shift ;;
    --install)         DO_INSTALL=1; shift ;;
    --no-align)        NO_ALIGN=1; shift ;;
    -f|--force)        FORCE_OVERWRITE=1; shift ;;
    --use-jarsigner)   USE_JARSIGNER=1; shift ;;
    --check-tools)     CHECK_TOOLS=1; shift ;;
    --install-deps)    INSTALL_DEPS=1; shift ;;
    -v|--verbose)      VERBOSE=1; shift ;;
    -h|--help)         usage; exit 0 ;;
    --)                shift; APKS+=("$@"); break ;;
    -*)                die "Unknown option: $1 (use --help for usage)" ;;
    *)                 APKS+=("$1"); shift ;;
  esac
done

discover_tools

if [[ "$CHECK_TOOLS" -eq 1 ]]; then
  print_tool_status
  exit 0
fi

if [[ "$INSTALL_DEPS" -eq 1 ]]; then
  install_dependencies
  exit 0
fi

if [[ -n "$GEN_KEY_PATH" ]]; then
  generate_keystore "$GEN_KEY_PATH"
  exit 0
fi

# Backward compatibility: `sign-apk.sh <input.apk> <password>` (2 positional args where arg2 is not an existing .apk)
if [[ ${#APKS[@]} -eq 2 && "$VERIFY_ONLY" -eq 0 && ! -f "${APKS[1]}" && "${APKS[1]}" != *.apk ]]; then
  LEGACY_PASS="${APKS[1]}"
  APKS=("${APKS[0]}")
fi

[[ ${#APKS[@]} -gt 0 ]] || { usage >&2; exit 1; }

if [[ "$VERIFY_ONLY" -eq 1 ]]; then
  rc=0
  for apk in "${APKS[@]}"; do
    verify_apk "$apk" || rc=1
  done
  exit "$rc"
fi

if [[ -n "$OUTPUT_APK" && ${#APKS[@]} -gt 1 ]]; then
  die "-o/--output can only be used when signing a single APK."
fi

if [[ "$DEBUG_MODE" -eq 1 ]]; then
  ensure_debug_keystore
else
  [[ -f "$KEYSTORE" ]] || die "Keystore '$KEYSTORE' not found! (Use --gen-key to create one or --debug for quick signing.)"
  resolve_password_env
fi

TEMP_DIR="$(mktemp -d /tmp/sign_apk_XXXXXX)"

for apk in "${APKS[@]}"; do
  sign_single_apk "$apk"
done
