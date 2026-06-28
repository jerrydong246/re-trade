"""
Curated local photo paths for every item type in the mock catalog.
Photos live in tradehack/photos/ — downloaded from Unsplash at setup time.
"""

from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent
_PHOTOS = _ROOT / "photos"
_PLACEHOLDER_AVATAR = _ROOT / "assets" / "images" / "avatars" / "placeholder.png"


def _p(filename: str) -> str:
    """Return absolute path to a photo file."""
    return str(_PHOTOS / filename)


# Ordered longest-match-first so "acoustic guitar" beats "guitar".
_NAME_MAP: list[tuple[str, str]] = [
    # ── Electronics ──────────────────────────────────────────────────────────
    ("vintage camera",          _p("vintage_camera.jpg")),
    ("polaroid",                _p("polaroid.jpg")),
    ("noise-cancelling",        _p("headphones.jpg")),
    ("headphone",               _p("headphones.jpg")),
    ("mechanical keyboard",     _p("keyboard.jpg")),
    ("keyboard",                _p("keyboard.jpg")),
    ("drone racing",            _p("drone_racing.jpg")),
    ("drone",                   _p("drone.jpg")),
    ("camera",                  _p("vintage_camera.jpg")),
    # ── Home ─────────────────────────────────────────────────────────────────
    ("standing desk",           _p("standing_desk.jpg")),
    ("mid-century armchair",    _p("armchair.jpg")),
    ("armchair",                _p("armchair.jpg")),
    ("ergonomic office chair",  _p("office_chair.jpg")),
    ("office chair",            _p("office_chair.jpg")),
    ("chair",                   _p("armchair.jpg")),
    ("cast iron",               _p("cast_iron.jpg")),
    ("cookware",                _p("cast_iron.jpg")),
    ("smart led lamp",          _p("lamp.jpg")),
    ("lamp",                    _p("lamp.jpg")),
    ("desk",                    _p("standing_desk.jpg")),
    # ── Fashion ──────────────────────────────────────────────────────────────
    ("leather jacket",          _p("leather_jacket.jpg")),
    ("vintage denim jacket",    _p("denim_jacket.jpg")),
    ("denim jacket",            _p("denim_jacket.jpg")),
    ("jacket",                  _p("leather_jacket.jpg")),
    ("designer sneaker",        _p("sneakers.jpg")),
    ("sneaker",                 _p("sneakers.jpg")),
    ("wool winter coat",        _p("winter_coat.jpg")),
    ("winter coat",             _p("winter_coat.jpg")),
    ("coat",                    _p("winter_coat.jpg")),
    # ── Sports ───────────────────────────────────────────────────────────────
    ("mountain bike",           _p("mountain_bike.jpg")),
    ("bike",                    _p("mountain_bike.jpg")),
    ("surfboard",               _p("surfboard.jpg")),
    ("climbing harness",        _p("climbing.jpg")),
    ("climbing",                _p("climbing.jpg")),
    ("harness",                 _p("climbing.jpg")),
    ("yoga mat",                _p("yoga_mat.jpg")),
    ("yoga",                    _p("yoga_mat.jpg")),
    # ── Books & Media ─────────────────────────────────────────────────────────
    ("sci-fi paperback",        _p("books.jpg")),
    ("graphic novel",           _p("graphic_novel.jpg")),
    ("paperback",               _p("books.jpg")),
    ("vinyl record",            _p("vinyl.jpg")),
    ("vinyl",                   _p("vinyl2.jpg")),
    ("board game",              _p("board_games.jpg")),
    ("book",                    _p("books.jpg")),
    # ── Tools & DIY ───────────────────────────────────────────────────────────
    ("cordless drill",          _p("drill.jpg")),
    ("drill",                   _p("drill.jpg")),
    ("table saw",               _p("table_saw.jpg")),
    ("3d printer",              _p("printer_3d.jpg")),
    ("tool chest",              _p("tool_chest.jpg")),
    ("tool",                    _p("drill.jpg")),
    # ── Food & Garden ─────────────────────────────────────────────────────────
    ("home-cooked meal",        _p("food_meal.jpg")),
    ("boiled potato",           _p("potatoes.jpg")),
    ("potato",                  _p("potatoes.jpg")),
    ("heirloom tomato",         _p("seedlings.jpg")),
    ("tomato seedling",         _p("seedlings.jpg")),
    ("seedling",                _p("seedlings.jpg")),
    ("beehive honey",           _p("honey.jpg")),
    ("honey",                   _p("honey.jpg")),
    ("meal",                    _p("food_meal.jpg")),
    # ── Services ──────────────────────────────────────────────────────────────
    ("web design",              _p("web_design.jpg")),
    ("spanish tutor",           _p("tutoring.jpg")),
    ("tutoring",                _p("tutoring.jpg")),
    ("personal training",       _p("training.jpg")),
    ("training",                _p("training.jpg")),
    ("resume",                  _p("resume.jpg")),
    ("cv rewrite",              _p("resume.jpg")),
    # ── Vehicles ──────────────────────────────────────────────────────────────
    ("vintage moped",           _p("moped.jpg")),
    ("electric scooter",        _p("electric_scooter.jpg")),
    ("roof rack",               _p("roof_rack.jpg")),
    ("car detailing",           _p("car.jpg")),
    ("moped",                   _p("moped.jpg")),
    ("scooter",                 _p("electric_scooter.jpg")),
    ("car",                     _p("car.jpg")),
    # ── Toys & Games ──────────────────────────────────────────────────────────
    ("lego technic",            _p("lego.jpg")),
    ("lego",                    _p("lego.jpg")),
    ("retro game console",      _p("retro_console.jpg")),
    ("game console",            _p("retro_console.jpg")),
    ("strategy board game",     _p("strategy_games.jpg")),
    # ── Music ─────────────────────────────────────────────────────────────────
    ("acoustic guitar",         _p("acoustic_guitar.jpg")),
    ("analog synthesizer",      _p("synthesizer.jpg")),
    ("synthesizer",             _p("synthesizer.jpg")),
    ("audio interface",         _p("audio_interface.jpg")),
    ("guitar",                  _p("acoustic_guitar.jpg")),
    # ── Misc ──────────────────────────────────────────────────────────────────
    ("mystery grab bag",        _p("mystery.jpg")),  # must be before "tent" / "content"
    ("mystery",                 _p("mystery.jpg")),
    ("4-person camping tent",   _p("camping_tent.jpg")),
    ("camping tent",            _p("camping_tent.jpg")),
    ("camping",                 _p("camping_tent.jpg")),
    ("houseplant collection",   _p("houseplants.jpg")),
    ("houseplant",              _p("houseplants.jpg")),
    ("plant collection",        _p("houseplants.jpg")),
]

