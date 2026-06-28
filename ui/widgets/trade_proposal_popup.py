"""'Propose Trade' popup — usable from anywhere (item card, item detail) so
starting a trade never requires leaving the page you're browsing. Framed as
4 clear options (pay points / give an object / give a service / Special
Trade), each expanding in place to show its own picker, plus a direct line
to talk to the owner before committing to anything."""
from __future__ import annotations

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput

import config
import ui.styles.theme as theme
from core.eligibility import eligibility_for
from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>
from core.escrow import propose_direct_trade, propose_loop_trade
from core.models import Listing, ListingKind, category_label
from core.points import value_for
from core.storage import get_user, load_backpack, load_listings
from ui.widgets.animated_button import AnimatedButton
from ui.widgets.toast import show_toast
from ui.utils.rounding import round_bg


def _group_by_category(items: list[Listing]) -> list[tuple[str, list[Listing]]]:
    """Groups listings by category, preserving first-seen order, for the
    'title / category / list' layout inside each option panel."""
    order: list[str] = []
    buckets: dict[str, list[Listing]] = {}
    for item in items:
        label = category_label(item.category)
        if label not in buckets:
            buckets[label] = []
            order.append(label)
        buckets[label].append(item)
    return [(label, buckets[label]) for label in order]


def open_trade_proposal(listing: Listing) -> None:
    listings = load_listings()
    backpack_ids = {b.listing_id for b in load_backpack()}
    my_listings = [l for l in listings if l.owner_id == config.LOCAL_USER_ID or l.id in backpack_ids]
    elig = eligibility_for(listing, my_listings, listings)
    owner = get_user(listing.owner_id)
    owner_name = owner.display_name if owner else "this trader"
    listing_value = value_for(listing)

    root = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(14))
    # ModalView instead of Popup — Popup adds an invisible title bar that
    # offsets widget Y-coords vs touch coords, causing the top option headers
    # to miss clicks.  ModalView has zero chrome; content fills its bounds.
    popup = ModalView(size_hint=(0.7, 0.85), auto_dismiss=False,
                      background="", background_color=(0, 0, 0, 0))
    round_bg(root, color=theme.BG_PANEL_ELEVATED, radius=dp(theme.RADIUS_LG))

    # "offers" is a dict[Listing.id -> (item, btn)] so several of your own
    # items can be checked on at once — the owner then sees all of them and
    # picks whichever one they actually want (accepting one auto-declines
    # the rest, see core.escrow._decline_other_proposals_for). A loop pick
    # is mutually exclusive with offers — it's one atomic multi-party
    # structure, not "one of several alternatives."
    selected: dict = {"offers": {}, "loop": None}
    option_cards: list[BoxLayout] = []
    offer_buttons: list[Button] = []
    loop_buttons: list[Button] = []

    # Custom header replaces Popup's own stock title bar (hidden above) —
    # a real back/cancel button top-left instead of one more button stacked
    # at the bottom of everything else.
    header_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(8))
    back_btn = Button(text="< Cancel", size_hint_x=None, width=dp(90), background_normal="",
                       background_color=(0, 0, 0, 0), color=theme.ACCENT_CYAN, font_size=theme.FONT_SIZE_SMALL)
    back_btn.bind(on_release=lambda _b: popup.dismiss())
    header_row.add_widget(back_btn)
    title_lbl = Label(text=f'Trade for "{listing.name}"', bold=True, color=theme.TEXT_PRIMARY,
                       font_size=theme.FONT_SIZE_BODY, halign="left", valign="middle", shorten=True)
    title_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    header_row.add_widget(title_lbl)
    root.add_widget(header_row)

    root.add_widget(Label(
        text=f"Choose how to trade with {owner_name} for this:",
        color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_SMALL,
        size_hint_y=None, height=dp(20), halign="left",
    ))

    scroller = BouncyScrollView(size_hint=(1, 1))
    options_box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
    options_box.bind(minimum_height=options_box.setter("height"))

    selection_label = Label(
        text="Tap as many items as you'd like to offer, then hit Send Proposal.", color=theme.TEXT_DISABLED,
        font_size=theme.FONT_SIZE_SMALL, size_hint_y=None, height=dp(20), halign="left", valign="middle",
    )
    selection_label.bind(size=lambda i, v: setattr(i, "text_size", v))

    def _offer_btn_color(btn: Button) -> None:
        color = theme.ACCENT_CYAN_DIM if btn in selected["_checked_btns"] else theme.BG_PANEL_LIGHT
        btn._round_bg_color_instr.rgba = color

    selected["_checked_btns"] = set()

    def refresh_selection_text() -> None:
        n = len(selected["offers"])
        if n == 0:
            selection_label.text = "Tap as many items as you'd like to offer, then hit Send Proposal."
            selection_label.color = theme.TEXT_DISABLED
        elif n == 1:
            name = next(iter(selected["offers"].values()))[0].name
            selection_label.text = f"You're offering: {name}. Add a note below if you'd like, then send."
            selection_label.color = theme.ACCENT_GREEN
        else:
            names = ", ".join(item.name for item, _btn in selected["offers"].values())
            selection_label.text = (f"You're offering {n} options ({names}) — "
                                     f"{owner_name} can pick whichever they want.")
            selection_label.color = theme.ACCENT_GREEN

    def clear_loop_selection() -> None:
        selected["loop"] = None
        for b in loop_buttons:
            b._round_bg_color_instr.rgba = theme.BG_PANEL_LIGHT

    def pick_offer(item, btn, _label_text: str) -> None:
        clear_loop_selection()
        if item.id in selected["offers"]:
            del selected["offers"][item.id]
            selected["_checked_btns"].discard(btn)
        else:
            selected["offers"][item.id] = (item, btn)
            selected["_checked_btns"].add(btn)
            # Brief scale-pop on selection
            Animation.cancel_all(btn, "opacity")
            (Animation(opacity=0.55, d=0.07) + Animation(opacity=1.0, d=0.12)).start(btn)
        _offer_btn_color(btn)
        refresh_selection_text()

    def pick_loop(loop, btn, label_text: str) -> None:
        selected["offers"].clear()
        selected["_checked_btns"].clear()
        for b in offer_buttons:
            _offer_btn_color(b)
        selected["loop"] = loop
        for b in loop_buttons:
            b._round_bg_color_instr.rgba = theme.ACCENT_CYAN_DIM if b is btn else theme.BG_PANEL_LIGHT
        selection_label.text = f"You're offering: {label_text}. Add a note below if you'd like, then send."
        selection_label.color = theme.ACCENT_GREEN

    def make_offer_row(label_text: str, on_pick, is_loop: bool = False) -> Button:
        btn = Button(text=label_text, size_hint_y=None, height=dp(40), background_normal="",
                     background_color=(0, 0, 0, 0), color=theme.TEXT_PRIMARY,
                     halign="left", valign="middle", padding=(dp(12), 0))
        round_bg(btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
        btn.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(24), None)))
        btn.bind(on_release=lambda _b: on_pick(btn))
        (loop_buttons if is_loop else offer_buttons).append(btn)
        return btn

    def add_panel_title(panel: BoxLayout, text: str) -> None:
        lbl = Label(text=text, bold=True, color=theme.TEXT_PRIMARY, font_size=theme.FONT_SIZE_SMALL,
                    size_hint_y=None, height=dp(20), halign="left", valign="middle")
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        panel.add_widget(lbl)

    def add_category_header(panel: BoxLayout, text: str) -> None:
        lbl = Label(text=text.upper(), bold=True, color=theme.TEXT_DISABLED, font_size=theme.FONT_SIZE_MICRO,
                    size_hint_y=None, height=dp(16), halign="left", valign="middle")
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        panel.add_widget(lbl)

    def add_offer_rows(panel: BoxLayout, items: list[Listing], matched_ids: set[str] | None = None) -> None:
        """List of stuff for an option panel, grouped under a category
        header per category so picking feels like browsing your backpack by
        category, not just a flat list. Items in `matched_ids` (already
        known to match what the owner wants) are marked with a check so
        they still stand out, but every item here is genuinely pickable."""
        grouped = _group_by_category(items)
        for cat_label, cat_items in grouped:
            add_category_header(panel, cat_label)
            for item in cat_items:
                tag = "Matches ✓  " if matched_ids and item.id in matched_ids else ""
                panel.add_widget(make_offer_row(
                    f"{tag}{item.name} — {value_for(item)} TP",
                    lambda b, it=item: pick_offer(it, b, it.name),
                ))

    def make_option(accent, title: str, subtitle: str, panel: BoxLayout):
        """One option section — a static header (accent bar + title +
        subtitle) followed immediately by its always-visible panel content.
        Previously this collapsed/expanded on click, but that header click
        was unreliable across nested scroll/touch layers — everything
        worth seeing is short enough to just show all 4 sections at once
        and let the outer scroller handle the length."""
        card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        card.bind(minimum_height=card.setter("height"))

        header = _OptionHeader(accent=accent, title_text=title, subtitle_text=subtitle)
        panel.size_hint_y = None
        panel.bind(minimum_height=panel.setter("height"))
        panel.spacing = dp(6)

        card.add_widget(header)
        card.add_widget(panel)
        card.opacity = 0
        option_cards.append(card)
        return card

    # ── Option 1: Exchange with points ──────────────────────────────────
    points_panel = BoxLayout(orientation="vertical", spacing=dp(4))
    add_panel_title(points_panel, "Pay instantly — no item needed:")

    def pay_with_points(_b) -> None:
        from core.points import buy_listing_with_points
        ok, error = buy_listing_with_points(listing, config.LOCAL_USER_ID)
        if ok:
            show_toast(f'Bought "{listing.name}" with Trade Points!', kind="success")
            popup.dismiss()
        else:
            show_toast(error, kind="error")

    points_btn = Button(
        text=f"Pay {listing_value} TP and take it home", size_hint_y=None, height=dp(40),
        background_normal="", background_color=(0, 0, 0, 0), color=theme.TYPE_POINTS, bold=True,
    )
    round_bg(points_btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
    points_btn.bind(on_release=pay_with_points)
    points_panel.add_widget(points_btn)
    options_box.add_widget(make_option(
        theme.TYPE_POINTS, "Exchange with points", f"{listing_value} TP — always available", points_panel))

    # ── Option 2: Exchange object — browse your *whole* backpack by
    # category, not just auto-matched items; matches are tagged but
    # everything is genuinely pickable ───────────────────────────────────
    matched_ids = {i.id for i in elig.direct_offers}
    goods_panel = BoxLayout(orientation="vertical", spacing=dp(4))
    all_goods = [i for i in my_listings if i.kind == ListingKind.GOOD]
    n_matched_goods = sum(1 for i in all_goods if i.id in matched_ids)
    if all_goods:
        add_panel_title(goods_panel, "Pick any item from your Backpack to give:")
        add_offer_rows(goods_panel, all_goods, matched_ids)
        goods_subtitle = (f"{n_matched_goods} match what they want"
                           if n_matched_goods else f"{len(all_goods)} item(s) to choose from")
    else:
        goods_panel.add_widget(Label(
            text="No goods in your Backpack yet — add one in My Items.", color=theme.TEXT_DISABLED,
            font_size=theme.FONT_SIZE_SMALL, size_hint_y=None, height=dp(36),
        ))
        goods_subtitle = "Your Backpack has no goods yet"
    options_box.add_widget(make_option(theme.TYPE_GOODS, "Exchange object", goods_subtitle, goods_panel))

    # ── Option 3: Exchange service — same idea, browse every service you
    # offer by category ───────────────────────────────────────────────────
    services_panel = BoxLayout(orientation="vertical", spacing=dp(4))
    all_services = [i for i in my_listings if i.kind == ListingKind.SERVICE]
    n_matched_services = sum(1 for i in all_services if i.id in matched_ids)
    if all_services:
        add_panel_title(services_panel, "Pick any service you offer to give:")
        add_offer_rows(services_panel, all_services, matched_ids)
        services_subtitle = (f"{n_matched_services} match what they want"
                              if n_matched_services else f"{len(all_services)} service(s) to choose from")
    else:
        services_panel.add_widget(Label(
            text="No services in your Backpack yet — add one in My Items.", color=theme.TEXT_DISABLED,
            font_size=theme.FONT_SIZE_SMALL, size_hint_y=None, height=dp(36),
        ))
        services_subtitle = "Your Backpack has no services yet"
    options_box.add_widget(make_option(theme.TYPE_SERVICES, "Exchange service", services_subtitle, services_panel))

    # ── Option 4: Special Trade — same idea as the other 3 (pick what you
    # personally give), except it can slot into a multi-person loop ──────
    special_panel = BoxLayout(orientation="vertical", spacing=dp(4))
    if elig.loop_options:
        add_panel_title(special_panel, "Choose what you give:")
        special_panel.add_widget(Label(
            text="3+ traders swap in a circle — you only pick your own item below.",
            color=theme.TEXT_DISABLED, font_size=theme.FONT_SIZE_MICRO, size_hint_y=None, height=dp(16),
            text_size=(dp(360), None), halign="left", valign="middle",
        ))
        for loop in elig.loop_options:
            my_leg = next((leg for leg in loop.legs if leg.giver_id == config.LOCAL_USER_ID), None)
            my_item_name = _listing_name(my_leg.listing_id, listings) if my_leg else f"{loop.size}-way loop"
            special_panel.add_widget(make_offer_row(
                f"You give: {my_item_name}  ({loop.size}-way loop)",
                lambda b, lp=loop, lbl=my_item_name: pick_loop(lp, b, lbl),
                is_loop=True,
            ))
        special_subtitle = f"{len(elig.loop_options)} loop(s) available"
    else:
        special_panel.add_widget(Label(
            text="No Special Trade loop found for this yet.", color=theme.TEXT_DISABLED,
            font_size=theme.FONT_SIZE_SMALL, size_hint_y=None, height=dp(36),
        ))
        special_subtitle = "None available yet"
    options_box.add_widget(make_option(theme.ACCENT_VIOLET, "Special Trade", special_subtitle, special_panel))

    if not elig.can_trade_now:
        options_box.add_widget(Label(
            text="Nothing in My Items matches yet — pay with points instead, "
                 "or add something they want.",
            color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_SMALL,
            size_hint_y=None, height=dp(36),
        ))

    scroller.add_widget(options_box)
    root.add_widget(scroller)

    note_input = TextInput(hint_text=f"Say something to {owner_name} (optional)", size_hint_y=None, height=dp(50),
                            multiline=True, background_normal="", background_active="",
                            background_color=(0, 0, 0, 0), foreground_color=theme.TEXT_PRIMARY)
    round_bg(note_input, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
    root.add_widget(note_input)

    def send(_instance) -> None:
        if selected["offers"]:
            note = note_input.text.strip()
            for item, _btn in selected["offers"].values():
                propose_direct_trade(item.id, listing.id, config.LOCAL_USER_ID, note)
            n = len(selected["offers"])
            show_toast("Trade proposed!" if n == 1 else f"Sent {n} offers — {owner_name} picks one!", kind="success")
            popup.dismiss()
        elif selected["loop"]:
            propose_loop_trade(selected["loop"], config.LOCAL_USER_ID, note_input.text.strip())
            show_toast("Trade loop proposed!", kind="success")
            popup.dismiss()
        else:
            show_toast("Pick something to offer first.", kind="error")
            # Shake the send button to signal nothing selected
            _shake(send_btn)

    def _shake(widget) -> None:
        ox = widget.x
        (Animation(x=ox - 6, d=0.04) + Animation(x=ox + 6, d=0.05)
         + Animation(x=ox - 4, d=0.04) + Animation(x=ox + 4, d=0.05)
         + Animation(x=ox, d=0.04)).start(widget)

    def open_chat(_b) -> None:
        from kivy.app import App
        from core.storage import trade_thread_key
        thread_key = trade_thread_key(config.LOCAL_USER_ID, listing.owner_id, listing.id)
        app = App.get_running_app()
        app.switch_screen("messages")
        app.root.ids.screen_manager.get_screen("messages").open_thread(
            listing.owner_id, owner_name, thread_key, listing.name)
        popup.dismiss()

    # One footer row, 2 buttons — Cancel moved up to the header (top-left),
    # so this is just the 2 actions you'd actually take from here.
    footer_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(10))

    chat_btn = Button(
        text="Talk about this trade", background_normal="",
        background_color=(0, 0, 0, 0), color=theme.ACCENT_CYAN, font_size=theme.FONT_SIZE_SMALL,
    )
    round_bg(chat_btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_MD))
    chat_btn.bind(on_release=open_chat)
    footer_row.add_widget(chat_btn)

    send_btn = AnimatedButton(text="Send Proposal", background_normal="",
                       background_color=(0, 0, 0, 0), color=theme.BG_DEEP, bold=True)
    round_bg(send_btn, color=theme.ACCENT_CYAN, radius=dp(theme.RADIUS_MD))
    send_btn.bind(on_release=send)
    footer_row.add_widget(send_btn)

    root.add_widget(footer_row)

    popup.add_widget(root)
    popup.open()

    # Sections fade/rise in one after another instead of all snapping into
    # view at once — each card starts a few px below its laid-out position
    # and opacity 0, then settles in with a slight stagger per card.
    for i, card in enumerate(option_cards):
        card.y -= dp(14)

        def _reveal(_dt, c=card):
            Animation.cancel_all(c, "opacity", "y")
            Animation(opacity=1, y=c.y + dp(14), d=0.22, t="out_cubic").start(c)

        Clock.schedule_once(_reveal, 0.05 * i)


