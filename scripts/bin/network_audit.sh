#!/usr/bin/env bash
# network_audit.sh - Automated Local Network Security Audit & Vulnerability Scanner
#
# Author: ShadowHarvy
# Version: 3.0.0
#
# DESCRIPTION:
#   Automatically detects local network subnets, discovers connected devices via
#   multi-protocol sweeping (ARP, ICMP, SSDP UPnP, mDNS), identifies hardware vendors
#   & operating systems, classifies devices (Routers, PCs, IoT, Mobile, Servers),
#   runs parallel active risk & TLS probes (Docker API, Redis, Memcached, Elastic,
#   FTP anon, Telnet, RTSP, expired TLS certs), tracks MAC-aware changes across
#   audits, computes a Network Security Score (0-100 / A-F), and produces XSS-safe
#   Markdown, JSON, and interactive dark-mode HTML reports.

set -uo pipefail

# --- ANSI Colors (TTY-aware) ---
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
  RED=$'\033[0;31m'; GREEN=$'\033[0;32m'; YELLOW=$'\033[1;33m'
  BLUE=$'\033[0;34m'; MAGENTA=$'\033[0;35m'; CYAN=$'\033[0;36m'
  WHITE=$'\033[1;37m'; GRAY=$'\033[0;90m'; BOLD=$'\033[1m'; NC=$'\033[0m'
else
  RED=''; GREEN=''; YELLOW=''; BLUE=''; MAGENTA=''
  CYAN=''; WHITE=''; GRAY=''; BOLD=''; NC=''
fi

# --- Global Variables ---
TARGET_RANGE=""
TARGET_IFACE=""
OUTPUT_MD=""
OUTPUT_HTML=""
OUTPUT_JSON=""
REPORT_DIR="$(pwd)/reports"
SCAN_MODE="standard"  # quick, standard, full
SKIP_VULN=0
SHOW_DIFF=1
THREADS=16
EXCLUDE_IPS=""
FORCE_SCAN=0
OPEN_HTML=0
NO_BANNER=0
NO_HTML=0
NO_MD=0
CHECK_DEPS_ONLY=0
TEMP_DIR=""
START_TIME=0
LOCAL_IP=""
GATEWAY_IP=""
PREFIX_LEN=""
TOTAL_HOSTS=0
PROBE_PID=""

# --- Title Banner ---
show_banner() {
  [[ "$NO_BANNER" -eq 1 ]] && return 0
  [[ -t 1 ]] && clear 2>/dev/null || true
  printf '%s' "$CYAN"
  cat <<EOF
╔═══════════════════════════════════════════════════════════════════════════════╗
║                                                                               ║
║  ${BOLD}${MAGENTA}   ███╗   ██╗███████╗████████╗     █████╗ ██╗   ██╗██████╗ ██╗████████╗${CYAN}        ║
║  ${BOLD}${MAGENTA}   ████╗  ██║██╔════╝╚══██╔══╝    ██╔══██╗██║   ██║██╔══██╗██║╚══██╔══╝${CYAN}        ║
║  ${BOLD}${MAGENTA}   ██╔██╗ ██║█████╗     ██║       ███████║██║   ██║██║  ██║██║   ██║   ${CYAN}        ║
║  ${BOLD}${MAGENTA}   ██║╚██╗██║██╔══╝     ██║       ██╔══██║██║   ██║██║  ██║██║   ██║   ${CYAN}        ║
║  ${BOLD}${MAGENTA}   ██║ ╚████║███████╗   ██║       ██║  ██║╚██████╔╝██████╔╝██║   ██║   ${CYAN}        ║
║  ${BOLD}${MAGENTA}   ╚═╝  ╚═══╝╚══════╝   ╚═╝       ╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝   ╚═╝   ${CYAN}        ║
║                                                                               ║
║              ${YELLOW}${BOLD}Automated Local Network Security Audit & Device Scanner${CYAN}          ║
║                                                                               ║
║    ${GREEN}Multi-Protocol Discovery • Parallel Active Probes • Security Scoring${CYAN}      ║
║     ${GREEN}MAC-Aware Rogue Diffing • TLS Cert Checks • Interactive HTML Dashboard${CYAN}    ║
║                                                                               ║
║  ${WHITE}Author:${NC} ${BLUE}${BOLD}ShadowHarvy${CYAN}                                                         ║
║  ${WHITE}Version:${NC} ${GREEN}3.0.0 (Parallel & Hardened Edition)${CYAN}                                  ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
${NC}
EOF
}

usage() {
  cat <<EOF
${BOLD}Usage:${NC} $0 [OPTIONS]

${BOLD}Description:${NC}
  Automated LAN security audit & device scanner. Discovers devices via ARP, ICMP,
  SSDP, and mDNS; identifies vendors/OS/device types; runs parallel vulnerability
  and active risk probes (Docker, Redis, Memcached, Elastic, FTP anon, TLS certs);
  tracks MAC-aware changes across runs; and generates MD/HTML/JSON reports.

${BOLD}Options:${NC}
  -r, --range CIDR       Target network range (default: auto-detected LAN)
  -i, --interface IFACE  Network interface to scan through (default: auto-detected)
  -o, --output FILE      Custom path for Markdown report
      --html FILE        Custom path for Interactive HTML report
      --json FILE        Custom path for structured JSON export
      --report-dir DIR   Directory for reports & diff history (default: ./reports)
  -q, --quick            Quick scan (top 100 ports, fast discovery, skips NSE vuln scripts)
  -f, --full             Full audit (all 65,535 ports + deep CVE checks)
      --skip-vuln        Skip Nmap NSE vulnerability scripts (still runs active probes)
      --diff / --no-diff Enable (default) or disable comparison against previous audit
  -t, --threads N        Parallel threads for discovery, resolution & probes (default: 16)
      --exclude IPS      Comma-separated IPs to exclude (e.g. 192.168.1.1,192.168.1.5)
      --force            Allow scanning subnets wider than /24 (e.g. /16)
      --open             Open the generated HTML dashboard in your browser on finish
      --no-html          Skip HTML report generation
      --no-md            Skip Markdown report generation
      --no-banner        Skip ASCII art banner and screen clear
      --check-deps       Check required & optional dependencies and exit
  -h, --help             Show this help message

${BOLD}Examples:${NC}
  sudo $0                           # Auto-detect LAN and run standard audit
  sudo $0 -q --open                 # Fast scan and open interactive HTML dashboard
  sudo $0 -f -r 192.168.1.0/24      # Full 65535-port + CVE audit
  sudo $0 --exclude 192.168.1.1     # Exclude gateway from audit
EOF
}

require_arg() {
  if [[ $# -lt 2 || -z "${2:-}" ]]; then
    printf '%sError: Option %s requires a value.%s\n' "$RED" "$1" "$NC" >&2
    exit 1
  fi
}

cleanup() {
  if [[ -n "${PROBE_PID:-}" ]]; then
    kill "$PROBE_PID" 2>/dev/null || true
  fi
  if [[ -n "${TEMP_DIR:-}" && -d "$TEMP_DIR" ]]; then
    rm -rf "$TEMP_DIR"
  fi
  [[ -t 1 ]] && tput cnorm 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# --- Parse Arguments ---
while [[ $# -gt 0 ]]; do
  case "$1" in
    -r|--range)       require_arg "$@"; TARGET_RANGE="$2"; shift 2 ;;
    -i|--interface)   require_arg "$@"; TARGET_IFACE="$2"; shift 2 ;;
    -o|--output)      require_arg "$@"; OUTPUT_MD="$2"; shift 2 ;;
    --html)           require_arg "$@"; OUTPUT_HTML="$2"; shift 2 ;;
    --json)           require_arg "$@"; OUTPUT_JSON="$2"; shift 2 ;;
    --report-dir)     require_arg "$@"; REPORT_DIR="$2"; shift 2 ;;
    -q|--quick)       SCAN_MODE="quick"; SKIP_VULN=1; shift ;;
    -f|--full)        SCAN_MODE="full"; shift ;;
    --skip-vuln)      SKIP_VULN=1; shift ;;
    --diff)           SHOW_DIFF=1; shift ;;
    --no-diff)        SHOW_DIFF=0; shift ;;
    -t|--threads)     require_arg "$@"; THREADS="$2"; shift 2 ;;
    --exclude)        require_arg "$@"; EXCLUDE_IPS="$2"; shift 2 ;;
    --force)          FORCE_SCAN=1; shift ;;
    --open)           OPEN_HTML=1; shift ;;
    --no-html)        NO_HTML=1; shift ;;
    --no-md)          NO_MD=1; shift ;;
    --no-banner)      NO_BANNER=1; shift ;;
    --check-deps)     CHECK_DEPS_ONLY=1; shift ;;
    -h|--help)        usage; exit 0 ;;
    *)
      printf '%sError: Unknown argument: %s%s\n' "$RED" "$1" "$NC" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ ! "$THREADS" =~ ^[1-9][0-9]*$ ]]; then
  printf '%sError: --threads must be a positive integer (got "%s").%s\n' "$RED" "$THREADS" "$NC" >&2
  exit 1
fi

