#!/usr/bin/env bash
#
# usb-mount.sh v2.0 — Mount removable USB drives cleanly and ensure user writability.
#
# Author:  ShadowHarvy
#
# Features:
#   - Space-safe lsblk -P parsing + udisks2 metadata fallback (handles labels &
#     mountpoints with spaces, whole-disk superfloppies, and unprobed partitions)
#   - Auto-unlocks LUKS (crypto_LUKS) partitions via udisksctl before mounting
#   - Verifies real writability; auto-passes uid/gid for FAT/exFAT/NTFS (even with -d)
#   - Safer POSIX ownership fix (top-level dir by default; opt-in --chown-recursive)
#   - Interactive gum picker (with numbered fallback), --all, --print-path, --open,
#     --dry-run, and --json
#
# Exit codes:
#   0 success | 1 bad usage | 2 nothing/unknown device | 3 mount failed
#   4 mounted but not writable | 5 user aborted

set -euo pipefail

PROG="${0##*/}"

# --- Colors (TTY-aware) ---
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
  C_RED=$'\033[0;31m'; C_GRN=$'\033[0;32m'; C_YEL=$'\033[1;33m'
  C_CYA=$'\033[0;36m'; C_DIM=$'\033[2m';   C_B=$'\033[1m'; C_0=$'\033[0m'
else
  C_RED=''; C_GRN=''; C_YEL=''; C_CYA=''; C_DIM=''; C_B=''; C_0=''
fi

# When --print-path (-q) is active, route status logs to stderr so stdout stays pure paths.
LOG_FD=1
info() { printf '%s==>%s %s\n' "$C_CYA" "$C_0" "$*" >&"$LOG_FD"; }
ok()   { printf '%s ✓ %s%s\n' "$C_GRN" "$*" "$C_0" >&"$LOG_FD"; }
dim()  { printf '%s%s%s\n' "$C_DIM" "$*" "$C_0" >&"$LOG_FD"; }
warn() { printf '%s ! %s%s\n' "$C_YEL" "$*" "$C_0" >&2; }
die()  { printf '%s ✗ %s%s\n' "$C_RED" "$1" "$C_0" >&2; exit "${2:-1}"; }

usage() {
  cat <<EOF
${C_B}${PROG} v2.0${C_0} — Mount removable USB storage drives and ensure writability.

${C_B}Usage:${C_0}
  ${PROG} [options] [device|disk]

${C_B}Targets:${C_0}
  (none)                 Interactive picker (uses gum if available)
  /dev/sda1 | sda1       Mount a single partition
  /dev/sda  | sda        Mount every mountable partition on the disk
  --label NAME           Mount partition matching LABEL (supports spaces)
  -a, --all              Mount all unmounted USB partitions

${C_B}Options:${C_0}
  -l, --list             List removable USB partitions and exit
  -r, --read-only        Mount read-only
      --no-fix           Do not modify ownership or remount; only report writability
      --chown-recursive  Use recursive chown -R (instead of top-level dir) for POSIX FS
  -y, --yes              Answer "yes" to interactive writability fix prompts
  -d, --dir DIR          Mount into DIR (uses sudo mount; creates subdirs if multi-part)
  -q, --print-path       Print only the mountpoint path(s) to stdout (for cd "\$(...)")
  -o, --open             Open mountpoint in your file manager (xdg-open) after mount
  -n, --dry-run          Preview mount steps without changing anything
  -j, --json             Output discovered USB partitions as JSON and exit
  -h, --help             Show this help message

${C_B}Exit Codes:${C_0}
  0 success · 1 bad usage · 2 no/unknown device · 3 mount failed
  4 mounted but not writable · 5 user aborted

${C_B}Examples:${C_0}
  ${PROG}                       # Interactive picker
  ${PROG} -l                    # Show connected USB partitions + hardware models
  ${PROG} sda1                  # Mount /dev/sda1 via udisks2 (no sudo)
  ${PROG} --label "MY USB"      # Mount by label (spaces supported)
  cd "\$(${PROG} -q sda1)"      # Mount and jump straight into the drive
  ${PROG} -n -a                 # Dry-run mounting all USB partitions
EOF
}

