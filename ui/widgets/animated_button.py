"""Drop-in Button replacement with a quick press-feedback animation —
applied only to the single highest-emphasis CTA per screen (Add Item, Send
Proposal, Convert-for-N-pts, Propose Trade), not every button, so the
polish reads as intentional rather than uniform busywork animation on
every click."""
from kivy.animation import Animation
from kivy.factory import Factory
from kivy.uix.button import Button


class AnimatedButton(Button):
    def on_press(self):
        super().on_press()
        from ui import sound
        sound.play("click")
        Animation.cancel_all(self, "opacity")
        Animation(opacity=0.72, d=0.06, t="out_quad").start(self)

    def on_release(self):
        super().on_release()
        Animation.cancel_all(self, "opacity")
        Animation(opacity=1.0, d=0.16, t="out_back").start(self)


Factory.register("AnimatedButton", cls=AnimatedButton)
