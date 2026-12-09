# -*- coding: utf-8 -*-
"""
Traffic Simulator Bot — Mobile & PC Optimized Runner (Zero Dependencies)

Uses only Python's built-in standard library (no pip install needed).
Features:
  - [1] Direct URL Mode (1 or multiple target URLs)
  - [2] Smart Burst Mode (random burst waves + uneven gaps + cooldowns)
  - [3] Schedule Mode (24h/12h Timezone Day/Night auto-pacing)
  - [4] 3-Step Funnel Mode (Step 1 -> Step 2 -> Step 3 Referer chain)
  - [5] Telegram Alert Setup (Bot + Chat/Channel signal on finish)
  - Auto-Resume System (resumes interrupted runs from exact click count)
  - Save Last Config (quick 1-key re-run of your last settings)
  - Mobile (Termux) & PC CMD responsive layout

Usage (PC CMD / Termux):
    python traffic_simulator_bot.py
"""

import base64
import csv
import datetime
import html
import http.client
import json
import os
import random
import re
import shutil
import socket
import ssl
import struct
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

# Ensure UTF-8 output
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _configure_windows_console():
    """Enables ANSI colors and disables Windows CMD QuickEdit Mode so mouse clicks never freeze execution."""
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        h_out = kernel32.GetStdHandle(-11)
        out_mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(h_out, ctypes.byref(out_mode)):
            kernel32.SetConsoleMode(h_out, out_mode.value | 0x0004)
        h_in = kernel32.GetStdHandle(-10)
        in_mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(h_in, ctypes.byref(in_mode)):
            kernel32.SetConsoleMode(h_in, (in_mode.value & ~0x0040) | 0x0080)
    except Exception:
        os.system("")


_configure_windows_console()


# ==============================================================================
# TERMINAL COLORS (APP & BROWSER BRAND COLORS)
# ==============================================================================
class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"


APP_COLORS = {
    "Facebook": "\033[38;5;33m" + C.BOLD,
    "Messenger": "\033[38;5;99m" + C.BOLD,
    "Instagram": "\033[38;5;205m" + C.BOLD,
    "TikTok": "\033[38;5;51m" + C.BOLD,
    "Chrome": "\033[38;5;40m" + C.BOLD,
    "Safari": "\033[38;5;39m" + C.BOLD,
}
GEO_COLOR = "\033[38;5;110m"


def format_app(app_name, suffix=""):
    if app_name == "TikTok":
        return f"\033[38;5;51m{C.BOLD}Tik\033[38;5;197m{C.BOLD}Tok{suffix}{C.RESET}"
    color = APP_COLORS.get(app_name, C.WHITE + C.BOLD)
    return f"{color}{app_name}{suffix}{C.RESET}"


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VERSION_CACHE_FILE = os.path.join(BASE_DIR, "versions_cache.json")
SCRIPT_VERSION = "1.1.0"
TELEGRAM_CONFIG_FILE = os.path.join(BASE_DIR, "telegram_config.json")
GITHUB_CONFIG_FILE = os.path.join(BASE_DIR, "github_config.json")
LAST_CONFIG_FILE = os.path.join(BASE_DIR, "last_config.json")
RESUME_STATE_FILE = os.path.join(BASE_DIR, "resume_state.json")

DEFAULT_CLICKS = 10
DEFAULT_DELAY = "1-10"
BACK_TOKEN = "__GO_BACK__"

# ==============================================================================
# REALISTIC DEVICE-TO-OS MAPPING (98 MODELS)
# ==============================================================================
IOS_18_VARIANTS = ["18_5", "18_6_2", "18_7_1"]
IOS_26_VARIANTS = ["26_0_1", "26_1", "26_2", "26_3"]
IOS_27_VARIANTS = ["27_0", "27_1", "27_2", "27_2_1"]