# --- Utilities ---

confirm() {
  local prompt="$1"
  [[ "$ASSUME_YES" -eq 1 ]] && return 0
  if [[ ! -t 0 ]]; then
    warn "no terminal to ask; treating as 'no'"
    return 1
  fi
  local reply
  read -r -p "$prompt [y/N] " reply </dev/tty
  [[ "$reply" =~ ^[Yy] ]]
}

# Extract a quoted field VALUE from an lsblk -P line safely (no eval).
# lsblk -P escapes quotes/backslashes and outputs KEY="VALUE".
lsblk_field() {
  local line="$1" key="$2"
  if [[ "$line" =~ ${key}=\"(([^\"\\]|\\.)*)\" ]]; then
    local val="${BASH_REMATCH[1]}"
    # Decode common lsblk \xNN escapes (e.g. \x20 -> space)
    printf '%b' "$val"
  fi
}

trim() {
  local s="$1"
  s="${s#"${s%%[![:space:]]*}"}"
  s="${s%"${s##*[![:space:]]}"}"
  printf '%s' "$s"
}

is_usb_disk() {
  local disk="$1" tran removable
  tran="$(lsblk -dno TRAN "/dev/$disk" 2>/dev/null | tr -d ' ' || true)"
  removable="$(cat "/sys/block/$disk/removable" 2>/dev/null || echo 0)"
  [[ "$tran" == "usb" || "$removable" == "1" ]]
}

# Probe udisks2 for extra metadata when lsblk has empty FSTYPE/LABEL.
udisks_prop() {
  local dev="$1" prop="$2"
  udisksctl info -b "$dev" 2>/dev/null \
    | awk -v k="${prop}:" '$1 == k { $1=""; sub(/^ +/, ""); print; exit }' || true
}

# Skip extended MBR containers and Microsoft Reserved partitions.
is_container_parttype() {
  local pt="${1,,}"
  case "$pt" in
    0x5|0x05|0xf|0x0f|0x85|e3c9e316-0b5c-4db8-817d-f92df00215ae) return 0 ;;
    *) return 1 ;;
  esac
}

# Emit TAB-separated records for every USB partition (or whole-disk FS):
#   dev_path<TAB>size<TAB>fstype<TAB>label<TAB>mountpoint<TAB>model
# Safe with spaces in label, mountpoint, and model.
usb_partitions() {
  local disk_line disk vendor model hw_name
  while IFS= read -r disk_line; do
    [[ -z "$disk_line" ]] && continue
    disk="$(lsblk_field "$disk_line" "NAME")"
    [[ -z "$disk" ]] && continue
    is_usb_disk "$disk" || continue

    vendor="$(trim "$(lsblk_field "$disk_line" "VENDOR")")"
    model="$(trim "$(lsblk_field "$disk_line" "MODEL")")"
    hw_name="$(trim "${vendor} ${model}")"
    [[ -n "$hw_name" ]] || hw_name="USB Drive"

    local part_lines=()
    mapfile -t part_lines < <(
      lsblk -P -o NAME,TYPE,SIZE,FSTYPE,LABEL,MOUNTPOINT,PARTTYPE "/dev/$disk" 2>/dev/null || true
    )

    local child_count=0 line name ptype size fstype label mnt parttype dev_path
    for line in "${part_lines[@]}"; do
      ptype="$(lsblk_field "$line" "TYPE")"
      [[ "$ptype" != "disk" ]] && child_count=$((child_count + 1))
    done

    for line in "${part_lines[@]}"; do
      [[ -z "$line" ]] && continue
      name="$(lsblk_field "$line" "NAME")"
      ptype="$(lsblk_field "$line" "TYPE")"
      size="$(lsblk_field "$line" "SIZE")"
      fstype="$(lsblk_field "$line" "FSTYPE")"
      label="$(lsblk_field "$line" "LABEL")"
      mnt="$(lsblk_field "$line" "MOUNTPOINT")"
      parttype="$(lsblk_field "$line" "PARTTYPE")"

      # Skip parent disk unless it's a whole-disk filesystem (no child partitions)
      if [[ "$ptype" == "disk" ]]; then
        [[ "$child_count" -eq 0 && -n "$fstype" ]] || continue
      fi
      # Skip extended/MSR container partitions with no filesystem
      if [[ -z "$fstype" ]] && is_container_parttype "$parttype"; then
        continue
      fi

      if [[ "$ptype" == "crypt" || "$ptype" == "lvm" ]]; then
        dev_path="/dev/mapper/${name}"
        [[ -e "$dev_path" ]] || dev_path="/dev/${name}"
      else
        dev_path="/dev/${name}"
      fi

      # Fallback to udisks2 if lsblk didn't expose fstype/label
      if [[ -z "$fstype" ]]; then
        fstype="$(udisks_prop "$dev_path" "IdType")"
      fi
      if [[ -z "$label" ]]; then
        label="$(udisks_prop "$dev_path" "IdLabel")"
      fi

      printf '%s\t%s\t%s\t%s\t%s\t%s\n' \
        "$dev_path" "${size:-?}" "${fstype:-unknown}" "${label:--}" "${mnt:--}" "$hw_name"
    done
  done < <(lsblk -d -P -o NAME,VENDOR,MODEL 2>/dev/null || true)
}

no_devices_hint() {
  warn "No removable USB partitions found. Is the drive plugged in?"
  local checked
  checked="$(lsblk -dno NAME,TRAN 2>/dev/null | awk '{print $1"("($2==""?"none":$2)")"}' | tr '\n' ' ')"
  printf '%sChecked disks: %s%s\n' "$C_DIM" "$checked" "$C_0" >&2
}

list_devices() {
  local rows
  rows="$(usb_partitions)"
  if [[ -z "$rows" ]]; then
    no_devices_hint
    return 2
  fi
  printf '%sRemovable USB Partitions%s\n' "$C_B" "$C_0"
  printf '%s%-3s %-14s %-8s %-10s %-16s %-22s %s%s\n' \
    "$C_DIM" "#" "DEVICE" "SIZE" "FSTYPE" "LABEL" "MODEL" "MOUNTPOINT" "$C_0"
  local i=0 dev size fstype label mnt model
  while IFS=$'\t' read -r dev size fstype label mnt model; do
    i=$((i + 1))
    local fs_col="$C_0"
    [[ "$fstype" == "crypto_LUKS" ]] && fs_col="$C_YEL"
    [[ "$fstype" == "unknown" ]] && fs_col="$C_DIM"
    printf '%s%-3s%s %-14s %-8s %s%-10s%s %-16.16s %-22.22s %s\n' \
      "$C_GRN" "$i" "$C_0" "$dev" "$size" "$fs_col" "$fstype" "$C_0" "$label" "$model" "$mnt"
  done <<<"$rows"
  return 0
}

print_json() {
  local rows
  rows="$(usb_partitions)"
  python3 -c '
import json, sys
items = []
for line in sys.stdin.read().splitlines():
    if not line.strip():
        continue
    dev, size, fstype, label, mnt, model = line.split("\t")
    items.append({
        "device": dev,
        "size": size,
        "fstype": None if fstype == "unknown" else fstype,
        "label": None if label == "-" else label,
        "mountpoint": None if mnt == "-" else mnt,
        "model": model,
    })
print(json.dumps({"partitions": items}, indent=2))
' <<<"$rows"
}

pick_devices() {
  local rows
  rows="$(usb_partitions)" || true
  if [[ -z "$rows" ]]; then
    no_devices_hint
    return 1
  fi

  if command -v gum >/dev/null 2>&1 && [[ -t 0 && -t 2 ]]; then
    local choices=() dev size fstype label mnt model i=0
    while IFS=$'\t' read -r dev size fstype label mnt model; do
      i=$((i + 1))
      choices+=("${dev}  |  ${size}  |  ${fstype}  |  ${label}  |  ${model}  [${mnt}]")
    done <<<"$rows"
    local picked
    if picked="$(gum choose --no-limit --header "Select USB partition(s) to mount (Space=toggle, Enter=confirm, Esc=cancel):" "${choices[@]}" </dev/tty)"; then
      [[ -n "$picked" ]] || return 1
      awk '{print $1}' <<<"$picked"
      return 0
    fi
    return 1
  fi

  list_devices >&2
  local n choice
  n="$(wc -l <<<"$rows")"
  printf 'Select a partition [1-%d, or "a" for all]: ' "$n" >&2
  read -r choice </dev/tty || return 1
  if [[ "$choice" == "a" || "$choice" == "A" ]]; then
    awk -F'\t' '{print $1}' <<<"$rows"
    return 0
  fi
  [[ "$choice" =~ ^[0-9]+$ ]] && ((choice >= 1 && choice <= n)) || return 1
  awk -F'\t' -v want="$choice" 'NR==want{print $1}' <<<"$rows"
}

resolve_targets() {
  local spec="$1" ptype
  [[ "$spec" == /dev/* ]] || spec="/dev/$spec"

  ptype="$(lsblk -dno TYPE "$spec" 2>/dev/null | tr -d ' ' || true)"
  case "$ptype" in
    disk)
      local found=() line name t fstype parttype
      while IFS= read -r line; do
        name="$(lsblk_field "$line" "NAME")"
        t="$(lsblk_field "$line" "TYPE")"
        fstype="$(lsblk_field "$line" "FSTYPE")"
        parttype="$(lsblk_field "$line" "PARTTYPE")"
        [[ "$t" == "disk" ]] && continue
        [[ -z "$fstype" ]] && is_container_parttype "$parttype" && continue
        found+=("/dev/${name}")
      done < <(lsblk -P -o NAME,TYPE,FSTYPE,PARTTYPE "$spec" 2>/dev/null || true)
      if [[ ${#found[@]} -eq 0 ]]; then
        # Check if whole disk itself has a filesystem
        fstype="$(lsblk -dno FSTYPE "$spec" 2>/dev/null | tr -d ' ' || true)"
        [[ -n "$fstype" ]] && found+=("$spec")
      fi
      [[ ${#found[@]} -gt 0 ]] || return 2
      printf '%s\n' "${found[@]}"
      ;;
    part|crypt|lvm|loop|rom)
      printf '%s\n' "$spec"
      ;;
    *)
      [[ -b "$spec" ]] || return 2
      printf '%s\n' "$spec"
      ;;
  esac
}

resolve_by_label() {
  local want="$1" line name label matches=() ci_matches=()
  while IFS= read -r line; do
    name="$(lsblk_field "$line" "NAME")"
    label="$(lsblk_field "$line" "LABEL")"
    [[ -z "$label" ]] && continue
    if [[ "$label" == "$want" ]]; then
      matches+=("/dev/${name}")
    elif [[ "${label,,}" == "${want,,}" ]]; then
      ci_matches+=("/dev/${name}")
    fi
  done < <(lsblk -P -o NAME,LABEL 2>/dev/null || true)

  if [[ ${#matches[@]} -gt 0 ]]; then
    printf '%s\n' "${matches[@]}"
    return 0
  elif [[ ${#ci_matches[@]} -gt 0 ]]; then
    printf '%s\n' "${ci_matches[@]}"
    return 0
  fi
  return 2
}

mountpoint_of() {
  findmnt -fn -o TARGET --source "$1" 2>/dev/null || true
}

fstype_of() {
  local fs
  fs="$(lsblk -dno FSTYPE "$1" 2>/dev/null | tr -d ' ' || true)"
  [[ -n "$fs" ]] || fs="$(udisks_prop "$1" "IdType")"
  printf '%s' "$fs"
}

is_fat_family() {
  case "$1" in
    vfat|fat|msdos|exfat|ntfs|ntfs3|fuseblk) return 0 ;;
    *) return 1 ;;
  esac
}

# --- Writability Checks & Fixes ---

writable_by_user() {
  local dir="$1" probe="${1}/.usb-mount-probe.$$"
  [[ -w "$dir" ]] || return 1
  { : >"$probe"; } 2>/dev/null || return 1
  rm -f -- "$probe" 2>/dev/null || true
  return 0
}

fix_fat_family() {
  local dev="$1" dir="$2" fstype="$3" opts
  opts="uid=$(id -u),gid=$(id -g),umask=022"
  case "$fstype" in
    ntfs|ntfs3|fuseblk) opts="${opts},windows_names" ;;
  esac
  warn "$dir is not writable; remounting $dev with $opts"
  confirm "Unmount and remount it now?" || return 1

  if [[ -n "$TARGET_DIR" ]]; then
    sudo umount "$dir" >/dev/null 2>&1 || true
    sleep 0.3
    if sudo mount -o "$opts" "$dev" "$dir"; then
      return 0
    fi
    warn "sudo remount with $opts failed"
    return 1
  fi

  udisksctl unmount -b "$dev" >/dev/null 2>&1 || true
  sleep 0.3
  local out
  if out="$(udisksctl mount -b "$dev" -o "$opts" 2>&1)"; then
    dim "  ${out//$'\n'/ }"
    return 0
  fi
  warn "remount with explicit uid/gid failed: $out"
  return 1
}

fix_posix_owner() {
  local dir="$1"
  command -v sudo >/dev/null 2>&1 || { warn "sudo not installed; cannot chown $dir"; return 1; }
  local owner_uid
  owner_uid="$(stat -c %u "$dir" 2>/dev/null || echo "?")"
  warn "$dir is owned by uid ${owner_uid} (you are $(id -u)); chown needs sudo"

  if [[ "$CHOWN_RECURSIVE" -eq 1 ]]; then
    confirm "Run RECURSIVE: sudo chown -R $(id -un):$(id -gn) '$dir' ?" || return 1
    sudo chown -R "$(id -un):$(id -gn)" "$dir" || { warn "chown -R failed"; return 1; }
  else
    confirm "Run (top-level only): sudo chown $(id -un):$(id -gn) '$dir' ?" || return 1
    sudo chown "$(id -un):$(id -gn)" "$dir" || { warn "chown failed"; return 1; }
  fi
}

ensure_writable() {
  local dev="$1" dir="$2" fstype="$3"
  if writable_by_user "$dir"; then
    ok "writable by $(id -un)"
    return 0
  fi
  if [[ "$NO_FIX" -eq 1 ]]; then
    warn "not writable (--no-fix given, leaving as is)"
    return 4
  fi

  if is_fat_family "$fstype"; then
    fix_fat_family "$dev" "$dir" "$fstype" || true
  else
    fix_posix_owner "$dir" || true
  fi

  if writable_by_user "$dir"; then
    ok "writable by $(id -un)"
    return 0
  fi
  warn "still not writable: $dir"
  return 4
}

# --- LUKS Unlock & Mounting ---

maybe_unlock_luks() {
  local dev="$1" fstype="$2"
  [[ "$fstype" == "crypto_LUKS" ]] || { printf '%s' "$dev"; return 0; }

  # Check if already unlocked (has a child crypt node)
  local existing
  existing="$(lsblk -lnpo NAME,TYPE "$dev" 2>/dev/null | awk '$2=="crypt"{print $1; exit}' || true)"
  if [[ -n "$existing" ]]; then
    dim "  LUKS container $dev already unlocked as $existing"
    printf '%s' "$existing"
    return 0
  fi

  info "unlocking LUKS container $dev"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    dim "  [dry-run] udisksctl unlock -b $dev"
    printf '%s' "$dev"
    return 0
  fi

  local out unlocked
  if ! out="$(udisksctl unlock -b "$dev" 2>&1)"; then
    warn "failed to unlock $dev: $out"
    return 3
  fi
  dim "  ${out//$'\n'/ }"
  unlocked="$(lsblk -lnpo NAME,TYPE "$dev" 2>/dev/null | awk '$2=="crypt"{print $1; exit}' || true)"
  [[ -n "$unlocked" ]] || { warn "unlocked $dev but could not find mapper device"; return 3; }
  printf '%s' "$unlocked"
}

mount_one() {
  local dev="$1" multi="$2"
  local fstype dir rc=0

  fstype="$(fstype_of "$dev")"
  if [[ "$fstype" == "crypto_LUKS" ]]; then
    dev="$(maybe_unlock_luks "$dev" "$fstype")" || return $?
    [[ "$DRY_RUN" -eq 0 ]] && fstype="$(fstype_of "$dev")"
  fi

  dir="$(mountpoint_of "$dev")"
  if [[ -n "$dir" ]]; then
    dim "  $dev already mounted at $dir"
    if [[ "$READ_ONLY" -eq 0 && "$DRY_RUN" -eq 0 ]]; then
      ensure_writable "$dev" "$dir" "$fstype" || rc=$?
    fi
    report "$dir"
    return "$rc"
  fi

  info "mounting $dev (${fstype:-unknown})"

  if [[ -n "$TARGET_DIR" ]]; then
    local dest="$TARGET_DIR"
    if [[ "$multi" -eq 1 ]]; then
      dest="${TARGET_DIR%/}/${dev##*/}"
    fi
    local mnt_opts=()
    [[ "$READ_ONLY" -eq 1 ]] && mnt_opts+=("ro")
    if [[ "$READ_ONLY" -eq 0 ]] && is_fat_family "$fstype"; then
      mnt_opts+=("uid=$(id -u)" "gid=$(id -g)" "umask=022")
    fi
    local mnt_args=()
    if [[ ${#mnt_opts[@]} -gt 0 ]]; then
      local joined
      joined="$(IFS=,; echo "${mnt_opts[*]}")"
      mnt_args=(-o "$joined")
    fi

    if [[ "$DRY_RUN" -eq 1 ]]; then
      dim "  [dry-run] mkdir -p '$dest' && sudo mount ${mnt_args[*]} '$dev' '$dest'"
      return 0
    fi

    mkdir -p "$dest"
    if ! sudo mount "${mnt_args[@]}" "$dev" "$dest"; then
      warn "sudo mount failed for $dev"
      return 3
    fi
    dir="$dest"
  else
    local opts=()
    [[ "$READ_ONLY" -eq 1 ]] && opts=(-o ro)
    if [[ "$DRY_RUN" -eq 1 ]]; then
      dim "  [dry-run] udisksctl mount -b '$dev' ${opts[*]}"
      return 0
    fi

    local out
    if ! out="$(udisksctl mount -b "$dev" "${opts[@]}" 2>&1)"; then
      warn "$out"
      return 3
    fi
    dim "  ${out//$'\n'/ }"
    dir="$(mountpoint_of "$dev")"
    [[ -n "$dir" ]] || { warn "udisks reported success but $dev is not in findmnt"; return 3; }
  fi

  ok "mounted at $dir"
  if [[ "$READ_ONLY" -eq 0 ]]; then
    ensure_writable "$dev" "$dir" "$fstype" || rc=$?
  fi
  report "$dir"

  if [[ "$OPEN_FM" -eq 1 ]] && command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$dir" >/dev/null 2>&1 &
  fi
  return "$rc"
}

report() {
  local dir="$1"
  if [[ "$PRINT_PATH" -eq 1 ]]; then
    printf '%s\n' "$dir"
    return 0
  fi
  local free_sp
  free_sp="$(df -h --output=avail "$dir" 2>/dev/null | tail -1 | tr -d ' ' || echo '?')"
  printf '   %spath:%s %s\n' "$C_DIM" "$C_0" "$dir"
  printf '   %sfree:%s %s\n' "$C_DIM" "$C_0" "$free_sp"
}

# --- Argument Parsing ---
LIST_ONLY=0
JSON_ONLY=0
MOUNT_ALL=0
READ_ONLY=0
NO_FIX=0
CHOWN_RECURSIVE=0
ASSUME_YES=0
PRINT_PATH=0
OPEN_FM=0
DRY_RUN=0
TARGET_DIR=""
LABEL_SPEC=""
SPECS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    -l|--list)            LIST_ONLY=1 ;;
    -j|--json)            JSON_ONLY=1 ;;
    -a|--all)             MOUNT_ALL=1 ;;
    -r|--read-only)       READ_ONLY=1 ;;
    --no-fix)             NO_FIX=1 ;;
    --chown-recursive)    CHOWN_RECURSIVE=1 ;;
    -y|--yes)             ASSUME_YES=1 ;;
    -q|--print-path)      PRINT_PATH=1; LOG_FD=2 ;;
    -o|--open)            OPEN_FM=1 ;;
    -n|--dry-run)         DRY_RUN=1 ;;
    -d|--dir)
      [[ $# -ge 2 ]] || die "--dir needs a path" 1
      TARGET_DIR="$2"; shift ;;
    --label)
      [[ $# -ge 2 ]] || die "--label needs a name" 1
      LABEL_SPEC="$2"; shift ;;
    -h|--help)            usage; exit 0 ;;
    --)                   shift; SPECS+=("$@"); break ;;
    -*)                   die "unknown option: $1 (try --help)" 1 ;;
    *)                    SPECS+=("$1") ;;
  esac
  shift
