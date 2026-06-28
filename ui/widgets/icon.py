"""Vector icon widget — every icon used in the app is drawn directly on
Kivy's canvas with Line/Ellipse/Rectangle/Triangle primitives instead of a
Unicode glyph. No external font or image asset is needed, so icons render
identically on every machine (the previous emoji-glyph approach silently
failed for 9 of the app's icons because the default font has no coverage
for them)."""
from __future__ import annotations

import math
from pathlib import Path

from kivy.factory import Factory
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle, Triangle
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget

import ui.styles.theme as theme


def _star_points(cx: float, cy: float, r_outer: float, r_inner: float, n: int) -> list:
    pts = []
    rotation = -math.pi / 2
    for i in range(n * 2):
        r = r_outer if i % 2 == 0 else r_inner
        angle = rotation + i * math.pi / n
        pts.extend([cx + r * math.cos(angle), cy + r * math.sin(angle)])
    pts.extend(pts[:2])
    return pts


def _inset(x: float, y: float, w: float, h: float, pad: float = 0.16):
    ix, iy = x + w * pad, y + h * pad
    return ix, iy, w - 2 * w * pad, h - 2 * h * pad


# ── Recipes ──────────────────────────────────────────────────────────────────
# Each recipe receives the widget's (x, y, w, h) box and issues canvas
# instructions only — Color is already pushed by the caller.

def _electronics(x, y, w, h, lw):
    cx = x + w * 0.5
    pts = [
        x + w * 0.58, y + h * 0.95,
        x + w * 0.28, y + h * 0.42,
        x + w * 0.48, y + h * 0.42,
        x + w * 0.34, y + h * 0.05,
        x + w * 0.74, y + h * 0.58,
        x + w * 0.50, y + h * 0.58,
    ]
    Line(points=pts, width=lw, joint="round", cap="round", close=True)


def _home(x, y, w, h, lw):
    Line(points=[x + w * 0.10, y + h * 0.50, x + w * 0.50, y + h * 0.92, x + w * 0.90, y + h * 0.50],
         width=lw, joint="round", cap="round")
    Line(rectangle=(x + w * 0.22, y + h * 0.08, w * 0.56, h * 0.46), width=lw)


def _fashion(x, y, w, h, lw):
    cx = x + w * 0.5
    Ellipse(pos=(cx - w * 0.07, y + h * 0.80), size=(w * 0.14, h * 0.16), angle_start=200, angle_end=340)
    Line(points=[
        cx, y + h * 0.78,
        x + w * 0.08, y + h * 0.30,
        x + w * 0.92, y + h * 0.30,
        cx, y + h * 0.78,
    ], width=lw, joint="round", cap="round")
    Line(points=[x + w * 0.20, y + h * 0.46, x + w * 0.80, y + h * 0.46], width=lw)


def _sports(x, y, w, h, lw):
    ix, iy, iw, ih = _inset(x, y, w, h, 0.12)
    Line(circle=(x + w * 0.5, y + h * 0.5, min(iw, ih) * 0.5), width=lw)
    Line(points=[x + w * 0.5, iy, x + w * 0.5, iy + ih], width=lw)
    Line(points=[ix, y + h * 0.5, ix + iw, y + h * 0.5], width=lw)


def _books_media(x, y, w, h, lw):
    Line(rectangle=(x + w * 0.16, y + h * 0.16, w * 0.34, h * 0.68), width=lw)
    Line(rectangle=(x + w * 0.50, y + h * 0.16, w * 0.34, h * 0.68), width=lw)
    Line(points=[x + w * 0.5, y + h * 0.16, x + w * 0.5, y + h * 0.84], width=lw)


def _tools_diy(x, y, w, h, lw):
    Line(circle=(x + w * 0.34, y + h * 0.70, w * 0.16), width=lw)
    Line(points=[x + w * 0.46, y + h * 0.58, x + w * 0.84, y + h * 0.18], width=lw * 1.4, cap="round")


def _food_garden(x, y, w, h, lw):
    Line(points=[
        x + w * 0.5, y + h * 0.92,
        x + w * 0.16, y + h * 0.55,
        x + w * 0.5, y + h * 0.12,
        x + w * 0.84, y + h * 0.55,
        x + w * 0.5, y + h * 0.92,
    ], width=lw, joint="round")
    Line(points=[x + w * 0.5, y + h * 0.92, x + w * 0.5, y + h * 0.30], width=lw)


