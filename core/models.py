"""Domain models for Re-Trade. Plain dataclasses, JSON-serializable.
No Kivy imports here — keeps the data layer testable/reusable if the UI is
ever swapped."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict, fields
from enum import Enum
from time import time
from typing import Optional


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def _known_fields(cls, d: dict) -> dict:
    """Drops dict keys that aren't real fields on cls before `cls(**d)`.
    data/*.json is shared across whichever process last wrote it — an
    older running process can otherwise crash on an unexpected keyword
    argument the instant a newer process adds a field and saves a record."""
    valid = {f.name for f in fields(cls)}
    return {k: v for k, v in d.items() if k in valid}


# --- Categories --------------------------------------------------------------
# Amazon-style left-nav taxonomy. "icon" is a key into ui/widgets/icon.py's
# vector icon recipes (drawn on canvas — no font/emoji glyph involved).
CATEGORIES: list[dict] = [
    {"key": "electronics", "label": "Electronics", "icon": "electronics"},
    {"key": "home", "label": "Home & Furniture", "icon": "home"},
    {"key": "fashion", "label": "Fashion", "icon": "fashion"},
    {"key": "sports", "label": "Sports & Outdoors", "icon": "sports"},
    {"key": "books_media", "label": "Books & Media", "icon": "books_media"},
    {"key": "tools_diy", "label": "Tools & DIY", "icon": "tools_diy"},
    {"key": "food_garden", "label": "Food & Garden", "icon": "food_garden"},
    {"key": "services", "label": "Services & Skills", "icon": "services"},
    {"key": "vehicles", "label": "Vehicles", "icon": "vehicles"},
    {"key": "toys_games", "label": "Toys & Games", "icon": "toys_games"},
    {"key": "music", "label": "Music & Instruments", "icon": "music"},
    {"key": "misc", "label": "Everything Else", "icon": "misc"},
]
CATEGORY_KEYS = [c["key"] for c in CATEGORIES]


def category_label(key: str) -> str:
    for c in CATEGORIES:
        if c["key"] == key:
            return c["label"]
    return key.title() if key else "Uncategorized"


class ListingKind(str, Enum):
    GOOD = "good"
    SERVICE = "service"


class ListingCondition(str, Enum):
    NEW = "new"
    LIKE_NEW = "like_new"
    GOOD = "good"
    FAIR = "fair"


class ListingStatus(str, Enum):
    AVAILABLE = "available"
    PENDING = "pending"      # a trade has been proposed against it
    RESERVED = "reserved"    # trade accepted / in escrow, locked from browsing
    TRADED = "traded"


@dataclass
class Listing:
    """Something a user is offering: a good or a service, no money attached."""

    id: str = field(default_factory=new_id)
    owner_id: str = "local_user"
    name: str = ""
    description: str = ""
    kind: ListingKind = ListingKind.GOOD
    category: str = "misc"
    condition: ListingCondition = ListingCondition.GOOD
    tags: list[str] = field(default_factory=list)
    photo_paths: list[str] = field(default_factory=list)  # multiple angles
    status: ListingStatus = ListingStatus.AVAILABLE
    wants: str = ""               # free-text: what the owner would accept
    wants_tags: list[str] = field(default_factory=list)  # structured, for matching
    requirements: str = ""        # services only: competence/criteria to request this
    value_points: int = 0          # estimated worth, used by the points economy
    quantity: int = 1              # how many identical copies the owner has
    view_count: int = 0
    rating_avg: float = 0.0
    rating_count: int = 0
    created_at: float = field(default_factory=time)
    favorite: bool = False

    @property
    def photo_path(self) -> str:
        """First photo, kept for any legacy single-photo call sites."""
        return self.photo_paths[0] if self.photo_paths else ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["kind"] = self.kind.value if isinstance(self.kind, ListingKind) else self.kind
        d["condition"] = self.condition.value if isinstance(self.condition, ListingCondition) else self.condition
        d["status"] = self.status.value if isinstance(self.status, ListingStatus) else self.status
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Listing":
        d = dict(d)
        d["kind"] = ListingKind(d.get("kind", "good"))
        d["condition"] = ListingCondition(d.get("condition", "good"))
        d["status"] = ListingStatus(d.get("status", "available"))
        # Legacy single-photo records: migrate photo_path -> photo_paths.
        legacy_photo = d.pop("photo_path", None)
        if not d.get("photo_paths") and legacy_photo:
            d["photo_paths"] = [legacy_photo]
        d.setdefault("photo_paths", [])
        d.setdefault("category", "misc")
        return cls(**_known_fields(cls, d))


@dataclass
class BackpackItem:
    """A listing the local user owns and is offering up for trade."""

    listing_id: str
    added_at: float = field(default_factory=time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "BackpackItem":
        return cls(**_known_fields(cls, d))


class TradeKind(str, Enum):
    DIRECT = "direct"  # classic 2-party swap
    LOOP = "loop"       # A->B->C->...->A multi-party cycle


class TradeStatus(str, Enum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    AWAITING_DROPOFF = "awaiting_dropoff"  # accepted, waiting for item(s) at the hub
    IN_ESCROW = "in_escrow"                # item(s) checked in, awaiting verification
    VERIFIED = "verified"                  # condition/service confirmed, releasing
    RETURNED = "returned"                  # verification failed, sent back to owner
    COMPLETED = "completed"


@dataclass
class TradeLeg:
    """One hand-off within a trade: `listing_id` moves from `giver_id` to
    `receiver_id`. A direct trade is 2 legs; a multi-party loop is N legs."""

    giver_id: str
    receiver_id: str
    listing_id: str

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "TradeLeg":
        return cls(**_known_fields(cls, d))


@dataclass
class Trade:
    """A proposal to swap goods/services — no money. `legs` is the source of
    truth for multi-party loops; offered/requested/proposer stay as the
    simple-case shorthand most direct-trade UI reads/writes."""

    id: str = field(default_factory=new_id)
    kind: TradeKind = TradeKind.DIRECT
    offered_listing_id: str = ""    # DIRECT: what the proposer puts up
    requested_listing_id: str = ""  # DIRECT: what the proposer wants back
    proposer_id: str = "local_user"
    legs: list[TradeLeg] = field(default_factory=list)  # LOOP: full cycle
    note: str = ""
    status: TradeStatus = TradeStatus.PROPOSED
    delivery_method: str = ""       # "deliver" | "handoff", set on accept
    escrow_hub: str = ""            # fake drop-off address, assigned on accept
    delivery_fee_points: int = 0
    proof_photo_path: str = ""
    proof_submitted: bool = False
    proof_verified: Optional[bool] = None  # None=pending, True/False=decided
    created_at: float = field(default_factory=time)
    # Per-side delivery tracking for a DIRECT trade — both have to be True
    # before the trade can move to IN_ESCROW/verification. The "other side"
    # is usually an NPC with nobody to drive it, so the UI auto-completes
    # that side a few seconds after acceptance instead of blocking forever.
    proposer_delivered: bool = False
    owner_delivered: bool = False
    proposer_delivered_at: float = 0.0
    owner_delivered_at: float = 0.0
    dispute_flagged: bool = False
    dispute_note: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["kind"] = self.kind.value if isinstance(self.kind, TradeKind) else self.kind
        d["status"] = self.status.value if isinstance(self.status, TradeStatus) else self.status
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Trade":
        d = dict(d)
        d["kind"] = TradeKind(d.get("kind", "direct"))
        d["status"] = TradeStatus(d.get("status", "proposed"))
        d["legs"] = [TradeLeg.from_dict(leg) for leg in d.get("legs", [])]
        return cls(**_known_fields(cls, d))


@dataclass
class UserProfile:
    """A trader's public profile. `is_local` marks the single account this
    install acts as — everyone else is a simulated counterparty."""

    id: str = field(default_factory=new_id)
    display_name: str = ""
    avatar_path: str = ""
    bio: str = ""
    location_hint: str = ""
    is_local: bool = False
    verified: bool = False
    points_balance: int = 0
    rating_avg: float = 0.0
    rating_count: int = 0
    member_since: float = field(default_factory=time)
    skills: list[str] = field(default_factory=list)   # manually entered competences (no LinkedIn API needed)
    ai_preferences: str = ""                            # free-text steer for the AI assistant's suggestions
    preferences: dict = field(default_factory=dict)    # flexible settings blob (notifications, privacy, appearance...)
    looking_for: str = ""                               # free-text: what they want to get in trades
    offering: str = ""                                  # free-text: what they usually have to offer
    social_links: str = ""                              # free-text: optional contact/social handles

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "UserProfile":
        return cls(**_known_fields(cls, d))


@dataclass
class PointsTransaction:
    """One ledger entry. `amount` is signed (+credit / -debit)."""

    id: str = field(default_factory=new_id)
    user_id: str = "local_user"
    amount: int = 0
    reason: str = ""  # "conversion" | "platform_fee" | "purchase" | "delivery_fee" | "starting_grant" | "trade_bonus"
    related_listing_id: str = ""
    related_trade_id: str = ""
    created_at: float = field(default_factory=time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "PointsTransaction":
        return cls(**_known_fields(cls, d))


@dataclass
class Review:
    id: str = field(default_factory=new_id)
    trade_id: str = ""
    reviewer_id: str = ""
    reviewee_id: str = ""
    rating: int = 5  # 1-5
    comment: str = ""
    created_at: float = field(default_factory=time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Review":
        return cls(**_known_fields(cls, d))


@dataclass
class Notification:
    id: str = field(default_factory=new_id)
    user_id: str = "local_user"
    kind: str = "system"  # trade_proposed | trade_accepted | trade_completed | points_received | review_received | system
    title: str = ""
    body: str = ""
    related_id: str = ""
    read: bool = False
    created_at: float = field(default_factory=time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Notification":
        return cls(**_known_fields(cls, d))


@dataclass
class ChatMessage:
    role: str  # "user" | "assistant" | "system"
    content: str
    listing_refs: list[str] = field(default_factory=list)  # listing IDs the AI surfaced
    timestamp: float = field(default_factory=time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "ChatMessage":
        d = dict(d)
        d.setdefault("listing_refs", [])
        return cls(**_known_fields(cls, d))


@dataclass
class TradeMessage:
    """One message in a peer-to-peer haggle thread between two traders,
    scoped to a thread_key (sorted pair of user ids + listing id) rather
    than a single trade record, so the conversation can start before a
    formal Trade exists yet."""
    id: str = field(default_factory=new_id)
    thread_key: str = ""
    sender_id: str = ""
    text: str = ""
    created_at: float = field(default_factory=time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "TradeMessage":
        return cls(**_known_fields(cls, d))
