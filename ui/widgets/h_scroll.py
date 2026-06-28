"""Horizontal-only ScrollView that doesn't swallow vertical mouse-wheel
ticks. Kivy's stock ScrollView, when do_scroll_y is False, only forwards an
unconsumed 'scrolldown' wheel tick to its parent — 'scrollup' falls through
to an unconditional `return True` instead (see ScrollView.on_scroll_start),
so scrolling up while the cursor sits over any horizontal carousel built
with do_scroll_y: False silently stops the page from scrolling. This
subclass detects a wheel touch up front and, when this view can't scroll
vertically itself, hands it straight to the parent instead of letting the
base class's fallthrough swallow it."""
from kivy.factory import Factory
from kivy.uix.scrollview import ScrollView

_WHEEL_BUTTONS = ("scrollup", "scrolldown")


class HWheelForwardScroll(ScrollView):
    def on_scroll_start(self, touch, check_children=True):
        button = touch.profile and "button" in touch.profile and touch.button
        if button in _WHEEL_BUTTONS and not self.do_scroll_y:
            # Walk up to the nearest ancestor ScrollView (self.parent is
            # usually just a plain layout container, not the outer page
            # ScrollView) and hand the wheel tick to it directly.
            ancestor = self.parent
            while ancestor is not None and not isinstance(ancestor, ScrollView):
                ancestor = ancestor.parent
            if ancestor is not None:
                # check_children=False: skip the ancestor's own
                # children-first dispatch (which would walk straight back
                # down into this same widget and recurse forever) and go
                # directly to its own scroll-position update logic.
                return ancestor.on_scroll_start(touch, False)
            return False
        return super().on_scroll_start(touch, check_children)


Factory.register("HWheelForwardScroll", cls=HWheelForwardScroll)