def _services(x, y, w, h, lw):
    pts = _star_points(x + w * 0.5, y + h * 0.5, min(w, h) * 0.46, min(w, h) * 0.16, 4)
    Line(points=pts, width=lw, joint="round", close=True)


def _vehicles(x, y, w, h, lw):
    Line(rounded_rectangle=(x + w * 0.10, y + h * 0.38, w * 0.80, h * 0.30, dp(3)), width=lw)
    Line(points=[x + w * 0.18, y + h * 0.68, x + w * 0.30, y + h * 0.86, x + w * 0.70, y + h * 0.86, x + w * 0.82, y + h * 0.68],
         width=lw, joint="round")
    Ellipse(pos=(x + w * 0.20, y + h * 0.18), size=(w * 0.16, h * 0.16))
    Ellipse(pos=(x + w * 0.64, y + h * 0.18), size=(w * 0.16, h * 0.16))


def _toys_games(x, y, w, h, lw):
    Line(rounded_rectangle=(x + w * 0.16, y + h * 0.16, w * 0.68, h * 0.68, dp(4)), width=lw)
    r = w * 0.07
    for px, py in [(0.32, 0.32), (0.5, 0.5), (0.68, 0.68)]:
        Ellipse(pos=(x + w * px - r / 2, y + h * py - r / 2), size=(r, r))


def _music(x, y, w, h, lw):
    Line(points=[x + w * 0.62, y + h * 0.85, x + w * 0.62, y + h * 0.30], width=lw, cap="round")
    Line(points=[x + w * 0.62, y + h * 0.85, x + w * 0.84, y + h * 0.78], width=lw, cap="round")
    Ellipse(pos=(x + w * 0.36, y + h * 0.16), size=(w * 0.26, h * 0.22))


def _misc(x, y, w, h, lw):
    pts = _star_points(x + w * 0.5, y + h * 0.5, min(w, h) * 0.46, min(w, h) * 0.20, 5)
    Line(points=pts, width=lw, joint="round", close=True)


def _heart(x, y, w, h, lw, filled):
    cx = x + w * 0.5
    r = w * 0.22
    if filled:
        Ellipse(pos=(x + w * 0.5 - r * 2, y + h * 0.42), size=(r * 2, r * 2))
        Ellipse(pos=(x + w * 0.5, y + h * 0.42), size=(r * 2, r * 2))
        Triangle(points=[x + w * 0.5 - r * 2, y + h * 0.50, x + w * 0.5 + r * 2, y + h * 0.50, cx, y + h * 0.10])
    else:
        Line(circle=(cx - r, y + h * 0.42 + r, r), width=lw)
        Line(circle=(cx + r, y + h * 0.42 + r, r), width=lw)
        Line(points=[cx - r * 2, y + h * 0.50, cx, y + h * 0.10, cx + r * 2, y + h * 0.50], width=lw, joint="round")


def _favorite_filled(x, y, w, h, lw):
    _heart(x, y, w, h, lw, True)


def _favorite_empty(x, y, w, h, lw):
    _heart(x, y, w, h, lw, False)


def _chat(x, y, w, h, lw):
    Line(rounded_rectangle=(x + w * 0.10, y + h * 0.30, w * 0.80, h * 0.58, dp(5)), width=lw)
    Line(points=[x + w * 0.28, y + h * 0.30, x + w * 0.20, y + h * 0.12, x + w * 0.42, y + h * 0.30],
         width=lw, joint="round")


def _search(x, y, w, h, lw):
    r = min(w, h) * 0.30
    cx, cy = x + w * 0.42, y + h * 0.58
    Line(circle=(cx, cy, r), width=lw)
    Line(points=[cx + r * 0.75, cy - r * 0.75, x + w * 0.88, y + h * 0.12], width=lw * 1.3, cap="round")


def _settings(x, y, w, h, lw):
    cx, cy = x + w * 0.5, y + h * 0.5
    r_in = min(w, h) * 0.16
    r_out = min(w, h) * 0.42
    Line(circle=(cx, cy, r_in), width=lw)
    for i in range(6):
        angle = i * math.pi / 3
        x1 = cx + r_in * 1.3 * math.cos(angle)
        y1 = cy + r_in * 1.3 * math.sin(angle)
        x2 = cx + r_out * math.cos(angle)
        y2 = cy + r_out * math.sin(angle)
        Line(points=[x1, y1, x2, y2], width=lw, cap="round")


