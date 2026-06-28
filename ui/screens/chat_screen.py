import threading
from pathlib import Path

from kivy.animation import Animation
from kivy.clock import Clock, mainthread
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

import ui.styles.theme as theme
from ai import chat_manager
from core.models import ChatMessage, Listing
from core.storage import load_chat_history, load_listings
from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>
from ui.widgets.chat_item_card import ChatItemCard
from ui.widgets.icon import Icon  # noqa: F401 — registers <Icon>

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

SUGGESTED_PROMPTS = [
    "What are my items worth?",
    "Find a trade for my guitar",
    "Is this a fair trade?",
]


def _bubble_box(role: str) -> BoxLayout:
    is_user = role == "user"
    color = theme.BG_PANEL_LIGHT if is_user else theme.BG_PANEL_ELEVATED
    border = theme.ACCENT_MAGENTA if not is_user else None

    box = BoxLayout(
        orientation="vertical", size_hint=(None, None),
        padding=dp(10), spacing=dp(2),
    )

    def _redraw(inst, _v=None):
        inst.canvas.before.clear()
        with inst.canvas.before:
            Color(*color)
            RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(theme.RADIUS_LG)])
            if border:
                Color(border[0], border[1], border[2], 0.35)
                Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(theme.RADIUS_LG)), width=0.8)

    box.bind(pos=_redraw, size=_redraw)
    box.bind(minimum_height=box.setter("height"))
    return box


def _cap_width_to_parent(row: BoxLayout, bubble: BoxLayout, ratio: float = 0.74) -> None:
    """Bubbles should take up to `ratio` of the row's width, not split the
    row proportionally with the alignment spacer — bind the bubble's width
    directly to a fraction of the row's actual width instead of relying on
    BoxLayout's normal size_hint stretch distribution.

    A freshly-added row's width isn't reliably resolved yet on the same
    frame it's created (worse right after a screen transition, e.g. the
    first time Messages is opened via switch_screen() immediately followed
    by open_thread() — the screen hasn't necessarily taken on the
    ScreenManager's real size yet) — a plain bind can end up reacting to a
    stale/default width and never firing again if nothing resizes the row
    afterwards. Re-check a frame later as a guaranteed correction."""
    def _resize(_inst, width):
        if width:
            bubble.width = width * ratio
    row.bind(width=_resize)
    if row.width:
        _resize(row, row.width)
    Clock.schedule_once(lambda *_: _resize(row, row.width), 0)


class ChatScreen(Screen):
    """AI research assistant. Routes through ai/chat_manager.py, which picks
    whichever provider (GPT, Claude, local Qwen) is available, and renders
    any listings the assistant grounded its answer in as tappable cards —
    this is what lets the AI "directly link to objects" instead of just
    describing them in text."""

    _typing_bubble = None

    def on_pre_enter(self, *args) -> None:
        self.ids.provider_label.text = f"Assistant: {chat_manager.get_active_provider().name}"
        self._render_history()

    def _render_history(self) -> None:
        messages_box = self.ids.messages_box
        messages_box.clear_widgets()
        history = load_chat_history()
        for msg in history:
            self._add_bubble(msg.role, msg.content, msg.listing_refs)
        self._show_suggestions(not history)

    def _show_suggestions(self, show: bool) -> None:
        row = self.ids.suggestions_row
        row.clear_widgets()
        row.opacity = 1 if show else 0
        row.disabled = not show
        if not show:
            return
        from kivy.factory import Factory
        for prompt in SUGGESTED_PROMPTS:
            chip = Factory.SuggestionChip(text=prompt)
            chip.bind(on_release=lambda _c, p=prompt: self.send_user_message(p))
            row.add_widget(chip)

    def _add_bubble(self, role: str, content: str, listing_refs: list[str] | None = None) -> None:
        row = BoxLayout(size_hint_y=None, height=dp(10))
        row.bind(minimum_height=row.setter("height"))

        bubble = _bubble_box(role)
        label = Label(
            text=content, size_hint_y=None, halign="left", valign="top",
            color=theme.TEXT_PRIMARY, font_size=theme.FONT_SIZE_BODY,
        )
        label.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        label.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1]))
        bubble.add_widget(label)

        spacer = BoxLayout()
        if role == "user":
            row.add_widget(spacer)
            row.add_widget(bubble)
        else:
            row.add_widget(bubble)
            row.add_widget(spacer)
        self.ids.messages_box.add_widget(row)
        _cap_width_to_parent(row, bubble)

        for listing in self._resolve_listings(listing_refs or []):
            card = ChatItemCard()
            card.set_listing(listing)
            self.ids.messages_box.add_widget(card)

    def _resolve_listings(self, listing_ids: list[str]) -> list[Listing]:
        if not listing_ids:
            return []
        by_id = {l.id: l for l in load_listings()}
        return [by_id[lid] for lid in listing_ids if lid in by_id]

    def _show_typing_indicator(self) -> None:
        bubble = _bubble_box("assistant")
        label = Label(
            text="thinking…", size_hint_y=None, height=dp(20),
            color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_BODY, italic=True,
        )
        bubble.add_widget(label)
        row = BoxLayout(size_hint_y=None, height=dp(10))
        row.bind(minimum_height=row.setter("height"))
        spacer = BoxLayout()
        row.add_widget(bubble)
        row.add_widget(spacer)
        self.ids.messages_box.add_widget(row)
        _cap_width_to_parent(row, bubble)
        self._typing_bubble = row
        anim = Animation(opacity=0.4, d=0.55) + Animation(opacity=1.0, d=0.55)
        anim.repeat = True
        anim.start(label)
        label._typing_anim = anim

    def _hide_typing_indicator(self) -> None:
        if self._typing_bubble is not None:
            self.ids.messages_box.remove_widget(self._typing_bubble)
            self._typing_bubble = None

    def send_user_message(self, text: str) -> None:
        """Public entry point used by the TopBar search bar — typing a
        question into the main search bar and hitting enter lands here."""
        self.ids.message_input.text = text
        self.send_message()

    def send_message(self) -> None:
        text = self.ids.message_input.text.strip()
        if not text:
            return
        self.ids.message_input.text = ""
        self._show_suggestions(False)
        self._add_bubble("user", text)
        self.ids.send_btn.disabled = True
        self._show_typing_indicator()

        def worker() -> None:
            reply: ChatMessage = chat_manager.send_message(text)
            self._on_reply(reply)

        threading.Thread(target=worker, daemon=True).start()

    @mainthread
    def _on_reply(self, reply: ChatMessage) -> None:
        self._hide_typing_indicator()
        self._add_bubble("assistant", reply.content, reply.listing_refs)
        self.ids.send_btn.disabled = False