IPHONE_MODELS = [
    ("iPhone 11", "iPhone12,1", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 11 Pro", "iPhone12,3", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 11 Pro Max", "iPhone12,5", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 12", "iPhone13,2", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 12 Mini", "iPhone13,1", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 12 Pro", "iPhone13,3", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 12 Pro Max", "iPhone13,4", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 13", "iPhone14,5", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 13 Mini", "iPhone14,4", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 13 Pro", "iPhone14,2", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 13 Pro Max", "iPhone14,3", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 14", "iPhone14,7", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 14 Plus", "iPhone14,8", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 14 Pro", "iPhone15,2", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 14 Pro Max", "iPhone15,3", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 15", "iPhone15,4", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 15 Plus", "iPhone15,5", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 15 Pro", "iPhone16,1", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 15 Pro Max", "iPhone16,2", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 16", "iPhone17,3", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 16 Plus", "iPhone17,4", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 16 Pro", "iPhone17,1", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 16 Pro Max", "iPhone17,2", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 16e", "iPhone17,5", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 17", "iPhone18,3", IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone Air", "iPhone18,4", IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 17 Pro", "iPhone18,1", IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 17 Pro Max", "iPhone18,2", IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 17e", "iPhone18,5", IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone 18 Pro", "iPhone19,1", IOS_27_VARIANTS),
    ("iPhone 18 Pro Max", "iPhone19,2", IOS_27_VARIANTS),
    ("iPhone Duo", "iPhone19,3", IOS_27_VARIANTS),
    ("iPhone SE (2nd gen)", "iPhone12,8", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
    ("iPhone SE (3rd gen)", "iPhone14,6", IOS_18_VARIANTS + IOS_26_VARIANTS + IOS_27_VARIANTS),
]

ANDROID_PRIMARY_MODELS = [
    ("Samsung Galaxy S21", "SM-G991U", ["14", "15"]),
    ("Samsung Galaxy S21 Ultra", "SM-G998U", ["14", "15"]),
    ("Samsung Galaxy S22", "SM-S901U", ["14", "15", "16"]),
    ("Samsung Galaxy S22 Ultra", "SM-S908U", ["14", "15", "16"]),
    ("Samsung Galaxy S23", "SM-S911U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S23+", "SM-S916U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S23 Ultra", "SM-S918U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S23 FE", "SM-S711U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S24", "SM-S921U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S24+", "SM-S926U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S24 Ultra", "SM-S928U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S25", "SM-S931U", ["15", "16", "17"]),
    ("Samsung Galaxy S25+", "SM-S936U", ["15", "16", "17"]),
    ("Samsung Galaxy S25 Ultra", "SM-S938U", ["15", "16", "17"]),
    ("Samsung Galaxy S26", "SM-S941U", ["16", "17"]),
    ("Samsung Galaxy S26+", "SM-S946U", ["16", "17"]),
    ("Samsung Galaxy S26 Ultra", "SM-S948U", ["16", "17"]),
    ("Samsung Galaxy A35 5G", "SM-A356U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy A54 5G", "SM-A546U", ["14", "15", "16"]),
    ("Samsung Galaxy A55 5G", "SM-A556B", ["14", "15", "16", "17"]),
    ("Samsung Galaxy A56 5G", "SM-A566B", ["15", "16", "17"]),
    ("Samsung Galaxy Z Flip5", "SM-F731U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy Z Fold5", "SM-F946U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S24 FE", "SM-S721U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy S25 FE", "SM-S731U", ["15", "16", "17"]),
    ("Samsung Galaxy A14 5G", "SM-A146U", ["14", "15"]),
    ("Samsung Galaxy A15 5G", "SM-A156U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy A16 5G", "SM-A166U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy A25 5G", "SM-A256U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy A36 5G", "SM-A366U", ["15", "16", "17"]),
    ("Samsung Galaxy A53 5G", "SM-A536U", ["14", "15", "16"]),
    ("Samsung Galaxy Z Flip6", "SM-F741U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy Z Fold6", "SM-F956U", ["14", "15", "16", "17"]),
    ("Samsung Galaxy Z Flip7", "SM-F751U", ["16", "17"]),
    ("Samsung Galaxy Z Fold7", "SM-F966U", ["16", "17"]),
    ("Google Pixel 6", "Pixel 6", ["14", "15", "16", "17"]),
    ("Google Pixel 6a", "Pixel 6a", ["14", "15", "16", "17"]),
    ("Google Pixel 6 Pro", "Pixel 6 Pro", ["14", "15", "16", "17"]),
    ("Google Pixel 7", "Pixel 7", ["14", "15", "16", "17"]),
    ("Google Pixel 7a", "Pixel 7a", ["14", "15", "16", "17"]),
    ("Google Pixel 7 Pro", "Pixel 7 Pro", ["14", "15", "16", "17"]),
    ("Google Pixel 8", "Pixel 8", ["14", "15", "16", "17"]),
    ("Google Pixel 8a", "Pixel 8a", ["14", "15", "16", "17"]),
    ("Google Pixel 8 Pro", "Pixel 8 Pro", ["14", "15", "16", "17"]),
    ("Google Pixel 9", "Pixel 9", ["14", "15", "16", "17"]),
    ("Google Pixel 9a", "Pixel 9a", ["15", "16", "17"]),
    ("Google Pixel 9 Pro", "Pixel 9 Pro", ["14", "15", "16", "17"]),
    ("Google Pixel 9 Pro XL", "Pixel 9 Pro XL", ["14", "15", "16", "17"]),
    ("Google Pixel 10", "Pixel 10", ["16", "17"]),
    ("Google Pixel 10a", "Pixel 10a", ["16", "17"]),
    ("Google Pixel 10 Pro", "Pixel 10 Pro", ["16", "17"]),
    ("Google Pixel 10 Pro XL", "Pixel 10 Pro XL", ["16", "17"]),
    ("Google Pixel 10 Pro Fold", "Pixel 10 Pro Fold", ["16", "17"]),
    ("Google Pixel 11", "Pixel 11", ["17"]),
    ("Google Pixel 11 Pro", "Pixel 11 Pro", ["17"]),
    ("Google Pixel 11 Pro XL", "Pixel 11 Pro XL", ["17"]),
    ("Google Pixel 11 Pro Fold", "Pixel 11 Pro Fold", ["17"]),
]

ANDROID_SECONDARY_MODELS = [
    ("Motorola Moto G Power 5G", "moto g power 5G", ["14", "15"]),
    ("Motorola Edge 50 Pro", "motorola edge 50 pro", ["14", "15", "16"]),
    ("Motorola Razr+", "motorola razr plus 2024", ["14", "15", "16"]),
    ("Xiaomi 14", "23127PN0CG", ["14", "15", "16"]),
    ("Xiaomi 15", "24129PN74G", ["15", "16", "17"]),
    ("Xiaomi Redmi Note 13 Pro", "2312DRA50G", ["14", "15"]),
    ("OPPO Find X8", "CPH2651", ["15", "16", "17"]),
    ("OPPO Reno 12", "CPH2625", ["14", "15", "16"]),
    ("Realme GT 6", "RMX3851", ["14", "15", "16"]),
    ("Realme 13 Pro+", "RMX3921", ["14", "15", "16"]),
    ("OnePlus 11", "CPH2451", ["14", "15", "16"]),
    ("OnePlus 12", "CPH2583", ["14", "15", "16", "17"]),
    ("OnePlus 13", "CPH2655", ["15", "16", "17"]),
    ("Nothing Phone (2)", "A065", ["14", "15", "16"]),
    ("Nothing Phone (3)", "A059", ["15", "16", "17"]),
    ("Vivo X200", "V2415", ["15", "16", "17"]),
    ("ASUS ROG Phone 8", "ASUS_AI2401", ["14", "15", "16"]),
]

DEFAULT_VERSIONS = {
    "chrome": ["157.0.8051.84", "158.0.8102.64", "159.0.8154.58"],
    "facebook": ["587.0.0.39.55", "588.0.0.42.55", "589.0.0.103.55"],
    "messenger": ["587.0.0.51.95", "588.0.0.63.96", "589.0.0.118.98"],
    "instagram": ["457.0.0.55.73", "458.0.0.39.54", "459.0.0.0.46"],
    "tiktok": ["48.0.3", "48.0.4", "48.1.3"],
}

COUNTRY_LOCALES = {
    "US": ("en_US", "en", "en-US,en;q=0.9", "America/New_York"),
    "GB": ("en_GB", "en", "en-GB,en;q=0.9", "Europe/London"),
    "UK": ("en_GB", "en", "en-GB,en;q=0.9", "Europe/London"),
    "CA": ("en_CA", "en", "en-CA,en;q=0.9,fr-CA;q=0.7", "America/Toronto"),
    "AU": ("en_AU", "en", "en-AU,en;q=0.9", "Australia/Sydney"),
    "NZ": ("en_NZ", "en", "en-NZ,en;q=0.9", "Pacific/Auckland"),
    "IE": ("en_IE", "en", "en-IE,en;q=0.9", "Europe/Dublin"),
    "NL": ("nl_NL", "nl", "nl-NL,nl;q=0.9,en;q=0.8", "Europe/Amsterdam"),
    "BE": ("nl_BE", "nl", "nl-BE,nl;q=0.9,fr-BE;q=0.8,en;q=0.7", "Europe/Brussels"),
    "DE": ("de_DE", "de", "de-DE,de;q=0.9,en;q=0.8", "Europe/Berlin"),
    "AT": ("de_AT", "de", "de-AT,de;q=0.9,en;q=0.8", "Europe/Vienna"),
    "CH": ("de_CH", "de", "de-CH,de;q=0.9,fr-CH;q=0.8,en;q=0.7", "Europe/Zurich"),
    "FR": ("fr_FR", "fr", "fr-FR,fr;q=0.9,en;q=0.8", "Europe/Paris"),
    "ES": ("es_ES", "es", "es-ES,es;q=0.9,en;q=0.8", "Europe/Madrid"),
    "IT": ("it_IT", "it", "it-IT,it;q=0.9,en;q=0.8", "Europe/Rome"),
    "PT": ("pt_PT", "pt", "pt-PT,pt;q=0.9,en;q=0.8", "Europe/Lisbon"),
    "BR": ("pt_BR", "pt", "pt-BR,pt;q=0.9,en;q=0.8", "America/Sao_Paulo"),
    "MX": ("es_MX", "es", "es-MX,es;q=0.9,en;q=0.8", "America/Mexico_City"),
    "AR": ("es_AR", "es", "es-AR,es;q=0.9,en;q=0.8", "America/Argentina/Buenos_Aires"),
    "CL": ("es_CL", "es", "es-CL,es;q=0.9,en;q=0.8", "America/Santiago"),
    "CO": ("es_CO", "es", "es-CO,es;q=0.9,en;q=0.8", "America/Bogota"),
    "SE": ("sv_SE", "sv", "sv-SE,sv;q=0.9,en;q=0.8", "Europe/Stockholm"),
    "NO": ("nb_NO", "nb", "nb-NO,nb;q=0.9,en;q=0.8", "Europe/Oslo"),
    "DK": ("da_DK", "da", "da-DK,da;q=0.9,en;q=0.8", "Europe/Copenhagen"),
    "FI": ("fi_FI", "fi", "fi-FI,fi;q=0.9,en;q=0.8", "Europe/Helsinki"),
    "PL": ("pl_PL", "pl", "pl-PL,pl;q=0.9,en;q=0.8", "Europe/Warsaw"),
    "CZ": ("cs_CZ", "cs", "cs-CZ,cs;q=0.9,en;q=0.8", "Europe/Prague"),
    "HU": ("hu_HU", "hu", "hu-HU,hu;q=0.9,en;q=0.8", "Europe/Budapest"),
    "RO": ("ro_RO", "ro", "ro-RO,ro;q=0.9,en;q=0.8", "Europe/Bucharest"),
    "GR": ("el_GR", "el", "el-GR,el;q=0.9,en;q=0.8", "Europe/Athens"),
    "TR": ("tr_TR", "tr", "tr-TR,tr;q=0.9,en;q=0.8", "Europe/Istanbul"),
    "UA": ("uk_UA", "uk", "uk-UA,uk;q=0.9,en;q=0.8", "Europe/Kyiv"),
    "RU": ("ru_RU", "ru", "ru-RU,ru;q=0.9,en;q=0.8", "Europe/Moscow"),
    "JP": ("ja_JP", "ja", "ja-JP,ja;q=0.9,en;q=0.8", "Asia/Tokyo"),
    "KR": ("ko_KR", "ko", "ko-KR,ko;q=0.9,en;q=0.8", "Asia/Seoul"),
    "CN": ("zh_CN", "zh", "zh-CN,zh;q=0.9,en;q=0.8", "Asia/Shanghai"),
    "TW": ("zh_TW", "zh", "zh-TW,zh;q=0.9,en;q=0.8", "Asia/Taipei"),
    "HK": ("zh_HK", "zh", "zh-HK,zh;q=0.9,en;q=0.8", "Asia/Hong_Kong"),
    "SG": ("en_SG", "en", "en-SG,en;q=0.9", "Asia/Singapore"),
    "MY": ("en_MY", "en", "en-MY,en;q=0.9,ms;q=0.5", "Asia/Kuala_Lumpur"),
    "ID": ("id_ID", "id", "id-ID,id;q=0.9,en;q=0.8", "Asia/Jakarta"),
    "TH": ("th_TH", "th", "th-TH,th;q=0.9,en;q=0.8", "Asia/Bangkok"),
    "VN": ("vi_VN", "vi", "vi-VN,vi;q=0.9,en;q=0.8", "Asia/Ho_Chi_Minh"),
    "PH": ("en_PH", "en", "en-PH,en;q=0.9", "Asia/Manila"),
    "IN": ("en_IN", "en", "en-IN,en;q=0.9,hi;q=0.8", "Asia/Kolkata"),
    "BD": ("en_US", "en", "en-US,en;q=0.9,bn;q=0.5", "Asia/Dhaka"),
    "PK": ("en_GB", "en", "en-GB,en;q=0.9,ur;q=0.5", "Asia/Karachi"),
    "AE": ("ar_AE", "ar", "ar-AE,ar;q=0.9,en;q=0.8", "Asia/Dubai"),
    "SA": ("ar_SA", "ar", "ar-SA,ar;q=0.9,en;q=0.8", "Asia/Riyadh"),
    "IL": ("he_IL", "he", "he-IL,he;q=0.9,en;q=0.8", "Asia/Jerusalem"),
    "ZA": ("en_ZA", "en", "en-ZA,en;q=0.9", "Africa/Johannesburg"),
    "NG": ("en_NG", "en", "en-NG,en;q=0.9", "Africa/Lagos"),
    "EG": ("ar_EG", "ar", "ar-EG,ar;q=0.9,en;q=0.8", "Africa/Cairo"),
}

APP_REFERERS = {
    "Facebook": "https://l.facebook.com/",
    "Messenger": "https://l.facebook.com/",
    "Instagram": "https://l.instagram.com/",
    "TikTok": "https://www.tiktok.com/",
    "Chrome": "https://www.google.com/",
    "Safari": "https://www.google.com/",
}


# ==============================================================================
# MOBILE-RESPONSIVE UI & PROGRESS HELPERS
# ==============================================================================
def term_width():
    """Returns safe terminal line width (adapts cleanly to Termux & PC CMD)."""
    try:
        return max(38, min(70, shutil.get_terminal_size((70, 24)).columns - 1))
    except Exception:
        return 60


def is_mobile_screen():
    return term_width() < 56


def print_section(title, color=C.CYAN):
    w = term_width()
    print(f"\n{color}{C.BOLD}" + "=" * w)
    print(f"  {title[:w - 4]}")
    print("=" * w + f"{C.RESET}")


def short_url(url, max_len=None):
    if max_len is None:
        max_len = max(24, term_width() - 16)
    return url if len(url) <= max_len else url[: max_len - 3] + "..."


def _fmt_time(sec):
    if sec < 60:
        return f"{sec:4.1f}s"
    total_s = int(round(sec))
    h, rem = divmod(total_s, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m:02d}m {s:02d}s"
    return f"{m:02d}m {s:02d}s"


def wait_with_progress(seconds, label="Waiting"):
    """Single-line animated spinner, % and MM:SS countdown sized to screen width."""
    if seconds <= 0:
        return
    spinner = ["|", "/", "-", "\\"]
    start = time.perf_counter()
    end = start + seconds
    idx = 0
    w = term_width()
    bar_len = 10 if w < 56 else 16
    max_lbl = max(8, w - bar_len - 24)
    short_lbl = label if len(label) <= max_lbl else label[:max_lbl - 3] + "..."
    while True:
        now = time.perf_counter()
        if now >= end:
            break
        remaining = end - now
        elapsed = now - start
        pct = min(100.0, (elapsed / seconds) * 100.0)
        filled = int((pct / 100.0) * bar_len)
        bar = ("#" * filled) + ("-" * (bar_len - filled))
        spin = spinner[idx % len(spinner)]
        line = f"  {C.YELLOW}{spin} {short_lbl}: [{C.CYAN}{bar}{C.YELLOW}] {pct:4.0f}% ({_fmt_time(remaining).strip()}){C.RESET}"
        sys.stdout.write("\r" + line + "  ")
        sys.stdout.flush()
        idx += 1
        time.sleep(min(0.2, max(0.01, end - time.perf_counter())))

    done_msg = f"  {C.GREEN}[OK] {short_lbl} ({_fmt_time(seconds).strip()}){C.RESET}"
    sys.stdout.write("\r" + done_msg + " " * max(2, w - len(short_lbl) - 16) + "\n")
    sys.stdout.flush()


def status_step(label, fn, *args, **kwargs):
    """Prints a single clean status line once (no repeating lines on mobile)."""
    w = term_width()
    max_lbl = max(12, w - 10)
    short_lbl = label if len(label) <= max_lbl else label[:max_lbl - 3] + "..."
    if short_lbl.endswith("..."):
        print(f"  {C.CYAN}[~] {short_lbl}{C.RESET}")
    else:
        print(f"  {C.CYAN}[~] {short_lbl}...{C.RESET}")
    return fn(*args, **kwargs)


# ==============================================================================
# SMART PROXY PARSER & PURE-PYTHON SOCKS5 / HTTP SUPPORT
# ==============================================================================
def _is_port(val):
    return val.isdigit() and 1 <= int(val) <= 65535


def _looks_like_host(val):
    return "." in val or val.lower() == "localhost"


def smart_parse_proxy(raw_str):
    s = raw_str.strip()
    if not s or s.lower() == "none":
        return ""

    scheme = "http"
    lower = s.lower()
    for prefix in ("https://", "http://", "socks5h://", "socks5://"):
        if lower.startswith(prefix):
            scheme = "socks5" if prefix.startswith("socks5") else prefix.replace("://", "")
            s = s[len(prefix):].strip()
            break
    else:
        m = re.match(r"^(https?|socks5h?|socks)\s+(.+)$", s, re.IGNORECASE)
        if m:
            proto = m.group(1).lower()
            scheme = "socks5" if proto.startswith("socks") else proto
            s = m.group(2).strip()

    if "@" in s:
        left, right = s.split("@", 1)
        l_parts = left.split(":", 1)
        r_parts = right.split(":", 1)
        if len(r_parts) == 2 and _is_port(r_parts[1]) and _looks_like_host(r_parts[0]):
            return f"{scheme}://{left}@{r_parts[0]}:{r_parts[1]}"
        if len(l_parts) == 2 and _is_port(l_parts[1]) and _looks_like_host(l_parts[0]):
            return f"{scheme}://{right}@{l_parts[0]}:{l_parts[1]}"
        return f"{scheme}://{s}"

    if any(sep in s for sep in (" ", "|", ";")):
        parts = [p for p in re.split(r"[\s|;]+", s) if p]
    else:
        parts = s.split(":")

    if len(parts) == 2 and _is_port(parts[1]):
        return f"{scheme}://{parts[0]}:{parts[1]}"

    if len(parts) == 4:
        if _is_port(parts[1]) and _looks_like_host(parts[0]):
            return f"{scheme}://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
        if _is_port(parts[3]) and _looks_like_host(parts[2]):
            return f"{scheme}://{parts[0]}:{parts[1]}@{parts[2]}:{parts[3]}"

    return f"{scheme}://{s}"


def _looks_like_proxy_line(line):
    s = line.strip()
    if not s or s.startswith("#"):
        return False
    lower = s.lower()
    if lower.startswith(("http://", "https://", "socks5://", "socks5h://", "socks5 ", "http ")):
        return True
    if re.search(r"[A-Za-z0-9.-]+\.[A-Za-z0-9-]+:\d{2,5}", s):
        return True
    if re.search(r"\d{1,3}(?:\.\d{1,3}){3}[:\s]+\d{2,5}", s):
        return True
    return False


def _file_has_proxies(filepath):
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            checked = 0
            for line in f:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                checked += 1
                if _looks_like_proxy_line(s):
                    return True
                if checked >= 10:
                    break
    except Exception:
        pass
    return False


def find_default_proxy_file(search_dirs=None):
    """Auto-detects ANY .txt file containing proxy strings in current or script folder."""
    if search_dirs is None:
        search_dirs = [os.getcwd()]
        if os.path.abspath(BASE_DIR) != os.path.abspath(os.getcwd()):
            search_dirs.append(BASE_DIR)

    for d in search_dirs:
        for name in ("proxies.txt", "proxy.txt"):
            fp = os.path.join(d, name)
            if os.path.isfile(fp) and _file_has_proxies(fp):
                return name

    for d in search_dirs:
        try:
            for fname in sorted(os.listdir(d)):
                if fname.lower().endswith(".txt"):
                    fp = os.path.join(d, fname)
                    if os.path.isfile(fp) and _file_has_proxies(fp):
                        return fname
        except Exception:
            pass
    return "none"


def load_proxies(raw_proxy):
    raw = raw_proxy.strip().strip('"').strip("'")
    if not raw or raw.lower() == "none":
        return []
    items = []
    script_rel = os.path.join(BASE_DIR, raw)
    file_path = raw if os.path.isfile(raw) else (script_rel if os.path.isfile(script_rel) else "")
    if file_path:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    items.append(line)
    else:
        items = [x.strip() for x in raw.split(",") if x.strip()]

    return [p for p in (smart_parse_proxy(x) for x in items) if p]


def mask_proxy(proxy_url):
    if not proxy_url:
        return "Direct"
    parsed = urllib.parse.urlsplit(proxy_url)
    return f"{parsed.scheme}://{parsed.hostname}:{parsed.port}" if parsed.port else (parsed.hostname or "Proxy")


def _socks5_connect(proxy_host, proxy_port, target_host, target_port, username=None, password=None, timeout=15):
    sock = socket.create_connection((proxy_host, proxy_port), timeout=timeout)
    sock.sendall(b"\x05\x02\x00\x02" if username is not None else b"\x05\x01\x00")
    ver, method = sock.recv(2)
    if ver != 5 or method == 0xFF:
        sock.close()
        raise ConnectionError("SOCKS5 handshake rejected")

    if method == 0x02:
        u = (username or "").encode("utf-8")
        p = (password or "").encode("utf-8")
        sock.sendall(bytes([1, len(u)]) + u + bytes([len(p)]) + p)
        _, auth_status = sock.recv(2)
        if auth_status != 0:
            sock.close()
            raise PermissionError("SOCKS5 authentication failed")

    host_bytes = target_host.encode("utf-8")
    sock.sendall(b"\x05\x01\x00\x03" + bytes([len(host_bytes)]) + host_bytes + struct.pack("!H", target_port))
    resp = sock.recv(4)
    if len(resp) < 4 or resp[1] != 0:
        sock.close()
        raise ConnectionError(f"SOCKS5 connect failed (code {resp[1] if len(resp) > 1 else 'unknown'})")

    atyp = resp[3]
    if atyp == 1:
        sock.recv(6)
    elif atyp == 3:
        sock.recv(sock.recv(1)[0] + 2)
    elif atyp == 4:
        sock.recv(18)
    return sock


def fetch_via_socks5(url, headers, proxy_url, timeout=15):
    p = urllib.parse.urlsplit(proxy_url)
    u = urllib.parse.urlsplit(url)
    is_https = u.scheme.lower() == "https"
    t_host = u.hostname
    t_port = u.port or (443 if is_https else 80)
    path = (u.path or "/") + (f"?{u.query}" if u.query else "")

    user = urllib.parse.unquote(p.username) if p.username is not None else None
    pwd = urllib.parse.unquote(p.password or "") if p.username is not None else None

    sock = _socks5_connect(p.hostname, p.port or 1080, t_host, t_port, user, pwd, timeout)
    if is_https:
        sock = ssl.create_default_context().wrap_socket(sock, server_hostname=t_host)

    conn = http.client.HTTPSConnection(t_host, t_port, timeout=timeout) if is_https else http.client.HTTPConnection(t_host, t_port, timeout=timeout)
    conn.sock = sock
    conn.request("GET", path, headers=headers)
    resp = conn.getresponse()
    body = resp.read()
    conn.close()
    return resp.status, resp.reason, body


# ==============================================================================
# AUTO VERSION CHECK & UPDATE ON STARTUP
# ==============================================================================
def load_cached_versions():
    if os.path.isfile(VERSION_CACHE_FILE):
        try:
            with open(VERSION_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULT_VERSIONS)
            for k in DEFAULT_VERSIONS:
                if isinstance(data.get(k), list) and data[k]:
                    merged[k] = data[k][-3:]
            return merged
        except Exception:
            pass
    return dict(DEFAULT_VERSIONS)


def fetch_url_text(url, timeout=5):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def auto_update_versions():
    print(f"{C.YELLOW}{C.BOLD}[ AUTO-UPDATE ]{C.RESET} {C.DIM}Checking latest versions...{C.RESET}")
    versions = load_cached_versions()
    updated_count = 0

    try:
        raw = fetch_url_text("https://versionhistory.googleapis.com/v1/chrome/platforms/android/channels/stable/versions")
        data = json.loads(raw)
        vers = [v["version"] for v in data.get("versions", []) if "version" in v]
        if vers:
            latest = list(reversed(vers[:3]))
            if latest != versions["chrome"]:
                versions["chrome"] = latest
                updated_count += 1
    except Exception:
        pass

    app_sources = [
        ("facebook", "https://facebook.en.uptodown.com/android/versions", r"\b(\d{3}\.\d+\.\d+\.\d+\.\d+)\b"),
        ("messenger", "https://facebook-messenger.en.uptodown.com/android/versions", r"\b(\d{3}\.\d+\.\d+\.\d+\.\d+)\b"),
        ("instagram", "https://instagram.en.uptodown.com/android/versions", r"\b(\d{3}\.\d+\.\d+\.\d+\.\d+)\b"),
        ("tiktok", "https://tiktok.en.uptodown.com/android/versions", r"\b(\d{2}\.\d+\.\d+)\b"),
    ]
    for key, url, pattern in app_sources:
        try:
            html = fetch_url_text(url)
            found = []
            for m in re.findall(pattern, html):
                if m not in found:
                    found.append(m)
                if len(found) == 3:
                    break
            if found:
                latest = list(reversed(found))
                if latest != versions[key]:
                    versions[key] = latest
                    updated_count += 1
        except Exception:
            pass

    try:
        with open(VERSION_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(versions, f, indent=2)
    except Exception:
        pass

    tag = f"{C.GREEN}[UPDATED]{C.RESET}" if updated_count > 0 else f"{C.GREEN}[READY]{C.RESET}"
    if is_mobile_screen():
        print(f"  {tag} Chrome {versions['chrome'][-1]} | FB {versions['facebook'][-1]}")
        print(f"          IG {versions['instagram'][-1]} | TT {versions['tiktok'][-1]}\n")
    else:
        print(f"  {tag} Chrome {versions['chrome'][-1]} | FB {versions['facebook'][-1]} | IG {versions['instagram'][-1]} | TT {versions['tiktok'][-1]}\n")
    return versions


# ==============================================================================
# STRICT MULTI-SOURCE GEO-IP DETECTION
# ==============================================================================
def build_opener(proxy_url=""):
    if not proxy_url:
        return urllib.request.build_opener(), None
    parsed = urllib.parse.urlsplit(proxy_url)
    clean_proxy = f"{parsed.scheme}://{parsed.hostname}:{parsed.port}" if parsed.port else f"{parsed.scheme}://{parsed.hostname}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": clean_proxy, "https": clean_proxy}))
    proxy_auth = None
    if parsed.username is not None:
        creds = f"{urllib.parse.unquote(parsed.username)}:{urllib.parse.unquote(parsed.password or '')}"
        proxy_auth = "Basic " + base64.b64encode(creds.encode()).decode("ascii")
    return opener, proxy_auth


