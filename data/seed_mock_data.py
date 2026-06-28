"""Run once to (re)generate mock listings, trader profiles, reviews,
notifications, and placeholder photos/avatars for Re-Trade.

    python data/seed_mock_data.py

A few listings are deliberately cross-wired (see LOCAL_USER items + the
Guitar/Bike pair below) so the trade-loop and direct-match engines
(core/eligibility.py, core/trade_cycles.py) have real things to find the
first time the app runs, instead of an empty graph.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFont

import config
from core.models import (
    Listing,
    ListingCondition,
    ListingKind,
    ListingStatus,
    Notification,
    Review,
    Trade,
    TradeStatus,
    UserProfile,
)
from core.storage import (
    add_to_backpack,
    ensure_local_user,
    save_listings,
    save_notifications,
    save_reviews,
    save_trades,
    upsert_user,
)

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "images" / "mock"
AVATAR_DIR = Path(__file__).resolve().parent.parent / "assets" / "images" / "avatars"

ACCENT = (0, 229, 255)
BG = (10, 14, 24)
PALETTE = [(0, 229, 255), (217, 51, 242), (60, 220, 130), (255, 199, 51), (255, 90, 110)]
ANGLES = ["Front", "Side", "Detail"]

GOOD, SERVICE = ListingKind.GOOD, ListingKind.SERVICE
NEW, LIKE_NEW, OK, FAIR = ListingCondition.NEW, ListingCondition.LIKE_NEW, ListingCondition.GOOD, ListingCondition.FAIR


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for name in (["arialbd.ttf", "arial.ttf"] if bold else ["arial.ttf"]):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_photos(name: str, idx: int, color) -> list[str]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for angle in ANGLES:
        path = ASSETS_DIR / f"item_{idx}_{angle.lower()}.png"
        img = Image.new("RGB", (480, 480), BG)
        draw = ImageDraw.Draw(img)
        draw.rectangle([10, 10, 469, 469], outline=color, width=4)
        font, angle_font = _font(32), _font(18, bold=False)
        text = name.upper()
        bbox = draw.textbbox((0, 0), text, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(((480 - w) / 2, (480 - h) / 2 - 14), text, fill=color, font=font)
        abbox = draw.textbbox((0, 0), angle, font=angle_font)
        aw = abbox[2] - abbox[0]
        draw.text(((480 - aw) / 2, (480 - h) / 2 + 40), angle, fill=(150, 160, 175), font=angle_font)
        img.save(path)
        paths.append(str(path.relative_to(ASSETS_DIR.parent.parent.parent)))
    return paths


def make_avatar(initials: str, filename: str, color) -> str:
    AVATAR_DIR.mkdir(parents=True, exist_ok=True)
    path = AVATAR_DIR / filename
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, size - 4, size - 4], fill=BG, outline=color, width=6)
    font = _font(90)
    bbox = draw.textbbox((0, 0), initials, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size - w) / 2, (size - h) / 2 - 8), initials, fill=color, font=font)
    img.save(path)
    return str(path.relative_to(AVATAR_DIR.parent.parent.parent))


def make_placeholder_avatar() -> None:
    """A neutral person-silhouette avatar shown whenever a real avatar can't
    be resolved (see ui/utils/photo_urls.py:resolve_avatar) — saved at a
    fixed absolute path rather than one written into JSON, so it can never
    itself trip the Windows-backslash needs_fallback() check. Mirrors the
    head+shoulders shape of ui/widgets/icon.py's "person" recipe instead of
    a '?' glyph, which read as an error state rather than "no photo."""
    AVATAR_DIR.mkdir(parents=True, exist_ok=True)
    path = AVATAR_DIR / "placeholder.png"
    size = 256
    gray = (110, 122, 138)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, size - 4, size - 4], fill=BG, outline=gray, width=6)
    lw = 7
    head_r = size * 0.15
    head_cx, head_cy = size * 0.5, size * 0.34
    draw.ellipse(
        [head_cx - head_r, head_cy - head_r, head_cx + head_r, head_cy + head_r],
        outline=gray, width=lw,
    )
    shoulder_box = [size * 0.24, size * 0.54, size * 0.76, size * 0.90]
    draw.rounded_rectangle(shoulder_box, radius=size * 0.16, outline=gray, width=lw)
    img.save(path)