_CATEGORY_MAP: dict[str, str] = {
    "electronics":  _p("electronics_cat.jpg"),
    "home":         _p("armchair.jpg"),
    "fashion":      _p("fashion_cat.jpg"),
    "sports":       _p("sports_cat.jpg"),
    "books_media":  _p("books.jpg"),
    "tools_diy":    _p("drill.jpg"),
    "food_garden":  _p("seedlings.jpg"),
    "services":     _p("web_design.jpg"),
    "vehicles":     _p("car.jpg"),
    "toys_games":   _p("board_games.jpg"),
    "music":        _p("acoustic_guitar.jpg"),
    "misc":         _p("houseplants.jpg"),
}

_DEFAULT = _p("vintage_camera.jpg")


def photo_url_for(name: str, category: str = "misc") -> str:
    """Return a local photo path for an item, matched by name then category."""
    lower = name.lower()
    for keyword, path in _NAME_MAP:
        if keyword in lower:
            return path
    return _CATEGORY_MAP.get(category, _DEFAULT)


def needs_fallback(photo_path: str) -> bool:
    """True when photo_path is missing, a Windows backslash path, or a dev placeholder."""
    if not photo_path:
        return True
    if "\\" in photo_path:          # Windows-style path from seed data
        return True
    if "/images/mock/" in photo_path:
        return True
    return False


def resolve_photo(raw_path: str, name: str = "", category: str = "misc") -> str:
    """Single entry point every screen/widget should use instead of reading
    listing.photo_path directly — wraps needs_fallback/photo_url_for so
    there's exactly one fallback code path used everywhere in the app."""
    return photo_url_for(name, category) if needs_fallback(raw_path) else raw_path


_INITIAL_AVATAR_DIR = _ROOT / "assets" / "images" / "avatars" / "initials"
_INITIAL_COLORS = [
    (0.20, 0.55, 0.95), (0.85, 0.35, 0.55), (0.30, 0.70, 0.45),
    (0.90, 0.55, 0.20), (0.55, 0.35, 0.85), (0.20, 0.70, 0.70),
]


def _initial_avatar_path(display_name: str) -> str:
    """Generates (and caches) a colored-circle + initial-letter avatar for
    someone with no real photo — a single shared silhouette doesn't help
    tell traders apart in a list, an initial does."""
    from PIL import Image, ImageDraw, ImageFont

    letter = (display_name or "?").strip()[:1].upper() or "?"
    color = _INITIAL_COLORS[hash(display_name) % len(_INITIAL_COLORS)]
    path = _INITIAL_AVATAR_DIR / f"{letter}_{_INITIAL_COLORS.index(color)}.png"
    if path.exists():
        return str(path)

    _INITIAL_AVATAR_DIR.mkdir(parents=True, exist_ok=True)
    size = 128
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    rgb = tuple(int(c * 255) for c in color)
    draw.ellipse([0, 0, size, size], fill=rgb)
    try:
        font = ImageFont.truetype("arialbd.ttf", int(size * 0.46))
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), letter, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1]), letter,
              fill=(255, 255, 255, 255), font=font)
    img.save(path)
    return str(path)


def resolve_avatar(raw_path: str, display_name: str = "") -> str:
    """Avatars have no name/category to keyword-match against. With a
    display name available, fall back to a generated initial-letter
    avatar (distinguishes traders in a list); otherwise the neutral
    silhouette placeholder."""
    if not needs_fallback(raw_path):
        return raw_path
    if display_name:
        try:
            return _initial_avatar_path(display_name)
        except Exception:
            pass
    return str(_PLACEHOLDER_AVATAR)