def _close(x, y, w, h, lw):
    ix, iy, iw, ih = _inset(x, y, w, h, 0.22)
    Line(points=[ix, iy, ix + iw, iy + ih], width=lw, cap="round")
    Line(points=[ix, iy + ih, ix + iw, iy], width=lw, cap="round")


def _back(x, y, w, h, lw):
    cx, cy = x + w * 0.58, y + h * 0.5
    Line(points=[cx, y + h * 0.20, x + w * 0.30, cy, cx, y + h * 0.80], width=lw, joint="round", cap="round")


def _accept(x, y, w, h, lw):
    Line(points=[x + w * 0.18, y + h * 0.48, x + w * 0.42, y + h * 0.22, x + w * 0.84, y + h * 0.74],
         width=lw, joint="round", cap="round")


def _points(x, y, w, h, lw):
    r = min(w, h) * 0.40
    cx, cy = x + w * 0.5, y + h * 0.5
    Line(circle=(cx, cy, r), width=lw)
    Line(points=[cx - r * 0.55, cy, cx + r * 0.55, cy], width=lw)


def _notification_bell(x, y, w, h, lw):
    cx = x + w * 0.5
    # Solid filled shapes, not thin Line arcs — at icon sizes this small
    # (~18dp) a thin stroked arc anti-aliases into a blurry blob instead of
    # a recognizable bell. Filled primitives stay crisp at any size.
    RoundedRectangle(
        pos=(x + w * 0.16, y + h * 0.30), size=(w * 0.68, h * 0.50),
        radius=[w * 0.34, w * 0.34, w * 0.06, w * 0.06],
    )
    RoundedRectangle(pos=(x + w * 0.10, y + h * 0.24), size=(w * 0.80, h * 0.08), radius=[h * 0.04])
    Ellipse(pos=(cx - w * 0.07, y + h * 0.08), size=(w * 0.14, h * 0.14))
    Ellipse(pos=(cx - w * 0.05, y + h * 0.86), size=(w * 0.10, h * 0.10))


def _person(x, y, w, h, lw):
    cx = x + w * 0.5
    r = min(w, h) * 0.18
    Line(circle=(cx, y + h * 0.68, r), width=lw)
    Line(rounded_rectangle=(x + w * 0.22, y + h * 0.10, w * 0.56, h * 0.40, dp(8)), width=lw)


def _backpack(x, y, w, h, lw):
    Line(rounded_rectangle=(x + w * 0.18, y + h * 0.12, w * 0.64, h * 0.68, dp(7)), width=lw)
    Line(points=[x + w * 0.34, y + h * 0.80, x + w * 0.34, y + h * 0.92,
                 x + w * 0.66, y + h * 0.92, x + w * 0.66, y + h * 0.80],
         width=lw, joint="round")
    Line(rounded_rectangle=(x + w * 0.36, y + h * 0.40, w * 0.28, h * 0.20, dp(4)), width=lw)


def _exchange(x, y, w, h, lw):
    Line(points=[x + w * 0.18, y + h * 0.64, x + w * 0.78, y + h * 0.64], width=lw, cap="round")
    Line(points=[x + w * 0.62, y + h * 0.50, x + w * 0.82, y + h * 0.64, x + w * 0.62, y + h * 0.80],
         width=lw, joint="round", cap="round")
    Line(points=[x + w * 0.82, y + h * 0.36, x + w * 0.22, y + h * 0.36], width=lw, cap="round")
    Line(points=[x + w * 0.38, y + h * 0.20, x + w * 0.18, y + h * 0.36, x + w * 0.38, y + h * 0.52],
         width=lw, joint="round", cap="round")


