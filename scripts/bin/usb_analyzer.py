#!/usr/bin/env python3
"""
usb_analyzer.py — USB Storage Discovery, Filesystem Limits & Content Analyzer
-----------------------------------------------------------------------------
Discovers USB storage devices via lsblk + sysfs + udev/findmnt (vendor, model,
USB version & link speed, partition table, filesystem, exact max file & volume
size limits, OS compatibility, cluster size, inodes, mount status) and performs
a fast os.scandir()-based content scan (file composition, age timeline, top
folders, largest files, cluster slack, trash detection, optional SHA-256
duplicate detection, non-destructive read benchmark, and JSON export).
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import heapq
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
    from rich.table import Table
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

console = Console() if HAS_RICH else None

TITLE_ART = r"""
  _   _  _____ ____      _                _
 | | | |/ ____|  _ \    / \   _ __   __ _| |_   _ _______ ____
 | | | | (___ | |_) |  / _ \ | '_ \ / _` | | | | |_  / _ \ '__|
 | |_| |\___ \|  _ <  / ___ \| | | | (_| | | |_| |/ /  __/ |
  \___/ _____) | |_) |/_/   \_\_| |_|\__,_|_|\__, /___\___|_|
       |_____/                               |___/
""".strip("\n")

KiB = 1024
MiB = 1024 ** 2
GiB = 1024 ** 3
TiB = 1024 ** 4
PiB = 1024 ** 5
EiB = 1024 ** 6

# Exact filesystem specifications: max file size, max volume size, OS support, notes
FILESYSTEM_SPECS: Dict[str, Dict[str, Any]] = {
    "fat32": {
        "name": "FAT32",
        "max_file_bytes": 4 * GiB - 1,
        "max_file_str": "4 GiB - 1 B",
        "max_volume_str": "2 TiB (512B) / 16 TiB (4K)",
        "os_support": "Win ✓ · macOS ✓ · Linux ✓",
        "journaling": False,
        "posix_perms": False,
        "restricted": True,
        "notes": "Universal compatibility, but single files >= 4 GiB will fail (ISOs, 4K video, VMs).",
        "best_for": "UEFI boot, cameras, legacy consoles, car stereos (<4 GiB files)",
    },
    "fat16": {
        "name": "FAT16",
        "max_file_bytes": 2 * GiB - 1,
        "max_file_str": "2 GiB (4 GiB w/ 64K clusters)",
        "max_volume_str": "2 GiB (4 GiB w/ 64K clusters)",
        "os_support": "Win ✓ · macOS ✓ · Linux ✓",
        "journaling": False,
        "posix_perms": False,
        "restricted": True,
        "notes": "Legacy DOS filesystem with strict 2 GiB file and partition ceiling.",
        "best_for": "Tiny embedded devices & retro hardware only",
    },
    "fat12": {
        "name": "FAT12",
        "max_file_bytes": 32 * MiB,
        "max_file_str": "32 MiB",
        "max_volume_str": "32 MiB",
        "os_support": "Win ✓ · macOS ✓ · Linux ✓",
        "journaling": False,
        "posix_perms": False,
        "restricted": True,
        "notes": "Legacy floppy/EFI-tiny format capped at 32 MiB.",
        "best_for": "Legacy floppy images & micro-boot partitions",
    },
    "vfat": {
        "name": "FAT / VFAT (likely FAT32)",
        "max_file_bytes": 4 * GiB - 1,
        "max_file_str": "4 GiB - 1 B (FAT32) / 2 GiB (FAT16)",
        "max_volume_str": "2 TiB (FAT32)",
        "os_support": "Win ✓ · macOS ✓ · Linux ✓",
        "journaling": False,
        "posix_perms": False,
        "restricted": True,
        "notes": "Universal FAT format; single files >= 4 GiB are rejected on FAT32.",
        "best_for": "Cross-platform small-file transfer & UEFI boot",
    },
    "exfat": {
        "name": "exFAT",
        "max_file_bytes": 16 * EiB - 1,
        "max_file_str": "16 EiB (Unlimited)",
        "max_volume_str": "128 PiB",
        "os_support": "Win ✓ · macOS ✓ · Linux ✓",
        "journaling": False,
        "posix_perms": False,
        "restricted": False,
        "notes": "Best universal USB/SD format — no 4 GiB limit; no journaling (always eject safely).",
        "best_for": "Large USB drives & SD cards shared across Windows, macOS & Linux",
    },
    "ntfs": {
        "name": "NTFS",
        "max_file_bytes": 16 * TiB,
        "max_file_str": "16 TiB (4K) – 8 PiB (Win10+)",
        "max_volume_str": "256 TiB – 8 PiB",
        "os_support": "Win ✓ · macOS R/O · Linux ✓ (ntfs3)",
        "journaling": True,
        "posix_perms": False,
        "restricted": False,
        "notes": "Journaled Windows format; macOS mounts read-only natively (needs 3rd-party driver to write).",
        "best_for": "Large external HDDs/SSDs used primarily on Windows + Linux",
    },
    "ext4": {
        "name": "ext4",
        "max_file_bytes": 16 * TiB,
        "max_file_str": "16 TiB (4 KiB blocks)",
        "max_volume_str": "1 EiB",
        "os_support": "Win ✗ (WSL2) · macOS ✗ · Linux ✓",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "Rock-solid Linux journaling filesystem with full POSIX permissions & symlinks.",
        "best_for": "Linux-only external drives, backups & portable workspaces",
    },
    "ext3": {
        "name": "ext3",
        "max_file_bytes": 2 * TiB,
        "max_file_str": "2 TiB (4 KiB blocks)",
        "max_volume_str": "16 TiB",
        "os_support": "Win ✗ · macOS ✗ · Linux ✓",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "Older Linux journaled filesystem (superseded by ext4).",
        "best_for": "Legacy Linux compatibility",
    },
    "ext2": {
        "name": "ext2",
        "max_file_bytes": 2 * TiB,
        "max_file_str": "2 TiB (4 KiB blocks)",
        "max_volume_str": "16 TiB",
        "os_support": "Win ✗ · macOS ✗ · Linux ✓",
        "journaling": False,
        "posix_perms": True,
        "restricted": False,
        "notes": "Non-journaled Linux filesystem; low flash write overhead but slow fsck after unsafe unplug.",
        "best_for": "Small Linux boot partitions",
    },
    "btrfs": {
        "name": "Btrfs",
        "max_file_bytes": 16 * EiB - 1,
        "max_file_str": "16 EiB (Unlimited)",
        "max_volume_str": "16 EiB",
        "os_support": "Win ✗ (WinBtrfs) · macOS ✗ · Linux ✓",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "Copy-on-Write with snapshots, transparent zstd compression & data checksums.",
        "best_for": "Linux backups, bit-rot protection & compressed portable archives",
    },
    "xfs": {
        "name": "XFS",
        "max_file_bytes": 8 * EiB - 1,
        "max_file_str": "8 EiB (Unlimited)",
        "max_volume_str": "8 EiB",
        "os_support": "Win ✗ · macOS ✗ · Linux ✓",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "High-throughput 64-bit Linux journaling FS (note: cannot be shrunk online).",
        "best_for": "High-speed Linux external SSDs & large media/VM storage",
    },
    "f2fs": {
        "name": "F2FS",
        "max_file_bytes": int(3.94 * TiB),
        "max_file_str": "3.94 TiB",
        "max_volume_str": "16 TiB",
        "os_support": "Win ✗ · macOS ✗ · Linux ✓",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "Flash-Friendly File System designed for NAND flash wear-leveling & random write speed.",
        "best_for": "Linux-only USB flash sticks & SD cards",
    },
    "zfs": {
        "name": "ZFS",
        "max_file_bytes": 16 * EiB - 1,
        "max_file_str": "16 EiB (Unlimited)",
        "max_volume_str": "256 ZiB",
        "os_support": "Win ✗ · macOS (OpenZFS) · Linux ✓",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "Enterprise CoW filesystem with end-to-end checksums, snapshots & compression.",
        "best_for": "Cold archival & ZFS send/receive backup pools",
    },
    "apfs": {
        "name": "APFS",
        "max_file_bytes": 8 * EiB - 1,
        "max_file_str": "8 EiB (Unlimited)",
        "max_volume_str": "8 EiB",
        "os_support": "Win ✗ · macOS ✓ · Linux R/O (FUSE)",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "Native Apple flash/SSD filesystem with snapshots & native encryption.",
        "best_for": "macOS-only drives & Time Machine",
    },
    "hfsplus": {
        "name": "HFS+",
        "max_file_bytes": 8 * EiB - 1,
        "max_file_str": "8 EiB (Unlimited)",
        "max_volume_str": "8 EiB",
        "os_support": "Win ✗ · macOS ✓ · Linux R/O (if journaled)",
        "journaling": True,
        "posix_perms": True,
        "restricted": False,
        "notes": "Legacy Apple format; Linux mounts journaled HFS+ read-only unless journaling is disabled.",
        "best_for": "Older macOS compatibility",
    },
    "udf": {
        "name": "UDF",
        "max_file_bytes": 16 * EiB - 1,
        "max_file_str": "16 EiB (Unlimited)",
        "max_volume_str": "2 TiB – 16 TiB",
        "os_support": "Win ✓ · macOS ✓ · Linux ✓",
        "journaling": False,
        "posix_perms": True,
        "restricted": False,
        "notes": "Universal Disk Format (optical/USB); cross-platform with large files & permissions.",
        "best_for": "Optical media & cross-platform read-mostly archives",
    },
    "iso9660": {
        "name": "ISO 9660",
        "max_file_bytes": 4 * GiB - 1,
        "max_file_str": "4 GiB (Lvl 1–2) / 8 TiB (Lvl 3)",
        "max_volume_str": "8 TiB",
        "os_support": "Win ✓ · macOS ✓ · Linux ✓ (Read-Only)",
        "journaling": False,
        "posix_perms": False,
        "restricted": True,
        "notes": "Read-only optical / bootable Live-USB installer image.",
        "best_for": "Bootable OS installer USBs",
    },
    "squashfs": {
        "name": "SquashFS",
        "max_file_bytes": 16 * EiB - 1,
        "max_file_str": "16 EiB (Read-Only)",
        "max_volume_str": "16 EiB",
        "os_support": "Linux ✓ (Read-Only)",
        "journaling": False,
        "posix_perms": True,
        "restricted": False,
        "notes": "Compressed read-only Linux filesystem image.",
        "best_for": "Live-USB system images & read-only archives",
    },
    "crypto_luks": {
        "name": "LUKS Encrypted",
        "max_file_bytes": None,
        "max_file_str": "Depends on unlocked inner FS",
        "max_volume_str": "Hardware / inner FS limit",
        "os_support": "Linux ✓ (cryptsetup)",
        "journaling": False,
        "posix_perms": False,
        "restricted": False,
        "notes": "Encrypted block container — unlock with cryptsetup / udisksctl to inspect inner FS.",
        "best_for": "Encrypted sensitive portable storage",
    },
    "swap": {
        "name": "Linux Swap",
        "max_file_bytes": None,
        "max_file_str": "N/A (Virtual Memory)",
        "max_volume_str": "OS swap limit",
        "os_support": "Linux ✓",
        "journaling": False,
        "posix_perms": False,
        "restricted": False,
        "notes": "Virtual memory swap partition (not a file storage filesystem).",
        "best_for": "Linux memory paging",
    },
}

FS_GUIDE_ORDER: Tuple[str, ...] = ("exfat", "fat32", "ntfs", "ext4", "btrfs", "xfs", "f2fs", "apfs", "udf")

TRASH_DIR_NAMES = {"$recycle.bin", "system volume information", ".trashes"}

EXT_MAP: Dict[str, str] = {
    # Code & Scripts
    ".py": "Python", ".pyw": "Python", ".ipynb": "Python",
    ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".jsx": "React (JS)", ".tsx": "React (TS)", ".vue": "Vue.js",
    ".svelte": "Svelte",
    ".c": "C", ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".h": "C/C++ Header", ".hpp": "C/C++ Header",
    ".cs": "C#", ".java": "Java", ".go": "Go", ".rs": "Rust", ".zig": "Zig",
    ".swift": "Swift", ".kt": "Kotlin", ".rb": "Ruby", ".php": "PHP", ".lua": "Lua",
    ".pl": "Perl", ".nix": "Nix", ".qml": "QML",
    ".html": "HTML", ".htm": "HTML", ".css": "CSS", ".scss": "CSS/Sass", ".less": "CSS/Less",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell", ".fish": "Shell", ".bat": "Shell/Batch", ".ps1": "PowerShell",
    # Docs & Config
    ".md": "Markdown", ".txt": "Text", ".log": "Logs", ".csv": "CSV/Data", ".tsv": "CSV/Data",
    ".json": "JSON", ".yaml": "YAML", ".yml": "YAML", ".toml": "TOML", ".xml": "XML", ".ini": "Config", ".conf": "Config",
    ".sql": "SQL/DB", ".db": "SQL/DB", ".sqlite": "SQL/DB", ".sqlite3": "SQL/DB",
    ".pdf": "PDF", ".epub": "eBook", ".mobi": "eBook",
    ".doc": "Document", ".docx": "Document", ".odt": "Document", ".rtf": "Document",
    ".xls": "Spreadsheet", ".xlsx": "Spreadsheet", ".ods": "Spreadsheet",
    ".ppt": "Presentation", ".pptx": "Presentation", ".odp": "Presentation",
    # Media
    ".jpg": "Image", ".jpeg": "Image", ".png": "Image", ".gif": "Image", ".svg": "Image",
    ".webp": "Image", ".bmp": "Image", ".heic": "Image", ".avif": "Image", ".tiff": "Image",
    ".raw": "Image", ".cr2": "Image", ".nef": "Image", ".arw": "Image", ".dng": "Image",
    ".mp4": "Video", ".mkv": "Video", ".mov": "Video", ".avi": "Video", ".webm": "Video",
    ".m4v": "Video", ".wmv": "Video", ".flv": "Video", ".ts": "TypeScript",
    ".mp3": "Audio", ".wav": "Audio", ".flac": "Audio", ".m4a": "Audio", ".ogg": "Audio",
    ".opus": "Audio", ".aac": "Audio", ".mid": "Audio", ".midi": "Audio",
    # Archives, Disk Images & Packages
    ".zip": "Archive", ".tar": "Archive", ".gz": "Archive", ".tgz": "Archive", ".bz2": "Archive",
    ".xz": "Archive", ".zst": "Archive", ".7z": "Archive", ".rar": "Archive",
    ".iso": "Disk Image", ".img": "Disk Image", ".qcow2": "Disk Image", ".vdi": "Disk Image",
    ".dmg": "Disk Image", ".vhd": "Disk Image", ".vmdk": "Disk Image",
    ".apk": "App/Package", ".deb": "App/Package", ".rpm": "App/Package", ".pkg": "App/Package",
    ".appimage": "App/Package", ".exe": "App/Package", ".msi": "App/Package",
    # ROMs / Games
    ".nes": "ROM/Game", ".sfc": "ROM/Game", ".smc": "ROM/Game", ".gba": "ROM/Game",
    ".nds": "ROM/Game", ".n64": "ROM/Game", ".nsp": "ROM/Game", ".xci": "ROM/Game", ".chd": "ROM/Game",
}


# --- Helpers -----------------------------------------------------------------

def human_size(size_bytes: Optional[int | float]) -> str:
    if size_bytes is None:
        return "Unknown"
    try:
        val = float(size_bytes)
    except (TypeError, ValueError):
        return str(size_bytes)
    if val < 0:
        return f"-{human_size(-val)}"
    if val == 0:
        return "0 B"
    units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")
    idx = min(int(math.floor(math.log(val, 1024))), len(units) - 1)
    scaled = val / (1024 ** idx)
    if idx == 0:
        return f"{int(scaled)} B"
    return f"{scaled:.2f} {units[idx]}" if scaled < 10 else f"{scaled:.1f} {units[idx]}"


def draw_bar(value: float, max_value: float, width: int = 12) -> str:
    if max_value <= 0:
        filled = 0
    else:
        ratio = max(0.0, min(1.0, value / max_value))
        filled = int(round(ratio * width))
    return "█" * filled + "░" * (width - filled)


def _clean_str(val: Optional[str]) -> Optional[str]:
    if val is None:
        return None
    s = str(val).strip()
    return s if s else None


def resolve_filesystem_info(
    fstype: Optional[str],
    fsver: Optional[str] = None,
    part_size: Optional[int] = None,
    free_bytes: Optional[int] = None,
) -> Dict[str, Any]:
    """Return rich filesystem capabilities, exact max file size, OS support, and practical limits."""
    raw_fs = (_clean_str(fstype) or "").lower()
    raw_ver = (_clean_str(fsver) or "").lower()

    key = raw_fs
    if raw_fs in ("vfat", "msdos", "fat"):
        if "fat12" in raw_ver:
            key = "fat12"
        elif "fat16" in raw_ver:
            key = "fat16"
        elif "fat32" in raw_ver:
            key = "fat32"
        elif part_size and part_size > 4 * GiB:
            key = "fat32"
        else:
            key = "vfat"
    elif raw_fs in ("ntfs3", "ntfs-3g", "fuseblk"):
        key = "ntfs"
    elif raw_fs in ("zfs_member",):
        key = "zfs"
    elif raw_fs in ("hfs",):
        key = "hfsplus"
    elif raw_fs == "fat_or_exfat":
        info = {
            "key": "fat_or_exfat",
            "raw_fstype": None,
            "fsver": None,
            "name": "FAT32 or exFAT",
            "max_file_bytes": None,
            "max_file_str": "4 GiB - 1 B (if FAT32) / 16 EiB (if exFAT)",
            "max_volume_str": "2 TiB (FAT32) / 128 PiB (exFAT)",
            "os_support": "Win ✓ · macOS ✓ · Linux ✓",
            "journaling": False,
            "posix_perms": False,
            "restricted": False,
            "notes": "32-bit volume UUID detected; mount or run blkid to distinguish FAT32 (4 GiB cap) vs exFAT.",
            "best_for": "",
            "effective_max_file_bytes": None,
            "limited_by_fs": False,
        }
        return info

    spec = FILESYSTEM_SPECS.get(key)
    if spec is None:
        disp = raw_fs.upper() if raw_fs else "Unknown / Unformatted"
        info: Dict[str, Any] = {
            "key": key or "unknown",
            "raw_fstype": _clean_str(fstype),
            "fsver": _clean_str(fsver),
            "name": disp,
            "max_file_bytes": None,
            "max_file_str": "Unknown (mount or inspect with sudo blkid)" if not raw_fs else "Unknown",
            "max_volume_str": "Unknown",
            "os_support": "Unknown",
            "journaling": None,
            "posix_perms": None,
            "restricted": False,
            "notes": "Unrecognized or unprobed filesystem metadata." if raw_fs else "Partition may be unformatted, encrypted, or unreadable without udev/root metadata.",
            "best_for": "",
        }
    else:
        info = dict(spec)
        info["key"] = key
        info["raw_fstype"] = _clean_str(fstype)
        info["fsver"] = _clean_str(fsver)

    # Effective single-file limit given current free space
    max_fb = info.get("max_file_bytes")
    if max_fb is not None and free_bytes is not None:
        info["effective_max_file_bytes"] = min(max_fb, free_bytes)
        info["limited_by_fs"] = (free_bytes > max_fb)
    else:
        info["effective_max_file_bytes"] = max_fb
        info["limited_by_fs"] = False

    return info


def read_vfs_info(mountpoint: str) -> Optional[Dict[str, Any]]:
    """Query os.statvfs() for exact cluster/block size, max filename length, inodes, and RO flag."""
    try:
        sv = os.statvfs(mountpoint)
    except OSError:
        return None
    block_size = sv.f_frsize or sv.f_bsize or 4096
    inodes_total = sv.f_files
    inodes_free = sv.f_ffree
    inodes_used = max(0, inodes_total - inodes_free) if inodes_total > 0 else 0
    inodes_pct = (inodes_used / inodes_total * 100.0) if inodes_total > 0 else None
    rdonly = bool(sv.f_flag & getattr(os, "ST_RDONLY", 1))
    return {
        "block_size": block_size,
        "namemax": sv.f_namemax,
        "inodes_total": inodes_total,
        "inodes_used": inodes_used,
        "inodes_free": inodes_free,
        "inodes_pct": round(inodes_pct, 1) if inodes_pct is not None else None,
        "mount_ro": rdonly,
    }


def query_findmnt(path: str) -> Dict[str, Optional[str]]:
    """Query findmnt for the exact underlying filesystem, source device, and mount options."""
    out: Dict[str, Optional[str]] = {"source": None, "target": None, "fstype": None, "options": None}
    try:
        res = subprocess.run(
            ["findmnt", "-n", "-J", "-T", path],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(res.stdout)
        fss = data.get("filesystems") or []
        if fss:
            entry = fss[0]
            out["source"] = _clean_str(entry.get("source"))
            out["target"] = _clean_str(entry.get("target"))
            out["fstype"] = _clean_str(entry.get("fstype"))
            out["options"] = _clean_str(entry.get("options"))
    except Exception:
        pass
    return out


def _scan_dev_disk_symlinks() -> Tuple[Dict[str, str], Dict[str, str]]:
    """Zero-privilege fallback mapping block dev name -> UUID and LABEL from /dev/disk/by-*."""
    uuid_by_dev: Dict[str, str] = {}
    label_by_dev: Dict[str, str] = {}
    for folder, target_map in (("/dev/disk/by-uuid", uuid_by_dev), ("/dev/disk/by-label", label_by_dev)):
        try:
            with os.scandir(folder) as it:
                for entry in it:
                    try:
                        dev_name = os.path.basename(os.path.realpath(entry.path))
                        if dev_name and dev_name not in target_map:
                            target_map[dev_name] = entry.name
                    except OSError:
                        pass
        except OSError:
            pass
    return uuid_by_dev, label_by_dev


def query_udev_fs_props(dev_name: str) -> Dict[str, Optional[str]]:
    """Fallback query to udevadm for ID_FS_TYPE, ID_FS_VERSION, ID_FS_LABEL, ID_FS_UUID, ID_PART_TABLE_TYPE."""
    props: Dict[str, Optional[str]] = {}
    try:
        res = subprocess.run(
            ["udevadm", "info", "--query=property", f"--name=/dev/{dev_name}"],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        if res.returncode != 0:
            return props
        for line in res.stdout.splitlines():
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            v_clean = _clean_str(v)
            if k == "ID_FS_TYPE":
                props["fstype"] = v_clean
            elif k == "ID_FS_VERSION":
                props["fsver"] = v_clean
            elif k == "ID_FS_LABEL":
                props["label"] = v_clean
            elif k == "ID_FS_UUID":
                props["uuid"] = v_clean
            elif k == "ID_PART_TABLE_TYPE":
                props["pttype"] = v_clean
    except Exception:
        pass
    return props


def read_sysfs_usb_info(disk_name: str) -> Dict[str, Optional[str]]:
    """Inspect /sys/block/<disk> ancestors for USB link speed, version, and IDs."""
    info: Dict[str, Optional[str]] = {
        "usb_speed_mbps": None,
        "usb_version": None,
        "usb_id": None,
        "usb_manufacturer": None,
        "usb_product": None,
    }
    block_path = Path("/sys/block") / disk_name
    if not block_path.exists():
        return info
    try:
        resolved = block_path.resolve()
        for parent in (resolved, *resolved.parents):
            speed_file = parent / "speed"
            if speed_file.is_file():
                info["usb_speed_mbps"] = _clean_str(speed_file.read_text(errors="ignore"))
                ver_file = parent / "version"
                if ver_file.is_file():
                    info["usb_version"] = _clean_str(ver_file.read_text(errors="ignore"))
                vid_file = parent / "idVendor"
                pid_file = parent / "idProduct"
                if vid_file.is_file() and pid_file.is_file():
                    vid = _clean_str(vid_file.read_text(errors="ignore"))
                    pid = _clean_str(pid_file.read_text(errors="ignore"))
                    if vid and pid:
                        info["usb_id"] = f"{vid}:{pid}"
                mfr_file = parent / "manufacturer"
                if mfr_file.is_file():
                    info["usb_manufacturer"] = _clean_str(mfr_file.read_text(errors="ignore"))
                prod_file = parent / "product"
                if prod_file.is_file():
                    info["usb_product"] = _clean_str(prod_file.read_text(errors="ignore"))
                break
    except OSError:
        pass
    return info


def format_usb_link(usb_info: Dict[str, Optional[str]]) -> str:
    ver = usb_info.get("usb_version")
    spd = usb_info.get("usb_speed_mbps")
    parts = []
    if ver:
        parts.append(f"USB {ver}")
    if spd:
        try:
            mbps = int(float(spd))
            if mbps >= 1000:
                parts.append(f"{mbps / 1000:g} Gbps")
            else:
                parts.append(f"{mbps} Mbps")
        except ValueError:
            parts.append(f"{spd} Mbps")
    return " · ".join(parts) if parts else "USB"


def detect_usb_bottleneck(usb_info: Optional[Dict[str, Optional[str]]]) -> Optional[str]:
    """Warn if a USB 3.x drive is connected at USB 2.0 (480 Mbps) or slower speeds."""
    if not usb_info:
        return None
    ver_s = usb_info.get("usb_version")
    spd_s = usb_info.get("usb_speed_mbps")
    if not ver_s or not spd_s:
        return None
    try:
        ver = float(ver_s)
        spd = float(spd_s)
    except ValueError:
        return None
    if ver >= 3.0 and spd <= 480:
        return f"USB {ver_s} drive running at {int(spd)} Mbps (USB 2.0 port/cable bottleneck!)"
    return None


# --- Block Device Discovery --------------------------------------------------

def get_lsblk_data() -> Optional[Dict[str, Any]]:
    col_sets = [
        "NAME,TRAN,MOUNTPOINT,MOUNTPOINTS,FSTYPE,FSVER,PTTYPE,SIZE,RO,RM,ROTA,MODEL,VENDOR,SERIAL,UUID,LABEL",
        "NAME,TRAN,MOUNTPOINT,MOUNTPOINTS,FSTYPE,SIZE,RO,RM,MODEL,VENDOR,SERIAL,UUID,LABEL",
        "NAME,TRAN,MOUNTPOINT,FSTYPE,SIZE,RO,RM,MODEL,VENDOR,SERIAL,UUID,LABEL",
    ]
    for cols in col_sets:
        try:
            res = subprocess.run(["lsblk", "-J", "-b", "-o", cols], capture_output=True, text=True, check=True)
            return json.loads(res.stdout)
        except FileNotFoundError:
            print("Error: 'lsblk' is not installed.", file=sys.stderr)
            return None
        except subprocess.CalledProcessError:
            continue
        except json.JSONDecodeError as e:
            print(f"Error parsing lsblk JSON: {e}", file=sys.stderr)
            return None
    print("Error running lsblk.", file=sys.stderr)
    return None


def _extract_mountpoints(dev: Dict[str, Any]) -> List[str]:
    mps: List[str] = []
    raw_list = dev.get("mountpoints")
    if isinstance(raw_list, list):
        for m in raw_list:
            if m and not str(m).startswith("["):
                mps.append(str(m))
    mp = dev.get("mountpoint")
    if mp and not str(mp).startswith("[") and str(mp) not in mps:
        mps.append(str(mp))
    return mps


def discover_usb_devices(
    lsblk_data: Dict[str, Any],
    device_filter: Optional[str] = None,
    include_all: bool = False,
    enrich_live: bool = True,
) -> List[Dict[str, Any]]:
    """Return enriched USB (or all) leaf partitions/devices with inherited parent hardware metadata."""
    found: List[Dict[str, Any]] = []
    seen: set[str] = set()
    uuid_links, label_links = _scan_dev_disk_symlinks() if enrich_live else ({}, {})

    def walk(devices: List[Dict[str, Any]], parent_meta: Optional[Dict[str, Any]] = None) -> None:
        for dev in devices:
            name = dev.get("name", "unknown")
            tran = _clean_str(dev.get("tran"))
            is_usb_root = (tran == "usb")
            is_usb = is_usb_root or (parent_meta is not None and parent_meta.get("is_usb", False))

            if not is_usb and not include_all:
                if dev.get("children"):
                    walk(dev["children"], None)
                continue

            if parent_meta is None:
                sys_usb = read_sysfs_usb_info(name) if (is_usb_root and enrich_live) else {}
                meta = {
                    "is_usb": is_usb,
                    "parent_disk": name,
                    "tran": tran or ("usb" if is_usb else None),
                    "vendor": _clean_str(dev.get("vendor")) or sys_usb.get("usb_manufacturer"),
                    "model": _clean_str(dev.get("model")) or sys_usb.get("usb_product"),
                    "serial": _clean_str(dev.get("serial")),
                    "pttype": _clean_str(dev.get("pttype")),
                    "rota": dev.get("rota"),
                    "usb_info": sys_usb,
                }
            else:
                meta = parent_meta

            children = dev.get("children") or []
            mps = _extract_mountpoints(dev)
            is_leaf = (len(children) == 0) or (len(mps) > 0)

            if is_leaf and name not in seen:
                if not (children and not mps):
                    seen.add(name)
                    fstype = _clean_str(dev.get("fstype"))
                    fsver = _clean_str(dev.get("fsver"))
                    label = _clean_str(dev.get("label")) or label_links.get(name)
                    uuid = _clean_str(dev.get("uuid")) or uuid_links.get(name)
                    pttype = _clean_str(dev.get("pttype")) or meta.get("pttype")
                    mount_options: Optional[str] = None
                    mp = mps[0] if mps else None

                    if enrich_live:
                        if mp:
                            fm = query_findmnt(mp)
                            fstype = fstype or fm.get("fstype")
                            mount_options = fm.get("options")
                        if not fstype or not fsver or not pttype:
                            uprops = query_udev_fs_props(name)
                            fstype = fstype or uprops.get("fstype")
                            fsver = fsver or uprops.get("fsver")
                            label = label or uprops.get("label")
                            uuid = uuid or uprops.get("uuid")
                            pttype = pttype or uprops.get("pttype")

                    # Subtle hint if lsblk/udev lacked fstype but UUID is a 32-bit XXXX-XXXX FAT/exFAT serial
                    uuid_hint_fs: Optional[str] = None
                    if not fstype and uuid and len(uuid) == 9 and uuid[4] == "-":
                        uuid_hint_fs = "fat_or_exfat"

                    size_b = int(dev.get("size") or 0)
                    rota_val = dev.get("rota")
                    if rota_val is None:
                        rota_val = meta.get("rota")

                    found.append({
                        "name": name,
                        "dev_path": f"/dev/{name}",
                        "parent_disk": meta["parent_disk"],
                        "tran": tran or meta.get("tran"),
                        "is_usb": is_usb,
                        "vendor": _clean_str(dev.get("vendor")) or meta["vendor"],
                        "model": _clean_str(dev.get("model")) or meta["model"],
                        "serial": _clean_str(dev.get("serial")) or meta["serial"],
                        "usb_info": meta["usb_info"],
                        "size": size_b,
                        "fstype": fstype,
                        "fsver": fsver,
                        "fstype_inferred": uuid_hint_fs,
                        "pttype": pttype,
                        "label": label,
                        "uuid": uuid,
                        "ro": bool(dev.get("ro")),
                        "rm": bool(dev.get("rm")),
                        "rota": rota_val,
                        "mountpoints": mps,
                        "mountpoint": mp,
                        "mount_options": mount_options,
                    })

            if children:
                walk(children, meta)

    walk(lsblk_data.get("blockdevices", []))

    if device_filter:
        filt = device_filter.removeprefix("/dev/")
        found = [d for d in found if d["name"] == filt or d["parent_disk"] == filt]

    found.sort(key=lambda d: (not d.get("is_usb", True), d["mountpoint"] is None, d["size"]))
    return found


# --- Non-Destructive Read Benchmark ------------------------------------------

def benchmark_read_speed(root_path: str, candidate_file: Optional[str] = None, max_bytes: int = 64 * MiB) -> Optional[Dict[str, Any]]:
    """Sequentially read up to 64 MiB from a large existing file to measure real read throughput."""
    target = candidate_file
    target_size = 0
    if target and os.path.isfile(target):
        try:
            target_size = os.path.getsize(target)
        except OSError:
            target = None

    if not target or target_size < 4 * MiB:
        # Quick scan up to depth 2 for a >= 4 MiB file
        best_p: Optional[str] = None
        best_sz = 0
        for dirpath, dirnames, filenames in os.walk(root_path):
            rel = os.path.relpath(dirpath, root_path)
            if rel != "." and rel.count(os.sep) >= 2:
                dirnames[:] = []
                continue
            for fn in filenames:
                fp = os.path.join(dirpath, fn)
                try:
                    st = os.lstat(fp)
                    if st.st_size > best_sz:
                        best_sz = st.st_size
                        best_p = fp
                except OSError:
                    pass
        target, target_size = best_p, best_sz

    if not target or target_size < 4 * MiB:
        return None

    to_read = min(target_size, max_bytes)
    t0 = time.perf_counter()
    read_total = 0
    try:
        with open(target, "rb") as f:
            while read_total < to_read:
                chunk = f.read(min(1024 * 1024, to_read - read_total))
                if not chunk:
                    break
                read_total += len(chunk)
    except OSError:
        return None
    elapsed = time.perf_counter() - t0
    if elapsed <= 0 or read_total <= 0:
        return None
    mb_s = (read_total / MiB) / elapsed
    return {
        "mb_per_sec": round(mb_s, 1),
        "bytes_read": read_total,
        "elapsed_sec": round(elapsed, 3),
        "sample_file": os.path.relpath(target, root_path),
    }


# --- Fast Content Scanner ----------------------------------------------------

def _quick_hash(path: str, size: int) -> Optional[str]:
    """Hash head + mid + tail (64 KiB each) for fast duplicate pre-filtering."""
    chunk = 65536
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            if size <= chunk * 3:
                h.update(f.read())
            else:
                h.update(f.read(chunk))
                f.seek(size // 2)
                h.update(f.read(chunk))
                f.seek(size - chunk)
                h.update(f.read(chunk))
        return h.hexdigest()
    except OSError:
        return None


def _full_hash(path: str) -> Optional[str]:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while block := f.read(1024 * 1024):
                h.update(block)
        return h.hexdigest()
    except OSError:
        return None


def analyze_directory(
    root_path: str,
    top_n: int = 10,
    max_depth: Optional[int] = None,
    find_dupes: bool = False,
    min_dupe_bytes: int = 1024 * 1024,
    cluster_size: int = 4096,
    excludes: Optional[set[str]] = None,
    quiet: bool = False,
) -> Dict[str, Any]:
    """Walk root_path with os.scandir(), staying on the same filesystem."""
    t0 = time.monotonic()
    now_ts = time.time()
    root_real = os.path.abspath(root_path)
    try:
        root_dev = os.lstat(root_real).st_dev
    except OSError:
        root_dev = None

    exclude_set = excludes or set()
    file_count = 0
    dir_count = 0
    symlink_count = 0
    hidden_count = 0
    empty_file_count = 0
    skipped_count = 0
    total_bytes = 0
    slack_bytes = 0
    trash_bytes = 0
    trash_files = 0
    interrupted = False

    cat_counts: Dict[str, int] = defaultdict(int)
    cat_sizes: Dict[str, int] = defaultdict(int)
    ext_counts: Dict[str, int] = defaultdict(int)
    top_folder_sizes: Dict[str, int] = defaultdict(int)
    largest_heap: List[Tuple[int, str]] = []
    size_buckets: Dict[int, List[str]] = defaultdict(list)

    age_buckets: Dict[str, Dict[str, int]] = {
        "< 30 Days":  {"count": 0, "size_bytes": 0},
        "1–6 Months": {"count": 0, "size_bytes": 0},
        "6–12 Months": {"count": 0, "size_bytes": 0},
        "1–3 Years":  {"count": 0, "size_bytes": 0},
        "> 3 Years":  {"count": 0, "size_bytes": 0},
    }

    def _is_trash_name(name: str) -> bool:
        nl = name.lower()
        return nl in TRASH_DIR_NAMES or nl.startswith(".trash-")

    def _scan_dir(current: str, depth: int, top_folder: str, in_trash: bool, on_tick) -> None:
        nonlocal file_count, dir_count, symlink_count, hidden_count, empty_file_count
        nonlocal skipped_count, total_bytes, slack_bytes, trash_bytes, trash_files
        if max_depth is not None and depth > max_depth:
            return
        try:
            with os.scandir(current) as it:
                for entry in it:
                    name = entry.name
                    if name in exclude_set:
                        continue
                    is_hidden = name.startswith(".")
                    try:
                        st = entry.stat(follow_symlinks=False)
                    except OSError:
                        skipped_count += 1
                        continue

                    if entry.is_symlink():
                        symlink_count += 1
                        continue

                    if entry.is_dir(follow_symlinks=False):
                        if root_dev is not None and st.st_dev != root_dev:
                            continue  # Don't cross mount boundaries
                        dir_count += 1
                        next_top = name if depth == 0 else top_folder
                        next_trash = in_trash or _is_trash_name(name)
                        _scan_dir(entry.path, depth + 1, next_top, next_trash, on_tick)
                    elif entry.is_file(follow_symlinks=False):
                        file_count += 1
                        if is_hidden:
                            hidden_count += 1
                        fsize = st.st_size
                        if fsize == 0:
                            empty_file_count += 1
                        else:
                            rem = fsize % cluster_size
                            if rem:
                                slack_bytes += (cluster_size - rem)
                        total_bytes += fsize
                        if in_trash:
                            trash_bytes += fsize
                            trash_files += 1

                        folder_key = top_folder if depth > 0 else "(root)"
                        top_folder_sizes[folder_key] += fsize

                        # Track top N largest files
                        rel_path = os.path.relpath(entry.path, root_real)
                        if len(largest_heap) < top_n:
                            heapq.heappush(largest_heap, (fsize, rel_path))
                        elif fsize > largest_heap[0][0]:
                            heapq.heappushpop(largest_heap, (fsize, rel_path))

                        # Age timeline
                        age_days = max(0.0, (now_ts - st.st_mtime) / 86400.0)
                        if age_days <= 30:
                            ab = age_buckets["< 30 Days"]
                        elif age_days <= 180:
                            ab = age_buckets["1–6 Months"]
                        elif age_days <= 365:
                            ab = age_buckets["6–12 Months"]
                        elif age_days <= 1095:
                            ab = age_buckets["1–3 Years"]
                        else:
                            ab = age_buckets["> 3 Years"]
                        ab["count"] += 1
                        ab["size_bytes"] += fsize

                        # Category & extension
                        _, ext = os.path.splitext(name)
                        ext_l = ext.lower()
                        if ext_l:
                            ext_counts[ext_l] += 1
                        category = EXT_MAP.get(ext_l, "Other")
                        cat_counts[category] += 1
                        cat_sizes[category] += fsize

                        if find_dupes and fsize >= min_dupe_bytes:
                            size_buckets[fsize].append(entry.path)

                        if file_count % 250 == 0:
                            on_tick(file_count, total_bytes)
        except PermissionError:
            skipped_count += 1
        except OSError:
            skipped_count += 1

    use_rich_progress = HAS_RICH and not quiet and sys.stdout.isatty()
    if use_rich_progress:
        assert console is not None
        with Progress(
            SpinnerColumn(),
            TextColumn("[cyan]{task.description}[/cyan]"),
            TimeElapsedColumn(),
            console=console,
            transient=True,
        ) as progress:
            task_id = progress.add_task(f"Scanning {root_real}...", total=None)

            def tick(fc: int, tb: int) -> None:
                progress.update(task_id, description=f"Scanning {root_real} — {fc:,} files ({human_size(tb)})")

            try:
                _scan_dir(root_real, 0, "(root)", False, tick)
            except KeyboardInterrupt:
                interrupted = True
    else:
        def tick_plain(fc: int, tb: int) -> None:
            if not quiet and sys.stderr.isatty():
                print(f"\rScanning {root_real}... {fc:,} files ({human_size(tb)})", end="", file=sys.stderr, flush=True)

        try:
            _scan_dir(root_real, 0, "(root)", False, tick_plain)
        except KeyboardInterrupt:
            interrupted = True
        if not quiet and sys.stderr.isatty():
            print("\r" + " " * 72 + "\r", end="", file=sys.stderr)

    # Duplicate verification (size -> 3-point sample hash -> full SHA-256)
    duplicate_groups: List[Dict[str, Any]] = []
    reclaimable_bytes = 0
    if find_dupes and not interrupted:
        for fsize, paths in size_buckets.items():
            if len(paths) < 2:
                continue
            quick_groups: Dict[str, List[str]] = defaultdict(list)
            for p in paths:
                qh = _quick_hash(p, fsize)
                if qh:
                    quick_groups[qh].append(p)
            for qpaths in quick_groups.values():
                if len(qpaths) < 2:
                    continue
                full_groups: Dict[str, List[str]] = defaultdict(list)
                for p in qpaths:
                    fh = _full_hash(p)
                    if fh:
                        full_groups[fh].append(os.path.relpath(p, root_real))
                for fh, rels in full_groups.items():
                    if len(rels) >= 2:
                        wasted = fsize * (len(rels) - 1)
                        reclaimable_bytes += wasted
                        duplicate_groups.append({
                            "size_bytes": fsize,
                            "wasted_bytes": wasted,
                            "sha256": fh[:12],
                            "files": sorted(rels),
                        })
        duplicate_groups.sort(key=lambda g: g["wasted_bytes"], reverse=True)

    largest_files = sorted(largest_heap, key=lambda x: x[0], reverse=True)
    top_folders = sorted(top_folder_sizes.items(), key=lambda x: x[1], reverse=True)[:top_n]
    elapsed = round(time.monotonic() - t0, 2)

    return {
        "path": root_real,
        "elapsed_sec": elapsed,
        "interrupted": interrupted,
        "file_count": file_count,
        "dir_count": dir_count,
        "symlink_count": symlink_count,
        "hidden_count": hidden_count,
        "empty_file_count": empty_file_count,
        "skipped_count": skipped_count,
        "size_bytes": total_bytes,
        "cluster_size": cluster_size,
        "slack_bytes": slack_bytes,
        "trash_bytes": trash_bytes,
        "trash_files": trash_files,
        "age_timeline": age_buckets,
        "categories": {k: {"count": cat_counts[k], "size_bytes": cat_sizes[k]} for k in cat_counts},
        "top_extensions": sorted(ext_counts.items(), key=lambda x: x[1], reverse=True)[:10],
        "top_folders": [{"name": k, "size_bytes": v} for k, v in top_folders],
        "largest_files": [{"size_bytes": sz, "path": rel} for sz, rel in largest_files],
        "duplicates": {
            "enabled": find_dupes,
            "groups": duplicate_groups[:top_n],
            "total_groups": len(duplicate_groups),
            "reclaimable_bytes": reclaimable_bytes,
        },
    }


# --- Diagnostics Builder -----------------------------------------------------

def build_device_alerts(
    dev: Dict[str, Any],
    fs_info: Dict[str, Any],
    vfs_info: Optional[Dict[str, Any]],
    disk_usage: Optional[Dict[str, int]],
    scan: Optional[Dict[str, Any]],
) -> List[Tuple[str, str]]:
    """Return a list of (severity, message) actionable diagnostics for a device."""
    alerts: List[Tuple[str, str]] = []

    # 1. Max file size restriction warning (FAT32 / FAT16 / FAT12)
    max_fb = fs_info.get("max_file_bytes")
    if fs_info.get("restricted") and max_fb is not None and max_fb <= 4 * GiB:
        dev_sz = dev.get("size") or (disk_usage["total"] if disk_usage else 0)
        if dev_sz > 4 * GiB:
            alerts.append((
                "warn",
                f"{fs_info['name']} caps single files at {fs_info['max_file_str']} — ISOs/4K videos >4 GiB will fail. "
                "Tip: Format as exFAT (Win/macOS/Linux) or ext4/Btrfs (Linux) for unlimited file sizes.",
            ))
        else:
            alerts.append(("warn", f"{fs_info['name']} single-file limit is {fs_info['max_file_str']}."))

    # 2. Largest file approaching filesystem limit
    if scan and scan.get("largest_files") and max_fb is not None and max_fb <= 16 * GiB:
        biggest = scan["largest_files"][0]["size_bytes"]
        if biggest >= max_fb * 0.85:
            pct = biggest / max_fb * 100.0
            alerts.append(("warn", f"Largest file ({human_size(biggest)}) is at {pct:.1f}% of {fs_info['name']}'s max file size!"))

    # 3. USB 3.x drive plugged into USB 2.0 port
    bn = detect_usb_bottleneck(dev.get("usb_info"))
    if bn:
        alerts.append(("warn", bn))

    # 4. Read-only hardware or mount
    if dev.get("ro") or (vfs_info and vfs_info.get("mount_ro")):
        alerts.append(("warn", "Device or mount is READ-ONLY (check physical lock switch or mount options)."))

    # 5. Low disk space or low inodes
    if disk_usage and disk_usage["total"] > 0:
        pct = disk_usage["used"] / disk_usage["total"] * 100.0
        if pct >= 95.0:
            alerts.append(("crit", f"Storage critically full ({pct:.1f}% used, only {human_size(disk_usage['free'])} free)."))
        elif pct >= 85.0:
            alerts.append(("warn", f"Storage running low ({pct:.1f}% used, {human_size(disk_usage['free'])} free)."))

    if vfs_info and vfs_info.get("inodes_pct") is not None and vfs_info["inodes_pct"] >= 85.0:
        alerts.append(("warn", f"Inodes {vfs_info['inodes_pct']:.1f}% used — drive may reject new files before space runs out."))

    # 6. MBR 2 TiB disk ceiling note
    pt = (dev.get("pttype") or "").lower()
    if pt == "dos" and (dev.get("size") or 0) >= 2 * TiB:
        alerts.append(("warn", "MBR/DOS partition table caps usable space at 2 TiB — consider GPT."))

    # 7. Reclaimable Trash / Recycle Bin
    if scan and scan.get("trash_bytes", 0) >= 10 * MiB:
        alerts.append((
            "info",
            f"Trash / Recycle Bin holds {human_size(scan['trash_bytes'])} across {scan['trash_files']:,} file(s) — empty trash to reclaim.",
        ))

    # 8. Significant cluster slack space
    if scan and scan.get("size_bytes", 0) > 0 and scan.get("slack_bytes", 0) >= 64 * MiB:
        slack_pct = scan["slack_bytes"] / (scan["size_bytes"] + scan["slack_bytes"]) * 100.0
        if slack_pct >= 5.0:
            alerts.append((
                "info",
                f"Cluster slack ({human_size(scan['cluster_size'])} clusters) wastes ~{human_size(scan['slack_bytes'])} ({slack_pct:.1f}%) across small files.",
            ))

    return alerts


# --- Rendering (Rich + Plain Fallback) ---------------------------------------

def render_banner() -> None:
    if HAS_RICH and console is not None:
        console.print(f"[bold cyan]{TITLE_ART}[/bold cyan]")
        console.print("[bold white]       USB Storage, Filesystem Limits & Content Analyzer v3.0[/bold white]\n")
    else:
        print(TITLE_ART)
        print("       USB Storage, Filesystem Limits & Content Analyzer v3.0\n")


def render_fs_guide() -> None:
    """Print a quick-reference comparison of USB/external drive filesystems and max file sizes."""
    if HAS_RICH and console is not None:
        tbl = Table(
            title="USB & Storage Filesystem Reference (Max File & Volume Limits)",
            title_style="bold cyan",
            header_style="bold white",
            border_style="cyan",
        )
        tbl.add_column("Filesystem", style="bold yellow")
        tbl.add_column("Max File Size", style="bold")
        tbl.add_column("Max Volume")
        tbl.add_column("OS Support")
        tbl.add_column("Best Use Case", overflow="fold")
        for k in FS_GUIDE_ORDER:
            s = FILESYSTEM_SPECS[k]
            mf_col = "red" if s["restricted"] else "green"
            tbl.add_row(
                s["name"],
                f"[{mf_col}]{s['max_file_str']}[/{mf_col}]",
                s["max_volume_str"],
                s["os_support"],
                s["best_for"],
            )
        console.print(tbl)
    else:
        print("USB & Storage Filesystem Reference:")
        print(f"{'Filesystem':<10} {'Max File Size':<28} {'Max Volume':<26} {'OS Support'}")
        print("-" * 92)
        for k in FS_GUIDE_ORDER:
            s = FILESYSTEM_SPECS[k]
            print(f"{s['name']:<10} {s['max_file_str']:<28} {s['max_volume_str']:<26} {s['os_support']}")


def render_device_report_rich(
    dev: Dict[str, Any],
    fs_info: Dict[str, Any],
    vfs_info: Optional[Dict[str, Any]],
    disk_usage: Optional[Dict[str, int]],
    scan: Optional[Dict[str, Any]],
    benchmark: Optional[Dict[str, Any]],
    alerts: List[Tuple[str, str]],
    sort_by: str,
) -> None:
    assert console is not None
    dev_path = dev.get("dev_path") or dev.get("name", "Target")
    vendor = dev.get("vendor") or ""
    model = dev.get("model") or ""
    hw_name = f"{vendor} {model}".strip() or "USB Storage Device"
    usb_link = format_usb_link(dev.get("usb_info", {})) if dev.get("usb_info") else None

    info_grid = Table.grid(padding=(0, 2))
    info_grid.add_column(style="bold cyan", justify="right")
    info_grid.add_column()

    if dev.get("dev_path"):
        tech = ""
        if dev.get("rota") is True and not dev.get("rm"):
            tech = " · HDD"
        elif dev.get("rota") is False:
            tech = " · Flash/SSD"
        elif dev.get("rm"):
            tech = " · Removable Flash"
        link_str = f" [dim]({usb_link}{tech})[/dim]" if usb_link else (f" [dim]({tech.lstrip(' · ')})[/dim]" if tech else "")
        info_grid.add_row("Hardware", f"[bold white]{hw_name}[/bold white]{link_str}")

        vid_pid = (dev.get("usb_info") or {}).get("usb_id")
        meta_bits = [f"Capacity: {human_size(dev.get('size'))}"]
        if dev.get("pttype"):
            pt_lbl = "MBR/DOS" if dev["pttype"].lower() == "dos" else dev["pttype"].upper()
            meta_bits.append(f"Table: {pt_lbl}")
        if dev.get("label"):
            meta_bits.append(f"Label: {dev['label']}")
        if dev.get("ro"):
            meta_bits.append("[red]READ-ONLY[/red]")
        if vid_pid:
            meta_bits.append(f"ID: {vid_pid}")
        info_grid.add_row("Partition", " · ".join(meta_bits))
        if dev.get("uuid"):
            info_grid.add_row("UUID", f"[dim]{dev['uuid']}[/dim]")

    # Filesystem & Exact Max File Size Capabilities
    fs_disp = fs_info["name"]
    if dev.get("fstype_inferred") and not dev.get("fstype"):
        fs_disp += " [dim](inferred from UUID)[/dim]"
    fs_bits = [f"[bold white]{fs_disp}[/bold white]"]
    if vfs_info:
        fs_bits.append(f"Cluster: {human_size(vfs_info['block_size'])}")
        if vfs_info.get("namemax"):
            fs_bits.append(f"Max Name: {vfs_info['namemax']} B")
    if fs_info.get("journaling") is True:
        fs_bits.append("[green]Journaled[/green]")
    elif fs_info.get("journaling") is False and fs_info["key"] not in ("unknown", "crypto_luks", "swap"):
        fs_bits.append("[dim]No Journal[/dim]")
    info_grid.add_row("Filesystem", " · ".join(fs_bits))

    mf_color = "bold yellow" if fs_info.get("restricted") else ("bold green" if fs_info.get("max_file_bytes") else "dim")
    mf_extra = ""
    if fs_info.get("limited_by_fs") and disk_usage:
        mf_extra = f" [bold red](capped below {human_size(disk_usage['free'])} free!)[/bold red]"
    elif fs_info.get("effective_max_file_bytes") is not None and disk_usage and not fs_info.get("limited_by_fs"):
        mf_extra = f" [dim](up to {human_size(disk_usage['free'])} fits in free space)[/dim]"
    info_grid.add_row("Max File Size", f"[{mf_color}]{fs_info['max_file_str']}[/{mf_color}]{mf_extra}")

    if fs_info.get("max_volume_str") and fs_info["max_volume_str"] != "Unknown":
        info_grid.add_row("Max Volume", f"{fs_info['max_volume_str']}  [dim]│  OS: {fs_info['os_support']}[/dim]")
    elif fs_info.get("os_support") and fs_info["os_support"] != "Unknown":
        info_grid.add_row("OS Support", fs_info["os_support"])

    mp = dev.get("mountpoint")
    if mp:
        mp_line = f"[green]{mp}[/green]"
        opts = dev.get("mount_options")
        if opts:
            # Show concise highlight options (rw/ro, compress, noatime, etc.)
            opt_parts = [o for o in opts.split(",") if o in ("rw", "ro", "noatime", "relatime", "sync", "ssd") or o.startswith("compress=")]
            if opt_parts:
                mp_line += f" [dim]({', '.join(opt_parts[:5])})[/dim]"
        info_grid.add_row("Mount", mp_line)
    elif dev.get("dev_path"):
        info_grid.add_row("Mount", f"[yellow]Not Mounted[/yellow] [dim](udisksctl mount -b {dev_path})[/dim]")

    if disk_usage:
        total = disk_usage["total"]
        used = disk_usage["used"]
        free = disk_usage["free"]
        pct = (used / total * 100.0) if total > 0 else 0.0
        bar_color = "red" if pct >= 85 else ("yellow" if pct >= 65 else "green")
        bar = draw_bar(used, total, width=18)
        info_grid.add_row(
            "Storage",
            f"[{bar_color}]{bar}[/{bar_color}] [bold]{pct:.1f}%[/bold]  "
            f"[dim]{human_size(used)} used · {human_size(free)} free · {human_size(total)} total[/dim]",
        )

    if vfs_info and vfs_info.get("inodes_total", 0) > 0 and vfs_info.get("inodes_pct") is not None:
        info_grid.add_row(
            "Inodes",
            f"{vfs_info['inodes_used']:,} / {vfs_info['inodes_total']:,} ({vfs_info['inodes_pct']:.1f}% used)",
        )

    if benchmark:
        info_grid.add_row(
            "Read Speed",
            f"[bold green]{benchmark['mb_per_sec']:.1f} MiB/s[/bold green] "
            f"[dim](sequential read of {human_size(benchmark['bytes_read'])} from {benchmark['sample_file']})[/dim]",
        )

    for sev, msg in alerts:
        if sev == "crit":
            info_grid.add_row("[bold red]Alert[/bold red]", f"[bold red]⚠ {msg}[/bold red]")
        elif sev == "warn":
            info_grid.add_row("[bold yellow]Notice[/bold yellow]", f"[yellow]⚠ {msg}[/yellow]")
        else:
            info_grid.add_row("[cyan]Tip[/cyan]", f"[dim]{msg}[/dim]")

    title_tag = f"[bold yellow]{dev_path}[/bold yellow]" + (f" [dim]({dev['label']})[/dim]" if dev.get("label") else "")
    console.print(Panel(info_grid, title=title_tag, border_style="cyan", padding=(0, 1)))

    if not scan:
        return

    status_note = " [bold yellow](partial — interrupted)[/bold yellow]" if scan["interrupted"] else ""
    extra_bits = [
        f"{scan['elapsed_sec']}s",
        f"{scan['hidden_count']:,} hidden",
        f"{scan['symlink_count']:,} symlinks",
    ]
    if scan.get("empty_file_count"):
        extra_bits.append(f"{scan['empty_file_count']:,} empty")
    if scan.get("slack_bytes", 0) >= MiB:
        extra_bits.append(f"~{human_size(scan['slack_bytes'])} cluster slack")
    if scan["skipped_count"]:
        extra_bits.append(f"{scan['skipped_count']:,} skipped")

    console.print(
        f"  [bold]Scanned:[/bold] {scan['file_count']:,} files · {scan['dir_count']:,} dirs · "
        f"{human_size(scan['size_bytes'])} [dim]({', '.join(extra_bits)})[/dim]{status_note}"
    )

    # Category composition table
    cats = scan["categories"]
    if cats:
        key_fn = (lambda kv: kv[1]["size_bytes"]) if sort_by == "size" else (lambda kv: kv[1]["count"])
        sorted_cats = sorted(cats.items(), key=key_fn, reverse=True)
        max_count = max(v["count"] for v in cats.values())
        max_size = max(v["size_bytes"] for v in cats.values())
        total_sz = max(1, scan["size_bytes"])

        ctable = Table(title="File Composition", title_style="bold green", box=None, padding=(0, 1), show_header=True, header_style="dim")
        ctable.add_column("Category", style="bold")
        ctable.add_column("Count", justify="right")
        ctable.add_column("Count Dist")
        ctable.add_column("Size", justify="right")
        ctable.add_column("Share", justify="right", style="dim")
        ctable.add_column("Size Dist")

        palette = ["cyan", "green", "yellow", "magenta", "blue", "bright_cyan"]
        for idx, (cat_name, info) in enumerate(sorted_cats[:15]):
            col = palette[idx % len(palette)]
            pct_sz = info["size_bytes"] / total_sz * 100.0
            ctable.add_row(
                f"[{col}]{cat_name}[/{col}]",
                f"{info['count']:,}",
                f"[{col}]{draw_bar(info['count'], max_count, 10)}[/{col}]",
                human_size(info["size_bytes"]),
                f"{pct_sz:4.1f}%",
                f"[{col}]{draw_bar(info['size_bytes'], max_size, 10)}[/{col}]",
            )
        console.print(ctable)
        console.print()

    # File Age Timeline
    timeline = scan.get("age_timeline") or {}
    active_ages = [(k, v) for k, v in timeline.items() if v["count"] > 0]
    if active_ages:
        max_age_c = max(v["count"] for _, v in active_ages)
        atable = Table(title="File Age Timeline", title_style="bold cyan", box=None, padding=(0, 1), show_header=True, header_style="dim")
        atable.add_column("Age", style="cyan")
        atable.add_column("Files", justify="right")
        atable.add_column("Dist")
        atable.add_column("Size", justify="right")
        for label, v in active_ages:
            atable.add_row(label, f"{v['count']:,}", f"[cyan]{draw_bar(v['count'], max_age_c, 12)}[/cyan]", human_size(v["size_bytes"]))
        console.print(atable)
        console.print()

    # Top folders table
    folders = scan["top_folders"]
    if folders:
        max_fsz = folders[0]["size_bytes"]
        ftable = Table(title="Top Directories", title_style="bold blue", box=None, padding=(0, 1), show_header=True, header_style="dim")
        ftable.add_column("Folder", style="blue")
        ftable.add_column("Size", justify="right")
        ftable.add_column("Bar")
        for f in folders[:8]:
            ftable.add_row(f["name"], human_size(f["size_bytes"]), f"[blue]{draw_bar(f['size_bytes'], max_fsz, 14)}[/blue]")
        console.print(ftable)
        console.print()

    # Largest files table
    largest = scan["largest_files"]
    if largest:
        ltable = Table(title=f"Top {len(largest)} Largest Files", title_style="bold magenta", box=None, padding=(0, 1), show_header=True, header_style="dim")
        ltable.add_column("Size", justify="right", style="bold magenta")
        ltable.add_column("Path", overflow="fold")
        for item in largest:
            ltable.add_row(human_size(item["size_bytes"]), item["path"])
        console.print(ltable)
        console.print()

    # Duplicates summary
    dupes = scan["duplicates"]
    if dupes["enabled"]:
        if dupes["groups"]:
            dtable = Table(
                title=f"Duplicate Files ({dupes['total_groups']} group(s) · {human_size(dupes['reclaimable_bytes'])} reclaimable)",
                title_style="bold red",
                box=None,
                padding=(0, 1),
            )
            dtable.add_column("Each", justify="right", style="yellow")
            dtable.add_column("Wasted", justify="right", style="red")
            dtable.add_column("SHA256", style="dim")
            dtable.add_column("Copies", overflow="fold")
            for g in dupes["groups"]:
                dtable.add_row(
                    human_size(g["size_bytes"]),
                    human_size(g["wasted_bytes"]),
                    g["sha256"],
                    "\n".join(g["files"]),
                )
            console.print(dtable)
            console.print()
        else:
            console.print("  [green]No duplicate files found above threshold.[/green]\n")


def render_device_report_plain(
    dev: Dict[str, Any],
    fs_info: Dict[str, Any],
    vfs_info: Optional[Dict[str, Any]],
    disk_usage: Optional[Dict[str, int]],
    scan: Optional[Dict[str, Any]],
    benchmark: Optional[Dict[str, Any]],
    alerts: List[Tuple[str, str]],
    sort_by: str,
) -> None:
    dev_path = dev.get("dev_path") or dev.get("name", "Target")
    hw = f"{dev.get('vendor') or ''} {dev.get('model') or ''}".strip() or "USB Storage Device"
    print("=" * 68)
    print(f"Device: {dev_path}  ({hw})")
    if dev.get("dev_path"):
        print(f"  Capacity: {human_size(dev.get('size'))} | Table: {dev.get('pttype') or '-'} | Label: {dev.get('label') or '-'}")
        if dev.get("uuid"):
            print(f"  UUID: {dev['uuid']}")
    cluster_s = f" | Cluster: {human_size(vfs_info['block_size'])}" if vfs_info else ""
    print(f"  Filesystem: {fs_info['name']}{cluster_s}")
    print(f"  Max File Size: {fs_info['max_file_str']} | Max Volume: {fs_info['max_volume_str']}")
    print(f"  OS Support: {fs_info['os_support']}")
    print(f"  Mount: {dev.get('mountpoint') or 'Not Mounted'}")
    if disk_usage:
        pct = (disk_usage["used"] / disk_usage["total"] * 100.0) if disk_usage["total"] else 0.0
        print(f"  Usage: {human_size(disk_usage['used'])} / {human_size(disk_usage['total'])} ({pct:.1f}%) | Free: {human_size(disk_usage['free'])}")
    if benchmark:
        print(f"  Read Speed: {benchmark['mb_per_sec']:.1f} MiB/s")
    for _, msg in alerts:
        print(f"  ! {msg}")
    if scan:
        print(f"  Files: {scan['file_count']:,} | Dirs: {scan['dir_count']:,} | Data: {human_size(scan['size_bytes'])} ({scan['elapsed_sec']}s)")
        cats = scan["categories"]
        if cats:
            key_fn = (lambda kv: kv[1]["size_bytes"]) if sort_by == "size" else (lambda kv: kv[1]["count"])
            print("  Composition:")
            for cat_name, info in sorted(cats.items(), key=key_fn, reverse=True)[:12]:
                print(f"    {cat_name:<14} {info['count']:>7,} files  {human_size(info['size_bytes']):>10}")
        if scan["largest_files"]:
            print("  Largest Files:")
            for item in scan["largest_files"]:
                print(f"    [{human_size(item['size_bytes']):>10}] {item['path']}")
    print()


# --- CLI & Entry Point -------------------------------------------------------

def parse_args() -> argparse.Namespace:
    prog = os.environ.get("USB_ANALYZER_PROG") or "usb_analyzer.py"
    p = argparse.ArgumentParser(
        prog=prog,
        description="Discover USB storage devices, show filesystem & max file-size limits, and analyze contents.",
    )
    p.add_argument("target_path", nargs="?", default=None, help="Optional directory/mountpoint to analyze directly instead of USB discovery.")
    p.add_argument("-p", "--path", dest="opt_path", default=None, help="Analyze a specific directory/mountpoint directly.")
    p.add_argument("-d", "--device", default=None, help="Filter discovery to a specific device or partition (e.g. sda or sda1).")
    p.add_argument("--all", dest="include_all", action="store_true", help="Include all block devices (NVMe/SATA/internal) in addition to USB.")
    p.add_argument("-f", "--fast", "--no-scan", dest="no_scan", action="store_true", help="Show hardware, filesystem limits & storage usage only (skip file scan).")
    p.add_argument("-b", "--benchmark", action="store_true", help="Run a non-destructive sequential read speed test on mounted drives.")
    p.add_argument("--fs-guide", action="store_true", help="Print a quick-reference chart of USB filesystems & max file sizes and exit.")
    p.add_argument("--sort", choices=("size", "count"), default="size", help="Sort file composition by 'size' (default) or 'count'.")
    p.add_argument("-n", "--top", type=int, default=10, help="Number of largest files / top folders to display (default: 10).")
    p.add_argument("--max-depth", type=int, default=None, help="Maximum directory recursion depth during scan.")
    p.add_argument("--exclude", nargs="+", default=None, help="Directory or file names to skip during scan (e.g. --exclude node_modules .git).")
    p.add_argument("--dupes", action="store_true", help="Detect duplicate files (>= --min-dupe-mb) using size + SHA-256.")
    p.add_argument("--min-dupe-mb", type=float, default=1.0, help="Minimum file size in MiB for duplicate detection (default: 1.0).")
    p.add_argument("-j", "--json", dest="json_out", action="store_true", help="Print full report as JSON to stdout.")
    p.add_argument("-o", "--export", default=None, help="Export full JSON report to FILE.")
    p.add_argument("--no-banner", action="store_true", help="Suppress ASCII art title banner.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    direct_path = args.opt_path or args.target_path
    top_n = max(1, args.top)
    min_dupe_bytes = max(1, int(args.min_dupe_mb * 1024 * 1024))
    excludes = set(args.exclude) if args.exclude else None

    if args.fs_guide:
        if not args.json_out and not args.no_banner:
            render_banner()
        if args.json_out:
            print(json.dumps({k: FILESYSTEM_SPECS[k] for k in FS_GUIDE_ORDER}, indent=2))
        else:
            render_fs_guide()
        return 0

    if not args.json_out and not args.no_banner:
        render_banner()

    targets: List[Dict[str, Any]] = []

    if direct_path:
        if not os.path.isdir(direct_path):
            print(f"Error: '{direct_path}' is not an accessible directory.", file=sys.stderr)
            return 1
        abs_path = os.path.abspath(direct_path)
        fm = query_findmnt(abs_path)
        src_dev = fm.get("source")
        if src_dev and "[" in src_dev:
            src_dev = src_dev.split("[", 1)[0]
        targets.append({
            "name": abs_path,
            "dev_path": src_dev if (src_dev and src_dev.startswith("/dev/")) else None,
            "vendor": None,
            "model": "Direct Directory Scan",
            "fstype": fm.get("fstype"),
            "fsver": None,
            "mountpoint": abs_path,
            "mountpoints": [abs_path],
            "mount_options": fm.get("options"),
        })
    else:
        lsblk_data = get_lsblk_data()
        if not lsblk_data:
            return 1
        targets = discover_usb_devices(lsblk_data, device_filter=args.device, include_all=args.include_all)
        if not targets:
            if args.json_out:
                print(json.dumps({"devices": []}, indent=2))
            else:
                msg = f"No USB storage devices found matching '{args.device}'." if args.device else "No USB storage devices found."
                if HAS_RICH and console is not None:
                    console.print(f"[yellow]{msg}[/yellow]")
                else:
                    print(msg)
            return 0

    results: List[Dict[str, Any]] = []
    for dev in targets:
        mp = dev.get("mountpoint")
        disk_usage: Optional[Dict[str, int]] = None
        vfs_info: Optional[Dict[str, Any]] = None
        scan: Optional[Dict[str, Any]] = None
        bench: Optional[Dict[str, Any]] = None

        if mp and os.path.isdir(mp):
            try:
                u = shutil.disk_usage(mp)
                disk_usage = {"total": u.total, "used": u.used, "free": u.free}
                if not dev.get("size"):
                    dev["size"] = u.total
            except OSError:
                disk_usage = None
            vfs_info = read_vfs_info(mp)

        eff_fs = dev.get("fstype") or dev.get("fstype_inferred")
        fs_info = resolve_filesystem_info(
            eff_fs,
            fsver=dev.get("fsver"),
            part_size=dev.get("size"),
            free_bytes=disk_usage["free"] if disk_usage else None,
        )

        if mp and os.path.isdir(mp):
            if not args.no_scan:
                csize = vfs_info["block_size"] if vfs_info else 4096
                scan = analyze_directory(
                    mp,
                    top_n=top_n,
                    max_depth=args.max_depth,
                    find_dupes=args.dupes,
                    min_dupe_bytes=min_dupe_bytes,
                    cluster_size=csize,
                    excludes=excludes,
                    quiet=args.json_out,
                )
            if args.benchmark:
                top_file = None
                if scan and scan.get("largest_files"):
                    top_file = os.path.join(mp, scan["largest_files"][0]["path"])
                bench = benchmark_read_speed(mp, candidate_file=top_file)

        alerts = build_device_alerts(dev, fs_info, vfs_info, disk_usage, scan)
        record = {
            "device": dev,
            "filesystem": fs_info,
            "vfs": vfs_info,
            "disk_usage": disk_usage,
            "benchmark": bench,
            "alerts": [{"severity": sev, "message": msg} for sev, msg in alerts],
            "scan": scan,
        }
        results.append(record)

        if not args.json_out:
            if HAS_RICH:
                render_device_report_rich(dev, fs_info, vfs_info, disk_usage, scan, bench, alerts, sort_by=args.sort)
            else:
                render_device_report_plain(dev, fs_info, vfs_info, disk_usage, scan, bench, alerts, sort_by=args.sort)

    payload = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "devices": results}

    if args.export:
        try:
            with open(args.export, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            if not args.json_out:
                print(f"Report exported to {args.export}")
        except OSError as e:
            print(f"Error exporting report to '{args.export}': {e}", file=sys.stderr)
            return 1

    if args.json_out:
        print(json.dumps(payload, indent=2))

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        raise SystemExit(130)