def _fetch_json_via_proxy(url, proxy_url="", timeout=7):
    headers = {"User-Agent": "Mozilla/5.0"}
    if proxy_url.startswith("socks5"):
        _, _, body = fetch_via_socks5(url, headers, proxy_url, timeout=timeout)
        return json.loads(body.decode("utf-8"))
    opener, proxy_auth = build_opener(proxy_url)
    if proxy_auth:
        headers["Proxy-Authorization"] = proxy_auth
    req = urllib.request.Request(url, headers=headers)
    with opener.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_country_from_proxy(proxy_url):
    if not proxy_url:
        return ""
    parsed = urllib.parse.urlsplit(proxy_url)
    user = parsed.username or ""
    host = parsed.hostname or ""
    host_no_tld = ".".join(host.split(".")[:-1]) if "." in host else host

    for text_part in (user, host_no_tld):
        m = re.search(r"(?:region|country|loc|geo)[-_:=]?([A-Za-z]{2})(?:[^A-Za-z]|$)", text_part, re.IGNORECASE)
        if m and m.group(1).upper() in COUNTRY_LOCALES:
            return m.group(1).upper()
        for tok in re.split(r"[-_.:/]+", text_part):
            if len(tok) == 2 and tok.upper() in COUNTRY_LOCALES:
                return tok.upper()
    return ""


def _build_geo_dict(ip, cc, tz=""):
    cc = (cc or "US").upper()
    if cc == "UK":
        cc = "GB"
    locale, short_lang, accept_lang, default_tz = COUNTRY_LOCALES.get(
        cc, (f"en_{cc}", "en", f"en-{cc},en;q=0.9", "UTC")
    )
    return {
        "ip": ip or "Unknown",
        "country": cc,
        "locale": locale,
        "short_lang": short_lang,
        "accept_lang": accept_lang,
        "timezone": tz or default_tz,
    }


def detect_ip_geo(proxy_url=""):
    try:
        d = _fetch_json_via_proxy("http://ip-api.com/json/?fields=status,query,countryCode,timezone", proxy_url)
        if d.get("status") == "success" and d.get("countryCode"):
            return _build_geo_dict(d.get("query"), d.get("countryCode"), d.get("timezone"))
    except Exception:
        pass

    try:
        d = _fetch_json_via_proxy("https://ipwho.is/", proxy_url)
        if d.get("success") and d.get("country_code"):
            tz = (d.get("timezone") or {}).get("id", "")
            return _build_geo_dict(d.get("ip"), d.get("country_code"), tz)
    except Exception:
        pass

    try:
        d = _fetch_json_via_proxy("https://ipinfo.io/json", proxy_url)
        if d.get("country"):
            return _build_geo_dict(d.get("ip"), d.get("country"), d.get("timezone"))
    except Exception:
        pass

    hint_cc = extract_country_from_proxy(proxy_url) or "US"
    return _build_geo_dict(mask_proxy(proxy_url) if proxy_url else "Direct", hint_cc)


# ==============================================================================
# REGION-WEIGHTED & GEO-AWARE USER-AGENT BUILDER
# ==============================================================================
TIER1_WEST = {"US", "CA", "GB", "AU", "NZ", "IE"}
EUROPE_REGIONS = {"NL", "BE", "DE", "AT", "CH", "FR", "ES", "IT", "PT", "SE", "NO", "DK", "FI", "PL", "CZ", "HU", "RO", "GR", "TR", "UA"}


def pick_android_device(country="US"):
    cc = (country or "US").upper()
    if cc in TIER1_WEST:
        w = [93, 7]
    elif cc in EUROPE_REGIONS:
        w = [70, 30]
    else:
        w = [50, 50]
    pool = random.choices([ANDROID_PRIMARY_MODELS, ANDROID_SECONDARY_MODELS], weights=w, k=1)[0]
    return random.choice(pool)


def localize_samsung_code(device_name, device_code, country):
    if not device_name.startswith("Samsung"):
        return device_code
    cc = (country or "US").upper()
    if cc in ("US", "CA"):
        return device_code[:-1] + "U" if device_code.endswith("B") else device_code
    return device_code[:-1] + "B" if device_code.endswith("U") else device_code


def pick_app_for_region(country):
    cc = (country or "US").upper()
    if cc in TIER1_WEST:
        w = [42, 8, 30, 15, 3, 2]
    elif cc in EUROPE_REGIONS:
        w = [41, 9, 29, 16, 3, 2]
    else:
        w = [45, 10, 25, 15, 3, 2]
    return random.choices(["Facebook", "Messenger", "Instagram", "TikTok", "Chrome", "Safari"], weights=w, k=1)[0]


def build_app_schedule(total):
    if total < 5:
        return [pick_app_for_region("US") for _ in range(total)]
    fb = max(1, round(total * 0.42))
    ig = max(1, round(total * 0.30))
    tt = max(1, round(total * 0.15))
    msg = max(1, round(total * 0.08))
    br = max(0, total - (fb + ig + tt + msg))
    sched = (
        ["Facebook"] * fb
        + ["Instagram"] * ig
        + ["TikTok"] * tt
        + ["Messenger"] * msg
        + [random.choice(["Chrome", "Safari"]) for _ in range(br)]
    )
    while len(sched) > total:
        sched.pop()
    while len(sched) < total:
        sched.append("Facebook")
    random.shuffle(sched)
    return sched


