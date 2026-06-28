from pathlib import Path

from kivy.animation import Animation
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import BooleanProperty, ListProperty, NumericProperty
from kivy.uix.widget import Widget

import ui.styles.theme as theme

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class ProgressDot(Widget):
    """One dot in a trade's step-progress bar. color_rgb lets the dot match
    the trade's type (Goods/Services/Points) instead of one fixed color."""

    active = BooleanProperty(False)
    color_rgb = ListProperty(list(theme.ACCENT_CYAN))
    pop_scale = NumericProperty(1.0)

    def on_active(self, _inst, is_active: bool) -> None:
        Animation.cancel_all(self, "pop_scale")
        if not is_active:
            self.pop_scale = 1.0
            return
        # Entry pop
        self.pop_scale = 1.0
        (Animation(pop_scale=1.6, d=0.10, t="out_quad") +
         Animation(pop_scale=1.0, d=0.18, t="out_back")).start(self)


Factory.register("ProgressDot", cls=ProgressDot)