TRADERS = [
    dict(id="trader_1", display_name="Mara Kessler", bio="Vintage electronics collector and weekend tinkerer.", skills=[], rating=4.8, n=22),
    dict(id="trader_2", display_name="Noah Brandt", bio="Musician, always trading instruments sideways.", skills=["guitar lessons", "audio mixing"], rating=4.6, n=14),
    dict(id="trader_3", display_name="Priya Anand", bio="Outdoors-first. If it doesn't fit in a backpack I don't need it.", skills=["rock climbing coaching"], rating=4.9, n=31),
    dict(id="trader_4", display_name="Theo Walsh", bio="Full-stack dev moonlighting in furniture flips.", skills=["web design", "react", "furniture restoration"], rating=4.7, n=19),
    dict(id="trader_5", display_name="Lina Fontaine", bio="Home cook, gardener, mildly obsessed with potatoes.", skills=["cooking", "gardening"], rating=4.5, n=11),
    dict(id="trader_6", display_name="Devon Okafor", bio="Tools guy. Will fix your thing for your other thing.", skills=["carpentry", "small engine repair"], rating=4.8, n=27),
    dict(id="trader_7", display_name="Sasha Petrov", bio="Board game hoarder turned reluctant declutterer.", skills=[], rating=4.3, n=9),
    dict(id="trader_8", display_name="Yuki Tanaka", bio="Cyclist and amateur bike mechanic.", skills=["bike repair"], rating=4.9, n=24),
    dict(id="trader_9", display_name="Imani Brooks", bio="Language tutor, five tongues and counting.", skills=["spanish tutoring", "french tutoring", "translation"], rating=5.0, n=17),
]

