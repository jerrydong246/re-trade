"""Rounds the corners of plain widgets built in pure Python (Button,
TextInput, etc.) that don't already get rounding from a .kv rule — popups
built as ad-hoc widget trees (trade_proposal_popup, convert_points_popup,
...) are the main case, since Kivy's stock Button/TextInput skins are flat
rectangles with hard corners."""
from __future__ import annotations

from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget

import ui.styles.theme as theme


def round_bg(widget: Widget, color=None, radius=None) -> None:
    """Replaces whatever flat background a Button/TextInput would normally
    paint with a rounded one. Pass the widget's intended fill as `color`;
    its own `background_color`/`background_normal` should be left at
    transparent ("", (0,0,0,0)) by the caller so this is the only fill."""
    fill = color if color is not None else getattr(widget, "background_color", theme.BG_PANEL_LIGHT)
    rad = radius if radius is not None else dp(theme.RADIUS_MD)
    with widget.canvas.before:
        gc = Color(rgba=fill)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[rad])
    widget.bind(pos=lambda _i, v: setattr(rect, "pos", v),
                size=lambda _i, v: setattr(rect, "size", v))
    widget._round_bg_color_instr = gc  # keep a ref so it isn't garbage-collected
    widget._round_bg_rect = rect
