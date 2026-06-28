import random
import threading
import time
from datetime import datetime
from pathlib import Path

from kivy.animation import Animation
from kivy.clock import Clock, mainthread
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, SlideTransition

import config
import ui.styles.theme as theme
from core.models import TradeMessage
from core.storage import append_trade_message, get_user, load_all_trade_messages, load_listings, load_trade_messages
from ui.utils.photo_urls import resolve_avatar
from ui.utils.rounding import round_bg
from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.screens.chat_screen import _bubble_box, _cap_width_to_parent

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

# Lightweight stand-in for a real counterparty — no LLM call, just enough
# variety that an otherwise-empty thread doesn't feel like talking to a wall.
_SIMULATED_REPLIES = [
    "Sounds good — what condition is it in?",
    "I'm interested. Can you do a handoff this week?",
    "Fair offer. Let me think about it for a bit.",
    "Would you take something else instead, or is it set?",
    "Yeah I'm still around, just busy — can chat properly tonight.",
    "That works for me. Want to send a formal proposal?",
    "Can you send another photo before we commit to anything?",
]


class MessageThreadRow(ButtonBehavior, BoxLayout):
    unread = BooleanProperty(False)


class MessagesScreen(Screen):
    """People the user has already messaged about a trade — searchable by
    name, each row opens that conversation inline on this same page."""

    has_threads = BooleanProperty(False)
    showing_chat = BooleanProperty(False)
    _active_thread_key = StringProperty("")
    _active_other_id = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # thread_keys opened this session — no persisted "read" field
        # exists, so this is the read-tracking behind the unread dot.
        self._seen_threads: set[str] = set()

    def on_pre_enter(self, *args) -> None:
        # Always land on the conversation list on a fresh visit — without
        # this, navigating to Messages via the sidebar after a previous
        # visit left a chat open would silently re-show that old chat
        # instead of the list (showing_chat is only meant to stay True
        # when getting here through open_thread()'s own explicit call).
        self.showing_chat = False
        self.ids.msg_sm.current = "list"
        self._all_threads = self._load_threads()
        self.has_threads = bool(self._all_threads)
        self._render(self._all_threads)

    def _load_threads(self) -> list[dict]:
        messages = load_all_trade_messages()
        listings_by_id = {l.id: l for l in load_listings()}

        by_thread: dict[str, list] = {}
        for msg in messages:
            by_thread.setdefault(msg.thread_key, []).append(msg)

        threads = []
        for thread_key, msgs in by_thread.items():
            parts = thread_key.split("__")
            if len(parts) != 3:
                continue
            user_a, user_b, listing_id = parts
            other_id = user_b if user_a == config.LOCAL_USER_ID else user_a
            if other_id == config.LOCAL_USER_ID:
                continue
            other = get_user(other_id)
            listing = listings_by_id.get(listing_id)
            msgs.sort(key=lambda m: m.created_at)
            last = msgs[-1]
            threads.append({
                "thread_key": thread_key,
                "other_id": other_id,
                "other_name": other.display_name if other else "Unknown trader",
                "avatar": resolve_avatar(other.avatar_path if other else "", other.display_name if other else ""),
                "listing_name": listing.name if listing else "a listing",
                "last_text": last.text,
                "last_time": last.created_at,
                # Lightweight unread heuristic — no read/seen tracking exists
                # in the data model, but "they spoke last, and I haven't
                # opened this thread this session" is a decent stand-in.
                "unread": last.sender_id != config.LOCAL_USER_ID and thread_key not in self._seen_threads,
            })
        threads.sort(key=lambda t: t["other_name"].lower())
        return threads

    @staticmethod
    def _fmt_time(ts: float) -> str:
        try:
            dt = datetime.fromtimestamp(ts)
            now = datetime.now()
            if dt.date() == now.date():
                return dt.strftime("%H:%M")
            if (now.date() - dt.date()).days < 7:
                return dt.strftime("%a")
            return dt.strftime("%d/%m")
        except Exception:
            return ""

    def _render(self, threads: list[dict]) -> None:
        box = self.ids.threads_box
        box.clear_widgets()
        for t in threads:
            row = MessageThreadRow()
            row.ids.name_label.text = t["other_name"]
            row.ids.preview_label.text = f'{t["listing_name"]}: {t["last_text"]}'
            row.ids.avatar_img.source = t["avatar"]
            row.ids.time_label.text = self._fmt_time(t.get("last_time", 0))
            row.unread = t["unread"]
            row.bind(on_release=lambda _w, th=t: self.open_thread(th["other_id"], th["other_name"], th["thread_key"], th["listing_name"]))
            box.add_widget(row)

    def on_search_text(self, text: str) -> None:
        query = text.strip().lower()
        if not query:
            self._render(self._all_threads)
            return
        filtered = [t for t in self._all_threads if query in t["other_name"].lower()]
        self._render(filtered)

    def go_discover(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("search")

    # ── Inline chat panel ────────────────────────────────────────────────

    def open_thread(self, other_user_id: str, other_user_name: str, thread_key: str, listing_name: str = "") -> None:
        self._active_thread_key = thread_key
        self._active_other_id = other_user_id
        self._seen_threads.add(thread_key)
        self.showing_chat = True
        self.ids.chat_name_label.text = other_user_name
        self.ids.chat_listing_label.text = f"About: {listing_name}" if listing_name else ""
        other = get_user(other_user_id)
        self.ids.chat_avatar.source = resolve_avatar(other.avatar_path if other else "", other_user_name)
        self.ids.msg_sm.transition = SlideTransition(direction="left", duration=0.22)
        self.ids.msg_sm.current = "chat"

        messages_box = self.ids.messages_box
        messages_box.clear_widgets()
        history = load_trade_messages(thread_key)
        if not history:
            messages_box.add_widget(Label(
                text=f"Say hello to {other_user_name} and work out the details of your trade here.",
                color=theme.TEXT_DISABLED, font_size=theme.FONT_SIZE_SMALL,
                size_hint_y=None, height=dp(36),
            ))
        for msg in history:
            is_me = msg.sender_id == config.LOCAL_USER_ID
            self._add_bubble(is_me, msg.text, "You" if is_me else other_user_name, msg.created_at)
        self._scroll_to_bottom()

    def back_to_list(self) -> None:
        self.showing_chat = False
        self._active_thread_key = ""
        self._active_other_id = ""
        self.ids.msg_sm.transition = SlideTransition(direction="right", duration=0.22)
        self.ids.msg_sm.current = "list"
        self._refresh_thread_list()

    def _add_bubble(self, is_me: bool, text: str, sender_name: str = "", created_at: float | None = None) -> None:
        row = BoxLayout(size_hint_y=None, height=dp(10), orientation="vertical")
        row.bind(minimum_height=row.setter("height"))
        inner = BoxLayout(size_hint_y=None, height=dp(10))
        inner.bind(minimum_height=inner.setter("height"))
        bubble = _bubble_box("user" if is_me else "assistant")

        name = sender_name or ("You" if is_me else self.ids.chat_name_label.text)
        when = self._fmt_time(created_at if created_at is not None else time.time())
        meta = Label(
            text=f"{name} · {when}" if when else name,
            size_hint_y=None, height=dp(15), halign="left", valign="middle",
            color=theme.TEXT_DISABLED, font_size=theme.FONT_SIZE_MICRO,
        )
        meta.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        bubble.add_widget(meta)

        label = Label(
            text=text, size_hint_y=None, halign="left", valign="top",
            color=theme.TEXT_PRIMARY, font_size=theme.FONT_SIZE_BODY,
        )
        label.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        label.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1]))
        bubble.add_widget(label)

        spacer = BoxLayout()
        if is_me:
            inner.add_widget(spacer)
            inner.add_widget(bubble)
        else:
            inner.add_widget(bubble)
            inner.add_widget(spacer)

        row.add_widget(inner)
        # Double-tap or right-click a bubble to show the emoji reaction picker.
        # Pass `row` (the outer vertical container) so reactions land below the bubble.
        bubble.bind(on_touch_down=lambda inst, touch: (
            self.show_reactions(row, is_me)
            if inst.collide_point(*touch.pos) and (
                getattr(touch, "is_double_tap", False) or getattr(touch, "button", None) == "right"
            )
            else None
        ))
        self.ids.messages_box.add_widget(row)
        _cap_width_to_parent(inner, bubble)

        # Slide-in animation for new messages
        bubble.opacity = 0
        Animation(opacity=1, d=0.18, t="out_cubic").start(bubble)

    def _scroll_to_bottom(self, *_a) -> None:
        Clock.schedule_once(lambda *_: setattr(self.ids.chat_scroller, "scroll_y", 0), 0.05)

    def send_message(self) -> None:
        text = self.ids.chat_input.text.strip()
        if not text or not self._active_thread_key:
            return
        msg = TradeMessage(thread_key=self._active_thread_key, sender_id=config.LOCAL_USER_ID, text=text)
        append_trade_message(msg)
        self._add_bubble(True, text)
        self.ids.chat_input.text = ""
        self._scroll_to_bottom()
        # Brief flash on the send button to confirm
        btn = self.ids.send_btn
        Animation.cancel_all(btn, "opacity")
        (Animation(opacity=0.6, d=0.06) + Animation(opacity=1.0, d=0.14)).start(btn)
        # Capture which thread this reply belongs to *now* — if the user
        # backs out and opens a different thread before this fires, reading
        # self._active_thread_key later would misattribute the reply to
        # whatever thread happens to be open at that point instead.
        thread_key, other_id = self._active_thread_key, self._active_other_id
        other_name = self.ids.chat_name_label.text or "the other trader"
        listing_name = (self.ids.chat_listing_label.text or "").removeprefix("About: ")
        Clock.schedule_once(
            lambda *_a: self._bot_reply(thread_key, other_id, other_name, listing_name, text),
            random.uniform(1.0, 2.2),
        )

    def _bot_reply(self, thread_key: str, other_id: str, other_name: str, listing_name: str, user_text: str) -> None:
        def worker() -> None:
            text = self._generate_bot_reply(other_name, listing_name, thread_key, user_text)
            self._on_bot_reply(thread_key, other_id, text)

        threading.Thread(target=worker, daemon=True).start()

    def _generate_bot_reply(self, other_name: str, listing_name: str, thread_key: str, user_text: str) -> str:
        """Lets the real AI provider play the other trader, grounded in
        who they are and what's being traded — falls back to a canned
        line if no AI backend is reachable, never blocks on a dead one."""
        try:
            from ai.chat_manager import get_active_provider
            from core.models import ChatMessage

            provider = get_active_provider()
            if not provider.is_available():
                return random.choice(_SIMULATED_REPLIES)

            recent = load_trade_messages(thread_key)[-6:]
            history = [
                ChatMessage(role="assistant" if m.sender_id != config.LOCAL_USER_ID else "user", content=m.text)
                for m in recent
            ]
            system = ChatMessage(role="system", content=(
                f"You are {other_name}, a trader on Re-Trade chatting with another trader about "
                f"trading \"{listing_name}\". Stay in character, be brief (1-2 sentences), friendly, "
                f"and specific to the trade — not a generic assistant."
            ))
            reply = provider.chat([system] + history, user_text)
            return reply.text.strip() or random.choice(_SIMULATED_REPLIES)
        except Exception:
            return random.choice(_SIMULATED_REPLIES)

    @mainthread
    def _on_bot_reply(self, thread_key: str, other_id: str, text: str) -> None:
        msg = TradeMessage(thread_key=thread_key, sender_id=other_id, text=text)
        append_trade_message(msg)
        # A new message just arrived — only keep showing it live (and only
        # leave this thread marked "seen") if that thread is still the one
        # actually on screen; otherwise it should show up as unread in the
        # list instead, same as a message that arrived while away.
        if thread_key == self._active_thread_key and self.showing_chat:
            self._add_bubble(False, text)
            self._scroll_to_bottom()
        else:
            self._seen_threads.discard(thread_key)

    def _refresh_thread_list(self, *_) -> None:
        self._all_threads = self._load_threads()
        self.has_threads = bool(self._all_threads)
        self._render(self._all_threads)

    def go_back(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("home")

    # ── AI assistant in chat ─────────────────────────────────────────────

    def open_ai_assist(self) -> None:
        """Popup that lets the AI help draft a message, estimate trade value, etc."""
        if not self._active_thread_key:
            return
        parts = self._active_thread_key.split("__")
        listing_id = parts[2] if len(parts) == 3 else ""
        from core.storage import load_listings as _ll
        listing = next((l for l in _ll() if l.id == listing_id), None)

        from kivy.uix.boxlayout import BoxLayout as BL
        from kivy.uix.textinput import TextInput as TI
        root = BL(orientation="vertical", spacing=dp(10), padding=dp(16))
        round_bg(root, color=theme.BG_PANEL_ELEVATED, radius=dp(theme.RADIUS_LG))

        popup = Popup(title="", separator_height=0, size_hint=(0.6, 0.7),
                      auto_dismiss=True, background="", background_color=(0, 0, 0, 0))

        from kivy.uix.label import Label as Lbl
        root.add_widget(Lbl(
            text="AI Trade Assistant", bold=True, color=theme.ACCENT_MAGENTA,
            font_size=theme.FONT_SIZE_SUBTITLE, size_hint_y=None, height=dp(28),
        ))

        listing_ctx = f"\nItem in discussion: {listing.name} ({listing.category})" if listing else ""
        other_name = self.ids.chat_name_label.text
        suggestions = [
            f"Suggest what to offer {other_name}",
            "Is this a fair trade?",
            "Draft a polite message",
            f"Estimate the value{listing_ctx.strip()}",
            "Summarize what both parties want",
        ]

        result_lbl = Lbl(
            text="Choose a question or type your own below.",
            color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_SMALL,
            halign="left", valign="top", size_hint_y=1,
        )
        result_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))

        def _ask(question: str) -> None:
            result_lbl.text = "Thinking…"
            result_lbl.color = theme.TEXT_DISABLED

            def _worker():
                try:
                    from ai import chat_manager
                    from core.models import ChatMessage
                    ctx = f"Context: user is negotiating a trade with {other_name}.{listing_ctx}\n{question}"
                    reply: ChatMessage = chat_manager.send_message(ctx)
                    _show_result(reply.content)
                except Exception as e:
                    _show_result(f"(AI unavailable: {e})")

            threading.Thread(target=_worker, daemon=True).start()

        @mainthread
        def _show_result(text: str) -> None:
            result_lbl.text = text
            result_lbl.color = theme.TEXT_PRIMARY

        chips_box = BL(size_hint_y=None, height=dp(36) * 3, orientation="vertical", spacing=dp(4))
        for sug in suggestions[:3]:
            btn = Button(text=sug, size_hint_y=None, height=dp(32),
                         background_normal="", background_color=(0, 0, 0, 0),
                         color=theme.ACCENT_CYAN, font_size=theme.FONT_SIZE_SMALL,
                         halign="left", valign="middle", padding=(dp(8), 0))
            round_bg(btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
            btn.bind(size=lambda i, v: setattr(i, "text_size", v))
            btn.bind(on_release=lambda _b, q=sug: _ask(q))
            chips_box.add_widget(btn)

        root.add_widget(chips_box)
        root.add_widget(result_lbl)

        custom_input = TI(hint_text="Or type your own question…", multiline=False,
                          size_hint_y=None, height=dp(40),
                          background_color=(0, 0, 0, 0),
                          foreground_color=theme.TEXT_PRIMARY,
                          hint_text_color=theme.TEXT_SECONDARY)
        round_bg(custom_input, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
        custom_input.bind(on_text_validate=lambda i: _ask(i.text.strip()))
        root.add_widget(custom_input)

        footer = BL(size_hint_y=None, height=dp(40), spacing=dp(10))
        close_btn = AnimatedButton(text="Close", background_normal="",
                                   background_color=(0, 0, 0, 0),
                                   color=theme.TEXT_SECONDARY, bold=True)
        round_bg(close_btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_MD))
        close_btn.bind(on_release=lambda _: popup.dismiss())
        ask_btn = AnimatedButton(text="Ask", background_normal="",
                                 background_color=(0, 0, 0, 0),
                                 color=theme.BG_DEEP, bold=True)
        round_bg(ask_btn, color=theme.ACCENT_MAGENTA, radius=dp(theme.RADIUS_MD))
        ask_btn.bind(on_release=lambda _: _ask(custom_input.text.strip()))
        footer.add_widget(close_btn)
        footer.add_widget(ask_btn)
        root.add_widget(footer)

        popup.content = root
        popup.open()

    # ── Emoji reactions ──────────────────────────────────────────────────

    # Plain text, not emoji glyphs — the default Kivy font has zero emoji
    # coverage on Windows, so emoji rendered as invisible tofu boxes both
    # in the picker and in the reaction strip added under a bubble.
    REACTIONS = ["+1", "OK", "Eyes", "Thanks", "Hot"]

    def show_reactions(self, bubble_row: BoxLayout, is_me: bool = False) -> None:
        """Emoji picker popup — adds the chosen emoji below the message bubble."""
        popup_box = BoxLayout(size_hint_y=None, height=dp(52),
                              orientation="horizontal", spacing=dp(4), padding=dp(8))
        round_bg(popup_box, color=theme.BG_PANEL_ELEVATED, radius=dp(26))
        popup = Popup(title="", separator_height=0, size_hint=(None, None), size=(dp(340), dp(68)),
                      auto_dismiss=True, background="", background_color=(0, 0, 0, 0))

        def _react(emoji: str) -> None:
            popup.dismiss()
            # Find or create a reaction strip below the bubble in the vertical row
            strip = None
            for child in bubble_row.children:
                if getattr(child, "_is_reaction_strip", False):
                    strip = child
                    break
            if strip is None:
                strip = BoxLayout(
                    size_hint_y=None, height=dp(30),
                    orientation="horizontal", spacing=dp(4),
                    padding=[dp(8 if not is_me else 50), 0],
                )
                strip._is_reaction_strip = True
                bubble_row.add_widget(strip)

            react_lbl = Label(
                text=emoji, font_size="11sp", bold=True, color=theme.ACCENT_CYAN,
                size_hint=(None, None), size=(dp(48), dp(24)),
            )
            react_lbl.opacity = 0
            strip.add_widget(react_lbl)
            # Pop-in: fade + scale up then settle
            (Animation(opacity=1, d=0.12, t="out_quad")
             + Animation(opacity=1, d=0.06)).start(react_lbl)

        for emoji in self.REACTIONS:
            btn = Button(text=emoji, font_size="12sp", bold=True, size_hint_x=None, width=dp(60),
                         background_normal="", background_color=(0, 0, 0, 0),
                         color=theme.TEXT_PRIMARY)
            btn.bind(on_release=lambda _b, e=emoji: _react(e))
            popup_box.add_widget(btn)

        popup.content = popup_box
        popup.open()