# name, category, kind, tags, wants_tags, wants(flavor), condition, owner, [requirements]
ITEMS = [
    ("Salvaged Vintage Camera", "electronics", GOOD, ["photography", "vintage", "electronics"], ["music"], "Looking for a synthesizer or audio gear.", OK, "trader_1"),
    ("Neural Noise-Cancelling Headphones", "electronics", GOOD, ["electronics", "audio"], ["music"], "Want anything music-related — vinyl, an instrument, studio gear.", LIKE_NEW, "trader_1"),
    ("Haptic Mechanical Keyboard", "electronics", GOOD, ["electronics", "gaming"], ["books"], "Looking for books or board games.", OK, "trader_4"),
    ("Recon Drone with Camera", "electronics", GOOD, ["electronics", "photography"], ["games"], "VR headset or gaming console.", OK, "trader_6"),
    ("Solar Charging Power Bank", "electronics", GOOD, ["electronics", "energy"], ["tools"], "Tools or fabrication gear.", NEW, "trader_1"),
    ("AR Smart Glasses (cracked lens, still works)", "electronics", GOOD, ["electronics", "wearable"], ["electronics"], "Other wearables or small electronics.", FAIR, "trader_6"),

    ("Modular Standing Desk Pod", "home", GOOD, ["furniture", "home"], ["sports"], "An ergonomic chair or monitor.", OK, "trader_4"),
    ("Induction Cookware Set", "home", GOOD, ["kitchen", "home"], ["food"], "Garden produce or home-cooked trades.", OK, "trader_5"),
    ("Adaptive Smart-Glow Lamp Set", "home", GOOD, ["home", "electronics"], ["home"], "Other smart-home gear.", NEW, "trader_5"),
    ("Compact Water Reclaimer Unit", "home", GOOD, ["home", "sustainability"], ["tools"], "Tools or other home tech.", OK, "trader_4"),
    ("Vertical Hydroponic Grow Rack", "home", GOOD, ["home", "garden"], ["food"], "Seedlings or garden gear.", LIKE_NEW, "trader_5"),

    ("Reclaimed Leather Jacket", "fashion", GOOD, ["fashion", "vintage"], ["fashion"], "Another statement jacket, my size (M).", OK, "trader_7"),
    ("Auto-Lacing Sneakers (barely worn)", "fashion", GOOD, ["fashion"], ["games"], "Open to games or collectibles.", LIKE_NEW, "trader_7"),
    ("Salvaged Denim Jacket", "fashion", GOOD, ["fashion", "vintage"], ["music"], "Music gear or vinyl.", FAIR, "trader_2"),
    ("Thermo-Weave Winter Coat", "fashion", GOOD, ["fashion"], ["sports"], "Winter sports gear.", OK, "trader_3"),

    ("Mountain Bike", "sports", GOOD, ["sports", "outdoors"], ["photography"], "Open to a road bike or camera gear.", OK, "trader_3"),
    ("Smart-Fin Surfboard", "sports", GOOD, ["sports", "outdoors"], ["vehicles"], "A bike rack or roof box.", OK, "trader_3"),
    ("Climbing Harness + Nano-Grip Rack", "sports", GOOD, ["sports", "outdoors"], ["tools"], "Tools or gear bags.", OK, "trader_3"),
    ("Bio-Sense Yoga Mat + Block Set", "sports", GOOD, ["sports", "fitness"], ["books"], "Books on mindfulness or fitness.", NEW, "trader_9"),
    ("Electric Hover-Skates", "sports", GOOD, ["sports", "vehicles"], ["tools"], "Tools or repair gear.", OK, "trader_8"),

    ("Pre-Collapse Sci-Fi Paperback Bundle (20 books)", "books_media", GOOD, ["books", "scifi"], ["electronics"], "Small electronics or a tablet.", OK, "trader_9"),
    ("Vinyl Record Archive (40 records)", "books_media", GOOD, ["music", "vintage"], ["electronics"], "A turntable or audio gear.", OK, "trader_2"),
    ("Holo-Board Game Bundle", "books_media", GOOD, ["games", "books"], ["home"], "Furniture or home decor.", OK, "trader_7"),
    ("Augmented Graphic Novel Box Set", "books_media", GOOD, ["books"], ["fashion"], "Clothes my size (L).", LIKE_NEW, "trader_7"),

    ("Cordless Drill Set", "tools_diy", GOOD, ["tools"], ["home"], "Furniture or home goods.", OK, "trader_6"),
    ("Laser-Guided Table Saw", "tools_diy", GOOD, ["tools"], ["vehicles"], "A trailer hitch or vehicle gear.", FAIR, "trader_6"),
    ("Desktop Nano-Printer (used, fully working)", "tools_diy", GOOD, ["tools", "electronics"], ["music"], "Audio gear or instruments.", OK, "trader_6"),
    ("Auto-Sorting Tool Chest (full)", "tools_diy", GOOD, ["tools"], ["sports"], "Sports or outdoor gear.", OK, "trader_8"),
    ("Drone Repair Kit + Spare Rotors", "tools_diy", GOOD, ["tools", "electronics"], ["electronics"], "Drone parts or small electronics.", OK, "trader_6"),

    ("Home-Cooked Meal Swap", "food_garden", SERVICE, ["food", "skills"], ["food"], "A baking lesson or fresh produce.", OK, "trader_5", "None — just tell me your allergies."),
    ("Bag of Vat-Grown Potatoes", "food_garden", GOOD, ["food", "questionable life choices"], ["questionable life choices"], "Genuinely anything. A sock. A compliment.", FAIR, "trader_5"),
    ("Hydroponic Tomato Seedlings (12)", "food_garden", GOOD, ["plants", "food"], ["tools"], "Other seedlings or garden tools.", NEW, "trader_5"),
    ("Rooftop Hydro-Hive Honey (6 jars)", "food_garden", GOOD, ["food"], ["tools"], "Garden tools.", NEW, "trader_5"),
    ("Nutrient-Synth Ration Pack (10 meals)", "food_garden", GOOD, ["food"], ["tools"], "Garden tools or seedlings.", NEW, "trader_5"),

    ("Holo-Interface Design Session", "services", SERVICE, ["design", "skills"], ["fashion"], "Logo design or copywriting help in return.", OK, "trader_4", "Have a clear idea of your site's purpose before booking."),
    ("Spanish Tutoring (5 sessions)", "services", SERVICE, ["education", "skills"], ["education"], "French or Japanese tutoring in exchange.", OK, "trader_9", "Beginner-friendly, no prerequisites."),
    ("Personal Training (4-pack)", "services", SERVICE, ["fitness", "skills"], ["music"], "Music lessons or gear.", OK, "trader_3", "Please disclose any injuries beforehand."),
    ("Resume / CV Rewrite", "services", SERVICE, ["career", "skills"], ["electronics"], "Small electronics or gadgets.", OK, "trader_4", "Send your current resume + target role."),
    ("Drone Repair & Calibration", "services", SERVICE, ["tools", "skills"], ["electronics"], "Electronics or drone parts in return.", OK, "trader_6", "Bring the drone and its charger."),

    ("Roof Rack + Cargo Box", "vehicles", GOOD, ["vehicles", "outdoors"], ["sports"], "Outdoor gear.", OK, "trader_8"),
    ("Pod-Car Detailing (full interior+exterior)", "vehicles", SERVICE, ["vehicles", "skills"], ["vehicles"], "Vehicle accessories or parts.", OK, "trader_6", "Car must be accessible at a fixed address."),
    ("Electric Cargo Trike", "vehicles", GOOD, ["vehicles", "outdoors"], ["tools"], "Tools or bike parts.", OK, "trader_8"),

    ("Microblock Engineering Set (used, complete)", "toys_games", GOOD, ["games"], ["books"], "Books or graphic novels.", OK, "trader_7"),
    ("Drone Racing Kit", "toys_games", GOOD, ["games", "electronics"], ["sports"], "Outdoor or sports gear.", OK, "trader_7"),
    ("Strategy Holo-Game Mega-Bundle", "toys_games", GOOD, ["games"], ["home"], "Shelving or storage furniture.", LIKE_NEW, "trader_7"),

    ("Acoustic Guitar", "music", GOOD, ["music", "instruments"], ["sports"], "Looking for a keyboard/MIDI controller, or sports gear.", OK, "trader_2"),
    ("Analog Synthesizer", "music", GOOD, ["music", "instruments", "electronics"], ["photography"], "Camera gear.", OK, "trader_2"),
    ("Audio Interface (4-in/4-out)", "music", GOOD, ["music", "electronics"], ["tools"], "Studio furniture or tools.", LIKE_NEW, "trader_2"),

    ("4-Person Climate-Sealed Tent", "misc", GOOD, ["outdoors"], ["fashion"], "Outdoor clothing.", OK, "trader_3"),
    ("Air-Scrubber Houseplant Collection (8 plants)", "misc", GOOD, ["plants", "home"], ["books"], "Plant care books or pots.", OK, "trader_5"),
    ("Ergonomic Pod-Office Chair", "misc", GOOD, ["furniture", "home"], ["electronics"], "A monitor or desk accessory.", OK, "trader_4"),
    ("Mystery Grab Bag (contents unknown, allegedly cursed)", "misc", GOOD, ["questionable life choices"], ["questionable life choices"], "Equally chaotic energy. Surprise me.", FAIR, "trader_7"),
    ("Air Quality Drone Sensor", "misc", GOOD, ["electronics", "home"], ["tools"], "Tools or other gadgets.", NEW, "trader_4"),
]

