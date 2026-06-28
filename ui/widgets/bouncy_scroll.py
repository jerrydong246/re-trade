"""Drag-scrolling already springs back at the top/bottom edge via Kivy's
default DampedScrollEffect — but that physics only engages for continuous
touch/drag gestures, not discrete mouse-wheel ticks (the primary input on
desktop), so wheel-scrolling past an edge just silently does nothing. This
fakes the same "scroll past the edge, then spring back" feel for wheel
input by nudging the content a few px further in that direction and
animating it back with an overshoot ease."""
from kivy.animation import Animation
from kivy.factory import Factory
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.scrollview import ScrollView

_WHEEL_BUTTONS = ("scrollup", "scrolldown")
_BOUNCE_DISTANCE = dp(16)


class BouncyScrollView(ScrollView):
    # Kivy's default (20sp/tick) feels sluggish on a long page — most of
    # this app's scroll areas are tall, so a wheel tick should move further.
    scroll_wheel_distance = NumericProperty("55sp")

    def on_scroll_start(self, touch, check_children=True):
        button = touch.profile and "button" in touch.profile and touch.button
        if button in _WHEEL_BUTTONS and self.children:
            at_top = self.scroll_y >= 0.999
            at_bottom = self.scroll_y <= 0.001
            if (button == "scrollup" and at_top) or (button == "scrolldown" and at_bottom):
                self._bounce(-1 if button == "scrollup" else 1)
        return super().on_scroll_start(touch, check_children)

    def _bounce(self, direction: int) -> None:
        content = self.children[0]
        Animation.cancel_all(content, "y")
        base_y = content.y
        (
            Animation(y=base_y + direction * _BOUNCE_DISTANCE, d=0.09, t="out_quad") +
            Animation(y=base_y, d=0.24, t="out_back")
        ).start(content)


Factory.register("BouncyScrollView", cls=BouncyScrollView)
