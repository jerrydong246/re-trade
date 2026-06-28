"""The points economy: a fallback for when nobody wants to trade for your
item directly. Convert it to points (Re-Trade takes a cut), then spend
points on anything else. Also backs the "Buy Points" store — package
purchases are mocked here (no real payment processor wired up yet, by
design: the UI/flow exists, charging a card does not)."""
from __future__ import annotations

import hashlib

import config
from core.models import Listing, ListingCondition, ListingKind, ListingStatus, PointsTransaction
from core.storage import add_points_transaction, adjust_points_balance, get_user

CONDITION_MULTIPLIER = {
    ListingCondition.NEW: 1.4,
    ListingCondition.LIKE_NEW: 1.15,
    ListingCondition.GOOD: 1.0,
    ListingCondition.FAIR: 0.75,
}

POINT_PACKAGES = [
    {"key": "starter", "points": 100, "label": "Starter Pack"},
    {"key": "trader", "points": 500, "label": "Trader Pack", "bonus": 25},
    {"key": "power", "points": 1200, "label": "Power Trader Pack", "bonus": 100},
    {"key": "whale", "points": 3000, "label": "Re-Trade Elite", "bonus": 350},
]


def estimate_value_points(listing: Listing) -> int:
    """Deterministic heuristic valuation — no real pricing data exists, so
    this turns listing attributes into a believable, stable point value
    instead of leaving every item worth 0."""
    digest = hashlib.sha1(f"{listing.name}|{listing.description}".encode("utf-8")).hexdigest()
    base = 30 + (int(digest[:4], 16) % 220)  # 30-250 spread, stable per listing

    multiplier = CONDITION_MULTIPLIER.get(listing.condition, 1.0)
    if listing.kind == ListingKind.SERVICE:
        multiplier *= 0.9  # services trend slightly lower than comparable goods
    multiplier *= 1 + min(len(listing.tags), 5) * 0.03
    multiplier *= 1 + min(len(listing.description), 400) / 2000

    return max(10, round(base * multiplier))


def value_for(listing: Listing) -> int:
    """Listing's stored value if set, otherwise estimate (without persisting)."""
    return listing.value_points or estimate_value_points(listing)


def platform_fee(value: int) -> int:
    return round(value * config.POINTS_PLATFORM_FEE_PCT)


def convert_to_points(listing: Listing) -> tuple[Listing, int]:
    """Owner gives up the listing in exchange for points, minus Future
    Trade's cut. Returns the updated listing and the net points credited."""
    from core.storage import update_listing

    value = value_for(listing)
    fee = platform_fee(value)
    net = value - fee

    listing.value_points = value
    listing.status = ListingStatus.TRADED
    update_listing(listing)

    adjust_points_balance(listing.owner_id, value)
    add_points_transaction(PointsTransaction(
        user_id=listing.owner_id, amount=value, reason="conversion",
        related_listing_id=listing.id,
    ))
    adjust_points_balance(listing.owner_id, -fee)
    add_points_transaction(PointsTransaction(
        user_id=listing.owner_id, amount=-fee, reason="platform_fee",
        related_listing_id=listing.id,
    ))
    return listing, net


def buy_listing_with_points(listing: Listing, buyer_id: str) -> tuple[bool, str]:
    """Skip bartering entirely and just pay the owner's asking value in
    Trade Points — the "Points" option alongside offering Goods/Services
    in the trade proposal flow. No platform fee here (that only applies
    to convert_to_points, where Re-Trade is the one buying it back);
    this is a direct peer-to-peer payment."""
    from core.storage import add_notification, update_listing
    from core.models import Notification

    value = value_for(listing)
    if not spend_points(buyer_id, value, "purchase", related_listing_id=listing.id):
        return False, "Not enough Trade Points to cover this item."

    seller_id = listing.owner_id
    adjust_points_balance(seller_id, value)
    add_points_transaction(PointsTransaction(
        user_id=seller_id, amount=value, reason="sale", related_listing_id=listing.id,
    ))

    listing.owner_id = buyer_id
    listing.status = ListingStatus.AVAILABLE
    update_listing(listing)

    add_notification(Notification(
        user_id=seller_id, kind="points_received",
        title="Item sold for Trade Points",
        body=f'"{listing.name}" sold for {value} TP.',
        related_id=listing.id,
    ))
    return True, ""


def spend_points(user_id: str, amount: int, reason: str, related_listing_id: str = "", related_trade_id: str = "") -> bool:
    """Returns False (no-op) if the balance can't cover it."""
    user = get_user(user_id)
    if not user or user.points_balance < amount:
        return False
    adjust_points_balance(user_id, -amount)
    add_points_transaction(PointsTransaction(
        user_id=user_id, amount=-amount, reason=reason,
        related_listing_id=related_listing_id, related_trade_id=related_trade_id,
    ))
    return True


def buy_points(user_id: str, package_key: str) -> int:
    """Mock purchase — no payment is actually charged. Returns points credited."""
    package = next((p for p in POINT_PACKAGES if p["key"] == package_key), None)
    if not package:
        return 0
    total = package["points"] + package.get("bonus", 0)
    adjust_points_balance(user_id, total)
    add_points_transaction(PointsTransaction(user_id=user_id, amount=total, reason="purchase"))
    return total
