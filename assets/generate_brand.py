"""Generates the Re-Trade brand assets: an icon mark (two interlocking
arcs — visually the same "A trades to B trades to C" loop the trade-cycle
feature finds) plus three horizontal lockups (mark + wordmark) at the sizes
the UI actually needs. Re-run any time the brand should change:

    python assets/generate_brand.py

Swap the name/colors via config.APP_NAME / ui/styles/theme.py and re-run —
nothing downstream hardcodes this look.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFont

import config

OUT_DIR = Path(__file__).resolve().parent / "images" / "brand"

CYAN = (0, 230, 255, 255)
MAGENTA = (217, 51, 242, 255)
BG_DEEP = (10, 13, 23, 255)
TEXT = (230, 245, 255, 255)


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    names = ["arialbd.ttf", "arial.ttf"] if bold else ["arial.ttf"]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _arrowhead(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, angle_deg: float, size: float, color) -> None:
    """Small triangle tangent to the circle of radius r at angle_deg, pointing
    in the direction of travel (clockwise)."""
    a = math.radians(angle_deg)
    tx, ty = cx + r * math.cos(a), cy + r * math.sin(a)
    tangent = a + math.pi / 2
    tip = (tx + size * math.cos(tangent), ty + size * math.sin(tangent))
    base1 = (tx + size * 0.6 * math.cos(tangent - math.pi / 2 + 0.5) - size * 0.2 * math.cos(tangent),
              ty + size * 0.6 * math.sin(tangent - math.pi / 2 + 0.5) - size * 0.2 * math.sin(tangent))
    base2 = (tx - size * 0.5 * math.cos(a), ty - size * 0.5 * math.sin(a))
    draw.polygon([tip, base1, base2], fill=color)


def draw_mark(img: Image.Image, cx: float, cy: float, r: float, stroke: int) -> None:
    draw = ImageDraw.Draw(img)
    bbox = [cx - r, cy - r, cx + r, cy + r]
    draw.arc(bbox, start=200, end=340, fill=CYAN, width=stroke)
    draw.arc(bbox, start=20, end=160, fill=MAGENTA, width=stroke)
    _arrowhead(draw, cx, cy, r, 340, stroke * 1.8, CYAN)
    _arrowhead(draw, cx, cy, r, 160, stroke * 1.8, MAGENTA)


def make_icon(size: int) -> Image.Image:
    """Square app-icon style mark: rounded dark tile + centered loop."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = size * 0.06
    draw.rounded_rectangle([pad, pad, size - pad, size - pad], radius=size * 0.22, fill=BG_DEEP)
    draw_mark(img, size / 2, size / 2, size * 0.30, max(2, round(size * 0.07)))
    return img


def make_lockup(mark_px: int, text_size: int, padding: int) -> Image.Image:
    """Transparent horizontal lockup: mark on the left, wordmark on the right
    — used directly on dark screen backgrounds (top bar, splash, about)."""
    font = _font(text_size)
    name = config.APP_NAME.upper()
    tmp = Image.new("RGBA", (10, 10))
    text_w = ImageDraw.Draw(tmp).textbbox((0, 0), name, font=font)[2]
    width = padding + mark_px + padding // 2 + text_w + padding
    height = max(mark_px, text_size + 6) + padding * 2
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw_mark(img, padding + mark_px / 2, height / 2, mark_px / 2, max(2, round(mark_px * 0.09)))
    draw = ImageDraw.Draw(img)
    text_x = padding + mark_px + padding // 2
    draw.text((text_x, height / 2), name, font=font, fill=TEXT, anchor="lm")
    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    make_icon(512).save(OUT_DIR / "icon_512.png")
    make_lockup(mark_px=40, text_size=20, padding=8).save(OUT_DIR / "logo_topbar.png")
    make_lockup(mark_px=72, text_size=30, padding=12).save(OUT_DIR / "logo_medium.png")
    make_lockup(mark_px=140, text_size=52, padding=20).save(OUT_DIR / "logo_splash.png")

    print(f"Generated brand assets in {OUT_DIR}:")
    for f in sorted(OUT_DIR.glob("*.png")):
        with Image.open(f) as im:
            print(f"  {f.name}  {im.size[0]}x{im.size[1]}")


if __name__ == "__main__":
    main()