# Already-settled trade for history/review flavor — owners set directly.
SETTLED_PAIR = [
    ("Electric Hover-Scooter", "vehicles", GOOD, ["vehicles", "electronics"], ["games"], "Games or gadgets.", OK, "trader_7"),   # now owned by the OTHER party
    ("Retro Game Console + 10 Games", "toys_games", GOOD, ["games", "electronics"], ["electronics"], "Other electronics or gadgets.", OK, "trader_8"),
]

# Deliberately cross-wired with the local user so eligibility/loop search
# has something real on first launch: Polaroid -> Guitar -> Bike -> Polaroid
# is a valid 3-way loop, and the Vinyl Archive is a *direct* match for
# the Headphones listing above.
LOCAL_USER_ITEMS = [
    ("Salvaged Polaroid Camera", "electronics", GOOD, ["photography", "vintage"], ["music"], "A synth or guitar, something musical.", OK),
    ("Personal Vinyl Archive (25 records)", "music", GOOD, ["music", "vintage"], ["electronics"], "Headphones or audio gear.", OK),
]


def build_listings() -> list[Listing]:
    listings = []
    idx = 0
    for entry in ITEMS:
        name, category, kind, tags, wants_tags, wants, condition, owner, *rest = entry
        requirements = rest[0] if rest else ""
        photos = make_photos(name, idx, PALETTE[idx % len(PALETTE)])
        listings.append(Listing(
            owner_id=owner, name=name, description=_describe(name, kind),
            kind=kind, category=category, condition=condition, tags=tags,
            wants_tags=wants_tags, wants=wants, requirements=requirements,
            photo_paths=photos,
        ))
        idx += 1

    for (name, category, kind, tags, wants_tags, wants, condition, owner), final_owner in zip(
        SETTLED_PAIR, ["trader_8", "trader_7"]
    ):
        photos = make_photos(name, idx, PALETTE[idx % len(PALETTE)])
        listings.append(Listing(
            owner_id=final_owner, name=name, description=_describe(name, kind),
            kind=kind, category=category, condition=condition, tags=tags,
            wants_tags=wants_tags, wants=wants, photo_paths=photos,
            status=ListingStatus.TRADED,
        ))
        idx += 1

    for name, category, kind, tags, wants_tags, wants, condition in LOCAL_USER_ITEMS:
        photos = make_photos(name, idx, PALETTE[idx % len(PALETTE)])
        listings.append(Listing(
            owner_id=config.LOCAL_USER_ID, name=name, description=_describe(name, kind),
            kind=kind, category=category, condition=condition, tags=tags,
            wants_tags=wants_tags, wants=wants, photo_paths=photos,
        ))
        idx += 1

    return listings


