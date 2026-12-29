#!/usr/bin/env python3
"""
usb_analyzer.py — USB Storage Discovery, Hardware Telemetry & Content Scanner
-----------------------------------------------------------------------------
Discovers USB storage devices via lsblk + sysfs (vendor, model, USB version &
link speed, filesystem, label, UUID, mount status) and performs a fast
os.scandir()-based content scan (file composition, top folders, largest files,
optional duplicate detection, and JSON export).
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
    from rich.text import Text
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

EXT_MAP: Dict[str, str] = {
    # Code & Scripts
    ".py": "Python", ".pyw": "Python", ".ipynb": "Python",
    ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".jsx": "React (JS)", ".tsx": "React (TS)", ".vue": "Vue.js",
    ".c": "C", ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".h": "C/C++ Header", ".hpp": "C/C++ Header",
    ".cs": "C#", ".java": "Java", ".go": "Go", ".rs": "Rust", ".zig": "Zig",
    ".swift": "Swift", ".kt": "Kotlin", ".rb": "Ruby", ".php": "PHP", ".lua": "Lua",
    ".pl": "Perl", ".nix": "Nix", ".qml": "QML",
    ".html": "HTML", ".htm": "HTML", ".css": "CSS", ".scss": "CSS/Sass", ".less": "CSS/Less",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell", ".fish": "Shell", ".bat": "Shell/Batch", ".ps1": "PowerShell",
    # Docs & Config
    ".md": "Markdown", ".txt": "Text", ".log": "Logs", ".csv": "CSV/Data",
    ".json": "JSON", ".yaml": "YAML", ".yml": "YAML", ".toml": "TOML", ".xml": "XML", ".ini": "Config", ".conf": "Config",
    ".sql": "SQL/DB", ".db": "SQL/DB", ".sqlite": "SQL/DB", ".sqlite3": "SQL/DB",
    ".pdf": "PDF", ".epub": "eBook", ".mobi": "eBook",
    ".doc": "Document", ".docx": "Document", ".odt": "Document", ".rtf": "Document",
    ".xls": "Spreadsheet", ".xlsx": "Spreadsheet", ".ods": "Spreadsheet",
    ".ppt": "Presentation", ".pptx": "Presentation", ".odp": "Presentation",
    # Media
    ".jpg": "Image", ".jpeg": "Image", ".png": "Image", ".gif": "Image", ".svg": "Image",
    ".webp": "Image", ".bmp": "Image", ".heic": "Image", ".avif": "Image", ".tiff": "Image", ".raw": "Image", ".cr2": "Image", ".nef": "Image",
    ".mp4": "Video", ".mkv": "Video", ".mov": "Video", ".avi": "Video", ".webm": "Video", ".m4v": "Video", ".wmv": "Video", ".flv": "Video",
    ".mp3": "Audio", ".wav": "Audio", ".flac": "Audio", ".m4a": "Audio", ".ogg": "Audio", ".opus": "Audio", ".aac": "Audio",
    # Archives, Disk Images & Packages
    ".zip": "Archive", ".tar": "Archive", ".gz": "Archive", ".tgz": "Archive", ".bz2": "Archive",
    ".xz": "Archive", ".zst": "Archive", ".7z": "Archive", ".rar": "Archive",
    ".iso": "Disk Image", ".img": "Disk Image", ".qcow2": "Disk Image", ".vdi": "Disk Image", ".dmg": "Disk Image",
    ".apk": "App/Package", ".deb": "App/Package", ".rpm": "App/Package", ".appimage": "App/Package", ".exe": "App/Package", ".msi": "App/Package",
    # ROMs / Games
    ".nes": "ROM/Game", ".sfc": "ROM/Game", ".smc": "ROM/Game", ".gba": "ROM/Game", ".nds": "ROM/Game", ".n64": "ROM/Game", ".nsp": "ROM/Game",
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
    units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB")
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


# --- Block Device Discovery --------------------------------------------------

def get_lsblk_data() -> Optional[Dict[str, Any]]:
    cols = "NAME,TRAN,MOUNTPOINT,MOUNTPOINTS,FSTYPE,SIZE,RO,RM,MODEL,VENDOR,SERIAL,UUID,LABEL"
    cmd = ["lsblk", "-J", "-b", "-o", cols]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(res.stdout)
    except FileNotFoundError:
        print("Error: 'lsblk' is not installed.", file=sys.stderr)
        return None
    except subprocess.CalledProcessError:
        # Older lsblk without MOUNTPOINTS column
        fallback = ["lsblk", "-J", "-b", "-o", "NAME,TRAN,MOUNTPOINT,FSTYPE,SIZE,RO,RM,MODEL,VENDOR,SERIAL,UUID,LABEL"]
        try:
            res = subprocess.run(fallback, capture_output=True, text=True, check=True)
            return json.loads(res.stdout)
        except Exception as e:
            print(f"Error running lsblk: {e}", file=sys.stderr)
            return None
    except json.JSONDecodeError as e:
        print(f"Error parsing lsblk JSON: {e}", file=sys.stderr)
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


def discover_usb_devices(lsblk_data: Dict[str, Any], device_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return enriched USB leaf partitions/devices with inherited parent hardware metadata."""
    found: List[Dict[str, Any]] = []
    seen: set[str] = set()

    def walk(devices: List[Dict[str, Any]], parent_meta: Optional[Dict[str, Any]] = None) -> None:
        for dev in devices:
            is_usb_root = dev.get("tran") == "usb"
            is_usb = is_usb_root or (parent_meta is not None)
            if not is_usb:
                if dev.get("children"):
                    walk(dev["children"], None)
                continue

            name = dev.get("name", "unknown")
            if is_usb_root:
                sys_usb = read_sysfs_usb_info(name)
                meta = {
                    "parent_disk": name,
                    "vendor": _clean_str(dev.get("vendor")) or sys_usb.get("usb_manufacturer"),
                    "model": _clean_str(dev.get("model")) or sys_usb.get("usb_product"),
                    "serial": _clean_str(dev.get("serial")),
                    "usb_info": sys_usb,
                }
            else:
                assert parent_meta is not None
                meta = parent_meta

            children = dev.get("children") or []
            mps = _extract_mountpoints(dev)
            is_leaf = (len(children) == 0) or (len(mps) > 0)

            if is_leaf and name not in seen:
                # Skip unmounted parent disk if it has child partitions
                if not (children and not mps):
                    seen.add(name)
                    found.append({
                        "name": name,
                        "dev_path": f"/dev/{name}",
                        "parent_disk": meta["parent_disk"],
                        "vendor": _clean_str(dev.get("vendor")) or meta["vendor"],
                        "model": _clean_str(dev.get("model")) or meta["model"],
                        "serial": _clean_str(dev.get("serial")) or meta["serial"],
                        "usb_info": meta["usb_info"],
                        "size": int(dev.get("size") or 0),
                        "fstype": _clean_str(dev.get("fstype")),
                        "label": _clean_str(dev.get("label")),
                        "uuid": _clean_str(dev.get("uuid")),
                        "ro": bool(dev.get("ro")),
                        "rm": bool(dev.get("rm")),
                        "mountpoints": mps,
                        "mountpoint": mps[0] if mps else None,
                    })

            if children:
                walk(children, meta)

    walk(lsblk_data.get("blockdevices", []))

    if device_filter:
        filt = device_filter.removeprefix("/dev/")
        found = [d for d in found if d["name"] == filt or d["parent_disk"] == filt]

    found.sort(key=lambda d: (d["mountpoint"] is None, d["size"]))
    return found


