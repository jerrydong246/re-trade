"""JSON-file storage. Deliberately simple — swap for a real DB later without
touching callers, since everything goes through this module's functions."""
from __future__ import annotations

import json
from pathlib import Path

import config
from core.models import (
    BackpackItem,
    ChatMessage,
    Listing,
    Notification,
    PointsTransaction,
    Review,
    Trade,
    TradeMessage,
    UserProfile,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LISTINGS_FILE = DATA_DIR / "listings.json"
BACKPACK_FILE = DATA_DIR / "backpack.json"
CHAT_FILE = DATA_DIR / "chat_history.json"
TRADES_FILE = DATA_DIR / "trades.json"
USERS_FILE = DATA_DIR / "users.json"
POINTS_LEDGER_FILE = DATA_DIR / "points_ledger.json"
REVIEWS_FILE = DATA_DIR / "reviews.json"
NOTIFICATIONS_FILE = DATA_DIR / "notifications.json"
TRADE_MESSAGES_FILE = DATA_DIR / "trade_messages.json"


def _read_json(path: Path) -> list:
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, data: list) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------- listings --

def load_listings() -> list[Listing]:
    return [Listing.from_dict(d) for d in _read_json(LISTINGS_FILE)]


def save_listings(listings: list[Listing]) -> None:
    _write_json(LISTINGS_FILE, [l.to_dict() for l in listings])


def add_listing(listing: Listing) -> None:
    listings = load_listings()
    listings.append(listing)
    save_listings(listings)


def update_listing(listing: Listing) -> None:
    listings = load_listings()
    for i, existing in enumerate(listings):
        if existing.id == listing.id:
            listings[i] = listing
            break
    save_listings(listings)


def delete_listing(listing_id: str) -> None:
    listings = [l for l in load_listings() if l.id != listing_id]
    save_listings(listings)


# ---------------------------------------------------------------- backpack --

def load_backpack() -> list[BackpackItem]:
    return [BackpackItem.from_dict(d) for d in _read_json(BACKPACK_FILE)]


def save_backpack(items: list[BackpackItem]) -> None:
    _write_json(BACKPACK_FILE, [i.to_dict() for i in items])


def add_to_backpack(listing_id: str) -> None:
    items = load_backpack()
    if any(i.listing_id == listing_id for i in items):
        return
    items.append(BackpackItem(listing_id=listing_id))
    save_backpack(items)


def remove_from_backpack(listing_id: str) -> None:
    items = [i for i in load_backpack() if i.listing_id != listing_id]
    save_backpack(items)


# --------------------------------------------------------------- trades --

def load_trades() -> list[Trade]:
    return [Trade.from_dict(d) for d in _read_json(TRADES_FILE)]


def save_trades(trades: list[Trade]) -> None:
    _write_json(TRADES_FILE, [t.to_dict() for t in trades])


def add_trade(trade: Trade) -> None:
    trades = load_trades()
    trades.append(trade)
    save_trades(trades)


def update_trade(trade: Trade) -> None:
    trades = load_trades()
    for i, existing in enumerate(trades):
        if existing.id == trade.id:
            trades[i] = trade
            break
    save_trades(trades)


# ------------------------------------------------------------------- chat --

def load_chat_history() -> list[ChatMessage]:
    return [ChatMessage.from_dict(d) for d in _read_json(CHAT_FILE)]


def save_chat_history(messages: list[ChatMessage]) -> None:
    _write_json(CHAT_FILE, [m.to_dict() for m in messages])


def append_chat_message(message: ChatMessage) -> None:
    history = load_chat_history()
    history.append(message)
    save_chat_history(history)


# ------------------------------------------------------------ trade chat --

def trade_thread_key(user_a: str, user_b: str, listing_id: str) -> str:
    """Stable thread id for a haggle conversation — same key regardless of
    which side opens it first."""
    return f"{min(user_a, user_b)}__{max(user_a, user_b)}__{listing_id}"


def load_all_trade_messages() -> list[TradeMessage]:
    return [TradeMessage.from_dict(d) for d in _read_json(TRADE_MESSAGES_FILE)]


def load_trade_messages(thread_key: str) -> list[TradeMessage]:
    return [m for m in load_all_trade_messages() if m.thread_key == thread_key]


def append_trade_message(message: TradeMessage) -> None:
    all_messages = _read_json(TRADE_MESSAGES_FILE)
    all_messages.append(message.to_dict())
    _write_json(TRADE_MESSAGES_FILE, all_messages)


