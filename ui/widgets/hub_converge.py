"""Replaces the plain "->" between a trade's give/get item photos — a hub
icon in the middle with a dot animation in two sequential phases: first a
dot travels from the left item to the hub and fades, then a dot travels
from the right item to the hub and fades, looping."""
from pathlib import Path

from kivy.animation import Animation
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import NumericProperty
from kivy.uix.boxlayout import BoxLayout

import ui.styles.theme as theme
from ui.widgets.icon import Icon  # noqa: F401 — registers <Icon>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class HubConverge(BoxLayout):
    left_travel = NumericProperty(0.0)   # 0 (left item) -> 1 (hub)
    right_travel = NumericProperty(0.0)  # 0 (right item) -> 1 (hub)
    left_alpha = NumericProperty(0.0)
    right_alpha = NumericProperty(0.0)
    hub_pulse = NumericProperty(0.0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._loop()

    def _loop(self) -> None:
        self.left_travel = self.right_travel = 0.0
        self.left_alpha = self.right_alpha = 0.0
        self.hub_pulse = 0.0
        anim = (
            Animation(left_alpha=1, d=0.10) +
            Animation(left_travel=1, hub_pulse=1, d=0.40, t="out_quad") +
            Animation(left_alpha=0, hub_pulse=0, d=0.12) +
            Animation(d=0.10) +
            Animation(right_alpha=1, d=0.10) +
            Animation(right_travel=1, hub_pulse=1, d=0.40, t="out_quad") +
            Animation(right_alpha=0, hub_pulse=0, d=0.12) +
            Animation(d=0.30)
        )
        anim.bind(on_complete=lambda *_a: self._loop())
        anim.start(self)


Factory.register("HubConverge", cls=HubConverge)