def build_geo_user_agent(geo, versions, forced_app=None):
    country = geo["country"]
    app = forced_app if forced_app else pick_app_for_region(country)

    if app == "Safari":
        is_ios = True
    elif app == "Chrome":
        is_ios = False
    else:
        if country in TIER1_WEST:
            ios_prob = 0.55
        elif country in EUROPE_REGIONS:
            ios_prob = 0.40
        else:
            ios_prob = 0.25
        is_ios = random.random() < ios_prob

    locale = geo["locale"]
    short_lang = geo["short_lang"]

    if is_ios:
        device_name, device_code, ios_list = random.choice(IPHONE_MODELS)
        os_ver = random.choice(ios_list)
        ios_dot = os_ver.replace("_", ".")
        ios_major_minor = ".".join(ios_dot.split(".")[:2])
        base = (
            f"Mozilla/5.0 (iPhone; CPU iPhone OS {os_ver} like Mac OS X) "
            f"AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/21G93"
        )
        if app == "Safari":
            ua = (
                f"Mozilla/5.0 (iPhone; CPU iPhone OS {os_ver} like Mac OS X) "
                f"AppleWebKit/605.1.15 (KHTML, like Gecko) Version/{ios_major_minor} "
                f"Mobile/15E148 Safari/604.1"
            )
        elif app == "Facebook":
            ver = random.choice(versions["facebook"])
            ua = (
                f"{base} [FBAN/FBIOS;FBAV/{ver};FBBV/{random.randint(600000000, 699999999)};"
                f"FBDV/{device_code};FBMD/iPhone;FBSN/iOS;FBSV/{ios_dot};"
                f"FBSS/3;FBID/phone;FBLC/{locale};FBOP/5]"
            )
        elif app == "Messenger":
            ver = random.choice(versions["messenger"])
            ua = (
                f"{base} [FBAN/MessengerForiOS;FBAV/{ver};"
                f"FBDV/{device_code};FBSN/iOS;FBSV/{ios_dot};FBLC/{locale};]"
            )
        elif app == "Instagram":
            ver = random.choice(versions["instagram"])
            ua = (
                f"{base} Instagram {ver} "
                f"({device_code}; iOS {ios_dot}; {locale}; {short_lang}; scale=3.00; 1290x2796; {random.randint(600000000, 699999999)})"
            )
        else:
            ver = random.choice(versions["tiktok"])
            ua = (
                f"{base} musical_ly_{ver} JsSdk/2.0 NetType/WIFI "
                f"Channel/App Store ByteLocale/{short_lang} Region/{country}"
            )
        return f"iOS {ios_dot} ({device_name})", app, ua

    device_name, device_code, and_list = pick_android_device(country)
    device_code = localize_samsung_code(device_name, device_code, country)
    os_ver = random.choice(and_list)
    chrome_ver = random.choice(versions["chrome"])

    if app == "Chrome":
        ua = (
            f"Mozilla/5.0 (Linux; Android {os_ver}; {device_code}) "
            f"AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_ver} Mobile Safari/537.36"
        )
        return f"Android {os_ver} ({device_name})", app, ua

    base = (
        f"Mozilla/5.0 (Linux; Android {os_ver}; {device_code}; wv) "
        f"AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 "
        f"Chrome/{chrome_ver} Mobile Safari/537.36"
    )
    if app == "Facebook":
        ver = random.choice(versions["facebook"])
        ua = f"{base} [FB_IAB/FB4A;FBAV/{ver};FBLC/{locale};]"
    elif app == "Messenger":
        ver = random.choice(versions["messenger"])
        ua = f"{base} [FB_IAB/FB4A;FBAN/Orca-Android;FBAV/{ver};FBLC/{locale};]"
    elif app == "Instagram":
        ver = random.choice(versions["instagram"])
        ua = (
            f"{base} Instagram {ver} Android "
            f"(34/{os_ver}; 420dpi; 1080x2400; {device_code}; {locale}; {random.randint(600000000, 699999999)})"
        )
    else:
        ver = random.choice(versions["tiktok"])
        ua = (
            f"{base} BytedanceWebview/d8a21c6 musical_ly_{ver} "
            f"ByteLocale/{short_lang} Region/{country}"
        )
    return f"Android {os_ver} ({device_name})", app, ua


# ==============================================================================
# INPUT, PARSING & PACERS
# ==============================================================================
def ask(color, label, default="", allow_back=False):
    parts = []
    if default != "":
        parts.append(f"Enter={default}")
    if allow_back:
        parts.append("#=Back")
    hint = f" {C.DIM}[{' | '.join(parts)}]{C.RESET}" if parts else ""
    try:
        val = input(f"{color}{label}{C.RESET}{hint}: ").strip()
        if allow_back and val.lower() in ("#", "b", "back"):
            return BACK_TOKEN
        return val if val != "" else str(default)
    except EOFError:
        return str(default)


def parse_referers(raw_ref):
    s = raw_ref.strip()
    if not s or s.lower() == "auto":
        return []
    refs = []
    for item in s.split(","):
        u = item.strip()
        if u:
            refs.append(u if u.startswith(("http://", "https://")) else "https://" + u)
    return refs


def _to_seconds(token):
    t = token.strip().lower()
    mult = 1.0
    if t.endswith("h"):
        mult = 3600.0
        t = t[:-1].strip()
    elif t.endswith("m"):
        mult = 60.0
        t = t[:-1].strip()
    elif t.endswith("s"):
        t = t[:-1].strip()
    return max(0.0, float(t) * mult)


def parse_delay(raw_delay):
    s = raw_delay.strip()
    if "-" in s:
        parts = s.split("-", 1)
        try:
            a = _to_seconds(parts[0])
            b = max(a, _to_seconds(parts[1]))
            return a, b
        except ValueError:
            return 1.0, 10.0
    try:
        v = _to_seconds(s)
        if v == 0:
            return 0.0, 0.0
        return (1.0, v) if v >= 1.0 else (0.0, v)
    except ValueError:
        return 1.0, 10.0


def parse_int_range(raw_val, default_min=3, default_max=10):
    s = raw_val.strip()
    if "-" in s:
        parts = s.split("-", 1)
        try:
            a = max(1, int(parts[0].strip()))
            b = max(a, int(parts[1].strip()))
            return a, b
        except ValueError:
            return default_min, default_max
    try:
        v = max(1, int(s))
        return 1, v
    except ValueError:
        return default_min, default_max


class SmartBurstPacer:
    def __init__(self, total_target, burst_min=3, burst_max=10, gap_min=2.0, gap_max=20.0, cooldown_min=900.0, cooldown_max=2700.0, daily_cap=0):
        self.daily_cap = max(0, int(daily_cap))
        self.effective_total = min(total_target, self.daily_cap) if self.daily_cap > 0 else total_target
        self.burst_min = max(1, int(burst_min))
        self.burst_max = max(self.burst_min, int(burst_max))
        self.gap_min = max(0.0, float(gap_min))
        self.gap_max = max(self.gap_min, float(gap_max))
        self.cooldown_min = max(0.0, float(cooldown_min))
        self.cooldown_max = max(self.cooldown_min, float(cooldown_max))
        self.burst_num = 1
        self.burst_done = 0
        self.burst_target = min(random.randint(self.burst_min, self.burst_max), max(1, self.effective_total))

    def record_step(self):
        self.burst_done += 1

    def status_label(self):
        return f"Burst #{self.burst_num} ({self.burst_done}/{self.burst_target})"

    def _next_intra_gap(self):
        if self.gap_max <= self.gap_min:
            return round(self.gap_min, 1)
        split = self.gap_min + (self.gap_max - self.gap_min) * 0.35
        if random.random() < 0.60:
            return round(random.uniform(self.gap_min, split), 1)
        return round(random.uniform(split, self.gap_max), 1)

    def next_wait(self, remaining):
        if remaining <= 0:
            return "done", 0.0
        if self.burst_done >= self.burst_target:
            cd = round(random.uniform(self.cooldown_min, self.cooldown_max), 1)
            self.burst_num += 1
            self.burst_done = 0
            self.burst_target = min(random.randint(self.burst_min, self.burst_max), remaining)
            return "cooldown", cd
        return "intra", self._next_intra_gap()

    def to_dict(self):
        return {
            "type": "burst",
            "total_target": self.effective_total,
            "burst_min": self.burst_min,
            "burst_max": self.burst_max,
            "gap_min": self.gap_min,
            "gap_max": self.gap_max,
            "cooldown_min": self.cooldown_min,
            "cooldown_max": self.cooldown_max,
            "daily_cap": self.daily_cap,
        }


FALLBACK_TZ_OFFSETS = {
    "America/New_York": -5.0, "America/Chicago": -6.0, "America/Denver": -7.0,
    "America/Los_Angeles": -8.0, "America/Toronto": -5.0, "Europe/London": 0.0,
    "Europe/Amsterdam": 1.0, "Europe/Berlin": 1.0, "Europe/Paris": 1.0,
    "Europe/Madrid": 1.0, "Asia/Kolkata": 5.5, "Asia/Dhaka": 6.0,
    "Asia/Tokyo": 9.0, "Australia/Sydney": 10.0,
}


def get_local_time_in_tz(tz_name):
    try:
        from zoneinfo import ZoneInfo
        now = datetime.datetime.now(ZoneInfo(tz_name))
        return now, now.hour
    except Exception:
        offset_h = FALLBACK_TZ_OFFSETS.get(tz_name, 0.0)
        tz = datetime.timezone(datetime.timedelta(hours=offset_h))
        now = datetime.datetime.now(tz)
        return now, now.hour


class TimezoneSchedulePacer:
    def __init__(self, total_target, duration_sec, tz_name="America/New_York"):
        self.effective_total = max(1, int(total_target))
        self.duration_sec = max(60.0, float(duration_sec))
        self.tz_name = tz_name
        self.start_ts = time.perf_counter()
        self.end_ts = self.start_ts + self.duration_sec
        self.burst_num = 1
        self.burst_target = self.effective_total

    def record_step(self):
        pass

    def phase_info(self):
        now_dt, hr = get_local_time_in_tz(self.tz_name)
        time_str = now_dt.strftime("%I:%M %p")
        if 9 <= hr < 22:
            return time_str, "Daytime", (0.45, 0.85)
        if 6 <= hr < 9 or 22 <= hr <= 23:
            return time_str, "Transition", (0.85, 1.35)
        return time_str, "Night", (1.80, 3.20)

    def status_label(self):
        t_str, phase, _ = self.phase_info()
        return f"TZ {t_str} | {phase}"

    def next_wait(self, remaining):
        if remaining <= 0:
            return "done", 0.0
        rem_time = max(1.0, self.end_ts - time.perf_counter())
        base_avg = rem_time / remaining
        _, _, (low_m, high_m) = self.phase_info()
        delay = round(max(1.0, min(rem_time, base_avg * random.uniform(low_m, high_m))), 1)
        return "schedule", delay

    def to_dict(self):
        return {
            "type": "schedule",
            "total_target": self.effective_total,
            "duration_sec": self.duration_sec,
            "tz_name": self.tz_name,
        }


def pacer_from_dict(d):
    if not d:
        return None
    if d.get("type") == "burst":
        return SmartBurstPacer(
            total_target=d["total_target"],
            burst_min=d["burst_min"],
            burst_max=d["burst_max"],
            gap_min=d["gap_min"],
            gap_max=d["gap_max"],
            cooldown_min=d["cooldown_min"],
            cooldown_max=d["cooldown_max"],
            daily_cap=d.get("daily_cap", 0),
        )
    if d.get("type") == "schedule":
        return TimezoneSchedulePacer(
            total_target=d["total_target"],
            duration_sec=d["duration_sec"],
            tz_name=d["tz_name"],
        )
    return None


def configure_timezone_schedule(total_target):
    print(f"\n  {C.CYAN}{C.BOLD}[ TIMEZONE SCHEDULE ]{C.RESET}  {C.DIM}('#' = Back){C.RESET}")
    print(f"  {C.DIM}Presets: US, GB, CA, NL, DE{C.RESET}")
    raw_tz, raw_dur, s_step = "US", "24h", 0
    while s_step <= 1:
        if s_step == 0:
            ans = ask(C.CYAN, "  a. Country/Timezone", raw_tz, allow_back=True)
            if ans == BACK_TOKEN:
                return BACK_TOKEN
            raw_tz = ans
            s_step = 1
        elif s_step == 1:
            ans = ask(C.YELLOW, "  b. Duration (24h, 12h, 6h)", raw_dur, allow_back=True)
            if ans == BACK_TOKEN:
                s_step = 0
                continue
            raw_dur = ans
            s_step = 2

    cc = raw_tz.strip().upper()
    tz_name = COUNTRY_LOCALES[cc][3] if cc in COUNTRY_LOCALES else raw_tz.strip()
    try:
        dur_sec = max(60.0, _to_seconds(raw_dur))
    except Exception:
        dur_sec = 86400.0
    return TimezoneSchedulePacer(total_target=total_target, duration_sec=dur_sec, tz_name=tz_name)


def configure_smart_burst(total_target):
    print(f"\n  {C.CYAN}{C.BOLD}[ SMART BURST PACING ]{C.RESET}  {C.DIM}('#' = Back){C.RESET}")
    raw_burst, raw_gap, raw_cooldown, raw_cap = "3-10", "2-20", "15m-45m", "0"
    b_step = 0
    while b_step <= 3:
        if b_step == 0:
            ans = ask(C.CYAN, "  a. Burst wave size", raw_burst, allow_back=True)
            if ans == BACK_TOKEN:
                return BACK_TOKEN
            raw_burst = ans
            b_step = 1
        elif b_step == 1:
            ans = ask(C.YELLOW, "  b. Intra-burst gap (s)", raw_gap, allow_back=True)
            if ans == BACK_TOKEN:
                b_step = 0
                continue
            raw_gap = ans
            b_step = 2
        elif b_step == 2:
            ans = ask(C.MAGENTA, "  c. Cooldown break", raw_cooldown, allow_back=True)
            if ans == BACK_TOKEN:
                b_step = 1
                continue
            raw_cooldown = ans
            b_step = 3
        elif b_step == 3:
            ans = ask(C.GREEN, "  d. Safety cap (0=none)", raw_cap, allow_back=True)
            if ans == BACK_TOKEN:
                b_step = 2
                continue
            raw_cap = ans
            b_step = 4

    b_min, b_max = parse_int_range(raw_burst, 3, 10)
    g_min, g_max = parse_delay(raw_gap)
    c_min, c_max = parse_delay(raw_cooldown)
    try:
        cap = max(0, int(raw_cap))
    except ValueError:
        cap = 0

    return SmartBurstPacer(
        total_target=total_target, burst_min=b_min, burst_max=b_max,
        gap_min=g_min, gap_max=g_max, cooldown_min=c_min, cooldown_max=c_max, daily_cap=cap,
    )


