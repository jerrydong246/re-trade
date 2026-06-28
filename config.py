"""App-wide settings. Read from environment variables so real API keys never
need to be committed to source. Local secrets live in .env (gitignored) and
are loaded here via python-dotenv."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

# --- Branding --------------------------------------------------------------
# Everything UI-facing reads from these two constants, so rebranding the app
# is a one-line change here instead of a find-and-replace across screens.
APP_NAME = os.environ.get("FUTURETRADE_APP_NAME", "Re-Trade")
APP_TAGLINE = os.environ.get("FUTURETRADE_TAGLINE", "Markets crash. Exchange doesn't.")
LOCAL_USER_ID = "local_user"

# --- AI providers --------------------------------------------------------
OLLAMA_URL = os.environ.get("FUTURTRADE_OLLAMA_URL", "http://localhost:11434")
QWEN_MODEL = os.environ.get("FUTURTRADE_QWEN_MODEL", "qwen2.5:0.5b")

CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY")  # unset until you add one
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")  # set in .env
OPENAI_MODEL = os.environ.get("FUTURETRADE_OPENAI_MODEL", "gpt-4o-mini")

# --- Window ---------------------------------------------------------------
# This is a desktop app first (think: a trading website, not a phone app) —
# default to a wide landscape window with denser, smaller UI chrome. Every
# screen is built with size_hint/relative units and the root layout re-flows
# on resize, so it still works fine all the way down to a narrow window.
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 800
MIN_WINDOW_WIDTH = 360
MIN_WINDOW_HEIGHT = 600

# --- Breakpoints (dp) for responsive layout decisions ----------------------
BREAKPOINT_COMPACT = 480   # phone-portrait: single column
BREAKPOINT_MEDIUM = 768    # tablet/portrait-desktop: 2-3 columns
BREAKPOINT_WIDE = 1100     # desktop: 4+ columns, side rails visible

# --- Points economy ---------------------------------------------------------
POINTS_PLATFORM_FEE_PCT = 0.10  # cut taken when converting a listing to points
STARTING_POINTS_BALANCE = 250

# --- Delivery / escrow -------------------------------------------------------
DELIVERY_FEE_POINTS = 15
ESCROW_HUB_NAMES = [
    "Re-Trade Hub — Sector 1, Riverside Locker Wall",
    "Re-Trade Hub — Sector 2, Old Mill Depot",
    "Re-Trade Hub — Sector 3, North Station Annex",
    "Re-Trade Hub — Sector 4, Greenline Market",
    "Re-Trade Hub — Sector 5, Harbor Point Lockers",
    "Re-Trade Hub — Sector 6, Central Exchange Plaza",
]
