"""Clean white/light palette + responsive design tokens shared across all
.kv files and widgets. Single source of visual truth — change a value here
and every screen picks it up."""
import config

# ── Backgrounds ──────────────────────────────────────────────────────────────
BG_DEEP           = (0.97,  0.975, 0.98,  1)   # page background — soft off-white
BG_PANEL          = (1.0,   1.0,   1.0,   1)   # card / panel surface — white
BG_PANEL_LIGHT    = (0.955, 0.96,  0.965, 1)   # hover / subtly elevated surface
BG_PANEL_ELEVATED = (1.0,   1.0,   1.0,   1)   # modals, sheets, popovers (white + stronger shadow)
BG_SKELETON       = (0.91,  0.92,  0.93,  1)   # shimmer placeholder base

# ── Accents — deepened/saturated so they read clearly on a white surface ────
ACCENT_CYAN      = (0.0,  0.52, 0.74, 1)   # primary / CTA
ACCENT_CYAN_DIM  = (0.78, 0.90, 0.95, 1)
ACCENT_VIOLET    = (0.46, 0.26, 0.82, 1)   # trade loops / secondary
ACCENT_MAGENTA   = (0.80, 0.16, 0.62, 1)   # Trade Assistant / AI
ACCENT_GREEN     = (0.07, 0.58, 0.36, 1)   # success / mint / match / Points
ACCENT_GOLD      = (0.80, 0.58, 0.04, 1)   # ratings
ACCENT_RED       = (0.82, 0.20, 0.24, 1)   # errors, declined, returned
ACCENT_ORANGE    = (0.95, 0.62, 0.22, 1)   # Goods — light orange
ACCENT_SKY       = (0.18, 0.68, 0.74, 1)   # Services — light blue/turquoise

# ── Type colors (goods / services / points) ─────────────────────────────────
TYPE_GOODS    = ACCENT_ORANGE
TYPE_SERVICES = ACCENT_SKY
TYPE_POINTS   = ACCENT_GREEN

# ── Text ──────────────────────────────────────────────────────────────────────
TEXT_PRIMARY   = (0.09, 0.10, 0.13, 1)
TEXT_SECONDARY = (0.36, 0.39, 0.45, 1)
TEXT_DISABLED  = (0.58, 0.60, 0.65, 1)

# ── Persistent nav chrome (top bar + sidebar) — stays dark on purpose,
# while the page content behind it went white. Distinct token set so nav
# chrome text/bg don't accidentally follow the white-content tokens above. ──
NAV_BG            = (0.094, 0.106, 0.137, 1)
NAV_BG_ELEVATED   = (0.137, 0.153, 0.192, 1)
NAV_BG_HOVER      = (0.176, 0.196, 0.243, 1)
NAV_TEXT_PRIMARY  = (0.95,  0.97,  1.0,   1)
NAV_TEXT_SECONDARY = (0.62, 0.67,  0.74,  1)
NAV_BORDER        = (1,     1,     1,     0.10)

# Item card fill — light gray, distinct enough from the white page to read
# as its own card, with type-colored borders (Goods/Services/Points) doing
# the accent work instead of the fill itself.
CARD_SURFACE = (0.91, 0.915, 0.925, 1)

# ── Borders ───────────────────────────────────────────────────────────────────
BORDER_SOFT  = (0,    0,    0,    0.10)  # default card border — hairline on white
BORDER_GLOW  = (0.0,  0.52, 0.74, 0.65) # active nav / primary focus glow
BORDER_MATCH = (0.0,  0.52, 0.74, 0.45) # item has a live trade match
BORDER_LOOP  = (0.46, 0.26, 0.82, 0.45) # trade loop card accent

# ── Semantic status ───────────────────────────────────────────────────────────
STATUS_COLORS = {
    "proposed":         ACCENT_CYAN,
    "accepted":         ACCENT_GREEN,
    "declined":         ACCENT_RED,
    "awaiting_dropoff": ACCENT_GOLD,
    "in_escrow":        ACCENT_VIOLET,
    "verified":         ACCENT_GREEN,
    "returned":         ACCENT_RED,
    "completed":        ACCENT_GREEN,
}