def _describe(name: str, kind: ListingKind) -> str:
    if "Potatoes" in name:
        return (
            "12 perfectly boiled potatoes, lightly salted, still faintly warm with the steam "
            "of unrealized potential. Each one boiled with intention. I have made too many."
        )
    if "Grab Bag" in name:
        return "Contents unknown. Weight suggests at least one (1) cursed object. Returns not accepted, mostly out of curiosity."
    if kind == ListingKind.SERVICE:
        return f"{name} — offered as a service, no money involved, just a fair trade back."
    return f"{name}, in good trading condition. Open to reasonable offers."


def build_users() -> list[UserProfile]:
    users = []
    for i, t in enumerate(TRADERS):
        initials = "".join(part[0] for part in t["display_name"].split()[:2]).upper()
        avatar = make_avatar(initials, f"{t['id']}.png", PALETTE[i % len(PALETTE)])
        users.append(UserProfile(
            id=t["id"], display_name=t["display_name"], bio=t["bio"], avatar_path=avatar,
            skills=t["skills"], rating_avg=t["rating"], rating_count=t["n"],
            points_balance=80 + i * 35, verified=t["n"] > 15,
        ))
    return users


def build_reviews() -> list[Review]:
    return [
        Review(trade_id="seed_trade_settled", reviewer_id="trader_7", reviewee_id="trader_8",
               rating=5, comment="Scooter was exactly as described, smooth handoff at the hub."),
        Review(trade_id="seed_trade_settled", reviewer_id="trader_8", reviewee_id="trader_7",
               rating=4, comment="Console worked great, a couple of cartridges were a bit dusty but no big deal."),
        Review(trade_id="", reviewer_id="trader_3", reviewee_id="trader_6",
               rating=5, comment="Devon fixed my tent poles in exchange for trail snacks. Absolute legend."),
        Review(trade_id="", reviewer_id="trader_9", reviewee_id="trader_2",
               rating=5, comment="Traded tutoring for guitar lessons, Noah is a patient teacher."),
    ]


