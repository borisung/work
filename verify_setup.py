"""
Run this before meltwater_claude.py to verify your environment is ready.
Usage: python verify_setup.py
"""

import importlib
import os
import subprocess
import sys

from dotenv import load_dotenv

load_dotenv()

PASS = "\033[92m[PASS]\033[0m"
FAIL = "\033[91m[FAIL]\033[0m"
WARN = "\033[93m[WARN]\033[0m"

errors = 0


def check(label, ok, fail_msg=""):
    global errors
    if ok:
        print(f"{PASS} {label}")
    else:
        print(f"{FAIL} {label}" + (f": {fail_msg}" if fail_msg else ""))
        errors += 1


def warn(label, msg=""):
    print(f"{WARN} {label}" + (f": {msg}" if msg else ""))


print("\n── Environment checks ──────────────────────────────")

# Python version
ok = sys.version_info >= (3, 9)
check(f"Python version ({sys.version.split()[0]})", ok, "need Python 3.9+")

# Required packages
for pkg, import_name in [("anthropic", "anthropic"), ("requests", "requests"), ("dotenv", "dotenv")]:
    try:
        importlib.import_module(import_name)
        check(f"Package '{pkg}' installed", True)
    except ImportError:
        check(f"Package '{pkg}' installed", False, "run: pip install -r requirements.txt")

# API keys
mw_key = os.getenv("MELTWATER_API_KEY")
ac_key = os.getenv("ANTHROPIC_API_KEY")
check("MELTWATER_API_KEY set in .env", bool(mw_key), "add it to .env")
check("ANTHROPIC_API_KEY set in .env", bool(ac_key), "add it to .env")

# Connectivity — Meltwater
if mw_key:
    import requests
    try:
        r = requests.get(
            "https://api.meltwater.com/v3/searches",
            headers={"apikey": mw_key, "Accept": "application/json"},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json()
            count = len(data.get("searches", data.get("data", [])))
            check(f"Meltwater API reachable ({count} saved searches)", True)
        elif r.status_code == 401:
            check("Meltwater API reachable", False, "401 Unauthorized — check your API key")
        else:
            check("Meltwater API reachable", False, f"HTTP {r.status_code}")
    except requests.exceptions.ConnectionError:
        check("Meltwater API reachable", False, "network error — check your internet connection")
    except Exception as e:
        check("Meltwater API reachable", False, str(e))
else:
    warn("Meltwater API connectivity", "skipped (no key set)")

# npx for Claude Desktop MCP
print("\n── Claude Desktop (MCP) checks ─────────────────────")
try:
    result = subprocess.run(["npx", "--version"], capture_output=True, text=True, timeout=5)
    check(f"npx available ({result.stdout.strip()})", result.returncode == 0)
except FileNotFoundError:
    warn("npx not found", "install Node.js if you want the Claude Desktop MCP option")
except Exception as e:
    warn("npx check failed", str(e))

print("\n────────────────────────────────────────────────────")
if errors == 0:
    print("All checks passed — you're ready to run:\n  python meltwater_claude.py\n")
else:
    print(f"{errors} check(s) failed. Fix the issues above and re-run.\n")
    sys.exit(1)
