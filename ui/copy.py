"""Plain-string wayfinding copy, centralized so the same explanation isn't
hand-written slightly differently in two places. Persistent captions, not
first-run tooltips — Kivy has no anchored-tooltip primitive, and captions
keep explaining every session instead of only the first one."""

NAV_SUBTITLES = {
    "home": "Your trade dashboard",
    "backpack": "Items you can trade away",
    "favorites": "Items you're watching",
    "search": "Browse everything available",
    "my_trades": "Active and past trade proposals",
    "profile": "Your account and settings",
}

CATEGORY_HINT = "Tap a category to preview a few items"

HOME_EMPTY_BACKPACK = "Your My Items is empty.\nAdd your first item to unlock trade matches."

CHAT_HEADER_SUBTITLE = (
    "Ask what your items are worth, find a trade for a specific item, "
    "or check if a trade is fair — grounded in the real catalog."
)

CONVERT_POINTS_HINT = "Trade this item in for Trade Points instead"
PROPOSE_TRADE_HINT = "Offer one of your items for this listing"

# ── Active Trades status display ─────────────────────────────────────────────
# Maps the underlying TradeStatus value to what a user actually sees: a
# short name, an explanation of what's happening, and a step index (0-4)
# for the progress-dot bar. Goods and services get different wording for
# the same underlying status since "awaiting_dropoff"/"in_escrow" mean
# physically different things for an object vs. a service.
TRADE_STATUS_TOTAL_STEPS = 5

_GOODS_STATUS = {
    "proposed":         ("Pending proposal",       "Waiting for the other trader to respond.", 0),
    "accepted":         ("Waiting for approval",   "Accepted — getting ready for drop-off.", 1),
    "awaiting_dropoff": ("Item arriving",           "On its way to the drop-off hub.", 2),
    "in_escrow":        ("Item ready for recovery", "Checked in at the hub — ready to collect.", 3),
    "verified":         ("Exchange completed",      "Confirmed and released.", 4),
    "completed":        ("Exchange completed",      "This trade is done.", 4),
    "returned":         ("Returned",                "Verification failed — sent back to the owner.", -1),
    "declined":         ("Declined",                "This proposal was turned down.", -1),
}
_SERVICE_STATUS = {
    "proposed":         ("Pending proposal",        "Waiting for the other trader to respond.", 0),
    "accepted":         ("Waiting for approval",    "Accepted — confirming a date.", 1),
    "awaiting_dropoff": ("Service date confirmed",  "Scheduled — waiting for the service date.", 2),
    "in_escrow":        ("Service done",            "Provider marked this done — awaiting confirmation.", 3),
    "verified":         ("Service approved",        "Confirmed by the other side.", 4),
    "completed":        ("Exchange completed",      "This trade is done.", 4),
    "returned":         ("Returned",                "Confirmation failed — flagged for review.", -1),
    "declined":         ("Declined",                "This proposal was turned down.", -1),
}


def trade_status_display(status_value: str, is_service: bool) -> tuple[str, str, int]:
    """Returns (display_name, explanation, step_index). step_index is -1
    for a terminal non-success status (declined/returned) — no progress
    dots fill in for those."""
    table = _SERVICE_STATUS if is_service else _GOODS_STATUS
    return table.get(status_value, (status_value.replace("_", " ").title(), "", 0))