def build_trades(listings: list[Listing]) -> list[Trade]:
    by_name = {l.name: l for l in listings}
    potatoes, camera = by_name["Bag of Vat-Grown Potatoes"], by_name["Salvaged Vintage Camera"]
    vinyl, headphones = by_name["Personal Vinyl Archive (25 records)"], by_name["Neural Noise-Cancelling Headphones"]
    bike, drill = by_name["Mountain Bike"], by_name["Cordless Drill Set"]
    scooter, console = by_name["Electric Hover-Scooter"], by_name["Retro Game Console + 10 Games"]

    return [
        Trade(
            offered_listing_id=potatoes.id, requested_listing_id=camera.id, proposer_id="trader_5",
            note="My entire bag of vat-grown potatoes for your salvaged camera. I cannot promise warmth. I CAN promise commitment to the bit.",
            status=TradeStatus.PROPOSED,
        ),
        Trade(
            offered_listing_id=vinyl.id, requested_listing_id=headphones.id, proposer_id=config.LOCAL_USER_ID,
            note="My vinyl collection for your headphones — seems like a fair swap?",
            status=TradeStatus.AWAITING_DROPOFF, delivery_method="handoff",
            escrow_hub=config.ESCROW_HUB_NAMES[0],
        ),
        Trade(
            offered_listing_id=bike.id, requested_listing_id=drill.id, proposer_id="trader_3",
            note="Bike for the drill set? Long shot but figured I'd ask.",
            status=TradeStatus.DECLINED,
        ),
        Trade(
            id="seed_trade_settled", offered_listing_id=scooter.id, requested_listing_id=console.id,
            proposer_id="trader_8", note="Scooter for the retro console + games bundle.",
            status=TradeStatus.COMPLETED, delivery_method="deliver",
            escrow_hub=config.ESCROW_HUB_NAMES[2], delivery_fee_points=config.DELIVERY_FEE_POINTS,
            proof_submitted=True, proof_verified=True,
        ),
    ]


def build_notifications(trades: list[Trade]) -> list[Notification]:
    headphones_trade = next(t for t in trades if t.status == TradeStatus.AWAITING_DROPOFF)
    return [
        Notification(user_id=config.LOCAL_USER_ID, kind="system", title="Welcome to Re-Trade",
                      body="Browse the marketplace, add something to your backpack, and let the AI find your first trade."),
        Notification(user_id=config.LOCAL_USER_ID, kind="trade_status", title="Trade accepted",
                      body=f"Drop off your vinyl collection at: {headphones_trade.escrow_hub}",
                      related_id=headphones_trade.id),
        Notification(user_id=config.LOCAL_USER_ID, kind="points_received", title="Starting balance granted",
                      body=f"You received {config.STARTING_POINTS_BALANCE} points to get started."),
    ]


def main() -> None:
    listings = build_listings()
    save_listings(listings)
    print(f"Seeded {len(listings)} listings ({len(LOCAL_USER_ITEMS)} in your backpack) with {len(ANGLES)} photos each.")

    for item in LOCAL_USER_ITEMS:
        listing = next(l for l in listings if l.name == item[0])
        add_to_backpack(listing.id)

    ensure_local_user()
    for user in build_users():
        upsert_user(user)
    make_placeholder_avatar()
    print(f"Seeded {len(TRADERS)} trader profiles with avatars.")

    save_reviews(build_reviews())
    trades = build_trades(listings)
    save_trades(trades)
    save_notifications(build_notifications(trades))
    print(f"Seeded {len(trades)} trades and notifications.")


if __name__ == "__main__":
    main()
