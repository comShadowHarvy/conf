#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "holidays",
# ]
# ///
"""
holiday_countdown.py — Live Holiday Countdown & Upcoming Calendar
-----------------------------------------------------------------
Defaults to Ontario, Canada (CA-ON). Uses the `holidays` library when run via
`uv run` (supporting any country/subdivision), with a zero-dependency built-in
Ontario/Canada calendar fallback when invoked directly with plain `python3`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

try:
    import holidays as _holidays_lib  # type: ignore[import-not-found]
except ImportError:
    _holidays_lib = None


# --- Colors (TTY-aware, respects NO_COLOR) ------------------------------------

def _init_colors(force_no_color: bool = False) -> Dict[str, str]:
    if not force_no_color and sys.stdout.isatty() and not os.environ.get("NO_COLOR"):
        return {
            "reset": "\033[0m",
            "bold": "\033[1m",
            "dim": "\033[2m",
            "red": "\033[38;5;210m",
            "green": "\033[38;5;114m",
            "yellow": "\033[38;5;221m",
            "blue": "\033[38;5;111m",
            "mauve": "\033[38;5;183m",
            "cyan": "\033[38;5;117m",
            "white": "\033[38;5;255m",
        }
    return {k: "" for k in ("reset", "bold", "dim", "red", "green", "yellow", "blue", "mauve", "cyan", "white")}


# --- Pure-Python Ontario/Canada Fallback Calendar -----------------------------

def _easter_sunday(year: int) -> date:
    """Anonymous Gregorian algorithm for Easter Sunday."""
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
    """Return the nth occurrence of weekday (0=Mon..6=Sun) in year/month."""
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + (n - 1) * 7)


def _ontario_fallback_holidays(years: List[int]) -> List[Tuple[date, str]]:
    """Accurate Ontario, Canada holiday schedule when `holidays` pkg isn't installed."""
    items: List[Tuple[date, str]] = []
    for y in years:
        easter = _easter_sunday(y)
        # Victoria Day: Monday strictly preceding May 25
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


def load_holidays(country: str, subdiv: Optional[str], years: List[int]) -> List[Tuple[date, str]]:
    if _holidays_lib is not None:
        try:
            cal = _holidays_lib.country_holidays(country, subdiv=subdiv or None, years=years)
            return sorted(cal.items(), key=lambda x: x[0])
        except Exception as exc:
            sys.stderr.write(f"Error loading holidays for {country}/{subdiv}: {exc}\n")
            sys.exit(2)

    if country.upper() != "CA":
        sys.stderr.write(
            "Note: 'holidays' package not installed; using built-in Canada (ON) calendar. "
            "Run with 'uv run holiday_countdown.py' for other countries.\n"
        )
    return _ontario_fallback_holidays(years)


def holiday_icon(name: str) -> str:
    low = name.lower()
    if "new year" in low:
        return "🎆"
    if "christmas" in low or "boxing" in low:
        return "🎄"
    if "canada" in low or "independence" in low:
        return "🍁"
    if "thanksgiving" in low:
        return "🍂"
    if "family" in low:
        return "🏡"
    if "easter" in low or "good friday" in low:
        return "🐣"
    if "victoria" in low:
        return "👑"
    if "labour" in low or "labor" in low:
        return "🛠️"
    if "remembrance" in low or "memorial" in low or "veteran" in low:
        return "🌺"
    if "truth" in low or "reconciliation" in low:
        return "🧡"
    if "halloween" in low:
        return "🎃"
    return "🎉"


def long_weekend_tag(d: date) -> str:
    wd = d.weekday()
    if wd == 0:
        return "3-day weekend (Mon)"
    if wd == 4:
        return "3-day weekend (Fri)"
    return ""


def get_holiday_window(
    country: str,
    subdiv: Optional[str],
    now: datetime,
    target_query: Optional[str] = None,
) -> Tuple[Optional[str], Optional[Tuple[datetime, str]], Optional[datetime], List[Tuple[datetime, str]]]:
    """
    Returns:
      today_holiday : name if today is a holiday, else None
      target        : (target_datetime, name) for countdown
      prev_dt       : previous holiday datetime (for progress bar)
      upcoming_list : sorted future holidays [(datetime, name), ...]
    """
    cal = load_holidays(country, subdiv, [now.year - 1, now.year, now.year + 1, now.year + 2])
    today = now.date()

    today_holiday: Optional[str] = None
    prev_dt: Optional[datetime] = None
    upcoming: List[Tuple[datetime, str]] = []

    for h_date, h_name in cal:
        h_dt = datetime(h_date.year, h_date.month, h_date.day)
        if h_date == today:
            today_holiday = h_name
        if h_dt <= now:
            prev_dt = h_dt
        else:
            upcoming.append((h_dt, h_name))

    if target_query:
        q = target_query.lower()
        matches = [item for item in upcoming if q in item[1].lower()]
        if not matches:
            return today_holiday, None, prev_dt, upcoming
        target = matches[0]
        # Find previous occurrence or previous holiday before target
        return today_holiday, target, prev_dt, upcoming

    target = upcoming[0] if upcoming else None
    return today_holiday, target, prev_dt, upcoming