# --- Fast Content Scanner ----------------------------------------------------

def _quick_hash(path: str, size: int) -> Optional[str]:
    """Hash first + last 64 KiB for fast duplicate pre-filtering."""
    chunk = 65536
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            h.update(f.read(chunk))
            if size > chunk:
                f.seek(max(chunk, size - chunk))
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
    quiet: bool = False,
) -> Dict[str, Any]:
    """Walk root_path with os.scandir(), staying on the same filesystem."""
    t0 = time.monotonic()
    root_real = os.path.abspath(root_path)
    try:
        root_dev = os.lstat(root_real).st_dev
    except OSError:
        root_dev = None

    file_count = 0
    dir_count = 0
    symlink_count = 0
    hidden_count = 0
    skipped_count = 0
    total_bytes = 0
    interrupted = False

    cat_counts: Dict[str, int] = defaultdict(int)
    cat_sizes: Dict[str, int] = defaultdict(int)
    ext_counts: Dict[str, int] = defaultdict(int)
    top_folder_sizes: Dict[str, int] = defaultdict(int)
    largest_heap: List[Tuple[int, str]] = []
    size_buckets: Dict[int, List[str]] = defaultdict(list)

    def _scan_dir(current: str, depth: int, top_folder: str, on_tick) -> None:
        nonlocal file_count, dir_count, symlink_count, hidden_count, skipped_count, total_bytes
        if max_depth is not None and depth > max_depth:
            return
        try:
            with os.scandir(current) as it:
                for entry in it:
                    name = entry.name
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
                        _scan_dir(entry.path, depth + 1, next_top, on_tick)
                    elif entry.is_file(follow_symlinks=False):
                        file_count += 1
                        if is_hidden:
                            hidden_count += 1
                        fsize = st.st_size
                        total_bytes += fsize
                        folder_key = top_folder if depth > 0 else "(root)"
                        top_folder_sizes[folder_key] += fsize

                        # Track top N largest files
                        rel_path = os.path.relpath(entry.path, root_real)
                        if len(largest_heap) < top_n:
                            heapq.heappush(largest_heap, (fsize, rel_path))
                        elif fsize > largest_heap[0][0]:
                            heapq.heappushpop(largest_heap, (fsize, rel_path))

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
                _scan_dir(root_real, 0, "(root)", tick)
            except KeyboardInterrupt:
                interrupted = True
    else:
        def tick_plain(fc: int, tb: int) -> None:
            if not quiet and sys.stderr.isatty():
                print(f"\rScanning {root_real}... {fc:,} files ({human_size(tb)})", end="", file=sys.stderr, flush=True)

        try:
            _scan_dir(root_real, 0, "(root)", tick_plain)
        except KeyboardInterrupt:
            interrupted = True
        if not quiet and sys.stderr.isatty():
            print("\r" + " " * 72 + "\r", end="", file=sys.stderr)

    # Duplicate verification (only for same-size buckets with >= 2 files)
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
        "skipped_count": skipped_count,
        "size_bytes": total_bytes,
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