check_dependencies() {
  local missing_req=()
  for cmd in ip ping awk python3; do
    command -v "$cmd" >/dev/null 2>&1 || missing_req+=("$cmd")
  done

  if [[ "$CHECK_DEPS_ONLY" -eq 1 ]]; then
    printf '%sNetwork Audit Dependency Check%s\n' "$BOLD" "$NC"
    for cmd in ip ping awk python3 nmap avahi-resolve nmblookup xdg-open; do
      local tag="optional"
      [[ "$cmd" =~ ^(ip|ping|awk|python3)$ ]] && tag="required"
      if command -v "$cmd" >/dev/null 2>&1; then
        printf '  %s✓%s %-15s %s(%s)%s\n' "$GREEN" "$NC" "$cmd" "$GRAY" "$tag" "$NC"
      else
        local col="$YELLOW"
        [[ "$tag" == "required" ]] && col="$RED"
        printf '  %s✗%s %-15s %smissing (%s)%s\n' "$col" "$NC" "$cmd" "$col" "$tag" "$NC"
      fi
    done
    [[ ${#missing_req[@]} -eq 0 ]] && return 0 || return 1
  fi

  if [[ ${#missing_req[@]} -gt 0 ]]; then
    printf '%s[error] Missing required system tools: %s%s\n' "$RED" "${missing_req[*]}" "$NC" >&2
    exit 1
  fi

  if ! command -v nmap >/dev/null 2>&1; then
    printf '%s[!] "nmap" is not installed — using built-in parallel Python port scanner.%s\n' "$YELLOW" "$NC"
    printf '    %sFor OS fingerprinting and NSE CVE checks, install nmap (e.g. sudo pacman -S nmap).%s\n\n' "$GRAY" "$NC"
  fi
}

check_dependencies
if [[ "$CHECK_DEPS_ONLY" -eq 1 ]]; then
  exit 0
fi

show_banner

if [[ "$EUID" -ne 0 ]]; then
  printf '%s[!] Notice: Running without root privileges.%s\n' "$YELLOW" "$NC"
  printf '%s    OS TCP fingerprinting (-O) and raw ARP/SYN scans require root.%s\n' "$YELLOW" "$NC"
  printf '%s    For best results and full MAC detection, run: %ssudo %s%s\n\n' "$YELLOW" "$BOLD" "$0" "$NC"
fi

TEMP_DIR="$(mktemp -d /tmp/net_audit_XXXXXX)"
START_TIME="$(date +%s)"
SCAN_DATE="$(date '+%Y-%m-%d %H:%M:%S')"

# -------------------------------------------------------------
# STEP 1: Auto-Detect Network Range & Interface
# -------------------------------------------------------------
printf '%s%s▶ Phase 1: Network Environment Auto-Detection%s\n' "$CYAN" "$BOLD" "$NC"

if [[ -z "$TARGET_IFACE" ]]; then
  DEFAULT_ROUTE="$(ip -o -4 route show to default 2>/dev/null | head -n1 || true)"
  if [[ -n "$DEFAULT_ROUTE" ]]; then
    TARGET_IFACE="$(awk '{for(i=1;i<=NF;i++) if($i=="dev"){print $(i+1); exit}}' <<<"$DEFAULT_ROUTE")"
    GATEWAY_IP="$(awk '{for(i=1;i<=NF;i++) if($i=="via"){print $(i+1); exit}}' <<<"$DEFAULT_ROUTE")"
  fi
fi

if [[ -z "$TARGET_IFACE" ]]; then
  TARGET_IFACE="$(ip -o -4 addr show scope global 2>/dev/null | awk '$2 != "lo" {print $2; exit}' || true)"
fi
if [[ -z "$TARGET_IFACE" && -n "$TARGET_RANGE" ]]; then
  TARGET_IFACE="$(ip -o -4 addr show 2>/dev/null | awk '{print $2; exit}' || echo "lo")"
fi

if [[ -z "$TARGET_IFACE" ]]; then
  printf '%s[error] Unable to detect an active network interface. Specify one with -i <iface>.%s\n' "$RED" "$NC" >&2
  exit 1
fi

LOCAL_IP_CIDR="$(ip -o -4 addr show dev "$TARGET_IFACE" scope global 2>/dev/null | awk '{print $4; exit}' || true)"
if [[ -z "$LOCAL_IP_CIDR" ]]; then
  LOCAL_IP_CIDR="$(ip -o -4 addr show dev "$TARGET_IFACE" 2>/dev/null | awk '{print $4; exit}' || true)"
fi

if [[ -z "$LOCAL_IP_CIDR" ]]; then
  printf '%s[error] Interface %s has no active IPv4 address.%s\n' "$RED" "$TARGET_IFACE" "$NC" >&2
  exit 1
fi

LOCAL_IP="${LOCAL_IP_CIDR%/*}"
PREFIX_LEN="${LOCAL_IP_CIDR#*/}"
if [[ -z "$GATEWAY_IP" ]]; then
  GATEWAY_IP="$(ip -4 route show default dev "$TARGET_IFACE" 2>/dev/null | awk '{print $3; exit}' || true)"
  GATEWAY_IP="${GATEWAY_IP:-Unknown}"
fi

if [[ -z "$TARGET_RANGE" ]]; then
  if [[ "$PREFIX_LEN" -lt 24 && "$FORCE_SCAN" -eq 0 ]]; then
    TARGET_RANGE="$(python3 -c "import ipaddress, sys; ip=ipaddress.IPv4Interface(sys.argv[1]); print(ipaddress.IPv4Network(f'{ip.ip}/24', strict=False))" "$LOCAL_IP_CIDR" 2>/dev/null || echo "$LOCAL_IP_CIDR")"
    printf '  %s⚠ Wide subnet detected (/%s). Safely clamping to local /24: %s%s%s (use --force to scan all).%s\n' \
      "$YELLOW" "$PREFIX_LEN" "$CYAN" "$TARGET_RANGE" "$YELLOW" "$NC"
  else
    TARGET_RANGE="$(python3 -c "import ipaddress, sys; print(ipaddress.IPv4Network(sys.argv[1], strict=False))" "$LOCAL_IP_CIDR" 2>/dev/null || echo "$LOCAL_IP_CIDR")"
  fi
fi

# Validate TARGET_RANGE is a real IPv4 CIDR/address
python3 -c "import ipaddress, sys; ipaddress.IPv4Network(sys.argv[1], strict=False)" "$TARGET_RANGE" 2>/dev/null \
  || { printf '%s[error] Invalid IPv4 CIDR range: %s%s\n' "$RED" "$TARGET_RANGE" "$NC" >&2; exit 1; }

printf '  %s✓%s Interface        : %s%s%s\n' "$GREEN" "$NC" "$BOLD" "$TARGET_IFACE" "$NC"
printf '  %s✓%s Local Host IP    : %s%s%s (/%s)\n' "$GREEN" "$NC" "$BOLD" "$LOCAL_IP" "$NC" "$PREFIX_LEN"
printf '  %s✓%s Default Gateway  : %s%s%s\n' "$GREEN" "$NC" "$BOLD" "$GATEWAY_IP" "$NC"
printf '  %s✓%s Target Subnet    : %s%s%s%s\n' "$GREEN" "$NC" "$BOLD" "$CYAN" "$TARGET_RANGE" "$NC"
printf '  %s✓%s Audit Scan Mode  : %s%s%s%s (%s threads%s)\n' \
  "$GREEN" "$NC" "$BOLD" "$MAGENTA" "${SCAN_MODE^^}" "$NC" "$THREADS" "$([[ "$SKIP_VULN" -eq 1 ]] && echo ', NSE vuln skipped')"
[[ -n "$EXCLUDE_IPS" ]] && printf '  %s•%s Excluded Hosts   : %s%s%s\n' "$YELLOW" "$NC" "$BOLD" "$EXCLUDE_IPS" "$NC"
printf '\n'

# Helper to write safely escaped JSON config files via Python
write_cfg_json() {
  local dest="$1"
  shift
  python3 -c '
import json, sys
out = sys.argv[1]
cfg = {}
for arg in sys.argv[2:]:
    k, typ, val = arg.split(":", 2)
    if typ == "int":
        cfg[k] = int(val)
    elif typ == "bool":
        cfg[k] = val.lower() in ("1", "true", "yes")
    elif typ == "list":
        cfg[k] = [x.strip() for x in val.split(",") if x.strip()]
    else:
        cfg[k] = val
with open(out, "w", encoding="utf-8") as f:
    json.dump(cfg, f)
' "$dest" "$@"
}

# -------------------------------------------------------------
# Generate Embedded Python Audit Engine (v3.0.0)
# -------------------------------------------------------------
cat << 'PY_EOF' > "$TEMP_DIR/audit_engine.py"
import datetime
import html
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed

TOP_VENDORS = {
    "00000C": "Cisco", "000142": "Cisco", "001422": "Dell", "001E4F": "Dell", "0024E8": "Dell", "B8AC6F": "Dell",
    "000C29": "VMware", "005056": "VMware", "080027": "Oracle VirtualBox", "525400": "QEMU / KVM",
    "001A11": "Google", "3C5AB4": "Google", "F4F5DB": "Google", "D83ADD": "Google", "546009": "Google",
    "001788": "Signify / Philips Hue", "ECB5FA": "Philips Lighting", "0017C5": "Philips Lighting",
    "001E8C": "ASUSTeK", "04D9F5": "ASUSTeK", "107B44": "ASUSTeK", "2C4D54": "ASUSTeK", "40167E": "ASUSTeK", "AC9E17": "ASUSTeK",
    "0014D1": "TP-Link", "50C7BF": "TP-Link", "984827": "TP-Link", "B09575": "TP-Link", "C006C3": "TP-Link", "E848B8": "TP-Link",
    "001132": "Synology", "00089B": "QNAP", "245EBE": "Synology",
    "B827EB": "Raspberry Pi", "DCA632": "Raspberry Pi", "E45F01": "Raspberry Pi", "28CDC1": "Raspberry Pi",
    "18FE34": "Espressif", "240AC4": "Espressif", "30AEA4": "Espressif", "84F3EB": "Espressif", "A4CF12": "Espressif", "C44F33": "Espressif", "485519": "Espressif",
    "102C6B": "Tuya Smart", "708976": "Tuya Smart", "D81F12": "Tuya Smart", "68C63A": "Tuya Smart",
    "000420": "Slim Devices", "000E58": "Sonos", "48A6B8": "Sonos", "5C8959": "Sonos", "949F3E": "Sonos",
    "002500": "Apple", "003EE1": "Apple", "00F4B9": "Apple", "34363B": "Apple", "38F9D3": "Apple", "705681": "Apple", "A483E7": "Apple", "F01898": "Apple", "BC926B": "Apple", "F437B7": "Apple",
    "0012FB": "Samsung", "002637": "Samsung", "508569": "Samsung", "842519": "Samsung", "A87C01": "Samsung", "BC4486": "Samsung",
    "00155D": "Microsoft", "70F35A": "Microsoft", "985FD3": "Microsoft", "DC5360": "Microsoft",
    "00215A": "HP", "3C4A92": "HP", "A0D3C1": "HP", "C8D3FF": "HP",
    "000E08": "Ubiquiti", "0418D6": "Ubiquiti", "24A43C": "Ubiquiti", "68D79A": "Ubiquiti", "7483C2": "Ubiquiti", "B4FBE4": "Ubiquiti", "F09FC2": "Ubiquiti",
    "000FB5": "Netgear", "20E52A": "Netgear", "288088": "Netgear", "841B5E": "Netgear", "A00460": "Netgear",
    "00234D": "Amazon", "34D270": "Amazon", "40B4CD": "Amazon", "6854FD": "Amazon", "747548": "Amazon", "AC63BE": "Amazon", "FC65DE": "Amazon",
    "00180A": "Sony", "001A80": "Sony", "709E29": "Sony", "F8461C": "Sony",
    "002261": "Roku", "2082C0": "Roku", "AC3A7A": "Roku", "D83134": "Roku",
    "0005CD": "Denon", "001B67": "Intel", "0024D7": "Intel", "F8633F": "Intel",
}

COMMON_PORT_NAMES = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 110: "pop3",
    135: "msrpc", 139: "netbios-ssn", 143: "imap", 443: "https", 445: "microsoft-ds",
    554: "rtsp", 631: "ipp", 993: "imaps", 995: "pop3s", 1433: "mssql", 1723: "pptp",
    1883: "mqtt", 2375: "docker", 2376: "docker-tls", 3306: "mysql", 3389: "rdp",
    5000: "upnp/http", 5353: "mdns", 5357: "wsdapi", 5432: "postgresql", 5900: "vnc",
    6379: "redis", 8000: "http-alt", 8006: "proxmox", 8080: "http-proxy", 8443: "https-alt",
    8888: "http-alt", 9000: "portainer/http", 9090: "cockpit", 9100: "jetdirect",
    9200: "elasticsearch", 9443: "https-admin", 11211: "memcached", 27017: "mongodb",
}

_OUI_CACHE = None


def _load_oui_cache():
    global _OUI_CACHE
    if _OUI_CACHE is not None:
        return _OUI_CACHE
    cache = dict(TOP_VENDORS)

    nmap_mac = "/usr/share/nmap/nmap-mac-prefixes"
    if os.path.isfile(nmap_mac):
        try:
            with open(nmap_mac, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if len(line) > 7 and line[0] != "#":
                        prefix = line[:6].upper()
                        if prefix not in cache:
                            cache[prefix] = line[7:].strip()
        except OSError:
            pass

    for oui_path in ("/usr/share/hwdata/oui.txt", "/var/lib/ieee-data/oui.txt"):
        if os.path.isfile(oui_path):
            try:
                with open(oui_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if "(base 16)" in line:
                            parts = line.split("\t")
                            prefix = line[:6].upper()
                            if prefix not in cache and parts:
                                cache[prefix] = parts[-1].strip()
            except OSError:
                pass
            break

    _OUI_CACHE = cache
    return cache


def _local_dmi_vendor():
    try:
        with open("/sys/class/dmi/id/sys_vendor", "r", encoding="utf-8") as f:
            v = f.read().strip()
            if v and v not in ("System manufacturer", "To be filled by O.E.M."):
                return v
    except OSError:
        pass
    return None


def lookup_vendor(mac, ip, local_ip):
    if ip == local_ip:
        dmi = _local_dmi_vendor()
        if dmi:
            return dmi

    if not mac or mac in ("-", "Unknown", "Local Device"):
        return "Unknown Manufacturer"

    clean_mac = mac.replace(":", "").replace("-", "").upper()[:6]
    oui = _load_oui_cache()
    if clean_mac in oui:
        return oui[clean_mac]

    try:
        if (int(clean_mac[:2], 16) & 0x02) != 0:
            return "Private / Randomized MAC"
    except ValueError:
        pass
    return "Unknown Manufacturer"


def get_neigh_table(target_iface):
    """Read kernel neighbor table once into an ip -> mac dict."""
    table = {}
    try:
        res = subprocess.run(
            ["ip", "-4", "neigh", "show", "dev", target_iface],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=1.5,
        )
        for line in res.stdout.splitlines():
            parts = line.split()
            if not parts:
                continue
            ip = parts[0]
            for tok in parts[1:]:
                if re.match(r"^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$", tok):
                    table[ip] = tok.lower()
                    break
    except Exception:
        pass
    return table


def probe_ssdp():
    found = set()
    msg = 'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 1\r\nST: ssdp:all\r\n\r\n'
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.settimeout(1.0)
    try:
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        s.sendto(msg.encode(), ("239.255.255.250", 1900))
        t_end = time.monotonic() + 1.0
        while time.monotonic() < t_end:
            try:
                _, addr = s.recvfrom(2048)
                found.add(addr[0])
            except socket.timeout:
                break
            except OSError:
                break
    except OSError:
        pass
    finally:
        s.close()
    return found


def probe_mdns():
    found = set()
    query = b"\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\t_services\x07_dns-sd\x04_udp\x05local\x00\x00\x0c\x00\x01"
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.settimeout(1.0)
    try:
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
        s.sendto(query, ("224.0.0.251", 5353))
        t_end = time.monotonic() + 1.0
        while time.monotonic() < t_end:
            try:
                _, addr = s.recvfrom(2048)
                found.add(addr[0])
            except socket.timeout:
                break
            except OSError:
                break
    except OSError:
        pass
    finally:
        s.close()
    return found


def resolve_name(ip, local_ip):
    if ip == local_ip:
        try:
            return socket.gethostname()
        except OSError:
            return "Local Host"

    for cmd, parser in (
        (["avahi-resolve", "-a", ip], lambda out: out.strip().split()[1].removesuffix(".local") if len(out.strip().split()) >= 2 and "Failed" not in out else ""),
        (["nmblookup", "-A", ip], lambda out: next((l.strip().split()[0] for l in out.splitlines() if "<00>" in l and "<GROUP>" not in l and "Looking" not in l), "")),
    ):
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=0.35, text=True)
            if res.returncode == 0 and res.stdout:
                name = parser(res.stdout)
                if name:
                    return name
        except Exception:
            pass

    try:
        host, _, _ = socket.gethostbyaddr(ip)
        if host and "not found" not in host:
            return host.split(".")[0]
    except OSError:
        pass

    for port in (80, 8080):
        try:
            with socket.create_connection((ip, port), timeout=0.3) as s:
                s.sendall(f"GET / HTTP/1.0\r\nHost: {ip}\r\nUser-Agent: NetAudit/3.0\r\n\r\n".encode())
                data = s.recv(2048).decode(errors="ignore")
            m = re.search(r"<title[^>]*>(.*?)</title>", data, re.IGNORECASE | re.DOTALL)
            if m:
                t = " ".join(m.group(1).split())
                if t and len(t) < 36 and not any(bad in t for bad in ("404", "302", "301", "403", "Error")):
                    return t
        except OSError:
            pass

    return "-"


def classify_device(ip, name, vendor, mac, os_str, ports, is_gateway):
    if is_gateway:
        return "Gateway / Router", "🌐"
    all_text = f"{name} {vendor} {os_str}".lower()
    port_ids = {p["port"] if isinstance(p, dict) else p for p in ports}

    if port_ids & {"9100/tcp", "631/tcp", "515/tcp"} or any(k in all_text for k in ("printer", "canon", "epson", "brother", "xerox", "laserjet")):
        return "Printer / Office", "🖨️"
    if port_ids & {"8006/tcp", "2375/tcp", "2376/tcp", "9000/tcp", "9443/tcp"} or any(k in all_text for k in ("synology", "qnap", "truenas", "proxmox", "esxi", "unraid")):
        return "Server / NAS", "🗄️"
    if "554/tcp" in port_ids or any(k in all_text for k in ("camera", "dahua", "hikvision", "amcrest", "reolink", "ring", "wyze")):
        return "Security Camera", "📷"
    if any(k in all_text for k in ("playstation", "xbox", "nintendo", "switch", "steamdeck")):
        return "Gaming Console", "🎮"
    if any(k in all_text for k in ("appletv", "apple tv", "roku", "chromecast", "firetv", "bravia", "webos", "tizen", "smarttv", "smart tv", "shield", "kodi")):
        return "Smart TV / Media", "📺"
    if any(k in all_text for k in ("espressif", "tuya", "tasmota", "shelly", "sonoff", "hue", "philips lighting", "smart plug", "wemo", "zigbee", "matter")):
        return "Smart Home / IoT", "💡"
    if any(k in all_text for k in ("iphone", "ipad", "android", "pixel", "galaxy", "oneplus", "xiaomi")):
        return "Mobile / Tablet", "📱"
    if any(k in all_text for k in ("windows", "linux", "cachyos", "ubuntu", "fedora", "arch", "macos", "macbook", "desktop", "laptop", "pc")):
        return "Workstation / PC", "💻"
    if port_ids & {"22/tcp", "3389/tcp", "5900/tcp", "445/tcp"}:
        return "Workstation / PC", "💻"
    return "Network Device", "🔌"


# --- Active Service & TLS Probes ---------------------------------------------

def _tcp_probe(ip, port, payload, timeout=0.6):
    try:
        with socket.create_connection((ip, port), timeout=timeout) as s:
            if payload:
                s.sendall(payload)
            return s.recv(2048)
    except OSError:
        return b""


def probe_redis_unauth(ip, port=6379):
    return b"+PONG" in _tcp_probe(ip, port, b"PING\r\n")


def probe_docker_unauth(ip, port=2375):
    resp = _tcp_probe(ip, port, b"GET /version HTTP/1.1\r\nHost: target\r\n\r\n")
    return b"ApiVersion" in resp or b"docker" in resp.lower()


def probe_memcached_unauth(ip, port=11211):
    return b"STAT pid" in _tcp_probe(ip, port, b"stats\r\n")


def probe_elastic_unauth(ip, port=9200):
    resp = _tcp_probe(ip, port, b"GET / HTTP/1.1\r\nHost: target\r\n\r\n")
    return b"cluster_name" in resp and b"200 OK" in resp


def probe_ftp_anon(ip, port=21):
    try:
        with socket.create_connection((ip, port), timeout=0.7) as s:
            s.recv(1024)
            s.sendall(b"USER anonymous\r\n")
            s.recv(1024)
            s.sendall(b"PASS anonymous@net-audit\r\n")
            return b"230" in s.recv(1024)
    except OSError:
        return False


def probe_tls_cert(ip, port):
    """Inspect TLS certificate expiry on HTTPS/management ports."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((ip, port), timeout=0.8) as raw_sock:
            with ctx.wrap_socket(raw_sock, server_hostname=ip) as ssock:
                cert_der = ssock.getpeercert(binary_form=True)
                cert_dict = ssock.getpeercert()
                if not cert_dict and cert_der:
                    # CERT_NONE returns empty dict; decode via openssl if available
                    res = subprocess.run(
                        ["openssl", "x509", "-inform", "DER", "-noout", "-enddate"],
                        input=cert_der, capture_output=True, timeout=1.0,
                    )
                    if res.returncode == 0:
                        m = re.search(r"notAfter=(.+)", res.stdout.decode(errors="ignore"))
                        if m:
                            exp = datetime.datetime.strptime(m.group(1).strip(), "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
                            days_left = (exp - datetime.datetime.now(datetime.timezone.utc)).days
                            return days_left
    except Exception:
        pass
    return None


def evaluate_risks(ip, ports, is_gateway):
    risks = []
    port_ids = {p["port"] if isinstance(p, dict) else p for p in ports}

    if "23/tcp" in port_ids or "2323/tcp" in port_ids:
        risks.append({
            "severity": "CRITICAL",
            "title": "Telnet (port 23/2323) active — unencrypted plaintext remote shell",
            "remediation": "Disable Telnet and migrate to SSH (port 22). On IoT hardware, disable Telnet in device settings.",
        })

    if "2375/tcp" in port_ids or "2376/tcp" in port_ids:
        p = 2375 if "2375/tcp" in port_ids else 2376
        if probe_docker_unauth(ip, p):
            risks.append({
                "severity": "CRITICAL",
                "title": f"Unauthenticated Docker Engine API exposed on port {p} (root RCE risk)",
                "remediation": "Bind dockerd strictly to unix:///var/run/docker.sock or 127.0.0.1, or enforce mutual TLS (--tlsverify).",
            })

    if "6379/tcp" in port_ids:
        if probe_redis_unauth(ip, 6379):
            risks.append({
                "severity": "CRITICAL",
                "title": "Redis (6379) accepts unauthenticated commands (PING -> +PONG)",
                "remediation": "Set requirepass in redis.conf and restrict bind to 127.0.0.1.",
            })
        else:
            risks.append({
                "severity": "HIGH",
                "title": "Redis server (6379) reachable on LAN",
                "remediation": "Confirm authentication is enabled and firewall port 6379 to authorized hosts only.",
            })

    if "11211/tcp" in port_ids:
        unauth = probe_memcached_unauth(ip, 11211)
        risks.append({
            "severity": "CRITICAL" if unauth else "HIGH",
            "title": "Memcached (11211) exposed unauthenticated on LAN" if unauth else "Memcached (11211) exposed on LAN",
            "remediation": "Bind Memcached to 127.0.0.1 (-l 127.0.0.1) and disable UDP (-U 0).",
        })

    if "9200/tcp" in port_ids:
        unauth = probe_elastic_unauth(ip, 9200)
        risks.append({
            "severity": "CRITICAL" if unauth else "HIGH",
            "title": "Elasticsearch (9200) API accessible without authentication" if unauth else "Elasticsearch (9200) exposed on LAN",
            "remediation": "Enable xpack.security.enabled: true with TLS and strong credentials.",
        })

    if "554/tcp" in port_ids:
        risks.append({
            "severity": "HIGH",
            "title": "RTSP video stream (554) accessible on LAN",
            "remediation": "Isolate IP cameras on a dedicated VLAN and enforce RTSP authentication.",
        })

    if "21/tcp" in port_ids:
        if probe_ftp_anon(ip, 21):
            risks.append({
                "severity": "HIGH",
                "title": "FTP (21) allows anonymous login without credentials",
                "remediation": "Disable anonymous_enable in FTP config and migrate to SFTP (SSH port 22).",
            })
        else:
            risks.append({
                "severity": "MEDIUM",
                "title": "Plaintext FTP (21) active — credentials sent unencrypted",
                "remediation": "Replace FTP with SFTP or FTPS.",
            })

    for port_key, label, rem in (
        ("27017/tcp", "MongoDB (27017) exposed on LAN", "Enable security.authorization and bind mongod to 127.0.0.1."),
        ("3306/tcp", "MySQL/MariaDB (3306) exposed on LAN", "Set bind-address = 127.0.0.1 or restrict with host firewall."),
        ("5432/tcp", "PostgreSQL (5432) exposed on LAN", "Set listen_addresses = 'localhost' and enforce scram-sha-256 in pg_hba.conf."),
    ):
        if port_key in port_ids:
            risks.append({"severity": "HIGH", "title": label, "remediation": rem})

    for port_key, label, rem in (
        ("5900/tcp", "VNC Remote Desktop (5900) exposed", "Tunnel VNC over SSH (ssh -L 5901:localhost:5900) and require strong auth."),
        ("3389/tcp", "RDP Remote Desktop (3389) exposed", "Enable Network Level Authentication (NLA) and restrict via VPN/firewall."),
        ("1883/tcp", "Unencrypted MQTT broker (1883) exposed", "Enable Mosquitto authentication and migrate clients to MQTTS (8883)."),
    ):
        if port_key in port_ids:
            risks.append({"severity": "MEDIUM", "title": label, "remediation": rem})

    if "445/tcp" in port_ids or "139/tcp" in port_ids:
        risks.append({
            "severity": "MEDIUM",
            "title": "SMB File Sharing (445/139) active on LAN",
            "remediation": "Disable SMBv1, enforce SMB signing/encryption, and disable guest shares.",
        })

    if port_ids & {"8006/tcp", "9443/tcp", "9090/tcp"}:
        risks.append({
            "severity": "LOW",
            "title": "Administrative web console exposed on LAN",
            "remediation": "Protect admin portals with MFA and restrict management VLAN access.",
        })

    if "80/tcp" in port_ids and "443/tcp" not in port_ids:
        risks.append({
            "severity": "LOW",
            "title": "Unencrypted HTTP (80) without HTTPS",
            "remediation": "Enable TLS/HTTPS and redirect plain HTTP traffic to HTTPS.",
        })

    if is_gateway and ("1900/udp" in port_ids or "5000/tcp" in port_ids):
        risks.append({
            "severity": "MEDIUM",
            "title": "Gateway UPnP service active (automatic WAN port-forwarding risk)",
            "remediation": "Disable UPnP in your router admin interface.",
        })

    # Active TLS certificate expiry inspection on HTTPS ports
    for tls_port in (443, 8443, 8006, 9443):
        if f"{tls_port}/tcp" in port_ids:
            days_left = probe_tls_cert(ip, tls_port)
            if days_left is not None and days_left < 0:
                risks.append({
                    "severity": "MEDIUM",
                    "title": f"Expired TLS certificate on port {tls_port} (expired {-days_left} day(s) ago)",
                    "remediation": f"Renew and reload the TLS certificate serving port {tls_port}.",
                })
            elif days_left is not None and days_left <= 14:
                risks.append({
                    "severity": "LOW",
                    "title": f"TLS certificate on port {tls_port} expires soon ({days_left} day(s) left)",
                    "remediation": f"Schedule renewal for the TLS certificate on port {tls_port}.",
                })

    return risks


def compute_security_score(inventory):
    """Compute 0-100 LAN security score and A-F letter grade."""
    penalties = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 5, "LOW": 2}
    score = 100
    for h in inventory:
        for r in h.get("risks", []):
            score -= penalties.get(r["severity"], 0)
        if h.get("cves"):
            score -= min(20, 10 * len(h["cves"]))
    score = max(0, min(100, score))
    if score >= 90:
        grade = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 55:
        grade = "D"
    else:
        grade = "F"
    return score, grade


def parse_nmap_xml(xml_file, hosts_list):
    results = {}
    if not xml_file or not os.path.isfile(xml_file):
        return results
    hosts_set = set(hosts_list)
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        for host in root.findall("host"):
            ip = None
            mac = "-"
            nmap_vendor = "Unknown"
            for addr in host.findall("address"):
                if addr.get("addrtype") == "ipv4":
                    ip = addr.get("addr")
                elif addr.get("addrtype") == "mac":
                    mac = addr.get("addr", "-").lower()
                    nmap_vendor = addr.get("vendor", "Unknown")
            if not ip or ip not in hosts_set:
                continue
            name = "-"
            hn = host.find(".//hostname")
            if hn is not None and hn.get("name"):
                name = hn.get("name").removesuffix(".local")
            os_match = "Unknown"
            osm = host.find(".//osmatch")
            if osm is not None and osm.get("name"):
                os_match = osm.get("name")
            ports = []
            for p in host.findall(".//port"):
                st = p.find("state")
                if st is not None and st.get("state") == "open":
                    portid = p.get("portid")
                    proto = p.get("protocol")
                    svc = p.find("service")
                    ports.append({
                        "port": f"{portid}/{proto}",
                        "service": svc.get("name", "unknown") if svc is not None else "unknown",
                        "product": svc.get("product", "") if svc is not None else "",
                        "version": svc.get("version", "") if svc is not None else "",
                    })
            results[ip] = {
                "ip": ip, "mac": mac, "nmap_vendor": nmap_vendor,
                "nmap_name": name, "os": os_match, "ports": ports,
            }
    except Exception:
        pass
    return results


def fallback_port_scan(ip, scan_mode):
    if scan_mode == "quick":
        probe_ports = [21, 22, 23, 53, 80, 139, 443, 445, 3389, 8080]
    elif scan_mode == "full":
        probe_ports = sorted(COMMON_PORT_NAMES.keys())
    else:
        probe_ports = [
            21, 22, 23, 53, 80, 135, 139, 443, 445, 554, 1883, 2375,
            3306, 3389, 5000, 5357, 5432, 5900, 6379, 8000, 8006, 8080,
            8443, 8888, 9000, 9200, 9443, 11211, 27017,
        ]

    def _check(port):
        try:
            with socket.create_connection((ip, port), timeout=0.25):
                return {
                    "port": f"{port}/tcp",
                    "service": COMMON_PORT_NAMES.get(port, "open"),
                    "product": "", "version": "",
                }
        except OSError:
            return None

    open_ports = []
    with ThreadPoolExecutor(max_workers=min(16, len(probe_ports))) as ex:
        for res in ex.map(_check, probe_ports):
            if res:
                open_ports.append(res)
    return open_ports


def compute_diff(current_hosts, history_file):
    """MAC-aware network diff (detects new devices, offline, DHCP IP changes, port changes)."""
    diff = {
        "has_diff": False,
        "prev_date": "",
        "new_hosts": [],
        "removed_hosts": [],
        "ip_changed": [],
        "opened_ports": [],
        "closed_ports": [],
    }
    if not os.path.isfile(history_file):
        return diff

    def _key(h):
        mac = (h.get("mac") or "").lower()
        if re.match(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$", mac):
            return f"mac:{mac}"
        return f"ip:{h['ip']}"

    try:
        with open(history_file, "r", encoding="utf-8") as f:
            prev = json.load(f)
        diff["prev_date"] = prev.get("scan_date", "Previous Audit")
        prev_map = {_key(h): h for h in prev.get("hosts", [])}
        curr_map = {_key(h): h for h in current_hosts}

        for k, ch in curr_map.items():
            if k not in prev_map:
                diff["new_hosts"].append({
                    "ip": ch["ip"], "name": ch["name"], "vendor": ch["vendor"], "category": ch["category"],
                })
                ch["is_new"] = True
            else:
                ph = prev_map[k]
                if ph["ip"] != ch["ip"]:
                    diff["ip_changed"].append({
                        "name": ch["name"], "mac": ch["mac"], "old_ip": ph["ip"], "new_ip": ch["ip"],
                    })
                curr_p = {p["port"] if isinstance(p, dict) else p for p in ch["ports"]}
                prev_p = {p["port"] if isinstance(p, dict) else p for p in ph["ports"]}
                for op in sorted(curr_p - prev_p):
                    diff["opened_ports"].append({"ip": ch["ip"], "name": ch["name"], "port": op})
                for cp in sorted(prev_p - curr_p):
                    diff["closed_ports"].append({"ip": ch["ip"], "name": ch["name"], "port": cp})

        for k, ph in prev_map.items():
            if k not in curr_map:
                diff["removed_hosts"].append({
                    "ip": ph["ip"], "name": ph["name"], "vendor": ph.get("vendor", "Unknown"),
                })

        if any(diff[x] for x in ("new_hosts", "removed_hosts", "ip_changed", "opened_ports", "closed_ports")):
            diff["has_diff"] = True
    except Exception:
        pass
    return diff


# --- XSS-Safe HTML Report Generator -----------------------------------------

def _e(val):
    return html.escape(str(val if val is not None else ""), quote=True)


def generate_html_report(data, output_path):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    diff = data["diff"]
    diff_html = ""
    if diff.get("has_diff"):
        items = []
        for h in diff.get("new_hosts", []):
            items.append(f"<li><span class='badge-pill badge-danger'>NEW DEVICE</span> <strong>{_e(h['ip'])}</strong> ({_e(h['name'])} · {_e(h['vendor'])} · {_e(h['category'])})</li>")
        for c in diff.get("ip_changed", []):
            items.append(f"<li><span class='badge-pill badge-info'>IP CHANGED</span> <strong>{_e(c['name'])}</strong> (<code>{_e(c['mac'])}</code>): <code>{_e(c['old_ip'])}</code> &rarr; <code>{_e(c['new_ip'])}</code></li>")
        for p in diff.get("opened_ports", []):
            items.append(f"<li><span class='badge-pill badge-warning'>NEW PORT</span> <strong>{_e(p['ip'])}</strong> ({_e(p['name'])}): Port <code>{_e(p['port'])}</code> opened</li>")
        for p in diff.get("closed_ports", []):
            items.append(f"<li><span class='badge-pill badge-clean'>CLOSED PORT</span> <strong>{_e(p['ip'])}</strong> ({_e(p['name'])}): Port <code>{_e(p['port'])}</code> closed</li>")
        for h in diff.get("removed_hosts", []):
            items.append(f"<li><span class='badge-pill badge-neutral'>OFFLINE</span> <strong>{_e(h['ip'])}</strong> ({_e(h['name'])} · {_e(h['vendor'])})</li>")
        diff_html = f"""
        <div class="diff-card">
            <div class="diff-header"><h3>🚨 Network Changes Since Previous Audit ({_e(diff.get('prev_date'))})</h3></div>
            <ul class="diff-list">{''.join(items)}</ul>
        </div>"""

    cards_html = []
    for h in data["hosts"]:
        risk_class, risk_label = "status-clean", "CLEAN"
        if any(r["severity"] == "CRITICAL" for r in h["risks"]):
            risk_class, risk_label = "status-critical", "CRITICAL RISK"
        elif any(r["severity"] == "HIGH" for r in h["risks"]):
            risk_class, risk_label = "status-high", "HIGH RISK"
        elif any(r["severity"] == "MEDIUM" for r in h["risks"]):
            risk_class, risk_label = "status-warning", "WARNING"
        elif any(r["severity"] == "LOW" for r in h["risks"]):
            risk_class, risk_label = "status-info", "INFO / LOW"

        new_badge = "<span class='badge-pill badge-danger'>NEW</span>" if h.get("is_new") else ""
        ports_badges = (
            "".join(f"<span class='port-pill'>{_e(p['port'])} {_e(p['service'])}</span>" for p in h["ports"])
            if h["ports"] else "<span class='text-muted'>None</span>"
        )

        risks_detail = ""
        if h["risks"]:
            r_items = []
            for r in h["risks"]:
                sev = r["severity"]
                cls = {"CRITICAL": "sev-crit", "HIGH": "sev-high", "MEDIUM": "sev-med"}.get(sev, "sev-low")
                r_items.append(f"""
                <div class="risk-item">
                    <span class="badge-pill {cls}">{_e(sev)}</span>
                    <div class="risk-content">
                        <div class="risk-title">{_e(r['title'])}</div>
                        <div class="risk-remediation"><strong>Remediation:</strong> {_e(r['remediation'])}</div>
                    </div>
                </div>""")
            risks_detail = f"<div class='risk-container'>{''.join(r_items)}</div>"

        cve_detail = ""
        if h.get("cves"):
            cve_detail = f"""
            <div class="cve-container">
                <div class="cve-title">🛡️ Automated CVE &amp; Script Findings:</div>
                <pre class="cve-code"><code>{_e(chr(10).join(h['cves']))}</code></pre>
            </div>"""

        if not risks_detail and not cve_detail:
            risks_detail = "<div class='text-muted'>No exposed risky services or automated CVEs detected on this host.</div>"

        ip_safe = _e(h["ip"])
        ip_id = re.sub(r"[^0-9A-Za-z_-]", "-", h["ip"])
        ports_search = " ".join(p["port"] for p in h["ports"])
        search_blob = _e(f"{h['ip']} {h['name']} {h['vendor']} {h['mac']} {h['os']} {ports_search}")

        cards_html.append(f"""
        <div class="host-card" data-category="{_e(h['category'])}" data-status="{_e(risk_label)}" data-search="{search_blob}">
            <div class="host-header" data-target="details-{ip_id}">
                <div class="host-title">
                    <span class="device-icon">{_e(h['icon'])}</span>
                    <div>
                        <div class="host-name">{_e(h['name'])} {new_badge}</div>
                        <div class="host-ip">{ip_safe} <button class="copy-btn" data-copy="{ip_safe}">copy</button></div>
                    </div>
                </div>
                <div class="host-meta">
                    <span class="category-pill">{_e(h['category'])}</span>
                    <span class="badge-status {risk_class}">{_e(risk_label)}</span>
                </div>
            </div>
            <div class="host-summary">
                <div class="summary-col"><strong>Vendor:</strong> {_e(h['vendor'])}</div>
                <div class="summary-col"><strong>MAC:</strong> <code>{_e(h['mac'])}</code></div>
                <div class="summary-col"><strong>OS:</strong> {_e(h['os'])}</div>
                <div class="summary-col"><strong>Ports:</strong> {ports_badges}</div>
            </div>
            <div id="details-{ip_id}" class="host-details">
                {risks_detail}
                {cve_detail}
            </div>
        </div>""")

    score = data["metrics"]["security_score"]
    grade = data["metrics"]["security_grade"]
    score_cls = "val-clean" if score >= 80 else ("val-warning" if score >= 60 else "val-danger")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Network Security Audit Report - {_e(data['target_range'])}</title>
    <style>
        :root {{
            --bg: #0b0f19; --surface: #111827; --surface-card: #172033;
            --border: #243049; --text: #f1f5f9; --text-muted: #94a3b8;
            --cyan: #38bdf8; --indigo: #6366f1; --green: #10b981;
            --yellow: #f59e0b; --orange: #f97316; --red: #ef4444;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.5; padding: 24px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        header {{ background: linear-gradient(135deg, rgba(30,41,59,0.85), rgba(15,23,42,0.95)); border: 1px solid var(--border); border-radius: 16px; padding: 26px; margin-bottom: 22px; }}
        .header-top {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
        .header-actions {{ display: flex; gap: 8px; flex-wrap: wrap; }}
        h1 {{ font-size: 24px; font-weight: 700; color: #fff; }}
        .header-meta {{ display: flex; gap: 18px; margin-top: 12px; flex-wrap: wrap; font-size: 13px; color: var(--text-muted); }}
        .header-meta span strong {{ color: var(--cyan); }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 22px; }}
        .stat-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 18px; }}
        .stat-title {{ font-size: 12px; font-weight: 600; text-transform: uppercase; color: var(--text-muted); letter-spacing: 0.5px; }}
        .stat-val {{ font-size: 28px; font-weight: 800; margin-top: 4px; }}
        .val-total {{ color: var(--cyan); }} .val-danger {{ color: var(--red); }} .val-warning {{ color: var(--yellow); }} .val-clean {{ color: var(--green); }}
        .diff-card {{ background: rgba(239,68,68,0.08); border: 1px solid rgba(239,68,68,0.3); border-radius: 12px; padding: 18px; margin-bottom: 22px; }}
        .diff-header h3 {{ font-size: 15px; color: #fca5a5; margin-bottom: 10px; }}
        .diff-list {{ list-style: none; display: flex; flex-direction: column; gap: 7px; font-size: 13px; }}
        .controls {{ display: flex; gap: 12px; margin-bottom: 18px; flex-wrap: wrap; align-items: center; }}
        .search-box {{ flex: 1; min-width: 240px; background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 10px 14px; color: #fff; font-size: 14px; outline: none; }}
        .search-box:focus {{ border-color: var(--cyan); }}
        .filter-tabs {{ display: flex; gap: 8px; flex-wrap: wrap; }}
        .filter-tab {{ background: var(--surface); border: 1px solid var(--border); color: var(--text-muted); border-radius: 8px; padding: 8px 12px; font-size: 13px; font-weight: 600; cursor: pointer; }}
        .filter-tab:hover, .filter-tab.active {{ background: var(--indigo); color: #fff; border-color: var(--indigo); }}
        .host-list {{ display: flex; flex-direction: column; gap: 12px; }}
        .host-card {{ background: var(--surface-card); border: 1px solid var(--border); border-radius: 12px; overflow: hidden; }}
        .host-card:hover {{ border-color: rgba(56,189,248,0.45); }}
        .host-header {{ padding: 14px 18px; display: flex; justify-content: space-between; align-items: center; cursor: pointer; border-bottom: 1px solid rgba(255,255,255,0.05); flex-wrap: wrap; gap: 10px; }}
        .host-title {{ display: flex; align-items: center; gap: 12px; }}
        .device-icon {{ font-size: 22px; }}
        .host-name {{ font-size: 15px; font-weight: 700; color: #fff; display: flex; align-items: center; gap: 8px; }}
        .host-ip {{ font-size: 13px; color: var(--cyan); font-family: monospace; display: flex; align-items: center; gap: 6px; }}
        .copy-btn {{ background: rgba(255,255,255,0.1); border: none; color: var(--text-muted); border-radius: 4px; padding: 2px 6px; font-size: 10px; cursor: pointer; }}
        .copy-btn:hover {{ background: var(--cyan); color: #000; }}
        .host-meta {{ display: flex; align-items: center; gap: 8px; }}
        .category-pill {{ background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; padding: 3px 9px; font-size: 12px; color: var(--text-muted); }}
        .badge-status {{ font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 6px; text-transform: uppercase; }}
        .status-critical {{ background: rgba(239,68,68,0.2); color: #f87171; border: 1px solid #ef4444; }}
        .status-high {{ background: rgba(249,115,22,0.2); color: #fb923c; border: 1px solid #f97316; }}
        .status-warning {{ background: rgba(245,158,11,0.2); color: #fbbf24; border: 1px solid #f59e0b; }}
        .status-info {{ background: rgba(56,189,248,0.2); color: #38bdf8; border: 1px solid #0284c7; }}
        .status-clean {{ background: rgba(16,185,129,0.2); color: #34d399; border: 1px solid #10b981; }}
        .badge-pill {{ font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 4px; text-transform: uppercase; }}
        .badge-danger {{ background: #ef4444; color: #fff; }} .badge-warning {{ background: #f59e0b; color: #000; }}
        .badge-info {{ background: #38bdf8; color: #000; }} .badge-clean {{ background: #10b981; color: #000; }} .badge-neutral {{ background: #475569; color: #fff; }}
        .host-summary {{ padding: 10px 18px; background: rgba(0,0,0,0.18); display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; font-size: 13px; }}
        .summary-col, .text-muted {{ color: var(--text-muted); }}
        .summary-col strong {{ color: var(--text); }}
        .port-pill {{ background: rgba(99,102,241,0.16); color: #a5b4fc; border: 1px solid rgba(99,102,241,0.3); border-radius: 4px; padding: 2px 6px; font-size: 11px; margin-right: 4px; display: inline-block; margin-top: 2px; }}
        .host-details {{ display: none; padding: 18px; border-top: 1px solid var(--border); }}
        .risk-container {{ display: flex; flex-direction: column; gap: 10px; }}
        .risk-item {{ background: rgba(15,23,42,0.65); border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px; display: flex; gap: 12px; align-items: flex-start; }}
        .sev-crit {{ background: #ef4444; color: #fff; }} .sev-high {{ background: #f97316; color: #fff; }} .sev-med {{ background: #f59e0b; color: #000; }} .sev-low {{ background: #38bdf8; color: #000; }}
        .risk-content {{ flex: 1; }} .risk-title {{ font-size: 14px; font-weight: 700; color: #fff; margin-bottom: 3px; }} .risk-remediation {{ font-size: 13px; color: #cbd5e1; }}
        .cve-container {{ margin-top: 14px; }} .cve-title {{ font-size: 13px; font-weight: 700; color: var(--cyan); margin-bottom: 6px; }}
        .cve-code {{ background: #000; color: #38bdf8; padding: 12px; border-radius: 8px; font-size: 12px; overflow-x: auto; border: 1px solid rgba(56,189,248,0.2); }}
        footer {{ margin-top: 32px; text-align: center; font-size: 12px; color: var(--text-muted); }}
        @media print {{ body {{ background: #fff; color: #000; }} .controls, .copy-btn, .header-actions {{ display: none; }} .host-details {{ display: block !important; }} }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="header-top">
                <h1>🛡️ Network Security Audit &amp; Device Inventory</h1>
                <div class="header-actions">
                    <button class="filter-tab" id="toggleAllBtn">Expand All</button>
                    <button class="filter-tab" onclick="window.print()">🖨️ Print / PDF</button>
                </div>
            </div>
            <div class="header-meta">
                <span>Target: <strong>{_e(data['target_range'])}</strong></span>
                <span>Interface: <strong>{_e(data['target_iface'])}</strong></span>
                <span>Gateway: <strong>{_e(data['gateway_ip'])}</strong></span>
                <span>Auditor: <strong>{_e(data['local_ip'])}</strong></span>
                <span>Date: <strong>{_e(data['scan_date'])}</strong></span>
                <span>Duration: <strong>{_e(data['duration'])}s</strong></span>
                <span>Mode: <strong>{_e(data['scan_mode'].upper())}</strong></span>
            </div>
        </header>

        <div class="stats-grid">
            <div class="stat-card"><div class="stat-title">Security Score</div><div class="stat-val {score_cls}">{score}/100 ({_e(grade)})</div></div>
            <div class="stat-card"><div class="stat-title">Total Devices</div><div class="stat-val val-total">{data['metrics']['total_devices']}</div></div>
            <div class="stat-card"><div class="stat-title">High / Critical</div><div class="stat-val val-danger">{data['metrics']['high_risks']}</div></div>
            <div class="stat-card"><div class="stat-title">Warnings / Info</div><div class="stat-val val-warning">{data['metrics']['warnings']}</div></div>
            <div class="stat-card"><div class="stat-title">Clean Devices</div><div class="stat-val val-clean">{data['metrics']['clean']}</div></div>
        </div>

        {diff_html}

        <div class="controls">
            <input type="text" id="searchBox" class="search-box" placeholder="🔍 Search IP, Device Name, Vendor, MAC, OS, or Port...">
            <div class="filter-tabs">
                <button class="filter-tab active" data-filter="ALL">All ({data['metrics']['total_devices']})</button>
                <button class="filter-tab" data-filter="RISK">⚠️ Risks ({data['metrics']['high_risks'] + data['metrics']['warnings']})</button>
                <button class="filter-tab" data-filter="Gateway / Router">🌐 Routers</button>
                <button class="filter-tab" data-filter="Workstation / PC">💻 PCs</button>
                <button class="filter-tab" data-filter="Mobile / Tablet">📱 Mobile</button>
                <button class="filter-tab" data-filter="Smart Home / IoT">💡 IoT</button>
                <button class="filter-tab" data-filter="Server / NAS">🗄️ Servers</button>
            </div>
        </div>

        <div class="host-list" id="hostList">{''.join(cards_html)}</div>

        <footer>Generated by ShadowHarvy Network Audit Tool v3.0.0 on {_e(data['scan_date'])}</footer>
    </div>

    <script>
        let currentFilter = 'ALL';
        let expandedAll = false;

        document.querySelectorAll('.host-header').forEach(hdr => {{
            hdr.addEventListener('click', () => {{
                const el = document.getElementById(hdr.getAttribute('data-target'));
                if (el) el.style.display = (el.style.display === 'block') ? 'none' : 'block';
            }});
        }});

        document.querySelectorAll('.copy-btn').forEach(btn => {{
            btn.addEventListener('click', e => {{
                e.stopPropagation();
                const txt = btn.getAttribute('data-copy');
                if (navigator.clipboard) navigator.clipboard.writeText(txt);
                const old = btn.textContent;
                btn.textContent = 'copied!';
                setTimeout(() => btn.textContent = old, 900);
            }});
        }});

        document.getElementById('toggleAllBtn').addEventListener('click', function() {{
            expandedAll = !expandedAll;
            document.querySelectorAll('.host-details').forEach(el => el.style.display = expandedAll ? 'block' : 'none');
            this.textContent = expandedAll ? 'Collapse All' : 'Expand All';
        }});

        function filterCards() {{
            const q = document.getElementById('searchBox').value.toLowerCase();
            document.querySelectorAll('.host-card').forEach(c => {{
                const search = (c.getAttribute('data-search') || '').toLowerCase();
                const cat = c.getAttribute('data-category');
                const status = c.getAttribute('data-status') || '';
                let matchCat = (currentFilter === 'ALL');
                if (currentFilter === 'RISK') matchCat = (status !== 'CLEAN');
                else if (currentFilter !== 'ALL') matchCat = (cat === currentFilter);
                c.style.display = (matchCat && (!q || search.includes(q))) ? 'block' : 'none';
            }});
        }}

        document.getElementById('searchBox').addEventListener('input', filterCards);
        document.querySelectorAll('.filter-tabs .filter-tab').forEach(btn => {{
            btn.addEventListener('click', () => {{
                currentFilter = btn.getAttribute('data-filter');
                document.querySelectorAll('.filter-tabs .filter-tab').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                filterCards();
            }});
        }});
    </script>
</body>
</html>"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_doc)


def generate_markdown_report(data, output_path):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    lines = [
        "# Network Security Audit Report",
        f"**Audit Date:** {data['scan_date']}  ",
        f"**Target Subnet:** `{data['target_range']}` | **Interface:** `{data['target_iface']}`  ",
        f"**Default Gateway:** `{data['gateway_ip']}` | **Auditor Host:** `{data['local_ip']}`  ",
        f"**Scan Duration:** {data['duration']}s | **Mode:** `{data['scan_mode'].upper()}`\n",
        "---\n",
        "## 📊 Executive Summary\n",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| **Security Score** | **{data['metrics']['security_score']}/100 (Grade {data['metrics']['security_grade']})** |",
        f"| **Total Devices Detected** | **{data['metrics']['total_devices']}** |",
        f"| **High / Critical Risk Devices** | **{data['metrics']['high_risks']}** |",
        f"| **Warning / Info Devices** | **{data['metrics']['warnings']}** |",
        f"| **Clean Devices** | **{data['metrics']['clean']}** |",
        "\n---\n",
    ]

    diff = data["diff"]
    if diff.get("has_diff"):
        lines.append(f"### 🚨 Network Changes Since Previous Audit ({diff.get('prev_date')})\n")
        for h in diff.get("new_hosts", []):
            lines.append(f"- 🆕 **New Device:** `{h['ip']}` ({h['name']} · {h['vendor']} · {h['category']})")
        for c in diff.get("ip_changed", []):
            lines.append(f"- 🔀 **IP Changed:** **{c['name']}** (`{c['mac']}`): `{c['old_ip']}` → `{c['new_ip']}`")
        for p in diff.get("opened_ports", []):
            lines.append(f"- 🔓 **Opened Port:** `{p['ip']}` ({p['name']}) → `{p['port']}`")
        for p in diff.get("closed_ports", []):
            lines.append(f"- 🔒 **Closed Port:** `{p['ip']}` ({p['name']}) → `{p['port']}`")
        for h in diff.get("removed_hosts", []):
            lines.append(f"- 📴 **Offline:** `{h['ip']}` ({h['name']} · {h['vendor']})")
        lines.append("\n---\n")

    lines.extend([
        "## 🖥️ Device Inventory\n",
        "| IP Address | Device Name | Category | Manufacturer | Detected OS | Open Ports | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for h in data["hosts"]:
        st = {
            "Critical": "🔴 Critical", "High Risk": "🟠 High Risk",
            "Warning": "🟡 Warning", "Info": "🔵 Info",
        }.get(h["status"], "🟢 Clean")
        ports_str = ", ".join(p["port"] for p in h["ports"]) if h["ports"] else "None"
        new_tag = " `[NEW]`" if h.get("is_new") else ""
        lines.append(f"| `{h['ip']}` | **{h['name']}**{new_tag} | {h['icon']} {h['category']} | {h['vendor']} | {h['os']} | `{ports_str}` | {st} |")

    lines.append("\n---\n## ⚠️ Detailed Security Findings & Remediation\n")
    has_findings = False
    for h in data["hosts"]:
        if h["risks"] or h.get("cves"):
            has_findings = True
            lines.append(f"### Device: `{h['ip']}` ({h['name']})")
            lines.append(f"- **Category:** {h['icon']} {h['category']} | **Vendor:** {h['vendor']} | **MAC:** `{h['mac']}`")
            lines.append(f"- **OS:** {h['os']} | **Ports:** `{', '.join(p['port'] for p in h['ports']) or 'None'}`\n")
            for r in h["risks"]:
                lines.append(f"- ⚠️ **[{r['severity']}] {r['title']}**")
                lines.append(f"  - *Remediation:* {r['remediation']}")
            if h.get("cves"):
                lines.append("\n```text")
                lines.extend(h["cves"][:20])
                lines.append("```")
            lines.append("")

    if not has_findings:
        lines.append("🎉 **No critical vulnerabilities or exposed risky management services were discovered.**\n")

    lines.append(f"---\n*Generated by ShadowHarvy Network Audit Tool v3.0.0 on {data['scan_date']}*")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    if len(sys.argv) < 2:
        sys.exit(1)
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        cfg = json.load(f)

    target_range = cfg["target_range"]
    target_iface = cfg["target_iface"]
    local_ip = cfg["local_ip"]
    gateway_ip = cfg["gateway_ip"]
    scan_mode = cfg.get("scan_mode", "standard")
    threads = int(cfg.get("threads", 16))
    exclude_ips = set(cfg.get("exclude_ips", []))
    reports_dir = cfg.get("reports_dir", "")
    temp_dir = cfg.get("temp_dir", "")
    action = cfg.get("action", "")

    if action == "probe_multicast":
        probed = probe_ssdp() | probe_mdns()
        with open(cfg["probe_output"], "w", encoding="utf-8") as f:
            for ip in sorted(probed):
                f.write(f"{ip}\n")
        return

    if action == "list_stage2":
        with open(cfg["hosts_file"], "r", encoding="utf-8") as f:
            hosts = [l.strip() for l in f if l.strip() and l.strip() not in exclude_ips]
        hosts.sort(key=lambda x: [int(p) for p in x.split(".")])
        neigh = get_neigh_table(target_iface)
        total = len(hosts)
        print("\033[1;37m  Stage 2 Live Devices (IP, Hardware MAC & Network Role):\033[0m")
        print("  \033[0;90m─────────────────────────────────────────────────────────────────────────────────────────────\033[0m")
        for idx, ip in enumerate(hosts, 1):
            mac = neigh.get(ip, "Local Device" if ip == local_ip else "-")
            vendor = lookup_vendor(mac, ip, local_ip)
            role = "\033[1;32mDefault Gateway\033[0m" if ip == gateway_ip else ("\033[1;35mLocal Auditor Host\033[0m" if ip == local_ip else "\033[0;36mNetwork Device\033[0m")
            v_short = (vendor[:22] + "..") if len(vendor) > 24 else vendor
            print(f"  \033[0;34m[{idx:>2}/{total}]\033[0m \033[1m{ip:<15}\033[0m │ MAC: \033[0;33m{mac:<17}\033[0m │ \033[1;37m{v_short:<24}\033[0m │ [{role}]")
        print("  \033[0;90m─────────────────────────────────────────────────────────────────────────────────────────────\033[0m\n")
        return

    if action == "process_stage3":
        with open(cfg["hosts_file"], "r", encoding="utf-8") as f:
            hosts = [l.strip() for l in f if l.strip() and l.strip() not in exclude_ips]
        nmap_data = parse_nmap_xml(cfg.get("nmap_xml", ""), hosts)
        neigh = get_neigh_table(target_iface)
        has_nmap = cfg.get("has_nmap", False)

        def worker(ip):
            is_gw = (ip == gateway_ip)
            nd = nmap_data.get(ip, {})
            mac = nd.get("mac", "-")
            if mac in ("-", "Unknown"):
                mac = neigh.get(ip, "Local Device" if ip == local_ip else "-")
            vendor = lookup_vendor(mac, ip, local_ip)
            if vendor == "Unknown Manufacturer" and nd.get("nmap_vendor") not in (None, "", "Unknown"):
                vendor = nd["nmap_vendor"]
            name = resolve_name(ip, local_ip)
            if (name == "-" or "Device" in name) and nd.get("nmap_name") not in (None, "", "-"):
                name = nd["nmap_name"]
            if name == "-":
                name = f"{vendor} Device" if vendor not in ("Unknown Manufacturer", "Private / Randomized MAC") else f"Device-{ip}"

            os_det = nd.get("os", "Unknown")
            if not os_det or os_det == "Unknown":
                if ip == local_ip:
                    try:
                        for l in open("/etc/os-release", encoding="utf-8"):
                            if l.startswith("PRETTY_NAME="):
                                os_det = l.split("=", 1)[1].strip().strip('"')
                                break
                    except OSError:
                        pass
                if not os_det or os_det == "Unknown":
                    try:
                        r = subprocess.run(["ping", "-c", "1", "-W", "1", ip], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=0.6)
                        m = re.search(r"ttl=(\d+)", r.stdout, re.IGNORECASE)
                        if m:
                            ttl = int(m.group(1))
                            os_det = f"Linux / Apple / Android (TTL ~{ttl})" if ttl <= 64 else (f"Windows (TTL ~{ttl})" if ttl <= 128 else f"Network Appliance (TTL ~{ttl})")
                    except Exception:
                        pass

            ports = nd.get("ports", [])
            if not ports and not has_nmap:
                ports = fallback_port_scan(ip, scan_mode)
            category, icon = classify_device(ip, name, vendor, mac, os_det, ports, is_gw)
            return {
                "ip": ip, "name": name, "vendor": vendor, "mac": mac,
                "category": category, "icon": icon, "os": os_det, "ports": ports,
                "risks": [], "cves": [], "status": "Clean", "is_new": False,
            }

        inventory = []
        with ThreadPoolExecutor(max_workers=min(threads, max(1, len(hosts)))) as ex:
            for res in ex.map(worker, hosts):
                if res:
                    inventory.append(res)
        inventory.sort(key=lambda x: [int(p) for p in x["ip"].split(".")])

        print("\033[1;37m  Stage 3 Device Signatures & Open Ports Identified:\033[0m")
        print("  \033[0;90m─────────────────────────────────────────────────────────────────────────────────────────────\033[0m")
        for h in inventory:
            cat_d = f"{h['icon']} {h['category']}"
            cat_d = cat_d[:18] + ".." if len(cat_d) > 19 else cat_d
            name_d = (h["name"][:17] + "..") if len(h["name"]) > 19 else h["name"]
            os_d = (h["os"][:17] + "..") if len(h["os"]) > 19 else h["os"]
            plist = [p["port"] for p in h["ports"]]
            pdisp = ", ".join(plist) if plist else "\033[0;32mNone (Clean)\033[0m"
            if plist and len(pdisp) > 28:
                pdisp = pdisp[:26] + ".."
            print(f"  \033[0;32m•\033[0m \033[1m{h['ip']:<15}\033[0m │ \033[0;36m{cat_d:<19}\033[0m │ \033[1;37m{name_d:<18}\033[0m │ \033[0;90m{os_d:<18}\033[0m │ Ports: \033[1;33m{pdisp}\033[0m")
        print("  \033[0;90m─────────────────────────────────────────────────────────────────────────────────────────────\033[0m\n")

        with open(os.path.join(temp_dir, "stage3_inventory.json"), "w", encoding="utf-8") as f:
            json.dump(inventory, f)
        return

    if action == "audit_stage4":
        stage3_file = os.path.join(temp_dir, "stage3_inventory.json")
        if not os.path.isfile(stage3_file):
            return
        with open(stage3_file, "r", encoding="utf-8") as f:
            inventory = json.load(f)
        has_nmap = cfg.get("has_nmap", False)
        skip_vuln = cfg.get("skip_vuln", False)

        def audit_host(h):
            ip = h["ip"]
            ports = h["ports"]
            h["risks"] = evaluate_risks(ip, ports, ip == gateway_ip)
            cves = []
            if has_nmap and not skip_vuln and ports:
                out_f = os.path.join(temp_dir, f"vuln_{ip}.txt")
                port_nums = ",".join(p["port"].split("/")[0] for p in ports)
                try:
                    subprocess.run(
                        ["nmap", "-sV", "--version-light", "--script", "vuln and not (dos or brute)", "--script-timeout", "20s", "-p", port_nums, ip, "-oN", out_f],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45,
                    )
                    if os.path.isfile(out_f):
                        with open(out_f, "r", encoding="utf-8", errors="ignore") as vf:
                            for l in vf:
                                if any(k in l for k in ("VULNERABLE", "CVE-", "State: VULNERABLE")):
                                    cves.append(l.strip())
                except Exception:
                    pass
            h["cves"] = cves
            if any(r["severity"] == "CRITICAL" for r in h["risks"]):
                h["status"] = "Critical"
            elif any(r["severity"] == "HIGH" for r in h["risks"]):
                h["status"] = "High Risk"
            elif any(r["severity"] == "MEDIUM" for r in h["risks"]):
                h["status"] = "Warning"
            elif any(r["severity"] == "LOW" for r in h["risks"]):
                h["status"] = "Info"
            else:
                h["status"] = "Clean"
            return h

        # Parallelize Stage 4 across hosts!
        with ThreadPoolExecutor(max_workers=min(threads, max(1, len(inventory)))) as ex:
            inventory = list(ex.map(audit_host, inventory))

        for h in inventory:
            ip = h["ip"]
            ports = h["ports"]
            if ports:
                pstr = ",".join(p["port"] for p in ports)
                print(f"  \033[0;34m•\033[0m Audited \033[1m{ip}\033[0m ({h['name']} │ ports: \033[1;33m{pstr}\033[0m)")
                for r in h["risks"]:
                    bc = "\033[1;31m" if r["severity"] in ("CRITICAL", "HIGH") else "\033[1;33m"
                    print(f"    {bc}⚠️  [{r['severity']}]\033[0m {r['title']}")
                if h["cves"]:
                    print(f"    \033[1;31m⚠ Potential CVEs Flagged:\033[0m {h['cves'][0][:72]}")
                elif not h["risks"]:
                    print("    \033[0;32m✓ Clean — no high-profile vulnerabilities flagged.\033[0m")
            else:
                print(f"  \033[0;32m•\033[0m \033[1m{ip}\033[0m ({h['name']}) ── \033[0;32mClean (No open services exposed)\033[0m")
        print()

        with open(os.path.join(temp_dir, "stage4_inventory.json"), "w", encoding="utf-8") as f:
            json.dump(inventory, f)
        return

    if action == "finalize_stage5":
        stage4_file = os.path.join(temp_dir, "stage4_inventory.json")
        if not os.path.isfile(stage4_file):
            return
        with open(stage4_file, "r", encoding="utf-8") as f:
            inventory = json.load(f)

        history_file = os.path.join(reports_dir, ".network_audit_last.json")
        diff = compute_diff(inventory, history_file) if cfg.get("show_diff", True) else {
            "has_diff": False, "prev_date": "", "new_hosts": [], "removed_hosts": [],
            "ip_changed": [], "opened_ports": [], "closed_ports": [],
        }

        high_r = sum(1 for h in inventory if any(r["severity"] in ("CRITICAL", "HIGH") for r in h["risks"]))
        warn_r = sum(1 for h in inventory if any(r["severity"] in ("MEDIUM", "LOW") for r in h["risks"]) and not any(r["severity"] in ("CRITICAL", "HIGH") for r in h["risks"]))
        clean_r = len(inventory) - (high_r + warn_r)
        sec_score, sec_grade = compute_security_score(inventory)

        data = {
            "scan_date": cfg["scan_date"],
            "target_range": target_range,
            "target_iface": target_iface,
            "gateway_ip": gateway_ip,
            "local_ip": local_ip,
            "duration": cfg["duration"],
            "scan_mode": scan_mode,
            "metrics": {
                "security_score": sec_score,
                "security_grade": sec_grade,
                "total_devices": len(inventory),
                "high_risks": high_r,
                "warnings": warn_r,
                "clean": clean_r,
                "new_devices": len(diff["new_hosts"]),
            },
            "diff": diff,
            "hosts": inventory,
        }

        if diff.get("has_diff"):
            print("\033[1;33m═══════════════════════════════════════════════════════════════════════════════════════════════\033[0m")
            print(f"\033[1;31m🚨 NETWORK CHANGES SINCE PREVIOUS AUDIT ({diff.get('prev_date')}):\033[0m")
            for h in diff.get("new_hosts", []):
                print(f"   \033[1;32m[+] NEW DEVICE:\033[0m {h['ip']} - {h['name']} ({h['vendor']}) [{h['category']}]")
            for c in diff.get("ip_changed", []):
                print(f"   \033[1;36m[~] IP CHANGED:\033[0m {c['name']} ({c['mac']}): {c['old_ip']} -> {c['new_ip']}")
            for p in diff.get("opened_ports", []):
                print(f"   \033[1;33m[!] OPENED PORT:\033[0m {p['ip']} ({p['name']}) -> {p['port']}")
            for p in diff.get("closed_ports", []):
                print(f"   \033[0;32m[-] CLOSED PORT:\033[0m {p['ip']} ({p['name']}) -> {p['port']}")
            for h in diff.get("removed_hosts", []):
                print(f"   \033[0;90m[-] OFFLINE:\033[0m {h['ip']} - {h['name']}")
            print("\033[1;33m═══════════════════════════════════════════════════════════════════════════════════════════════\033[0m\n")

        print("\033[1;37m=== Master Device Inventory & Security Audit Summary ===\033[0m")
        print("\033[0;34mIP ADDRESS      DEVICE NAME          CATEGORY           MANUFACTURER           OPEN PORTS     RISK STATUS\033[0m")
        print("\033[0;90m─────────────────────────────────────────────────────────────────────────────────────────────────────────────\033[0m")
        for h in inventory:
            name = (h["name"][:17] + "..") if len(h["name"]) > 19 else h["name"]
            cat = (h["icon"] + " " + h["category"][:13] + "..") if len(h["category"]) > 15 else (h["icon"] + " " + h["category"])
            vendor = (h["vendor"][:19] + "..") if len(h["vendor"]) > 21 else h["vendor"]
            ports_str = ",".join(p["port"] for p in h["ports"]) if h["ports"] else "None"
            if len(ports_str) > 13:
                ports_str = ports_str[:11] + ".."
            badge = {
                "Critical": "\033[1;31mCRITICAL\033[0m",
                "High Risk": "\033[0;31mHIGH RISK\033[0m",
                "Warning": "\033[1;33mWARNING\033[0m",
                "Info": "\033[0;36mINFO\033[0m",
            }.get(h["status"], "\033[0;32mCLEAN\033[0m")
            new_b = " \033[1;31m[NEW]\033[0m" if h.get("is_new") else ""
            print(f"{h['ip']:<15} {name:<20}{new_b} {cat:<18} {vendor:<22} {ports_str:<14} {badge}")

        score_col = "\033[1;32m" if sec_score >= 80 else ("\033[1;33m" if sec_score >= 60 else "\033[1;31m")
        print("\033[0;90m─────────────────────────────────────────────────────────────────────────────────────────────────────────────\033[0m")
        print(
            f"\033[1;37m📊 Executive Metrics:\033[0m Score: {score_col}{sec_score}/100 ({sec_grade})\033[0m │ "
            f"Total: \033[1;36m{len(inventory)}\033[0m │ High/Critical: \033[1;31m{high_r}\033[0m │ "
            f"Warnings: \033[1;33m{warn_r}\033[0m │ Clean: \033[1;32m{clean_r}\033[0m\n"
        )

        if cfg.get("output_md"):
            generate_markdown_report(data, cfg["output_md"])
        if cfg.get("output_html"):
            generate_html_report(data, cfg["output_html"])
        if cfg.get("output_json"):
            os.makedirs(os.path.dirname(os.path.abspath(cfg["output_json"])), exist_ok=True)
            with open(cfg["output_json"], "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        try:
            os.makedirs(reports_dir, exist_ok=True)
            with open(history_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass


if __name__ == "__main__":
    main()
PY_EOF

# -------------------------------------------------------------
# STEP 2: Multi-Protocol Host Discovery (ARP + ICMP + SSDP + mDNS)
# -------------------------------------------------------------
printf '%s%s▶ Phase 2: Host Discovery (ARP, ICMP, SSDP & mDNS Sweep)%s\n' "$CYAN" "$BOLD" "$NC"
printf '%sSweeping subnet %s%s%s for responsive devices...%s\n' "$WHITE" "$CYAN" "$TARGET_RANGE" "$WHITE" "$NC"

DISCOVERED_HOSTS_FILE="$TEMP_DIR/discovered_hosts.txt"
touch "$DISCOVERED_HOSTS_FILE"

HAS_NMAP=0
command -v nmap >/dev/null 2>&1 && HAS_NMAP=1

PROBE_OUT="$TEMP_DIR/probed_multicast.txt"
write_cfg_json "$TEMP_DIR/probe_cfg.json" \
  "target_range:str:$TARGET_RANGE" "target_iface:str:$TARGET_IFACE" \
  "local_ip:str:$LOCAL_IP" "gateway_ip:str:$GATEWAY_IP" \
  "action:str:probe_multicast" "probe_output:str:$PROBE_OUT"

python3 "$TEMP_DIR/audit_engine.py" "$TEMP_DIR/probe_cfg.json" >/dev/null 2>&1 &
PROBE_PID=$!

if [[ "$HAS_NMAP" -eq 1 ]]; then
  printf '  %s•%s Running high-speed Nmap host sweep...\n' "$BLUE" "$NC"
  nmap -sn -T4 --min-parallelism 64 "$TARGET_RANGE" -oG "$TEMP_DIR/nmap_hosts.gnmap" >/dev/null 2>&1 || true
  grep "Status: Up" "$TEMP_DIR/nmap_hosts.gnmap" 2>/dev/null | awk '{print $2}' >> "$DISCOVERED_HOSTS_FILE" || true
else
  printf '  %s•%s Running multi-threaded ping sweep...\n' "$BLUE" "$NC"
  python3 -c '
import ipaddress, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
net = ipaddress.IPv4Network(sys.argv[1], strict=False)
def ping(ip):
    r = subprocess.run(["ping", "-c", "1", "-W", "1", str(ip)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return str(ip) if r.returncode == 0 else None
with ThreadPoolExecutor(max_workers=int(sys.argv[2])) as ex:
    live = [h for h in ex.map(ping, net.hosts()) if h]
with open(sys.argv[3], "a", encoding="utf-8") as f:
    for h in live: f.write(f"{h}\n")
' "$TARGET_RANGE" "$THREADS" "$DISCOVERED_HOSTS_FILE" 2>/dev/null || true
fi

wait "$PROBE_PID" 2>/dev/null || true
PROBE_PID=""
[[ -f "$PROBE_OUT" ]] && cat "$PROBE_OUT" >> "$DISCOVERED_HOSTS_FILE"
[[ -n "$LOCAL_IP" ]] && printf '%s\n' "$LOCAL_IP" >> "$DISCOVERED_HOSTS_FILE"
[[ -n "$GATEWAY_IP" && "$GATEWAY_IP" != "Unknown" ]] && printf '%s\n' "$GATEWAY_IP" >> "$DISCOVERED_HOSTS_FILE"
ip -4 neigh show dev "$TARGET_IFACE" 2>/dev/null | grep -E 'REACHABLE|STALE|DELAY' | awk '{print $1}' >> "$DISCOVERED_HOSTS_FILE" || true

# Deduplicate, filter to TARGET_RANGE & remove excluded IPs
python3 -c '
import ipaddress, sys
net = ipaddress.IPv4Network(sys.argv[1], strict=False)
excl = {x.strip() for x in sys.argv[2].split(",") if x.strip()}
hosts_file = sys.argv[3]
valid = set()
with open(hosts_file, "r", encoding="utf-8") as f:
    for line in f:
        h = line.strip()
        if not h or h in excl: continue
        try:
            ip = ipaddress.IPv4Address(h)
            if ip in net: valid.add(str(ip))
        except ValueError:
            pass
with open(hosts_file, "w", encoding="utf-8") as f:
    for v in sorted(valid, key=lambda x: [int(p) for p in x.split(".")]):
        f.write(f"{v}\n")
' "$TARGET_RANGE" "$EXCLUDE_IPS" "$DISCOVERED_HOSTS_FILE"

TOTAL_HOSTS="$(wc -l < "$DISCOVERED_HOSTS_FILE" 2>/dev/null || echo 0)"
if [[ "$TOTAL_HOSTS" -eq 0 ]]; then
  printf '%s[!] No responsive devices detected on %s.%s\n' "$RED" "$TARGET_RANGE" "$NC"
  exit 0
fi

printf '  %s✓%s Discovered %s%s%s live device(s)%s on the network.\n\n' "$GREEN" "$NC" "$BOLD" "$GREEN" "$TOTAL_HOSTS" "$NC"

write_cfg_json "$TEMP_DIR/stage2_cfg.json" \
  "target_range:str:$TARGET_RANGE" "target_iface:str:$TARGET_IFACE" \
  "local_ip:str:$LOCAL_IP" "gateway_ip:str:$GATEWAY_IP" \
  "hosts_file:str:$DISCOVERED_HOSTS_FILE" "exclude_ips:list:$EXCLUDE_IPS" \
  "action:str:list_stage2"
python3 "$TEMP_DIR/audit_engine.py" "$TEMP_DIR/stage2_cfg.json"

# -------------------------------------------------------------
# STEP 3: Parallel Service, Vendor & OS Detection
# -------------------------------------------------------------
printf '%s%s▶ Phase 3: Service, Vendor & Operating System Detection%s\n' "$CYAN" "$BOLD" "$NC"
printf '%sScanning service signatures, open ports, and device metadata...%s\n' "$WHITE" "$NC"

NMAP_XML="$TEMP_DIR/nmap_batch.xml"
if [[ "$HAS_NMAP" -eq 1 ]]; then
  scan_args=("-sV" "--version-light")
  [[ "$EUID" -eq 0 ]] && scan_args+=("-O" "--osscan-guess" "--max-os-tries" "2")
  if [[ "$SCAN_MODE" == "quick" ]]; then
    scan_args+=("-F" "-T4" "--max-retries" "1" "--host-timeout" "10s")
  elif [[ "$SCAN_MODE" == "full" ]]; then
    scan_args+=("-p-" "-T4" "--host-timeout" "120s")
  else
    scan_args+=("-p" "21,22,23,25,53,80,110,135,139,143,443,445,554,631,993,995,1433,1723,1883,2375,2376,3306,3389,5000,5353,5357,5432,5900,6379,8000,8006,8080,8443,8888,9000,9090,9100,9200,9443,11211,27017" "-T4" "--max-retries" "1" "--host-timeout" "15s")
  fi
  printf '  %s•%s Executing batch parallel Nmap port scan on %s target(s)...\n' "$BLUE" "$NC" "$TOTAL_HOSTS"
  nmap "${scan_args[@]}" -iL "$DISCOVERED_HOSTS_FILE" -oX "$NMAP_XML" -oN "$TEMP_DIR/nmap_all.txt" >/dev/null 2>&1 || true
fi

write_cfg_json "$TEMP_DIR/stage3_cfg.json" \
  "target_range:str:$TARGET_RANGE" "target_iface:str:$TARGET_IFACE" \
  "local_ip:str:$LOCAL_IP" "gateway_ip:str:$GATEWAY_IP" \
  "scan_mode:str:$SCAN_MODE" "threads:int:$THREADS" \
  "hosts_file:str:$DISCOVERED_HOSTS_FILE" "nmap_xml:str:$NMAP_XML" \
  "has_nmap:bool:$HAS_NMAP" "exclude_ips:list:$EXCLUDE_IPS" \
  "temp_dir:str:$TEMP_DIR" "action:str:process_stage3"
python3 "$TEMP_DIR/audit_engine.py" "$TEMP_DIR/stage3_cfg.json"

# -------------------------------------------------------------
# STEP 4: Parallel Vulnerability & Active Risk Assessment
# -------------------------------------------------------------
printf '%s%s▶ Phase 4: Parallel CVE, TLS & Active Risk Assessment%s\n' "$CYAN" "$BOLD" "$NC"
printf '%sExecuting parallel active service probes and security checks...%s\n\n' "$WHITE" "$NC"

write_cfg_json "$TEMP_DIR/stage4_cfg.json" \
  "target_range:str:$TARGET_RANGE" "target_iface:str:$TARGET_IFACE" \
  "local_ip:str:$LOCAL_IP" "gateway_ip:str:$GATEWAY_IP" \
  "threads:int:$THREADS" "has_nmap:bool:$HAS_NMAP" \
  "skip_vuln:bool:$SKIP_VULN" "temp_dir:str:$TEMP_DIR" \
  "action:str:audit_stage4"
python3 "$TEMP_DIR/audit_engine.py" "$TEMP_DIR/stage4_cfg.json"

# -------------------------------------------------------------
# STEP 5: Final Assembly & Audit Report Generation
# -------------------------------------------------------------
printf '%s%s▶ Phase 5: Final Assembly & Audit Report Generation%s\n' "$CYAN" "$BOLD" "$NC"
printf '%sSynthesizing security score, diff, and reports...%s\n\n' "$WHITE" "$NC"

mkdir -p "$REPORT_DIR"
STAMP="$(date +%Y%m%d_%H%M%S)"
if [[ "$NO_MD" -eq 0 && -z "$OUTPUT_MD" ]]; then
  OUTPUT_MD="${REPORT_DIR}/network_audit_${STAMP}.md"
fi
if [[ "$NO_HTML" -eq 0 && -z "$OUTPUT_HTML" ]]; then
  if [[ -n "$OUTPUT_MD" ]]; then
    OUTPUT_HTML="${OUTPUT_MD%.md}.html"
  else
    OUTPUT_HTML="${REPORT_DIR}/network_audit_${STAMP}.html"
  fi
fi
if [[ -z "$OUTPUT_JSON" ]]; then
  if [[ -n "$OUTPUT_MD" ]]; then
    OUTPUT_JSON="${OUTPUT_MD%.md}.json"
  else
    OUTPUT_JSON="${REPORT_DIR}/network_audit_${STAMP}.json"
  fi
fi

END_TIME="$(date +%s)"
DURATION=$((END_TIME - START_TIME))

write_cfg_json "$TEMP_DIR/stage5_cfg.json" \
  "target_range:str:$TARGET_RANGE" "target_iface:str:$TARGET_IFACE" \
  "local_ip:str:$LOCAL_IP" "gateway_ip:str:$GATEWAY_IP" \
  "scan_mode:str:$SCAN_MODE" "scan_date:str:$SCAN_DATE" \
  "duration:int:$DURATION" "reports_dir:str:$REPORT_DIR" \
  "temp_dir:str:$TEMP_DIR" "show_diff:bool:$SHOW_DIFF" \
  "output_md:str:$OUTPUT_MD" "output_html:str:$OUTPUT_HTML" \
  "output_json:str:$OUTPUT_JSON" "action:str:finalize_stage5"
python3 "$TEMP_DIR/audit_engine.py" "$TEMP_DIR/stage5_cfg.json"

# Hand report ownership back to the invoking user when run via sudo
if [[ "$EUID" -eq 0 && -n "${SUDO_USER:-}" ]]; then
  SUDO_GROUP="$(id -gn "$SUDO_USER" 2>/dev/null || echo "$SUDO_USER")"
  for f in "$REPORT_DIR" "$REPORT_DIR/.network_audit_last.json" "$OUTPUT_MD" "$OUTPUT_HTML" "$OUTPUT_JSON"; do
    [[ -n "$f" && -e "$f" ]] && chown "${SUDO_USER}:${SUDO_GROUP}" "$f" 2>/dev/null || true
  done
fi

printf '%s%s✔ Network audit complete! (%ss)%s\n' "$GREEN" "$BOLD" "$DURATION" "$NC"
[[ -n "$OUTPUT_MD" ]]   && printf '  %s• Markdown Report      :%s %s%s%s%s\n' "$WHITE" "$NC" "$BLUE" "$BOLD" "$OUTPUT_MD" "$NC"
[[ -n "$OUTPUT_HTML" ]] && printf '  %s• Interactive Dashboard:%s %s%s%s%s\n' "$WHITE" "$NC" "$CYAN" "$BOLD" "$OUTPUT_HTML" "$NC"
[[ -n "$OUTPUT_JSON" ]] && printf '  %s• JSON Export          :%s %s%s%s%s\n' "$WHITE" "$NC" "$MAGENTA" "$BOLD" "$OUTPUT_JSON" "$NC"
printf '\n'

if [[ "$OPEN_HTML" -eq 1 && -n "$OUTPUT_HTML" && -f "$OUTPUT_HTML" ]] && command -v xdg-open >/dev/null 2>&1; then
  if [[ "$EUID" -eq 0 && -n "${SUDO_USER:-}" ]]; then
    sudo -u "$SUDO_USER" xdg-open "$OUTPUT_HTML" >/dev/null 2>&1 &
  else
    xdg-open "$OUTPUT_HTML" >/dev/null 2>&1 &
  fi
fi