def _hub(x, y, w, h, lw):
    """Drop-off tray with an arrow pointing down into it — used wherever
    items are converging on the escrow hub (give/get preview, drop-off
    status)."""
    cx = x + w * 0.5
    Line(points=[cx, y + h * 0.92, cx, y + h * 0.42], width=lw, cap="round")
    Line(points=[cx - w * 0.16, y + h * 0.58, cx, y + h * 0.42, cx + w * 0.16, y + h * 0.58],
         width=lw, joint="round", cap="round")
    Line(points=[
        x + w * 0.12, y + h * 0.36,
        x + w * 0.12, y + h * 0.14,
        x + w * 0.88, y + h * 0.14,
        x + w * 0.88, y + h * 0.36,
    ], width=lw, joint="round", cap="round")


def _help(x, y, w, h, lw):
    cx, cy = x + w * 0.5, y + h * 0.5
    r = min(w, h) * 0.40
    Line(circle=(cx, cy, r), width=lw)
    # Question-mark hook: one smooth rounded arc curving down into a stem,
    # simpler than a multi-segment path so it stays legible at icon size.
    Line(circle=(cx, cy + r * 0.18, r * 0.34, 0, 290), width=lw)
    Line(points=[cx + r * 0.05, cy - r * 0.05, cx + r * 0.05, cy - r * 0.22],
         width=lw, cap="round")
    Ellipse(pos=(cx - lw * 0.6, y + h * 0.22), size=(lw * 1.2, lw * 1.2))


def _menu(x, y, w, h, lw):
    for frac in (0.28, 0.5, 0.72):
        Line(points=[x + w * 0.16, y + h * frac, x + w * 0.84, y + h * frac], width=lw, cap="round")


def _globe(x, y, w, h, lw):
    cx, cy = x + w * 0.5, y + h * 0.5
    r = min(w, h) * 0.40
    Line(circle=(cx, cy, r), width=lw)
    Line(ellipse=(cx - r * 0.45, cy - r, r * 0.9, r * 2), width=lw)
    Line(points=[cx - r, cy, cx + r, cy], width=lw)


_RECIPES = {
    "electronics": _electronics,
    "home": _home,
    "fashion": _fashion,
    "sports": _sports,
    "books_media": _books_media,
    "tools_diy": _tools_diy,
    "food_garden": _food_garden,
    "services": _services,
    "vehicles": _vehicles,
    "toys_games": _toys_games,
    "music": _music,
    "misc": _misc,
    "favorite_filled": _favorite_filled,
    "favorite_empty": _favorite_empty,
    "chat": _chat,
    "search": _search,
    "settings": _settings,
    "close": _close,
    "decline": _close,
    "back": _back,
    "accept": _accept,
    "points": _points,
    "notification_bell": _notification_bell,
    "person": _person,
    "backpack": _backpack,
    "exchange": _exchange,
    "hub": _hub,
    "help": _help,
    "menu": _menu,
    "globe": _globe,
}


class Icon(Widget):
    """Draws a small flat-color vector icon. Set `name` to one of the keys
    in _RECIPES and `color` to an RGBA tuple/list."""

    name = StringProperty("misc")
    color = ListProperty(list(theme.TEXT_PRIMARY))
    line_width = NumericProperty(1.6)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, name=self._redraw, color=self._redraw)
        self._redraw()

    def _redraw(self, *_args) -> None:
        self.canvas.clear()
        recipe = _RECIPES.get(self.name)
        if recipe is None or self.width <= 0 or self.height <= 0:
            return
        with self.canvas:
            Color(*self.color)
            recipe(self.x, self.y, self.width, self.height, dp(self.line_width))


class IconLabel(BoxLayout):
    """Icon + text side by side — the standard replacement anywhere a raw
    emoji glyph used to sit next to a label inside a single Button
    (Button.text can't mix a drawn icon with text). A real Python class
    (not a kv "@" dynamic class) so its properties compose correctly when
    further mixed with ButtonBehavior etc. in other widgets' kv rules —
    Kivy's "@" dynamic-class properties don't reliably propagate through a
    second level of "+" composition."""

    icon_name = StringProperty("misc")
    icon_color = ListProperty(list(theme.TEXT_PRIMARY))
    icon_size = NumericProperty(dp(16))
    text = StringProperty("")
    text_color = ListProperty(list(theme.TEXT_PRIMARY))
    text_bold = BooleanProperty(False)
    text_font_size = StringProperty(theme.FONT_SIZE_SMALL)


Factory.register("Icon", cls=Icon)
Factory.register("IconLabel", cls=IconLabel)
Builder.load_file(str(Path(__file__).with_suffix(".kv")))