class _OptionHeader(BoxLayout):
    """Static header row for one option section: colored accent bar +
    title + subtitle, all in one strip. Not interactive — the section's
    content sits right below it, always visible."""

    def __init__(self, accent, title_text: str, subtitle_text: str, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(48),
                          padding=(dp(10), dp(6)), spacing=dp(10), **kwargs)
        from kivy.graphics import Color, Line, RoundedRectangle
        with self.canvas.before:
            Color(rgba=theme.BG_PANEL_LIGHT)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(theme.RADIUS_MD)])
            Color(rgba=(accent[0], accent[1], accent[2], 0.7))
            self._border = Line(rounded_rectangle=(*self.pos, *self.size, dp(theme.RADIUS_MD)), width=1.1)
        self.bind(pos=self._redraw, size=self._redraw)

        bar = BoxLayout(size_hint_x=None, width=dp(4))
        with bar.canvas.before:
            Color(rgba=accent)
            self._bar_rect = RoundedRectangle(pos=bar.pos, size=bar.size, radius=[dp(2)])
        bar.bind(pos=lambda _i, v: setattr(self._bar_rect, "pos", v),
                 size=lambda _i, v: setattr(self._bar_rect, "size", v))
        self.add_widget(bar)

        text_col = BoxLayout(orientation="vertical")
        self._title_lbl = Label(text=title_text, bold=True, color=theme.TEXT_PRIMARY,
                                 font_size=theme.FONT_SIZE_BODY, halign="left", valign="middle")
        self._title_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self._subtitle_lbl = Label(text=subtitle_text, color=theme.TEXT_SECONDARY,
                                    font_size=theme.FONT_SIZE_MICRO, halign="left", valign="middle")
        self._subtitle_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        text_col.add_widget(self._title_lbl)
        text_col.add_widget(self._subtitle_lbl)
        self.add_widget(text_col)

    def _redraw(self, *_args) -> None:
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._border.rounded_rectangle = (*self.pos, *self.size, dp(theme.RADIUS_MD))


def _listing_name(listing_id: str, listings: list[Listing]) -> str:
    return next((l.name for l in listings if l.id == listing_id), "?")
