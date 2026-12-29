#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "holidays",
#     "rich",
#     "httpx",
#     "psutil",
# ]
# ///
"""
holiday_dashboard.py — SHADOWHARVY.INIT System, Weather & Holiday Dashboard
---------------------------------------------------------------------------
Displays hardware metrics, active network status, local weather/solar cycle,
and next holiday countdown in a styled Rich dashboard (one-shot or --watch).
Runs via `uv run` or directly with `python3` (built-in Ontario/Canada holiday
fallback if the `holidays` package is not installed).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
import glob
import json
import os
import platform
import random
import re
import shutil
import socket
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
import psutil
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

try:
    import holidays as _holidays_lib  # type: ignore[import-not-found]
except ImportError:
    _holidays_lib = None

console = Console()

# --- Defaults ---
DEFAULT_LAT = 43.83   # Palmerston, ON
DEFAULT_LON = -80.85
DEFAULT_TIMEOUT = 1.5

GLADOS_QUOTES = [
    "Here come the test results: You are a horrible person.",
    "I'm making a note here: Huge success.",
    "The Enrichment Center reminds you that the Weighted Companion Cube will never threaten to stab you.",
    "Please assume the party escort submission position.",
    "I honestly, truly didn't think you'd fall for that.",
    "This was a triumph.",
    "It's been a long time. How have you been?",
    "Look at you, sailing through the air majestically. Like an eagle. Piloting a blimp.",
    "We do what we must because we can.",
    "Momentum, a function of mass and velocity, is conserved between portals. In layman's terms: speedy thing goes in, speedy thing comes out.",
]

HACKER_PHRASES = [
    "Bypassing mainframe firewall...",
    "Injecting SQL payload...",
    "Rerouting encryption keys...",
    "Tracing packet signature...",
    "Establishing secure handshake...",
    "Overriding security protocols...",
    "Compiling kernel modules...",
    "Scanning for open ports...",
    "Decrypting user hashes...",
    "Synchronizing neural telemetry...",
]


def get_bar(percent: float, color: str = "green", invert: bool = False, width: int = 10) -> str:
    """Return a colored Rich progress bar. Set invert=True for battery (low=red)."""
    pct = max(0.0, min(100.0, percent))
    filled = int(round((pct / 100.0) * width))
    bar = "█" * filled + "░" * (width - filled)

    if invert:
        if pct <= 20:
            color = "red"
        elif pct <= 45:
            color = "yellow"
        else:
            color = "green"
    else:
        if pct >= 85:
            color = "red"
        elif pct >= 65:
            color = "yellow"

    return f"[{color}]{bar}[/{color}]"


def _fmt_gib(nbytes: int) -> str:
    return f"{nbytes / (1024 ** 3):.1f}G"


def get_distro_info() -> str:
    name = platform.system()
    try:
        with open("/etc/os-release", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    name = line.split("=", 1)[1].strip().strip('"')
                    break
    except OSError:
        pass
    kernel = platform.release().split("-", 1)[0]
    return f"{name} ({kernel})"


def get_gpu_info() -> str:
    """Detect primary GPU model cleanly without shell=True."""
    if shutil.which("lspci"):
        try:
            out = subprocess.check_output(["lspci"], text=True, stderr=subprocess.DEVNULL, timeout=1.5)
            for line in out.splitlines():
                if any(tag in line for tag in ("VGA compatible controller", "3D controller", "Display controller")):
                    desc = line.split(":", 2)[-1].strip()
                    # Prefer bracketed friendly name like [GeForce RTX 4070] or [Radeon RX 7900]
                    brackets = re.findall(r"\[([^\]]+)\]", desc)
                    if brackets:
                        model = brackets[-1]
                        for vendor in ("NVIDIA", "AMD", "Intel"):
                            if vendor.lower() in desc.lower() and vendor.lower() not in model.lower():
                                return f"{vendor} {model}"
                        return model
                    return desc[:38]
        except Exception:
            pass
    return "Unknown GPU"


def get_cpu_temp() -> Optional[float]:
    try:
        temps = psutil.sensors_temperatures()
        if not temps:
            return None
        for key in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "acpitz"):
            if key in temps and temps[key]:
                return temps[key][0].current
        first_group = next(iter(temps.values()))
        if first_group:
            return first_group[0].current
    except Exception:
        pass
    return None


def get_system_stats() -> Dict[str, Any]:
    boot_time = datetime.fromtimestamp(psutil.boot_time())
    uptime_s = max(0, int((datetime.now() - boot_time).total_seconds()))
    days, rem = divmod(uptime_s, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, _ = divmod(rem, 60)
    uptime_str = f"{days}d {hours}h {minutes}m" if days > 0 else f"{hours}h {minutes}m"

    cpu_pct = psutil.cpu_percent(interval=0.1)
    load1, load5, load15 = os.getloadavg() if hasattr(os, "getloadavg") else (0.0, 0.0, 0.0)
    cpu_temp = get_cpu_temp()

    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return {
        "os": get_distro_info(),
        "uptime": uptime_str,
        "cpu_pct": cpu_pct,
        "cpu_bar": get_bar(cpu_pct, "cyan"),
        "cpu_temp": f"{cpu_temp:.0f}°C" if cpu_temp is not None else None,
        "load": f"{load1:.2f} {load5:.2f} {load15:.2f}",
        "load1": f"{load1:.2f}",
        "ram_pct": mem.percent,
        "ram_used": _fmt_gib(mem.used),
        "ram_total": _fmt_gib(mem.total),
        "ram_bar": get_bar(mem.percent, "green"),
        "disk_pct": disk.percent,
        "disk_used": _fmt_gib(disk.used),
        "disk_total": _fmt_gib(disk.total),
        "disk_bar": get_bar(disk.percent, "blue"),
    }


def get_power_stats() -> Dict[str, Any]:
    battery = psutil.sensors_battery()
    if not battery:
        return {"exists": False}

    wattage: Optional[float] = None
    try:
        bat_paths = sorted(glob.glob("/sys/class/power_supply/BAT*"))
        if bat_paths:
            path = bat_paths[0]
            if os.path.exists(f"{path}/power_now"):
                with open(f"{path}/power_now", "r", encoding="utf-8") as f:
                    wattage = int(f.read().strip()) / 1_000_000
            elif os.path.exists(f"{path}/voltage_now") and os.path.exists(f"{path}/current_now"):
                with open(f"{path}/voltage_now", "r", encoding="utf-8") as f:
                    v = int(f.read().strip())
                with open(f"{path}/current_now", "r", encoding="utf-8") as f:
                    a = int(f.read().strip())
                wattage = (v * a) / 1_000_000_000_000
    except Exception:
        pass

    if battery.secsleft == psutil.POWER_TIME_UNLIMITED:
        time_left = "AC"
    elif battery.secsleft == psutil.POWER_TIME_UNKNOWN or battery.secsleft < 0:
        time_left = "?"
    else:
        h, rem = divmod(int(battery.secsleft), 3600)
        m, _ = divmod(rem, 60)
        time_left = f"{h}h {m:02d}m"

    plugged = bool(battery.power_plugged)
    icon = "⚡" if plugged else "🔋"
    draw_sym = "+" if plugged else "-"
    w_str = f"{draw_sym}{wattage:.1f}W" if wattage is not None else "N/A"

    return {
        "exists": True,
        "percent": round(battery.percent, 1),
        "bar": get_bar(battery.percent, invert=True),
        "wattage": w_str,
        "time": time_left,
        "icon": icon,
        "plugged": plugged,
    }


def _detect_local_ip_and_iface() -> Tuple[str, str]:
    local_ip = "Offline"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
    except OSError:
        pass

    # Match the actual interface carrying local_ip (never accidentally picking 'lo')
    iface_label = "Offline"
    if local_ip != "Offline":
        addrs = psutil.net_if_addrs()
        for iface, addr_list in addrs.items():
            if iface == "lo":
                continue
            if any(a.family == socket.AF_INET and a.address == local_ip for a in addr_list):
                if iface.startswith(("wl", "wlan")):
                    iface_label = f"WIFI ({iface})"
                elif iface.startswith(("en", "eth")):
                    iface_label = f"ETH ({iface})"
                else:
                    iface_label = iface
                break
        if iface_label == "Offline":
            iface_label = "NET"
    return local_ip, iface_label


def _fetch_wan_ip(timeout: float) -> str:
    try:
        return httpx.get("https://api.ipify.org", timeout=timeout).text.strip()
    except Exception:
        return "Offline"


def _fetch_latency(timeout: float) -> str:
    try:
        t1 = time.monotonic()
        with socket.create_connection(("1.1.1.1", 53), timeout=timeout):
            pass
        return f"{(time.monotonic() - t1) * 1000:.0f}ms"
    except OSError:
        return "TIMEOUT"


def _weather_code_desc(code: Optional[int]) -> Tuple[str, str]:
    if code is None:
        return "🌡️", "Unknown"
    if code == 0:
        return "☀️", "Clear"
    if code in (1, 2):
        return "⛅", "Partly Cloudy"
    if code == 3:
        return "☁️", "Overcast"
    if code in (45, 48):
        return "🌫️", "Fog"
    if 51 <= code <= 57:
        return "🌦️", "Drizzle"
    if 61 <= code <= 67 or 80 <= code <= 82:
        return "🌧️", "Rain"
    if 71 <= code <= 77 or 85 <= code <= 86:
        return "❄️", "Snow"
    if code >= 95:
        return "⚡", "Thunderstorm"
    return "🌤️", f"Code {code}"


def _fetch_weather(lat: float, lon: float, timeout: float) -> Dict[str, str]:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true",
        "daily": "sunrise,sunset",
        "timezone": "auto",
    }
    try:
        data = httpx.get(url, params=params, timeout=timeout).json()
        cur = data.get("current_weather", {})
        temp = cur.get("temperature")
        wind = cur.get("windspeed")
        code = cur.get("weathercode")
        icon, label = _weather_code_desc(code)

        daily = data.get("daily", {})
        sunrise = daily.get("sunrise", ["?"])[0][-5:]
        sunset = daily.get("sunset", ["?"])[0][-5:]

        wind_str = f" · {wind:.0f} km/h" if wind is not None else ""
        return {
            "desc": f"{icon} {temp}°C ({label}{wind_str})",
            "solar": f"🌅 {sunrise} │ 🌇 {sunset}",
        }
    except Exception:
        return {"desc": "Offline / N/A", "solar": "N/A"}


def fetch_network_and_weather(
    lat: float, lon: float, timeout: float, offline: bool, hide_wan: bool
) -> Tuple[Dict[str, str], Dict[str, str]]:
    local_ip, iface_label = _detect_local_ip_and_iface()

    if offline:
        return (
            {"lan": local_ip, "wan": "Offline mode", "ping": "Skipped", "iface": iface_label},
            {"desc": "Offline mode", "solar": "Skipped"},
        )

    # Fetch WAN IP, DNS TCP ping, and weather concurrently!
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_wan = None if hide_wan else pool.submit(_fetch_wan_ip, timeout)
        f_ping = pool.submit(_fetch_latency, timeout)
        f_wx = pool.submit(_fetch_weather, lat, lon, timeout)

        wan_ip = "Hidden" if hide_wan else (f_wan.result() if f_wan else "Unknown")
        ping = f_ping.result()
        wx = f_wx.result()

    return {"lan": local_ip, "wan": wan_ip, "ping": ping, "iface": iface_label}, wx


# --- Holiday Calculation (with pure-Python Ontario fallback) ------------------

def _easter_sunday(year: int) -> date:
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + (n - 1) * 7)


def _ontario_fallback_holidays(years: List[int]) -> List[Tuple[date, str]]:
    items: List[Tuple[date, str]] = []
    for y in years:
        easter = _easter_sunday(y)
        may25 = date(y, 5, 25)
        victoria = may25 - timedelta(days=(may25.weekday() - 0) % 7 or 7)
        items.extend([
            (date(y, 1, 1), "New Year's Day"),
            (_nth_weekday(y, 2, 0, 3), "Family Day"),
            (easter - timedelta(days=2), "Good Friday"),
            (victoria, "Victoria Day"),
            (date(y, 7, 1), "Canada Day"),
            (_nth_weekday(y, 8, 0, 1), "Civic Holiday"),
            (_nth_weekday(y, 9, 0, 1), "Labour Day"),
            (date(y, 9, 30), "National Day for Truth and Reconciliation"),
            (_nth_weekday(y, 10, 0, 2), "Thanksgiving Day"),
            (date(y, 11, 11), "Remembrance Day"),
            (date(y, 12, 25), "Christmas Day"),
            (date(y, 12, 26), "Boxing Day"),
        ])
    items.sort(key=lambda x: x[0])
    return items


def get_next_holiday(country: str = "CA", subdiv: Optional[str] = "ON") -> Dict[str, Any]:
    today = datetime.now().date()
    years = [today.year, today.year + 1]
    if _holidays_lib is not None:
        try:
            cal = sorted(_holidays_lib.country_holidays(country, subdiv=subdiv or None, years=years).items())
        except Exception:
            cal = _ontario_fallback_holidays(years)
    else:
        cal = _ontario_fallback_holidays(years)

    upcoming = [(d, name) for d, name in cal if d >= today]
    if not upcoming:
        return {"name": "Unknown", "days": None, "label": "N/A", "date": "", "long_weekend": False}

    next_date, next_name = upcoming[0]
    delta = (next_date - today).days
    long_wknd = next_date.weekday() in (0, 4)

    if delta == 0:
        label = "[blink bold red]TODAY![/blink bold red]"
    elif delta == 1:
        label = "[bold green]Tomorrow[/bold green]"
    else:
        label = f"{delta} days"

    return {
        "name": next_name,
        "days": delta,
        "label": label,
        "date": next_date.strftime("%a %b %d"),
        "long_weekend": long_wknd,
    }


# --- Rendering ----------------------------------------------------------------

def build_dashboard(
    sys_stats: Dict[str, Any],
    net: Dict[str, str],
    pwr: Dict[str, Any],
    wx: Dict[str, str],
    gpu: str,
    hol: Dict[str, Any],
    quote: str,
    status_phrase: str,
    watching: bool = False,
) -> Group:
    grid = Table.grid(expand=True, padding=(0, 2))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)

    # Left column: Hardware
    left = Table.grid(padding=(0, 1))
    left.add_column(style="bold white", justify="right")
    left.add_column(justify="left")

    left.add_row("[cyan]SYSTEM[/cyan]", f"[dim]{sys_stats['os']}[/dim]")
    left.add_row("[cyan]UPTIME[/cyan]", f"[dim]{sys_stats['uptime']} · load {sys_stats['load1']}[/dim]")
    left.add_row("[cyan]GPU[/cyan]", f"[dim]{gpu}[/dim]")
    left.add_row()

    temp_suffix = f" [dim]{sys_stats['cpu_temp']}[/dim]" if sys_stats["cpu_temp"] else ""
    left.add_row("CPU", f"{sys_stats['cpu_bar']} {sys_stats['cpu_pct']:4.1f}%{temp_suffix}")
    left.add_row("RAM", f"{sys_stats['ram_bar']} {sys_stats['ram_pct']:4.1f}% [dim]{sys_stats['ram_used']}/{sys_stats['ram_total']}[/dim]")
    left.add_row("DISK", f"{sys_stats['disk_bar']} {sys_stats['disk_pct']:4.1f}% [dim]{sys_stats['disk_used']}/{sys_stats['disk_total']}[/dim]")

    if pwr["exists"]:
        left.add_row("BATT", f"{pwr['bar']} {pwr['percent']:4.1f}% {pwr['icon']}")
        left.add_row("PWR", f"[yellow]{pwr['wattage']}[/yellow] [dim]({pwr['time']})[/dim]")

    # Right column: Network & Environment
    right = Table.grid(padding=(0, 1))
    right.add_column(style="bold white", justify="right")
    right.add_column(justify="left")

    right.add_row("[magenta]UPLINK[/magenta]", f"[dim]{net['iface']}[/dim]")
    right.add_row("[magenta]LAN IP[/magenta]", f"[dim]{net['lan']}[/dim]")
    right.add_row("[magenta]WAN IP[/magenta]", f"[bold]{net['wan']}[/bold]")
    right.add_row("[magenta]PING[/magenta]", f"[dim]{net['ping']}[/dim]")
    right.add_row()
    right.add_row("WEATHER", wx["desc"])
    right.add_row("SOLAR", f"[dim]{wx['solar']}[/dim]")

    lw = " [green]★ 3-day[/green]" if hol["long_weekend"] else ""
    right.add_row("HOLIDAY", f"[yellow]{hol['name']}[/yellow] ({hol['label']})")
    if hol["date"]:
        right.add_row("WHEN", f"[dim]{hol['date']}[/dim]{lw}")

    grid.add_row(left, right)

    footer_text = Text()
    footer_text.append(f">> {status_phrase}\n", style="bold green")
    footer_text.append(f'"{quote}"', style="italic cyan")

    footer = Panel(
        footer_text,
        border_style="dim",
        padding=(0, 1),
        title="[dim]STATUS LOG[/dim]",
        title_align="left",
    )

    subtitle = "[dim]LIVE TELEMETRY (Ctrl+C to exit)[/dim]" if watching else f"[bold white]SECURE CONNECTION ESTABLISHED · {datetime.now().strftime('%H:%M:%S')}[/bold white]"
    main_panel = Panel(
        grid,
        title="[bold red]💀 SHADOWHARVY.INIT[/bold red]",
        subtitle=subtitle,
        border_style="red",
        padding=(1, 2),
    )

    return Group(main_panel, footer)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="holiday_dashboard.py",
        description="SHADOWHARVY.INIT — Rich terminal system, network, weather & holiday dashboard.",
    )
    p.add_argument("-w", "--watch", nargs="?", const=2.0, type=float, default=None, help="Live refresh every SEC seconds (default: 2.0).")
    p.add_argument("--offline", action="store_true", help="Skip external WAN IP, ping, and weather requests.")
    p.add_argument("--hide-wan", action="store_true", help="Hide public WAN IP (safe for screenshots/streams).")
    p.add_argument("--lat", type=float, default=DEFAULT_LAT, help=f"Weather latitude (default: {DEFAULT_LAT}).")
    p.add_argument("--lon", type=float, default=DEFAULT_LON, help=f"Weather longitude (default: {DEFAULT_LON}).")
    p.add_argument("--country", default="CA", help="Holiday ISO country code (default: CA).")
    p.add_argument("--subdiv", default="ON", help="Holiday subdivision code (default: ON).")
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help=f"Network timeout in seconds (default: {DEFAULT_TIMEOUT}).")
    p.add_argument("-j", "--json", dest="json_out", action="store_true", help="Output collected dashboard stats as JSON.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    gpu = get_gpu_info()
    hol = get_next_holiday(args.country, args.subdiv or None)
    net, wx = fetch_network_and_weather(args.lat, args.lon, args.timeout, args.offline, args.hide_wan)

    if args.json_out:
        sys_stats = get_system_stats()
        pwr = get_power_stats()
        payload = {
            "system": {k: v for k, v in sys_stats.items() if not k.endswith("_bar")},
            "gpu": gpu,
            "power": {k: v for k, v in pwr.items() if k != "bar"},
            "network": net,
            "weather": wx,
            "next_holiday": {k: v for k, v in hol.items() if k != "label"},
        }
        print(json.dumps(payload, indent=2))
        return 0

    quote = random.choice(GLADOS_QUOTES)
    phrase = random.choice(HACKER_PHRASES)

    if args.watch is not None:
        interval = max(0.5, args.watch)
        last_net_refresh = time.monotonic()
        try:
            with Live(console=console, refresh_per_second=4, transient=False) as live:
                while True:
                    if time.monotonic() - last_net_refresh > 60.0:
                        net, wx = fetch_network_and_weather(args.lat, args.lon, args.timeout, args.offline, args.hide_wan)
                        hol = get_next_holiday(args.country, args.subdiv or None)
                        last_net_refresh = time.monotonic()
                    sys_stats = get_system_stats()
                    pwr = get_power_stats()
                    live.update(build_dashboard(sys_stats, net, pwr, wx, gpu, hol, quote, phrase, watching=True))
                    time.sleep(interval)
        except KeyboardInterrupt:
            return 0
    else:
        sys_stats = get_system_stats()
        pwr = get_power_stats()
        console.print(build_dashboard(sys_stats, net, pwr, wx, gpu, hol, quote, phrase, watching=False))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