# ==============================================================================
# SAVE CONFIG & AUTO-RESUME STATE
# ==============================================================================
def save_last_config(cfg):
    try:
        with open(LAST_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass


def load_last_config():
    if os.path.isfile(LAST_CONFIG_FILE):
        try:
            with open(LAST_CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("urls"):
                return data
        except Exception:
            pass
    return None


def save_resume_state(state):
    try:
        with open(RESUME_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
    except Exception:
        pass


def load_resume_state():
    if os.path.isfile(RESUME_STATE_FILE):
        try:
            with open(RESUME_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("done", 0) < data.get("total", 0):
                return data
        except Exception:
            pass
    return None


def clear_resume_state():
    try:
        if os.path.isfile(RESUME_STATE_FILE):
            os.remove(RESUME_STATE_FILE)
    except Exception:
        pass


# ==============================================================================
# TELEGRAM NOTIFICATION & SUMMARY
# ==============================================================================
def load_telegram_config():
    if os.path.isfile(TELEGRAM_CONFIG_FILE):
        try:
            with open(TELEGRAM_CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("bot_token") and data.get("chat_id"):
                return data
        except Exception:
            pass
    return None


def _tg_esc(val):
    return html.escape(str(val), quote=False)


def _tg_progress_bar(done, total, width=10):
    if total <= 0:
        return "░" * width
    filled = max(0, min(width, int(round((done / float(total)) * width))))
    return ("█" * filled) + ("░" * (width - filled))


def _tg_mode_label(cfg, pacer=None):
    if cfg.get("funnel_urls"):
        return "🪜 3-Step Funnel Mode"
    if isinstance(pacer, TimezoneSchedulePacer) or (cfg.get("pacer") or {}).get("type") == "schedule":
        return "🗓️ Schedule Mode (24h/12h)"
    if isinstance(pacer, SmartBurstPacer) or (cfg.get("pacer") or {}).get("type") == "smart_burst":
        return "⚡ Smart Burst Mode"
    return "🎯 Direct URL Mode"


def _tg_tz_label(cfg, pacer=None):
    if isinstance(pacer, TimezoneSchedulePacer):
        t_str, ph, _ = pacer.phase_info()
        return f"{pacer.tz_name} ({t_str} • {ph})"
    p_dict = cfg.get("pacer") or {}
    if p_dict.get("type") == "schedule" and p_dict.get("tz_name"):
        return str(p_dict["tz_name"])
    return "Auto (Geo-IP per Proxy)"


def _tg_targets_block(cfg):
    funnel = cfg.get("funnel_urls")
    if funnel and len(funnel) >= 3:
        return (
            "🪜 <b>Funnel Steps:</b>\n"
            f"  1️⃣ <code>{_tg_esc(funnel[0])}</code>\n"
            f"  2️⃣ <code>{_tg_esc(funnel[1])}</code>\n"
            f"  3️⃣ <code>{_tg_esc(funnel[2])}</code>"
        )
    urls = cfg.get("urls") or []
    if not urls:
        return "🎯 <b>Target URL:</b> <i>N/A</i>"
    if len(urls) == 1:
        return f"🎯 <b>Target URL:</b>\n  🔗 <code>{_tg_esc(urls[0])}</code>"
    lines = [f"🎯 <b>Target URLs ({len(urls)}):</b>"]
    for idx, u in enumerate(urls[:5], 1):
        lines.append(f"  {idx}. 🔗 <code>{_tg_esc(u)}</code>")
    if len(urls) > 5:
        lines.append(f"  <i>...and {len(urls) - 5} more</i>")
    return "\n".join(lines)


def send_telegram_message(bot_token, chat_id, message_text, parse_mode="HTML"):
    api_url = f"https://api.telegram.org/bot{bot_token.strip()}/sendMessage"
    params = {
        "chat_id": str(chat_id).strip(),
        "text": message_text,
        "disable_web_page_preview": "true",
    }
    if parse_mode:
        params["parse_mode"] = parse_mode
    payload = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(api_url, data=payload, method="POST")
    try:
        with _tg_urlopen(req, timeout=10) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            return bool(res.get("ok"))
    except urllib.error.HTTPError:
        if parse_mode:
            # Fallback to plain text if HTML formatting is rejected
            return send_telegram_message(bot_token, chat_id, re.sub(r"<[^>]+>", "", message_text), parse_mode=None)
        raise


def _mask_token(tok):
    if not tok or len(tok) < 12:
        return tok
    return f"{tok[:6]}...{tok[-6:]}"


def configure_telegram_interactive():
    print_section("[ TELEGRAM ALERT SETUP ]", C.CYAN)
    print(f"  {C.DIM}Bot Token (@BotFather) & Chat/Channel ID (@channel or -100...).{C.RESET}")
    print(f"  {C.DIM}Type 'clear' to disable, or '#' to go back.{C.RESET}\n")
    existing = load_telegram_config() or {}
    saved_tok = existing.get("bot_token", "")
    tok_hint = _mask_token(saved_tok) if saved_tok else ""
    token = ask(C.CYAN, "  1. Bot Token", tok_hint, allow_back=True)
    if token == BACK_TOKEN:
        return
    if token == tok_hint and saved_tok:
        token = saved_tok
    if token.lower() in ("clear", "none", "off"):
        if os.path.isfile(TELEGRAM_CONFIG_FILE):
            os.remove(TELEGRAM_CONFIG_FILE)
        print(f"  {C.YELLOW}[DISABLED]{C.RESET} Telegram alerts turned off.\n")
        return
    chat_id = ask(C.CYAN, "  2. Chat/Channel ID", existing.get("chat_id", ""), allow_back=True)
    if chat_id == BACK_TOKEN:
        return

    cfg = {"bot_token": token.strip(), "chat_id": chat_id.strip()}
    try:
        with open(TELEGRAM_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        print(f"  {C.GREEN}[SAVED]{C.RESET} Testing Telegram signal...")
        test_msg = (
            "✅ <b>Traffic Simulator Bot — Connected!</b>\n\n"
            "🔔 Telegram alerts are now <b>ON</b>.\n"
            "📡 You will receive Start, Milestone, Error &amp; Completion updates here.\n"
            "💡 <i>Tip: Send</i> <code>/status</code> <i>anytime during a run for live progress.</i>"
        )
        if send_telegram_message(cfg["bot_token"], cfg["chat_id"], test_msg):
            print(f"  {C.GREEN}[OK]{C.RESET} Test signal delivered!\n")
        else:
            print(f"  {C.RED}[ERROR]{C.RESET} Telegram API returned ok=False.\n")
    except Exception as err:
        print(f"  {C.RED}[ERROR]{C.RESET} Failed: {err}\n")


def _tg_urlopen(req, timeout=10):
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.URLError as err:
        if "CERTIFICATE_VERIFY_FAILED" in str(err):
            return urllib.request.urlopen(req, timeout=timeout, context=ssl._create_unverified_context())
        raise


def send_telegram_safe(text_msg):
    tg = load_telegram_config()
    if not tg:
        return False
    try:
        return send_telegram_message(tg["bot_token"], tg["chat_id"], text_msg)
    except Exception:
        return False


class TelegramStatusMonitor:
    """
    Background listener for '/status' command on Telegram (read-only progress report).
    """

    def __init__(self, state_dict):
        self.state = state_dict
        self.stop_event = threading.Event()
        self.thread = None
        self.tg = load_telegram_config()
        self.offset = 0

    def format_status(self):
        s = self.state
        done = s.get("done", 0)
        tot = s.get("total", 0)
        pct = round((done * 100.0 / tot), 1) if tot else 0.0
        bar = _tg_progress_bar(done, tot)
        elapsed = _fmt_time(time.perf_counter() - s.get("start_ts", time.perf_counter())).strip()
        tz_live = s.get("tz_fn")() if callable(s.get("tz_fn")) else s.get("timezone", "Auto")
        lines = [
            "📡 <b>Live Status — Traffic Simulator Bot</b>",
            "",
            f"⚙️ <b>Mode:</b> {_tg_esc(s.get('mode', 'Direct URL Mode'))}",
            f"🔄 <b>Phase:</b> {_tg_esc(s.get('phase', 'Running'))}",
            f"🌍 <b>Timezone:</b> {_tg_esc(tz_live)}",
            f"🛡️ <b>Proxy:</b> {_tg_esc(s.get('proxy', 'Direct'))}",
            "",
            f"📈 <b>Progress:</b> {done} / {tot} (<b>{pct}%</b>)",
            f"<code>[{bar}]</code>",
            f"✅ <b>Success:</b> {s.get('ok', 0)}  |  ❌ <b>Error:</b> {s.get('err', 0)}",
        ]
        if s.get("last_hit"):
            lines.append(f"🌐 <b>Last Hit:</b> {_tg_esc(s['last_hit'])}")
        lines.append(f"⏱️ <b>Elapsed:</b> {_tg_esc(elapsed)}")
        if s.get("targets_block"):
            lines.append("")
            lines.append(s["targets_block"])
        return "\n".join(lines)

    def _poll_loop(self):
        token = self.tg["bot_token"].strip()
        allowed_chat = str(self.tg["chat_id"]).strip()
        try:
            url0 = f"https://api.telegram.org/bot{token}/getUpdates?timeout=0"
            with _tg_urlopen(urllib.request.Request(url0), timeout=6) as r:
                d0 = json.loads(r.read().decode("utf-8"))
                res0 = d0.get("result", [])
                if res0:
                    self.offset = res0[-1]["update_id"] + 1
        except Exception:
            pass

        while not self.stop_event.is_set():
            try:
                url = f"https://api.telegram.org/bot{token}/getUpdates?offset={self.offset}&timeout=4"
                with _tg_urlopen(urllib.request.Request(url), timeout=8) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                for upd in data.get("result", []):
                    self.offset = upd["update_id"] + 1
                    msg = upd.get("message") or upd.get("channel_post") or {}
                    cid = str((msg.get("chat") or {}).get("id", ""))
                    txt = (msg.get("text") or "").strip().lower()
                    if cid == allowed_chat and txt.startswith("/status"):
                        send_telegram_message(token, allowed_chat, self.format_status())
            except Exception:
                pass
            self.stop_event.wait(1.5)

    def start(self):
        if not self.tg:
            return
        self.thread = threading.Thread(target=self._poll_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()


def notify_telegram_completion(ok_count, fail_count, rate, avg_ms, app_hits, url_hits, log_file, meta=None):
    tg = load_telegram_config()
    if not tg:
        return
    meta = meta or {}
    mode_lbl = meta.get("mode", "Direct URL Mode")
    tz_lbl = meta.get("timezone", "Auto")
    dur_str = meta.get("duration", "0.0s")
    app_emojis = {
        "Facebook": "🔵",
        "Instagram": "🟣",
        "TikTok": "🎵",
        "Messenger": "💬",
        "Chrome": "🟢",
        "Safari": "🧭",
    }
    lines = [
        "🏁 <b>Traffic Simulator Bot — Completed!</b>",
        "",
        f"⚙️ <b>Mode:</b> {_tg_esc(mode_lbl)}",
        f"🌍 <b>Timezone:</b> {_tg_esc(tz_lbl)}",
        f"⏱️ <b>Duration:</b> {_tg_esc(dur_str)}  |  ⚡ <b>Avg Latency:</b> {avg_ms} ms",
        "",
        "📊 <b>Results:</b>",
        f"  ✅ <b>Success:</b> {ok_count}  |  ❌ <b>Error:</b> {fail_count}  |  📈 <b>Rate:</b> {rate}%",
        "",
        "📱 <b>Traffic Sources:</b>",
    ]
    for k, v in sorted(app_hits.items(), key=lambda x: -x[1]):
        em = app_emojis.get(k, "•")
        lines.append(f"  {em} {_tg_esc(k)}: <b>{v}</b>")
    lines.append("")
    lines.append("🎯 <b>Target URLs:</b>")
    for u, c in url_hits.items():
        lines.append(f"  🔗 <code>{_tg_esc(u)}</code> — <b>{c} hits</b>")
    if log_file:
        lines.append("")
        lines.append(f"📄 <b>CSV Log:</b> <code>{_tg_esc(log_file)}</code>")
    try:
        if send_telegram_message(tg["bot_token"], tg["chat_id"], "\n".join(lines)):
            print(f"  {C.GREEN}[TELEGRAM]{C.RESET} Completion signal sent!")
    except Exception as err:
        print(f"  {C.YELLOW}[TELEGRAM WARN]{C.RESET} {err}")


# ==============================================================================
# GITHUB SELF-UPDATER (PUBLIC & PRIVATE REPO SUPPORT)
# ==============================================================================
def load_github_config():
    if os.path.isfile(GITHUB_CONFIG_FILE):
        try:
            with open(GITHUB_CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("raw_url"):
                return data
        except Exception:
            pass
    return None


def _extract_script_version(code_text):
    m = re.search(r"""^SCRIPT_VERSION\s*=\s*["']([^"']+)["']""", code_text, re.MULTILINE)
    return m.group(1).strip() if m else ""


def _ver_tuple(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except Exception:
        return (0,)


def run_github_self_update():
    print_section(f"[ GITHUB SELF-UPDATER (Current v{SCRIPT_VERSION}) ]", C.CYAN)
    print(f"  {C.DIM}Works with Public or Private GitHub Raw URLs.{C.RESET}")
    print(f"  {C.DIM}Type 'clear' in Raw URL to reset, or '#' to go back.{C.RESET}\n")

    existing = load_github_config() or {}
    raw_url = ask(C.CYAN, "  1. GitHub Raw URL", existing.get("raw_url", ""), allow_back=True)
    if raw_url == BACK_TOKEN:
        return False
    if raw_url.lower() in ("clear", "none", "off"):
        if os.path.isfile(GITHUB_CONFIG_FILE):
            os.remove(GITHUB_CONFIG_FILE)
        print(f"  {C.YELLOW}[CLEARED]{C.RESET} GitHub update config removed.\n")
        return False
    if not raw_url.startswith(("http://", "https://")):
        print(f"  {C.RED}[ERROR]{C.RESET} Invalid URL.\n")
        return False

    saved_tok = existing.get("token", "")
    tok_hint = _mask_token(saved_tok) if saved_tok else "none"
    token = ask(C.YELLOW, "  2. GitHub Token (Enter = Public / keep)", tok_hint, allow_back=True)
    if token == BACK_TOKEN:
        return False
    if token == tok_hint and saved_tok:
        token = saved_tok
    elif token.lower() == "none":
        token = ""

    cfg = {"raw_url": raw_url.strip(), "token": token.strip()}
    try:
        with open(GITHUB_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass

    print(f"\n  {C.CYAN}[~] Checking remote script...{C.RESET}")
    headers = {"User-Agent": "TrafficSimulatorBot-Updater", "Cache-Control": "no-cache"}
    if cfg["token"]:
        headers["Authorization"] = f"Bearer {cfg['token']}"

    try:
        req = urllib.request.Request(cfg["raw_url"], headers=headers)
        with _tg_urlopen(req, timeout=12) as resp:
            new_code = resp.read().decode("utf-8")
    except Exception as err:
        print(f"  {C.RED}[ERROR]{C.RESET} Download failed: {err}\n")
        return False

    remote_ver = _extract_script_version(new_code)
    if not remote_ver:
        print(f"  {C.RED}[ERROR]{C.RESET} Remote file is not a valid Traffic Simulator Bot script.\n")
        return False

    try:
        compile(new_code, "remote_update.py", "exec")
    except SyntaxError as err:
        print(f"  {C.RED}[ERROR]{C.RESET} Remote script has syntax error: {err}\n")
        return False

    if _ver_tuple(remote_ver) <= _ver_tuple(SCRIPT_VERSION):
        print(f"  {C.GREEN}[UP TO DATE]{C.RESET} You already have the latest version (v{SCRIPT_VERSION}).")
        force = ask(C.YELLOW, "  Re-download and overwrite anyway? (y/n)", "n")
        if force.lower() not in ("y", "yes", "1"):
            print("")
            return False

    script_path = os.path.abspath(__file__)
    backup_path = script_path + ".bak"
    try:
        with open(script_path, "r", encoding="utf-8") as f:
            old_code = f.read()
        with open(backup_path, "w", encoding="utf-8") as f:
            f.write(old_code)
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(new_code)
        print(f"  {C.GREEN}{C.BOLD}[UPDATED]{C.RESET} Updated v{SCRIPT_VERSION} -> v{remote_ver}! (Backup: {os.path.basename(backup_path)})")
        print(f"  {C.CYAN}Restarting script with new version...{C.RESET}\n")
        os.execv(sys.executable, [sys.executable] + sys.argv)
    except Exception as err:
        print(f"  {C.RED}[ERROR]{C.RESET} Could not write update: {err}\n")
        return False


def send_request(url, headers, timeout=15, proxy_url=""):
    start = time.perf_counter()
    try:
        if proxy_url.startswith("socks5"):
            status, reason, _ = fetch_via_socks5(url, headers, proxy_url, timeout=timeout)
            ms = round((time.perf_counter() - start) * 1000, 1)
            return status, reason, ms

        opener, proxy_auth = build_opener(proxy_url)
        req_headers = dict(headers)
        if proxy_auth:
            req_headers["Proxy-Authorization"] = proxy_auth

        req = urllib.request.Request(url, headers=req_headers, method="GET")
        with opener.open(req, timeout=timeout) as resp:
            resp.read()
            ms = round((time.perf_counter() - start) * 1000, 1)
            return resp.status, resp.reason, ms
    except urllib.error.HTTPError as err:
        ms = round((time.perf_counter() - start) * 1000, 1)
        return err.code, err.reason, ms
    except Exception as err:
        ms = round((time.perf_counter() - start) * 1000, 1)
        return f"ERR: {err.__class__.__name__}", str(err), ms


def print_summary(ok_count, fail_count, app_hits, url_hits, log_rows, elapsed_sec=0.0, tg_meta=None):
    log_file = ""
    times = []
    ios_count = 0
    android_count = 0
    countries = {}
    statuses = {}
    if log_rows:
        log_file = f"click_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(log_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(log_rows[0].keys()))
            writer.writeheader()
            writer.writerows(log_rows)
        for r in log_rows:
            if isinstance(r.get("time_ms"), (int, float)):
                times.append(float(r["time_ms"]))
            dev = str(r.get("device", ""))
            if dev.startswith("iOS"):
                ios_count += 1
            elif dev.startswith("Android"):
                android_count += 1
            cc = str(r.get("country", "Unknown"))
            countries[cc] = countries.get(cc, 0) + 1
            st = str(r.get("status", "Unknown"))
            statuses[st] = statuses.get(st, 0) + 1

    total_done = ok_count + fail_count
    rate = round((ok_count * 100.0 / total_done), 1) if total_done else 0.0
    avg_ms = round(sum(times) / len(times), 1) if times else 0.0
    min_ms = round(min(times), 1) if times else 0.0
    max_ms = round(max(times), 1) if times else 0.0
    dur_str = _fmt_time(elapsed_sec).strip() if elapsed_sec > 0 else "0.0s"

    print_section("[ SUMMARY REPORT ]", C.YELLOW)
    print(f"  {C.GREEN}{C.BOLD}[OK]: {ok_count}{C.RESET} | {C.RED}{C.BOLD}[ERR]: {fail_count}{C.RESET} | {C.CYAN}Rate: {rate}%{C.RESET}")
    print(f"  {C.WHITE}Duration :{C.RESET} {C.YELLOW}{dur_str}{C.RESET}  |  {C.WHITE}Total:{C.RESET} {total_done}")
    print(f"  {C.WHITE}Latency  :{C.RESET} avg {C.CYAN}{avg_ms}ms{C.RESET} {C.DIM}({min_ms}–{max_ms}ms){C.RESET}")
    print(f"  {C.WHITE}Devices  :{C.RESET} {C.CYAN}iOS {ios_count}{C.RESET} | {C.GREEN}Android {android_count}{C.RESET}")

    if statuses:
        st_str = ", ".join(f"{k}:{v}" for k, v in sorted(statuses.items(), key=lambda x: -x[1])[:4])
        print(f"  {C.WHITE}Statuses :{C.RESET} {C.DIM}{short_url(st_str, term_width() - 14)}{C.RESET}")

    if countries:
        cc_str = ", ".join(f"{k}:{v}" for k, v in sorted(countries.items(), key=lambda x: -x[1])[:6])
        print(f"  {C.WHITE}Countries:{C.RESET} {GEO_COLOR}{short_url(cc_str, term_width() - 14)}{C.RESET}")

    print(f"\n  {C.MAGENTA}{C.BOLD}Traffic Sources :{C.RESET}")
    for k, v in sorted(app_hits.items(), key=lambda x: -x[1]):
        pct = round((v * 100.0 / total_done), 1) if total_done else 0.0
        pad = " " * max(0, 10 - len(k))
        print(f"    • {format_app(k)}{pad} : {C.WHITE}{C.BOLD}{v}{C.RESET} {C.DIM}({pct}%){C.RESET}")

    print(f"\n  {C.CYAN}{C.BOLD}Hits Per URL    :{C.RESET}")
    url_len = max(20, term_width() - 14)
    for u, c in url_hits.items():
        if is_mobile_screen():
            print(f"    • {C.DIM}{short_url(u, url_len)}{C.RESET} ({C.WHITE}{C.BOLD}{c}{C.RESET})")
        else:
            print(f"    • {C.DIM}{short_url(u, url_len):<{url_len}}{C.RESET} : {C.WHITE}{C.BOLD}{c}{C.RESET}")

    if log_file:
        print(f"\n  {C.GREEN}{C.BOLD}CSV Log :{C.RESET} {C.YELLOW}{short_url(log_file, term_width() - 13)}{C.RESET}")
    tg_meta = dict(tg_meta or {})
    tg_meta["duration"] = dur_str
    notify_telegram_completion(ok_count, fail_count, rate, avg_ms, app_hits, url_hits, log_file, meta=tg_meta)
    print(f"{C.YELLOW}{C.BOLD}" + "=" * term_width() + f"{C.RESET}")


# ==============================================================================
# EXECUTION ENGINE (SUPPORTS FRESH START + AUTO-RESUME + MOBILE LAYOUT)
# ==============================================================================
def setup_run_config(force_smart_burst=False, force_schedule=False, preset_pacer=None):
    mode_lbl = "SCHEDULE" if force_schedule else ("SMART BURST" if force_smart_burst else "DIRECT")
    print(f"\n{C.MAGENTA}{C.BOLD}[ SETUP — {mode_lbl} ]{C.RESET} {C.DIM}('#' = Back){C.RESET}\n")

    urls = []
    total = DEFAULT_CLICKS
    raw_delay = DEFAULT_DELAY
    raw_proxy = find_default_proxy_file()
    raw_ref = "auto"
    pacer = preset_pacer
    step = 0

    while step <= 6:
        if step == 0:
            raw_urls = ask(C.CYAN, "  1. Target URL(s)", ",".join(urls) if urls else "", allow_back=True)
            if raw_urls == BACK_TOKEN:
                return BACK_TOKEN
            parsed_urls = [u if u.startswith(("http://", "https://")) else "https://" + u for u in (x.strip() for x in raw_urls.split(",")) if u]
            if not parsed_urls:
                print(f"  {C.RED}[ERROR]{C.RESET} Enter at least one valid URL.\n")
                continue
            urls = parsed_urls
            step = 1
        elif step == 1:
            ans = ask(C.GREEN, "  2. Total clicks", total, allow_back=True)
            if ans == BACK_TOKEN:
                step = 0
                continue
            try:
                total = max(1, int(ans))
            except ValueError:
                total = DEFAULT_CLICKS
            step = 2
        elif step == 2:
            if force_smart_burst or force_schedule:
                raw_delay = "schedule" if force_schedule else "burst"
                step = 3
                continue
            ans = ask(C.YELLOW, "  3. Delay ('20', '30m', 'burst', '0')", raw_delay, allow_back=True)
            if ans == BACK_TOKEN:
                step = 1
                continue
            raw_delay = ans
            step = 3
        elif step == 3:
            ans = ask(C.MAGENTA, "  4. Proxy IP or .txt file", raw_proxy, allow_back=True)
            if ans == BACK_TOKEN:
                step = 2 if not (force_smart_burst or force_schedule) else 1
                continue
            raw_proxy = ans
            step = 4
        elif step == 4:
            ans = ask(C.YELLOW, "  5. Custom Referer URL(s)", raw_ref, allow_back=True)
            if ans == BACK_TOKEN:
                step = 3
                continue
            raw_ref = ans
            step = 5
        elif step == 5:
            if preset_pacer is not None:
                preset_pacer.effective_total = max(1, int(total))
                pacer = preset_pacer
            elif force_schedule or raw_delay.strip().lower() == "schedule":
                pacer = configure_timezone_schedule(total)
                if pacer == BACK_TOKEN:
                    step = 4
                    continue
            elif force_smart_burst or raw_delay.strip().lower() == "burst":
                pacer = configure_smart_burst(total)
                if pacer == BACK_TOKEN:
                    step = 4
                    continue
            else:
                pacer = None
            step = 6
        elif step == 6:
            confirm = ask(C.GREEN, "  Press Enter to START", "", allow_back=True)
            if confirm == BACK_TOKEN:
                step = 5 if (force_smart_burst or raw_delay.strip().lower() in ("burst", "schedule")) and preset_pacer is None else 4
                continue
            step = 7

    return {
        "urls": urls,
        "total": pacer.effective_total if pacer else total,
        "raw_delay": raw_delay,
        "raw_proxy": raw_proxy,
        "raw_ref": raw_ref,
        "pacer": pacer.to_dict() if pacer else None,
    }


def setup_funnel_config():
    print(f"\n{C.CYAN}{C.BOLD}[ SETUP — 3-STEP FUNNEL ]{C.RESET} {C.DIM}('#' = Back){C.RESET}\n")
    s1, s2, s3 = "", "", ""
    total = DEFAULT_CLICKS
    funnel_gap = "2-5"
    raw_delay = DEFAULT_DELAY
    raw_proxy = find_default_proxy_file()
    raw_ref = "auto"
    pacer = None
    step = 0

    def _norm_u(val):
        u = val.strip()
        if not u:
            return ""
        return u if u.startswith(("http://", "https://")) else "https://" + u

    while step <= 9:
        if step == 0:
            ans = ask(C.CYAN, "  1. Step 1 URL (Entry Page)", s1, allow_back=True)
            if ans == BACK_TOKEN:
                return BACK_TOKEN
            u = _norm_u(ans)
            if not u:
                print(f"  {C.RED}[ERROR]{C.RESET} Enter a valid Step 1 URL.\n")
                continue
            s1 = u
            step = 1
        elif step == 1:
            ans = ask(C.CYAN, "  2. Step 2 URL (Middle Page)", s2, allow_back=True)
            if ans == BACK_TOKEN:
                step = 0
                continue
            u = _norm_u(ans)
            if not u:
                print(f"  {C.RED}[ERROR]{C.RESET} Enter a valid Step 2 URL.\n")
                continue
            s2 = u
            step = 2
        elif step == 2:
            ans = ask(C.CYAN, "  3. Step 3 URL (Final Target)", s3, allow_back=True)
            if ans == BACK_TOKEN:
                step = 1
                continue
            u = _norm_u(ans)
            if not u:
                print(f"  {C.RED}[ERROR]{C.RESET} Enter a valid Step 3 URL.\n")
                continue
            s3 = u
            step = 3
        elif step == 3:
            ans = ask(C.GREEN, "  4. Total Funnel Sessions", total, allow_back=True)
            if ans == BACK_TOKEN:
                step = 2
                continue
            try:
                total = max(1, int(ans))
            except ValueError:
                total = DEFAULT_CLICKS
            step = 4
        elif step == 4:
            ans = ask(C.YELLOW, "  5. Step-to-Step Gap (sec, e.g. 2-5)", funnel_gap, allow_back=True)
            if ans == BACK_TOKEN:
                step = 3
                continue
            funnel_gap = ans.strip() or "2-5"
            step = 5
        elif step == 5:
            ans = ask(C.YELLOW, "  6. Session Delay ('20', '30m', 'burst', 'schedule', '0')", raw_delay, allow_back=True)
            if ans == BACK_TOKEN:
                step = 4
                continue
            raw_delay = ans
            step = 6
        elif step == 6:
            ans = ask(C.MAGENTA, "  7. Proxy IP or .txt file", raw_proxy, allow_back=True)
            if ans == BACK_TOKEN:
                step = 5
                continue
            raw_proxy = ans
            step = 7
        elif step == 7:
            ans = ask(C.YELLOW, "  8. Initial Referer URL(s)", raw_ref, allow_back=True)
            if ans == BACK_TOKEN:
                step = 6
                continue
            raw_ref = ans
            step = 8
        elif step == 8:
            dl = raw_delay.strip().lower()
            if dl == "schedule":
                pacer = configure_timezone_schedule(total)
                if pacer == BACK_TOKEN:
                    step = 7
                    continue
            elif dl == "burst":
                pacer = configure_smart_burst(total)
                if pacer == BACK_TOKEN:
                    step = 7
                    continue
            else:
                pacer = None
            step = 9
        elif step == 9:
            confirm = ask(C.GREEN, "  Press Enter to START Funnel", "", allow_back=True)
            if confirm == BACK_TOKEN:
                step = 8 if raw_delay.strip().lower() in ("burst", "schedule") else 7
                continue
            step = 10

    return {
        "urls": [s1, s2, s3],
        "funnel_urls": [s1, s2, s3],
        "funnel_gap": funnel_gap,
        "total": pacer.effective_total if pacer else total,
        "raw_delay": raw_delay,
        "raw_proxy": raw_proxy,
        "raw_ref": raw_ref,
        "pacer": pacer.to_dict() if pacer else None,
    }


def execute_run(versions, cfg, resume_state=None):
    save_last_config(cfg)
    urls = cfg["urls"]
    funnel_urls = cfg.get("funnel_urls")
    is_funnel = bool(funnel_urls and len(funnel_urls) >= 3)
    f_min, f_max = parse_delay(cfg.get("funnel_gap", "2-5")) if is_funnel else (0.0, 0.0)

    total = int(cfg["total"])
    pacer = pacer_from_dict(cfg.get("pacer"))
    if pacer:
        total = pacer.effective_total
        min_d, max_d = 0.0, 0.0
        delay_txt = f"TZ {pacer.tz_name}" if isinstance(pacer, TimezoneSchedulePacer) else f"Burst {pacer.burst_min}-{pacer.burst_max}"
    else:
        min_d, max_d = parse_delay(cfg.get("raw_delay", DEFAULT_DELAY))
        delay_txt = f"{min_d}s" if min_d == max_d else f"{min_d}s-{max_d}s"

    proxies = load_proxies(cfg.get("raw_proxy", "none"))
    custom_referers = parse_referers(cfg.get("raw_ref", "auto"))
    proxy_txt = f"Gateway ({mask_proxy(proxies[0])})" if len(proxies) == 1 else (f"{len(proxies)} Proxies" if proxies else "Direct (No Proxy)")

    start_idx = 1
    ok_count = 0
    fail_count = 0
    url_hits = {u: 0 for u in (funnel_urls if is_funnel else urls)}
    app_hits = {}
    log_rows = []

    if resume_state:
        start_idx = resume_state["done"] + 1
        ok_count = resume_state["ok_count"]
        fail_count = resume_state["fail_count"]
        url_hits = resume_state.get("url_hits", url_hits)
        app_hits = resume_state.get("app_hits", {})

    mode_lbl = _tg_mode_label(cfg, pacer)
    tz_lbl = _tg_tz_label(cfg, pacer)
    targets_block = _tg_targets_block(cfg)

    run_title = f"3-STEP FUNNEL ({start_idx - 1}/{total} -> {total}) | {delay_txt}" if is_funnel else f"RUNNING ({start_idx - 1}/{total} -> {total}) | {delay_txt}"
    print_section(run_title, C.GREEN)
    if is_funnel:
        print(f"  {C.CYAN}Funnel:{C.RESET} Step 1 -> Step 2 -> Step 3  |  {C.MAGENTA}Proxy:{C.RESET} {proxy_txt}")
    else:
        print(f"  {C.CYAN}URLs :{C.RESET} {len(urls)}  |  {C.MAGENTA}Proxy:{C.RESET} {proxy_txt}")
    print(f"  {C.DIM}Press Ctrl+C anytime to pause/save & exit.{C.RESET}\n")

    live_state = {
        "done": start_idx - 1,
        "total": total,
        "ok": ok_count,
        "err": fail_count,
        "mode": mode_lbl,
        "phase": f"Running ({delay_txt})",
        "timezone": tz_lbl,
        "tz_fn": (lambda: _tg_tz_label(cfg, pacer)),
        "proxy": proxy_txt,
        "targets_block": targets_block,
        "last_hit": "",
        "start_ts": time.perf_counter(),
    }
    tg_monitor = TelegramStatusMonitor(live_state)
    tg_monitor.start()

    start_badge = "▶️ <b>Traffic Simulator Bot — Resumed</b>" if resume_state else "🚀 <b>Traffic Simulator Bot — Started</b>"
    send_telegram_safe(
        f"{start_badge}\n\n"
        f"⚙️ <b>Mode:</b> {_tg_esc(mode_lbl)}\n"
        f"🌍 <b>Timezone:</b> {_tg_esc(tz_lbl)}\n"
        f"🛡️ <b>Proxy:</b> {_tg_esc(proxy_txt)}\n"
        f"📊 <b>Clicks:</b> {start_idx - 1} / {total}\n"
        f"⏱️ <b>Pacing:</b> {_tg_esc(delay_txt)}\n\n"
        f"{targets_block}\n\n"
        f"💡 <i>Send</i> <code>/status</code> <i>anytime for live progress.</i>"
    )

    app_schedule = build_app_schedule(total)
    consecutive_errors = 0
    error_alert_sent = False
    completed_cleanly = False

    try:
        for i in range(start_idx, total + 1):
            proxy_url = random.choice(proxies) if proxies else ""

            print(f"{C.DIM}" + "-" * term_width() + f"{C.RESET}")
            geo = status_step(f"[{i}/{total}] Geo/IP check", detect_ip_geo, proxy_url)
            device, app, ua = build_geo_user_agent(geo, versions, forced_app=app_schedule[i - 1])
            init_ref = random.choice(custom_referers) if custom_referers else APP_REFERERS.get(app, "https://www.google.com/")

            if is_funnel:
                # 3-Step Sequential Funnel: Step 1 -> Step 2 -> Step 3
                step_results = []
                cur_ref = init_ref
                session_ok = True
                last_err_status = ""
                for s_idx, f_url in enumerate(funnel_urls[:3], 1):
                    headers = {
                        "User-Agent": ua,
                        "Accept-Language": geo["accept_lang"],
                        "Referer": cur_ref,
                    }
                    st, rsn, ms = status_step(
                        f"[{i}/{total}] Step {s_idx}/3 {short_url(f_url, 20)}",
                        send_request, f_url, headers, timeout=15, proxy_url=proxy_url
                    )
                    url_hits[f_url] = url_hits.get(f_url, 0) + 1
                    s_ok = isinstance(st, int) and 200 <= st < 400
                    step_results.append((s_idx, f_url, cur_ref, st, ms, s_ok))
                    log_rows.append({
                        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "click_no": f"{i}-S{s_idx}",
                        "result": "SUCCESS" if s_ok else "ERROR",
                        "device": device,
                        "app": app,
                        "country": geo["country"],
                        "locale": geo["locale"],
                        "timezone": geo["timezone"],
                        "exit_ip": geo["ip"],
                        "url": f_url,
                        "referer": cur_ref,
                        "status": st,
                        "time_ms": ms,
                        "user_agent": ua,
                    })
                    if not s_ok:
                        session_ok = False
                        last_err_status = st
                        break
                    cur_ref = f_url
                    if s_idx < 3:
                        sgap = round(random.uniform(f_min, f_max), 1)
                        if sgap > 0:
                            wait_with_progress(sgap, f"Step {s_idx} -> {s_idx + 1}")

                app_hits[app] = app_hits.get(app, 0) + 1
                is_ok = session_ok
                status = step_results[-1][3] if step_results else "ERR"
                url = funnel_urls[-1]
                ok_count += 1 if is_ok else 0
                fail_count += 0 if is_ok else 1

                badge = f"{C.GREEN}{C.BOLD}[OK]{C.RESET}" if is_ok else f"{C.RED}{C.BOLD}[ERR]{C.RESET}"
                dev_color = C.CYAN if device.startswith("iOS") else C.GREEN
                burst_tag = f" {C.CYAN}[{pacer.status_label()}]{C.RESET}" if pacer else ""
                print(f"  {C.WHITE}{C.BOLD}[ FUNNEL {i}/{total} ]{C.RESET}{burst_tag} {badge} {C.DIM}(OK:{ok_count} ERR:{fail_count}){C.RESET}")
                print(f"  {C.DIM}Dev :{C.RESET} {dev_color}{device}{C.RESET}  |  {C.DIM}App:{C.RESET} {format_app(app)}")
                print(f"  {C.DIM}Geo :{C.RESET} {GEO_COLOR}{geo['ip']} ({geo['country']}|{geo['locale']}|{geo['timezone']}){C.RESET}")
                for s_idx, f_url, s_ref, st, ms, s_ok in step_results:
                    sc = C.GREEN if s_ok else C.RED
                    print(f"  {C.DIM}S{s_idx}  :{C.RESET} {sc}{st}{C.RESET} {C.DIM}({ms}ms){C.RESET} {C.CYAN}{short_url(f_url, 28)}{C.RESET}")
            else:
                url = random.choice(urls)
                ref_url = init_ref
                headers = {
                    "User-Agent": ua,
                    "Accept-Language": geo["accept_lang"],
                    "Referer": ref_url,
                }
                status, reason, ms = status_step(f"[{i}/{total}] Requesting {short_url(url, 26)}", send_request, url, headers, timeout=15, proxy_url=proxy_url)

                url_hits[url] = url_hits.get(url, 0) + 1
                app_hits[app] = app_hits.get(app, 0) + 1
                is_ok = isinstance(status, int) and 200 <= status < 400
                ok_count += 1 if is_ok else 0
                fail_count += 0 if is_ok else 1

                badge = f"{C.GREEN}{C.BOLD}[OK]{C.RESET}" if is_ok else f"{C.RED}{C.BOLD}[ERR]{C.RESET}"
                s_color = C.GREEN if is_ok else C.RED
                dev_color = C.CYAN if device.startswith("iOS") else C.GREEN
                burst_tag = f" {C.CYAN}[{pacer.status_label()}]{C.RESET}" if pacer else ""

                if is_mobile_screen():
                    print(f"  {C.WHITE}{C.BOLD}[{i}/{total}]{C.RESET}{burst_tag}")
                    print(f"  {badge} {s_color}{C.BOLD}{status}{C.RESET} {C.DIM}({ms}ms | OK:{ok_count} ERR:{fail_count}){C.RESET}")
                    print(f"  {C.DIM}Dev :{C.RESET} {dev_color}{device}{C.RESET}")
                    print(f"  {C.DIM}App :{C.RESET} {format_app(app)}")
                    print(f"  {C.DIM}Geo :{C.RESET} {GEO_COLOR}{geo['ip']} ({geo['country']}|{geo['locale']}){C.RESET}")
                    print(f"  {C.DIM}TZ  :{C.RESET} {GEO_COLOR}{geo['timezone']}{C.RESET}")
                    print(f"  {C.DIM}URL :{C.RESET} {C.CYAN}{short_url(url)}{C.RESET}")
                    print(f"  {C.DIM}Ref :{C.RESET} {C.YELLOW}{short_url(ref_url)}{C.RESET}")
                else:
                    print(f"  {C.WHITE}{C.BOLD}[ CLICK {i} / {total} ]{C.RESET}{burst_tag}  {badge}  {s_color}{C.BOLD}HTTP {status}{C.RESET}  {C.DIM}•  {ms} ms  •  (OK:{ok_count} ERR:{fail_count}){C.RESET}")
                    print(f"    Device  : {dev_color}{device}{C.RESET}")
                    print(f"    Source  : {format_app(app)}")
                    print(f"    Geo/IP  : {GEO_COLOR}{geo['ip']}  ({geo['country']}  |  {geo['locale']}  |  {geo['timezone']}){C.RESET}")
                    print(f"    URL     : {C.CYAN}{short_url(url)}{C.RESET}")
                    print(f"    Referer : {C.YELLOW}{short_url(ref_url)}{C.RESET}")

                log_rows.append({
                    "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "click_no": i,
                    "result": "SUCCESS" if is_ok else "ERROR",
                    "device": device,
                    "app": app,
                    "country": geo["country"],
                    "locale": geo["locale"],
                    "timezone": geo["timezone"],
                    "exit_ip": geo["ip"],
                    "url": url,
                    "referer": ref_url,
                    "status": status,
                    "time_ms": ms,
                    "user_agent": ua,
                })

            if is_ok:
                consecutive_errors = 0
                error_alert_sent = False
            else:
                consecutive_errors += 1
                if consecutive_errors >= 5 and not error_alert_sent:
                    error_alert_sent = True
                    send_telegram_safe(
                        f"🚨 <b>Warning: {consecutive_errors} Consecutive Errors!</b>\n\n"
                        f"📍 <b>Click:</b> {i} / {total}\n"
                        f"❌ <b>Last Error:</b> <code>{_tg_esc(status)}</code>\n"
                        f"🛡️ <b>Proxy:</b> {_tg_esc(proxy_txt)}\n"
                        f"🎯 <b>URL:</b> <code>{_tg_esc(url)}</code>\n\n"
                        f"⚠️ <i>Please check your proxy or network connection.</i>"
                    )

            live_state["done"] = i
            live_state["ok"] = ok_count
            live_state["err"] = fail_count
            live_state["last_hit"] = f"{geo['country']} • {app} • {device}"

            if pacer:
                pacer.record_step()
                live_state["phase"] = pacer.status_label()
                if isinstance(pacer, SmartBurstPacer) and pacer.burst_done >= pacer.burst_target and i < total:
                    pct_b = round((i * 100.0 / total), 1)
                    send_telegram_safe(
                        f"⚡ <b>Burst #{pacer.burst_num} Complete</b>\n\n"
                        f"⚙️ <b>Mode:</b> {_tg_esc(mode_lbl)}\n"
                        f"📈 <b>Progress:</b> {i} / {total} (<b>{pct_b}%</b>)\n"
                        f"✅ <b>Success:</b> {ok_count}  |  ❌ <b>Error:</b> {fail_count}\n"
                        f"🎯 <b>Target:</b> <code>{_tg_esc(urls[0])}</code>"
                    )
            elif total >= 25 and i % 25 == 0 and i < total:
                pct_m = round((i * 100.0 / total), 1)
                send_telegram_safe(
                    f"📍 <b>Milestone Update</b>\n\n"
                    f"⚙️ <b>Mode:</b> {_tg_esc(mode_lbl)}\n"
                    f"🌍 <b>Timezone:</b> {_tg_esc(_tg_tz_label(cfg, pacer))}\n"
                    f"📈 <b>Progress:</b> {i} / {total} (<b>{pct_m}%</b>)\n"
                    f"✅ <b>Success:</b> {ok_count}  |  ❌ <b>Error:</b> {fail_count}\n"
                    f"🎯 <b>Target:</b> <code>{_tg_esc(urls[0])}</code>"
                )

            # Persist Auto-Resume checkpoint after each click/session
            save_resume_state({
                "cfg": cfg,
                "done": i,
                "total": total,
                "ok_count": ok_count,
                "fail_count": fail_count,
                "url_hits": url_hits,
                "app_hits": app_hits,
            })

            if i < total:
                if pacer:
                    w_type, wait = pacer.next_wait(total - i)
                    if wait > 0:
                        print("")
                        if w_type == "schedule":
                            _, ph, _ = pacer.phase_info()
                            live_state["phase"] = f"Schedule Waiting ({ph})"
                            wait_with_progress(wait, f"Schedule ({ph})")
                        elif w_type == "cooldown":
                            live_state["phase"] = f"Cooldown before Burst #{pacer.burst_num}"
                            wait_with_progress(wait, f"Cooldown -> Burst #{pacer.burst_num}")
                        else:
                            live_state["phase"] = f"Gap in Burst #{pacer.burst_num}"
                            wait_with_progress(wait, f"Gap (Burst #{pacer.burst_num})")
                else:
                    wait = round(random.uniform(min_d, max_d), 1)
                    if wait > 0:
                        print("")
                        wait_with_progress(wait, "Next session" if is_funnel else "Next click")

        completed_cleanly = True
    except KeyboardInterrupt:
        print(f"\n\n{C.YELLOW}{C.BOLD}--- Paused/Stopped by User (Progress saved for Auto-Resume) ---{C.RESET}")

    tg_monitor.stop()
    if completed_cleanly:
        clear_resume_state()

    print_summary(
        ok_count, fail_count, app_hits, url_hits, log_rows,
        elapsed_sec=time.perf_counter() - live_state['start_ts'],
        tg_meta={"mode": mode_lbl, "timezone": _tg_tz_label(cfg, pacer)},
    )

def main():
    print_section(f"TRAFFIC SIMULATOR BOT  v{SCRIPT_VERSION}", C.CYAN)
    if is_mobile_screen():
        print(f"  {C.WHITE}Apps   :{C.RESET} {format_app('Facebook')}, {format_app('Instagram')}, {format_app('TikTok')}")
        print(f"           {format_app('Messenger')}, {format_app('Chrome')}, {format_app('Safari')} (5%)")
        print(f"  {C.DIM}Devices: iPhone 11-18 | Samsung | Pixel 6-11{C.RESET}")
    else:
        print(f"  {C.WHITE}Sources :{C.RESET} {format_app('Facebook')}, {format_app('Messenger')}, {format_app('Instagram')}, {format_app('TikTok')} | {format_app('Chrome')}, {format_app('Safari')} (5%)")
        print(f"  {C.DIM}Devices : iPhone 11–18 | Samsung S21–S26 | Pixel 6–11 + more{C.RESET}")
    print(f"{C.CYAN}" + "=" * term_width() + f"{C.RESET}\n")

    versions = auto_update_versions()

    # Auto-Resume Check
    pending = load_resume_state()
    if pending:
        done_n = pending["done"]
        tot_n = pending["total"]
        print(f"{C.YELLOW}{C.BOLD}[ AUTO-RESUME ]{C.RESET} Unfinished run found: {C.CYAN}{done_n}/{tot_n} clicks done.{C.RESET}")
        ans = ask(C.YELLOW, "Resume from where it stopped? (y/n)", "y")
        if ans.lower() in ("y", "yes", "1"):
            execute_run(versions, pending["cfg"], resume_state=pending)
            return
        clear_resume_state()

    while True:
        last_cfg = load_last_config()
        tg_status = f"{C.GREEN}ON{C.RESET}" if load_telegram_config() else f"{C.DIM}OFF{C.RESET}"

        print(f"{C.YELLOW}{C.BOLD}[ SELECT MODE ]{C.RESET}\n")
        if is_mobile_screen():
            print(f"  {C.GREEN}{C.BOLD}[1]{C.RESET} Direct URL Mode")
            print(f"  {C.MAGENTA}{C.BOLD}[2]{C.RESET} Smart Burst Mode")
            print(f"  {C.YELLOW}{C.BOLD}[3]{C.RESET} Schedule Mode (24h/12h TZ)")
            print(f"  {C.CYAN}{C.BOLD}[4]{C.RESET} 3-Step Funnel Mode")
            print(f"  {C.BLUE}{C.BOLD}[5]{C.RESET} Telegram Alert [{tg_status}]")
            print(f"  {C.CYAN}{C.BOLD}[U]{C.RESET} Update Script (GitHub)")
            if last_cfg:
                print(f"  {C.CYAN}{C.BOLD}[R]{C.RESET} Re-run Last ({last_cfg['total']} clicks)")
        else:
            print(f"  {C.GREEN}{C.BOLD}[1]{C.RESET} Direct URL Mode     {C.DIM}(1 or multiple URLs){C.RESET}")
            print(f"  {C.MAGENTA}{C.BOLD}[2]{C.RESET} Smart Burst Mode    {C.DIM}(Burst waves + cooldowns){C.RESET}")
            print(f"  {C.YELLOW}{C.BOLD}[3]{C.RESET} Schedule Mode       {C.DIM}(24h/12h Timezone pacing){C.RESET}")
            print(f"  {C.CYAN}{C.BOLD}[4]{C.RESET} 3-Step Funnel Mode  {C.DIM}(Step 1 -> Step 2 -> Step 3){C.RESET}")
            print(f"  {C.BLUE}{C.BOLD}[5]{C.RESET} Telegram Alert      {C.DIM}(Bot/Channel [{tg_status}{C.DIM}]){C.RESET}")
            gh_status = f"{C.GREEN}SET{C.RESET}" if load_github_config() else f"{C.DIM}NEW{C.RESET}"
            print(f"  {C.CYAN}{C.BOLD}[U]{C.RESET} Update Script       {C.DIM}(GitHub OTA [{gh_status}{C.DIM}]){C.RESET}")
            if last_cfg:
                print(f"  {C.CYAN}{C.BOLD}[R]{C.RESET} Re-run Last Config  {C.DIM}({last_cfg['total']} clicks | {short_url(last_cfg['urls'][0], 24)}){C.RESET}")
        print("")

        mode = ask(C.YELLOW, "Choose Mode", "1").upper()

        if mode == "5":
            configure_telegram_interactive()
            continue
        if mode == "U":
            run_github_self_update()
            continue
        if mode == "R" and last_cfg:
            execute_run(versions, last_cfg)
            break
        if mode == "3":
            tz_pacer = configure_timezone_schedule(DEFAULT_CLICKS)
            if tz_pacer == BACK_TOKEN:
                continue
            t_str, ph, _ = tz_pacer.phase_info()
            print(f"  {C.GREEN}[TIMEZONE]{C.RESET} {tz_pacer.tz_name} ({t_str} - {ph})")
            cfg = setup_run_config(force_schedule=True, preset_pacer=tz_pacer)
        elif mode == "4":
            cfg = setup_funnel_config()
        elif mode == "2":
            cfg = setup_run_config(force_smart_burst=True)
        else:
            cfg = setup_run_config()

        if cfg == BACK_TOKEN:
            continue

        execute_run(versions, cfg)
        break


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\n{C.RED}[FATAL ERROR]{C.RESET} {exc}")
    try:
        input(f"\n{C.DIM}Press Enter to exit...{C.RESET}")
    except (EOFError, KeyboardInterrupt):
        pass