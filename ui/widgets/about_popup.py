"""'About' — organized into short topics instead of one wall of text, so a
first-time user can jump straight to what they're curious about. Reachable
from the home screen and Settings."""
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

import config
import ui.styles.theme as theme
from ui.utils.rounding import round_bg

TOPICS = [
    (
        f"What is {config.APP_NAME}?",
        f"{config.APP_NAME} is a trading marketplace built on items, services, and "
        "Trade Points instead of cash. When prices and currencies get shaky, "
        "direct exchange still works — that's the idea here.",
    ),
    (
        "How trading works",
        "List a good or a service. Browse what other people are offering. "
        "Propose a direct swap, join a Special Trade loop with several "
        "people, or just pay with Trade Points if nobody wants what you "
        "have right now. Every proposal needs the other side to accept "
        "before anything moves.",
    ),
    (
        "Trade Points",
        "Trade Points are this app's internal currency-of-last-resort — "
        "use them to buy something outright when you have nothing the "
        "owner wants, or convert one of your own items into points if it's "
        "not getting any trade offers. A small platform fee applies on "
        "conversion.",
    ),
    (
        "Special Trade loops",
        "Sometimes nobody wants exactly what you have, but a longer chain "
        "still works: you give your item to person B, B gives theirs to "
        "person C, and C gives you what you wanted. Re-Trade finds these"
        "loops automatically and lets everyone confirm their own leg.",
    ),
    (
        "Safety & ratings",
        "Every accepted trade goes through a confirm step and a drop-off "
        "hub instead of a direct unsupervised handoff. Every trader builds "
        "a star rating that everyone else can see, so trades stay fair "
        "even between strangers.",
    ),
]


class _TopicHeader(ButtonBehavior, BoxLayout):
    def __init__(self, title: str, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(40),
                          padding=(dp(10), dp(4)), **kwargs)
        from kivy.graphics import Color, RoundedRectangle
        with self.canvas.before:
            Color(rgba=theme.BG_PANEL_LIGHT)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(theme.RADIUS_MD)])
        self.bind(pos=self._redraw, size=self._redraw)

        self._title_lbl = Label(text=title, bold=True, color=theme.TEXT_PRIMARY,
                                 font_size=theme.FONT_SIZE_BODY, halign="left", valign="middle")
        self._title_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(self._title_lbl)
        self._chevron = Label(text="[+]", color=theme.ACCENT_CYAN, bold=True, size_hint_x=None, width=dp(30))
        self.add_widget(self._chevron)

    def _redraw(self, *_args) -> None:
        self._bg.pos = self.pos
        self._bg.size = self.size

    def set_expanded(self, expanded: bool) -> None:
        self._chevron.text = "[-]" if expanded else "[+]"


def open_about_popup() -> None:
    root = BoxLayout(orientation="vertical", spacing=dp(12), padding=dp(18))

    root.add_widget(Label(
        text=f"About {config.APP_NAME}",
        bold=True, color=theme.TEXT_PRIMARY, font_size=theme.FONT_SIZE_TITLE,
        size_hint_y=None, height=dp(28), halign="left",
    ))

    scroller = ScrollView(size_hint=(1, 1))
    topics_box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
    topics_box.bind(minimum_height=topics_box.setter("height"))

    panels: list[BoxLayout] = []

    for i, (title, body) in enumerate(TOPICS):
        card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        card.bind(minimum_height=card.setter("height"))

        header = _TopicHeader(title)
        panel = BoxLayout(size_hint_y=None, height=0, opacity=0, padding=(dp(4), dp(2)))
        body_lbl = Label(
            text=body, color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_SMALL,
            halign="left", valign="top", size_hint_y=None,
        )
        body_lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        body_lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1]))
        panel.add_widget(body_lbl)

        def toggle(_inst, p=panel, h=header) -> None:
            opening = p.height == 0
            target = p.minimum_height
            for other_p, other_h in panels:
                if other_p is not p:
                    other_p.height, other_p.opacity = 0, 0
                    other_h.set_expanded(False)
            if opening:
                p.height, p.opacity = target, 1
            else:
                p.height, p.opacity = 0, 0
            h.set_expanded(opening)

        header.bind(on_release=toggle)
        panels.append((panel, header))
        card.add_widget(header)
        card.add_widget(panel)
        topics_box.add_widget(card)

        if i == 0:
            from kivy.clock import Clock

            def _open_first(*_a, p=panel, h=header) -> None:
                p.height, p.opacity = p.minimum_height, 1
                h.set_expanded(True)

            Clock.schedule_once(_open_first, 0)

    scroller.add_widget(topics_box)
    root.add_widget(scroller)

    close_btn = Button(
        text="Got it", size_hint_y=None, height=dp(44), background_normal="",
        background_color=(0, 0, 0, 0), color=theme.BG_DEEP, bold=True,
    )
    round_bg(close_btn, color=theme.ACCENT_CYAN, radius=dp(theme.RADIUS_MD))
    popup = Popup(title="", separator_height=0, size_hint=(0.55, 0.6), content=root, auto_dismiss=False,
                  background="", background_color=(0, 0, 0, 0))
    round_bg(root, color=theme.BG_PANEL_ELEVATED, radius=dp(theme.RADIUS_LG))
    close_btn.bind(on_release=lambda _b: popup.dismiss())
    root.add_widget(close_btn)
    popup.open()