# --- Rendering (Rich + Plain Fallback) ---------------------------------------

def render_banner() -> None:
    if HAS_RICH and console is not None:
        console.print(f"[bold cyan]{TITLE_ART}[/bold cyan]")
        console.print("[bold white]       USB Storage Discovery & Content Analyzer v2.0[/bold white]\n")
    else:
        print(TITLE_ART)
        print("       USB Storage Discovery & Content Analyzer v2.0\n")


def render_device_report_rich(
    dev: Dict[str, Any],
    disk_usage: Optional[Dict[str, int]],
    scan: Optional[Dict[str, Any]],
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
        info_grid.add_row("Hardware", f"[bold white]{hw_name}[/bold white]" + (f" [dim]({usb_link})[/dim]" if usb_link else ""))
        vid_pid = (dev.get("usb_info") or {}).get("usb_id")
        meta_bits = [f"Size: {human_size(dev.get('size'))}"]
        if dev.get("fstype"):
            meta_bits.append(f"FS: {dev['fstype']}")
        if dev.get("label"):
            meta_bits.append(f"Label: {dev['label']}")
        if dev.get("ro"):
            meta_bits.append("[red]READ-ONLY[/red]")
        if vid_pid:
            meta_bits.append(f"ID: {vid_pid}")
        info_grid.add_row("Partition", " · ".join(meta_bits))
        if dev.get("uuid"):
            info_grid.add_row("UUID", f"[dim]{dev['uuid']}[/dim]")

    mp = dev.get("mountpoint")
    if mp:
        info_grid.add_row("Mount", f"[green]{mp}[/green]")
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

    title_tag = f"[bold yellow]{dev_path}[/bold yellow]" + (f" [dim]({dev['label']})[/dim]" if dev.get("label") else "")
    console.print(Panel(info_grid, title=title_tag, border_style="cyan", padding=(0, 1)))

    if not scan:
        return

    status_note = " [bold yellow](partial — interrupted)[/bold yellow]" if scan["interrupted"] else ""
    console.print(
        f"  [bold]Scanned:[/bold] {scan['file_count']:,} files · {scan['dir_count']:,} dirs · "
        f"{human_size(scan['size_bytes'])} [dim]({scan['elapsed_sec']}s, "
        f"{scan['hidden_count']:,} hidden, {scan['symlink_count']:,} symlinks, {scan['skipped_count']:,} skipped)[/dim]{status_note}"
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
    disk_usage: Optional[Dict[str, int]],
    scan: Optional[Dict[str, Any]],
    sort_by: str,
) -> None:
    dev_path = dev.get("dev_path") or dev.get("name", "Target")
    hw = f"{dev.get('vendor') or ''} {dev.get('model') or ''}".strip() or "USB Storage Device"
    print("=" * 64)
    print(f"Device: {dev_path}  ({hw})")
    if dev.get("dev_path"):
        print(f"  Size: {human_size(dev.get('size'))} | FS: {dev.get('fstype') or 'Unknown'} | Label: {dev.get('label') or '-'}")
        if dev.get("uuid"):
            print(f"  UUID: {dev['uuid']}")
    print(f"  Mount: {dev.get('mountpoint') or 'Not Mounted'}")
    if disk_usage:
        pct = (disk_usage["used"] / disk_usage["total"] * 100.0) if disk_usage["total"] else 0.0
        print(f"  Usage: {human_size(disk_usage['used'])} / {human_size(disk_usage['total'])} ({pct:.1f}%) | Free: {human_size(disk_usage['free'])}")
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
    p = argparse.ArgumentParser(
        prog="usb_analyzer.py",
        description="Discover USB storage devices and analyze their filesystem contents.",
    )
    p.add_argument("target_path", nargs="?", default=None, help="Optional directory/mountpoint to analyze directly instead of USB discovery.")
    p.add_argument("-p", "--path", dest="opt_path", default=None, help="Analyze a specific directory/mountpoint directly.")
    p.add_argument("-d", "--device", default=None, help="Filter USB discovery to a specific device or partition (e.g. sda or sda1).")
    p.add_argument("-f", "--fast", "--no-scan", dest="no_scan", action="store_true", help="Show hardware & storage usage only (skip file content scan).")
    p.add_argument("--sort", choices=("size", "count"), default="size", help="Sort file composition by 'size' (default) or 'count'.")
    p.add_argument("-n", "--top", type=int, default=10, help="Number of largest files / top folders to display (default: 10).")
    p.add_argument("--max-depth", type=int, default=None, help="Maximum directory recursion depth during scan.")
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

    if not args.json_out and not args.no_banner:
        render_banner()

    targets: List[Dict[str, Any]] = []

    if direct_path:
        if not os.path.isdir(direct_path):
            print(f"Error: '{direct_path}' is not an accessible directory.", file=sys.stderr)
            return 1
        targets.append({
            "name": os.path.abspath(direct_path),
            "dev_path": None,
            "vendor": None,
            "model": "Direct Directory Scan",
            "mountpoint": os.path.abspath(direct_path),
            "mountpoints": [os.path.abspath(direct_path)],
        })
    else:
        lsblk_data = get_lsblk_data()
        if not lsblk_data:
            return 1
        targets = discover_usb_devices(lsblk_data, device_filter=args.device)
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
        scan: Optional[Dict[str, Any]] = None

        if mp and os.path.isdir(mp):
            try:
                u = shutil.disk_usage(mp)
                disk_usage = {"total": u.total, "used": u.used, "free": u.free}
            except OSError:
                disk_usage = None

            if not args.no_scan:
                scan = analyze_directory(
                    mp,
                    top_n=top_n,
                    max_depth=args.max_depth,
                    find_dupes=args.dupes,
                    min_dupe_bytes=min_dupe_bytes,
                    quiet=args.json_out,
                )

        record = {"device": dev, "disk_usage": disk_usage, "scan": scan}
        results.append(record)

        if not args.json_out:
            if HAS_RICH and sys.stdout.isatty():
                render_device_report_rich(dev, disk_usage, scan, sort_by=args.sort)
            elif HAS_RICH:
                # Still use Rich cleanly when piped (Rich auto-strips ANSI if non-TTY)
                render_device_report_rich(dev, disk_usage, scan, sort_by=args.sort)
            else:
                render_device_report_plain(dev, disk_usage, scan, sort_by=args.sort)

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
