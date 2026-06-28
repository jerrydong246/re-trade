"""Visualizes a multi-party trade loop as an actual node graph — circles for
each item in the cycle, arranged in a circle, connected by directional
arrows — instead of just a text list. Matches how core/trade_cycles.py
actually models it internally (a directed graph, searched with a pruned
DFS), just rendered."""
import math
from pathlib import Path

from kivy.graphics import Color, Ellipse, Line
from kivy.lang import Builder
from kivy.properties import ListProperty
from kivy.uix.label import Label
from kivy.uix.widget import Widget

import ui.styles.theme as theme

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class TradeLoopGraph(Widget):
    node_labels = ListProperty([])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(size=self._redraw, pos=self._redraw, node_labels=self._redraw)

    def _redraw(self, *_args) -> None:
        self.canvas.after.clear()
        for child in list(self.children):
            self.remove_widget(child)

        n = len(self.node_labels)
        if n < 2 or self.width <= 1 or self.height <= 1:
            return

        cx, cy = self.x + self.width / 2, self.y + self.height / 2
        radius = max(30, min(self.width, self.height) / 2 - 40)
        points = []
        for i in range(n):
            angle = 2 * math.pi * i / n - math.pi / 2
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))

        with self.canvas.after:
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                Color(*theme.ACCENT_CYAN)
                Line(points=[x1, y1, x2, y2], width=1.4)
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                ang = math.atan2(y2 - y1, x2 - x1)
                size = 7
                Line(points=[
                    mx - size * math.cos(ang - 0.45), my - size * math.sin(ang - 0.45),
                    mx, my,
                    mx - size * math.cos(ang + 0.45), my - size * math.sin(ang + 0.45),
                ], width=1.4)
            for i, (px, py) in enumerate(points):
                Color(*(theme.ACCENT_MAGENTA if i == 0 else theme.BG_PANEL_LIGHT))
                Ellipse(pos=(px - 9, py - 9), size=(18, 18))
                Color(*theme.BORDER_GLOW)
                Line(circle=(px, py, 9), width=1.2)

        for i, (px, py) in enumerate(points):
            below = py < cy
            label = Label(
                text=self.node_labels[i], color=theme.TEXT_PRIMARY, font_size="11sp",
                size_hint=(None, None), size=(130, 32),
                pos=(px - 65, py - 40 if below else py + 12),
                halign="center", valign="middle", shorten=True,
            )
            label.text_size = label.size
            self.add_widget(label)