done

command -v lsblk >/dev/null 2>&1 || die "lsblk not found (install util-linux)" 1
if [[ "$LIST_ONLY" -eq 0 && "$JSON_ONLY" -eq 0 && -z "$TARGET_DIR" ]]; then
  command -v udisksctl >/dev/null 2>&1 || die "udisksctl not found (install udisks2)" 1
fi

if [[ "$JSON_ONLY" -eq 1 ]]; then
  print_json
  exit 0
fi

if [[ "$LIST_ONLY" -eq 1 ]]; then
  list_devices || exit 2
  exit 0
fi

# Resolve target device(s)
DEVICES=()
if [[ "$MOUNT_ALL" -eq 1 ]]; then
  mapfile -t DEVICES < <(usb_partitions | awk -F'\t' '$5 == "-" {print $1}')
  [[ ${#DEVICES[@]} -gt 0 ]] || die "no unmounted USB partitions found" 2
elif [[ -n "$LABEL_SPEC" ]]; then
  mapfile -t DEVICES < <(resolve_by_label "$LABEL_SPEC") || true
  [[ ${#DEVICES[@]} -gt 0 && -n "${DEVICES[0]:-}" ]] || die "no partition labelled '$LABEL_SPEC'" 2
elif [[ ${#SPECS[@]} -gt 0 ]]; then
  for sp in "${SPECS[@]}"; do
    mapfile -t tmp_devs < <(resolve_targets "$sp") || true
    [[ ${#tmp_devs[@]} -gt 0 && -n "${tmp_devs[0]:-}" ]] || die "no such block device: $sp" 2
    DEVICES+=("${tmp_devs[@]}")
  done
else
  mapfile -t DEVICES < <(pick_devices) || true
  [[ ${#DEVICES[@]} -gt 0 && -n "${DEVICES[0]:-}" ]] || die "no device selected" 2
fi

multi=0
[[ ${#DEVICES[@]} -gt 1 ]] && multi=1

rc=0
for dev in "${DEVICES[@]}"; do
  mount_one "$dev" "$multi" || rc=$?
  [[ "$rc" -eq 5 ]] && die "aborted by user" 5
done
exit "$rc"