# ── Typography ────────────────────────────────────────────────────────────────
FONT_SIZE_HERO     = "26sp"
FONT_SIZE_TITLE    = "20sp"
FONT_SIZE_SUBTITLE = "15sp"
FONT_SIZE_BODY     = "13sp"
FONT_SIZE_SMALL    = "11sp"
FONT_SIZE_MICRO    = "9.5sp"

# ── Spacing scale (dp) ────────────────────────────────────────────────────────
SPACE_XS  = 4
SPACE_SM  = 8
SPACE_MD  = 12
SPACE_LG  = 16
SPACE_XL  = 24
SPACE_XXL = 32

# ── Corner radii ─────────────────────────────────────────────────────────────
# Design rule: round every corner.
RADIUS_SM   = 12
RADIUS_MD   = 16
RADIUS_LG   = 20
RADIUS_XL   = 26
RADIUS_PILL = 999

NAV_HEIGHT      = 64
TOPBAR_HEIGHT   = 64
SIDEBAR_COLLAPSED_WIDTH = 76
SIDEBAR_EXPANDED_WIDTH  = 232


# ── Responsive helpers ────────────────────────────────────────────────────────
def grid_columns(width: float) -> int:
    """ItemCard column count for a given window width (dp)."""
    if width >= config.BREAKPOINT_WIDE:
        return 5
    if width >= config.BREAKPOINT_MEDIUM:
        return 4
    if width >= config.BREAKPOINT_COMPACT:
        return 2
    return 1


def is_compact(width: float) -> bool:
    return width < config.BREAKPOINT_COMPACT


# ── Category accent system — deepened for white-bg contrast ─────────────────
CATEGORY_COLORS: dict[str, tuple] = {
    "electronics":  (0.05, 0.45, 0.80, 1),
    "home":         (0.80, 0.46, 0.06, 1),
    "fashion":      (0.70, 0.18, 0.62, 1),
    "sports":       (0.10, 0.58, 0.38, 1),
    "books_media":  (0.42, 0.32, 0.78, 1),
    "tools_diy":    (0.78, 0.40, 0.05, 1),
    "food_garden":  (0.16, 0.55, 0.24, 1),
    "services":     (0.05, 0.46, 0.78, 1),
    "vehicles":     (0.20, 0.42, 0.68, 1),
    "toys_games":   (0.05, 0.52, 0.78, 1),
    "music":        (0.50, 0.22, 0.74, 1),
    "misc":         (0.40, 0.43, 0.50, 1),
}


def category_color(cat: str) -> tuple:
    """RGBA accent tuple for a category (full saturation — apply at partial alpha)."""
    return CATEGORY_COLORS.get(cat, CATEGORY_COLORS["misc"])


def kind_color(kind) -> tuple:
    """Goods = orange, Services = blue — used for type chips/borders."""
    value = kind.value if hasattr(kind, "value") else str(kind)
    return TYPE_SERVICES if value == "service" else TYPE_GOODS


# ── Card state system ─────────────────────────────────────────────────────────
CARD_STATE_LABELS: dict[str, str] = {
    "match_found": "MATCH FOUND",
    "in_trade":    "IN TRADE",
    "ready":       "READY",
    "loop_key":    "LOOP KEY",
    "new":         "NEW",
}
CARD_STATE_COLORS: dict[str, tuple] = {
    "match_found": ACCENT_CYAN,
    "in_trade":    ACCENT_VIOLET,
    "ready":       ACCENT_GREEN,
    "loop_key":    ACCENT_GOLD,
    "new":         TEXT_PRIMARY,
}


# ── Backpack progression ──────────────────────────────────────────────────────
_BACKPACK_TIERS = [
    (0,  1,  "Empty"),
    (1,  2,  "Starter"),
    (3,  3,  "Collector"),
    (6,  4,  "Trader"),
    (10, 5,  "Power Trader"),
    (15, 6,  "Master Trader"),
]


def backpack_level(item_count: int) -> tuple[int, str]:
    """Return (level_int, level_name) for the given item count."""
    result = (1, "Starter")
    for threshold, lv, name in _BACKPACK_TIERS:
        if item_count >= threshold:
            result = (lv, name)
    return result