def format_progress_bar(pct: float, width: int, c: Dict[str, str]) -> str:
    pct = max(0.0, min(1.0, pct))
    filled = int(round(pct * width))
    bar = f"{c['green']}{'█' * filled}{c['dim']}{'░' * (width - filled)}{c['reset']}"
    return f"[{bar}] {pct * 100:5.1f}%"


def format_remaining(td: timedelta) -> Tuple[int, int, int, int]:
    total_sec = max(0, int(td.total_seconds()))
    days, rem = divmod(total_sec, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    return days, hours, minutes, seconds


def print_upcoming_list(
    country: str,
    subdiv: Optional[str],
    count: int,
    c: Dict[str, str],
) -> None:
    now = datetime.now()
    today_holiday, _, _, upcoming = get_holiday_window(country, subdiv, now)
    region = f"{country.upper()}-{subdiv.upper()}" if subdiv else country.upper()

    print(f"\n{c['bold']}{c['mauve']}Upcoming Holidays ({region}){c['reset']}")
    print(f"{c['dim']}{'─' * 72}{c['reset']}")

    if today_holiday:
        print(f"  {c['bold']}{c['green']}{holiday_icon(today_holiday)} TODAY: {today_holiday}!{c['reset']}\n")

    for h_dt, h_name in upcoming[:count]:
        days_away = (h_dt.date() - now.date()).days
        lw = long_weekend_tag(h_dt.date())
        lw_str = f"  {c['yellow']}★ {lw}{c['reset']}" if lw else ""
        print(
            f"  {holiday_icon(h_name)}  {c['cyan']}{h_dt.strftime('%a %b %d, %Y')}{c['reset']}"
            f"  {c['dim']}({days_away:3d}d){c['reset']}"
            f"  {c['bold']}{h_name}{c['reset']}{lw_str}"
        )
    print()


def render_live_countdown(
    target_dt: datetime,
    target_name: str,
    prev_dt: Optional[datetime],
    today_holiday: Optional[str],
    upcoming: List[Tuple[datetime, str]],
    region: str,
    once: bool,
    c: Dict[str, str],
) -> None:
    icon = holiday_icon(target_name)
    lw = long_weekend_tag(target_dt.date())
    lw_badge = f"  {c['yellow']}[★ {lw}]{c['reset']}" if lw else ""

    print()
    if today_holiday:
        print(f"  {c['bold']}{c['green']}{holiday_icon(today_holiday)} Happy {today_holiday}!{c['reset']}\n")

    print(f"  {c['bold']}{c['mauve']}{icon}  Next Holiday ({region}): {c['green']}{target_name}{c['reset']}{lw_badge}")
    print(f"  {c['dim']}Date: {target_dt.strftime('%A, %B %d, %Y')}{c['reset']}")
    print(f"  {c['dim']}{'─' * 58}{c['reset']}")

    if once:
        now = datetime.now()
        rem = target_dt - now
        d, h, m, s = format_remaining(rem)
        pct = 0.0
        if prev_dt and target_dt > prev_dt:
            pct = (now - prev_dt).total_seconds() / (target_dt - prev_dt).total_seconds()
        bar = format_progress_bar(pct, 26, c)
        print(f"  {c['bold']}{c['cyan']}Remaining:{c['reset']} {c['bold']}{d}d {h:02d}h {m:02d}m {s:02d}s{c['reset']}   {bar}\n")
        return

    # Show next 3 holidays after target for context
    after = [(dt, nm) for dt, nm in upcoming if dt > target_dt][:3]
    if after:
        # Reserve 2 live lines above the static preview by printing preview after? No: keep single live updating line below!
        print(f"  {c['dim']}Also coming up:{c['reset']}")
        for dt, nm in after:
            da = (dt.date() - datetime.now().date()).days
            print(f"    {c['dim']}• {dt.strftime('%b %d')} ({da}d) — {nm}{c['reset']}")
        print()

    is_tty = sys.stdout.isatty()
    try:
        if is_tty:
            sys.stdout.write("\033[?25l")
            sys.stdout.flush()

        while True:
            now = datetime.now()
            rem = target_dt - now
            if rem.total_seconds() <= 0:
                sys.stdout.write(f"\r  {c['bold']}{c['green']}{icon}  HAPPY {target_name.upper()}!  {icon}{c['reset']}\033[K\n\n")
                sys.stdout.flush()
                break

            d, h, m, s = format_remaining(rem)
            pct = 0.0
            if prev_dt and target_dt > prev_dt:
                pct = (now - prev_dt).total_seconds() / (target_dt - prev_dt).total_seconds()
            bar = format_progress_bar(pct, 22, c)

            line = (
                f"\r  {c['bold']}{c['cyan']}⏱  {d}d {h:02d}h {m:02d}m {s:02d}s{c['reset']}"
                f"   {bar}  {c['dim']}(Ctrl+C to quit){c['reset']}\033[K"
            )
            sys.stdout.write(line)
            sys.stdout.flush()

            # Sleep aligned to the next whole second so ticks stay crisp
            sleep_s = 1.0 - (time.time() % 1.0)
            time.sleep(max(0.05, sleep_s))
    except KeyboardInterrupt:
        sys.stdout.write("\n\n")
    finally:
        if is_tty:
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="holiday_countdown.py",
        description="Live countdown timer & upcoming schedule for holidays (default: Ontario, Canada).",
    )
    p.add_argument("--country", default="CA", help="ISO country code (default: CA).")
    p.add_argument("--subdiv", default="ON", help="Subdivision/province/state code (default: ON; use '' for none).")
    p.add_argument("-t", "--target", default=None, help="Count down to a specific holiday by name substring (e.g. 'christmas').")
    p.add_argument("--date", dest="custom_date", default=None, help="Count down to a custom date (YYYY-MM-DD).")
    p.add_argument("--name", dest="custom_name", default="Target Date", help="Label for --date countdown.")
    p.add_argument("-l", "--list", nargs="?", const=10, type=int, default=None, help="List next N upcoming holidays (default: 10) and exit.")
    p.add_argument("-1", "--once", action="store_true", help="Print a single countdown snapshot and exit.")
    p.add_argument("-j", "--json", dest="json_out", action="store_true", help="Output countdown data as JSON and exit.")
    p.add_argument("--no-color", action="store_true", help="Disable ANSI color output.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    c = _init_colors(args.no_color)
    subdiv = args.subdiv or None
    region = f"{args.country.upper()}-{subdiv.upper()}" if subdiv else args.country.upper()

    if args.list is not None:
        print_upcoming_list(args.country, subdiv, max(1, args.list), c)
        return 0

    now = datetime.now()
    today_holiday: Optional[str] = None
    prev_dt: Optional[datetime] = None
    upcoming: List[Tuple[datetime, str]] = []

    if args.custom_date:
        try:
            d = date.fromisoformat(args.custom_date)
        except ValueError:
            sys.stderr.write(f"Invalid --date '{args.custom_date}': expected YYYY-MM-DD.\n")
            return 2
        target_dt = datetime(d.year, d.month, d.day)
        target_name = args.custom_name
        prev_dt = datetime(now.year, 1, 1)
    else:
        today_holiday, target, prev_dt, upcoming = get_holiday_window(args.country, subdiv, now, args.target)
        if target is None:
            if args.target:
                sys.stderr.write(f"No upcoming holiday matching '{args.target}' found in {region}.\n")
            else:
                sys.stderr.write(f"Could not find an upcoming holiday for {region}.\n")
            return 1
        target_dt, target_name = target

    if args.json_out:
        rem = target_dt - now
        d, h, m, s = format_remaining(rem)
        payload = {
            "region": region,
            "today_holiday": today_holiday,
            "target_name": target_name,
            "target_date": target_dt.date().isoformat(),
            "long_weekend": bool(long_weekend_tag(target_dt.date())),
            "remaining": {"days": d, "hours": h, "minutes": m, "seconds": s, "total_seconds": max(0, int(rem.total_seconds()))},
        }
        print(json.dumps(payload, indent=2))
        return 0

    render_live_countdown(target_dt, target_name, prev_dt, today_holiday, upcoming, region, args.once, c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