# ------------------------------------------------------------------- users --

def load_users() -> list[UserProfile]:
    return [UserProfile.from_dict(d) for d in _read_json(USERS_FILE)]


def save_users(users: list[UserProfile]) -> None:
    _write_json(USERS_FILE, [u.to_dict() for u in users])


def get_user(user_id: str) -> UserProfile | None:
    for u in load_users():
        if u.id == user_id:
            return u
    return None


def upsert_user(user: UserProfile) -> None:
    users = load_users()
    for i, existing in enumerate(users):
        if existing.id == user.id:
            users[i] = user
            save_users(users)
            return
    users.append(user)
    save_users(users)


def ensure_local_user() -> UserProfile:
    """Bootstraps the single local account (with a starting points grant) the
    first time the app runs, since there's no signup flow."""
    user = get_user(config.LOCAL_USER_ID)
    if user:
        return user
    user = UserProfile(
        id=config.LOCAL_USER_ID,
        display_name="You",
        bio="Trading the future, one swap at a time.",
        is_local=True,
        points_balance=config.STARTING_POINTS_BALANCE,
    )
    upsert_user(user)
    add_points_transaction(
        PointsTransaction(
            user_id=user.id,
            amount=config.STARTING_POINTS_BALANCE,
            reason="starting_grant",
        )
    )
    return user


def get_preference(user_id: str, key: str, default=None):
    user = get_user(user_id)
    return user.preferences.get(key, default) if user else default


def set_preference(user_id: str, key: str, value) -> None:
    user = get_user(user_id) or UserProfile(id=user_id)
    user.preferences[key] = value
    upsert_user(user)


def adjust_points_balance(user_id: str, delta: int) -> UserProfile:
    user = get_user(user_id)
    if not user:
        user = UserProfile(id=user_id, display_name=user_id)
    user.points_balance += delta
    upsert_user(user)
    return user


# ------------------------------------------------------------ points ledger --

def load_points_ledger() -> list[PointsTransaction]:
    return [PointsTransaction.from_dict(d) for d in _read_json(POINTS_LEDGER_FILE)]


def save_points_ledger(entries: list[PointsTransaction]) -> None:
    _write_json(POINTS_LEDGER_FILE, [e.to_dict() for e in entries])


def add_points_transaction(entry: PointsTransaction) -> None:
    entries = load_points_ledger()
    entries.append(entry)
    save_points_ledger(entries)


def points_history_for(user_id: str) -> list[PointsTransaction]:
    return sorted(
        (e for e in load_points_ledger() if e.user_id == user_id),
        key=lambda e: e.created_at,
        reverse=True,
    )


# ----------------------------------------------------------------- reviews --

def load_reviews() -> list[Review]:
    return [Review.from_dict(d) for d in _read_json(REVIEWS_FILE)]


def save_reviews(reviews: list[Review]) -> None:
    _write_json(REVIEWS_FILE, [r.to_dict() for r in reviews])


def add_review(review: Review) -> None:
    reviews = load_reviews()
    reviews.append(review)
    save_reviews(reviews)


def reviews_for_user(user_id: str) -> list[Review]:
    return [r for r in load_reviews() if r.reviewee_id == user_id]


# ------------------------------------------------------------ notifications --

def load_notifications(user_id: str | None = None) -> list[Notification]:
    items = [Notification.from_dict(d) for d in _read_json(NOTIFICATIONS_FILE)]
    if user_id is not None:
        items = [n for n in items if n.user_id == user_id]
    return sorted(items, key=lambda n: n.created_at, reverse=True)


def save_notifications(notifications: list[Notification]) -> None:
    _write_json(NOTIFICATIONS_FILE, [n.to_dict() for n in notifications])


def add_notification(notification: Notification) -> None:
    notifications = [Notification.from_dict(d) for d in _read_json(NOTIFICATIONS_FILE)]
    notifications.append(notification)
    save_notifications(notifications)


def mark_notification_read(notification_id: str) -> None:
    notifications = [Notification.from_dict(d) for d in _read_json(NOTIFICATIONS_FILE)]
    for n in notifications:
        if n.id == notification_id:
            n.read = True
    save_notifications(notifications)


def unread_notification_count(user_id: str) -> int:
    return sum(1 for n in load_notifications(user_id) if not n.read)
