import random
from pathlib import Path

from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle as KvRR
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import AsyncImage
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.widget import Widget

import config
import ui.styles.theme as theme
from core import escrow, storage
from core.models import ListingKind, TradeStatus
from ui.copy import TRADE_STATUS_TOTAL_STEPS, trade_status_display
from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.widgets.progress_dot import ProgressDot
from ui.widgets.hub_converge import HubConverge
from ui.widgets.toast import show_toast
from ui.widgets.trade_loop_graph import TradeLoopGraph  # noqa: F401 - registers <TradeLoopGraph>

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class TradeRow(BoxLayout):
    loop_mode = BooleanProperty(False)


class MyTradesScreen(Screen):
    """Trades involving the local user, plus multi-party trade loops the
    engine has discovered but nobody has proposed yet."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Guards against scheduling the bot's auto-delivery timer again on
        # every refresh() — only ever once per trade, until it fires.
        self._bot_timers_pending: set[str] = set()

    def on_pre_enter(self, *args) -> None:
        self.refresh()

    def refresh(self) -> None:
        box = self.ids.trades_box
        box.clear_widgets()
        all_listings = storage.load_listings()
        listings_by_id = {l.id: l for l in all_listings}
        users_by_id = {u.id: u for u in storage.load_users()}

        def name_of(uid: str) -> str:
            if uid == config.LOCAL_USER_ID:
                return "You"
            user = users_by_id.get(uid)
            return user.display_name if user else uid

        # Discovered-but-unproposed loops used to get their own suggestion
        # cards here too, duplicating what "Special Trade" already offers
        # from the propose-trade popup — removed, that's the one place a
        # multi-way loop should be started from.
        trades = [t for t in storage.load_trades() if self._involves_me(t, listings_by_id)]
        self.ids.empty_label.opacity = 0 if trades else 1

        for trade in trades:
            box.add_widget(self._build_trade_row(trade, listings_by_id, name_of))

    def _involves_me(self, trade, listings_by_id) -> bool:
        uid = config.LOCAL_USER_ID
        if trade.proposer_id == uid:
            return True
        if trade.legs:
            return any(leg.giver_id == uid or leg.receiver_id == uid for leg in trade.legs)
        requested = listings_by_id.get(trade.requested_listing_id)
        return bool(requested and requested.owner_id == uid)

    def _mini_item_widget(self, listing, role_text: str) -> BoxLayout:
        """Big item-photo corner card — what's actually changing hands is
        the point of this card, so the image is the largest thing on it;
        no description, just enough text to say what it is."""
        from ui.utils.photo_urls import photo_url_for

        outer = BoxLayout(
            orientation="vertical", spacing=dp(4),
            size_hint_x=None, width=dp(128),
            size_hint_y=None, height=dp(152),
        )

        img_holder = BoxLayout(size_hint=(1, None), height=dp(110))
        with img_holder.canvas.before:
            Color(0, 0, 0, 0.30)
            _shadow = KvRR(pos=(img_holder.x, img_holder.y - dp(5)), size=img_holder.size, radius=[dp(14)])
            Color(*theme.BG_PANEL_LIGHT)
            _bg = KvRR(pos=img_holder.pos, size=img_holder.size, radius=[dp(14)])
        img_holder.bind(
            pos=lambda w, _: (setattr(_bg, "pos", w.pos), setattr(_shadow, "pos", (w.x, w.y - dp(5)))),
            size=lambda w, _: (setattr(_bg, "size", w.size), setattr(_shadow, "size", w.size)),
        )
        img_holder.add_widget(AsyncImage(
            source=photo_url_for(listing.name, listing.category),
            allow_stretch=True, keep_ratio=True,
        ))
        outer.add_widget(img_holder)

        for txt, clr, h in [
            (role_text, theme.TEXT_DISABLED, dp(14)),
            (listing.name[:18] + "..." if len(listing.name) > 18 else listing.name, theme.TEXT_PRIMARY, dp(16)),
        ]:
            lbl = Label(text=txt, color=clr, font_size="11sp", bold=(h == dp(16)),
                        size_hint_y=None, height=h, halign="center", valign="middle")
            lbl.bind(size=lambda w, v: setattr(w, "text_size", v))
            outer.add_widget(lbl)

        return outer

    def _build_trade_row(self, trade, listings_by_id, name_of) -> TradeRow:
        row = TradeRow()
        local_id = config.LOCAL_USER_ID
        is_proposer = trade.proposer_id == local_id
        offered = requested = None

        if trade.legs:
            row.loop_mode = True
            leg_listings = [listings_by_id[leg.listing_id] for leg in trade.legs if leg.listing_id in listings_by_id]
            labels = [l.name for l in leg_listings]
            row.ids.graph_holder.add_widget(TradeLoopGraph(node_labels=labels))
            row.ids.graph_holder.size_hint_y = None
            row.ids.graph_holder.height = 220
            row.ids.summary_label.text = f"{len(trade.legs)}-way trade loop"
            is_service = any(l.kind == ListingKind.SERVICE for l in leg_listings)
        else:
            offered = listings_by_id.get(trade.offered_listing_id)
            requested = listings_by_id.get(trade.requested_listing_id)
            row.ids.summary_label.text = (
                f'{name_of(trade.proposer_id)} offers "{offered.name if offered else "?"}" '
                f'for "{requested.name if requested else "?"}"'
            )
            # Big corner item cards with the hub centered between them
            if offered and requested:
                prow = row.ids.mini_preview_row
                prow.height = dp(152)
                prow.add_widget(self._mini_item_widget(offered, "You give"))

                # mid fills the gap between the two fixed-width item cards —
                # without this AnchorLayout wrapper, a plain BoxLayout left-
                # aligns its content, so the hub icon hugged the left card
                # instead of sitting centered in the gap.
                mid = AnchorLayout(anchor_x="center", anchor_y="top")
                inner = BoxLayout(orientation="vertical", spacing=dp(4),
                                  size_hint=(None, None), size=(dp(100), dp(100)))
                inner.add_widget(HubConverge())
                mid.add_widget(inner)
                prow.add_widget(mid)
                prow.add_widget(self._mini_item_widget(requested, "You get"))
            is_service = any(l and l.kind == ListingKind.SERVICE for l in (offered, requested))

        row.ids.note_label.text = trade.note or ""

        kind_clr = theme.TYPE_SERVICES if is_service else theme.TYPE_GOODS
        self._apply_status_display(row, trade.status.value, is_service, kind_clr)

        # Wire chat button — find the other user in this trade
        other_uid = self._other_user_id(trade, listings_by_id)
        other_name_str = name_of(other_uid) if other_uid else "trader"
        if other_uid:
            row.ids.chat_btn.bind(on_release=lambda *_a, uid=other_uid, nm=other_name_str, t=trade:
                                  self._open_chat(uid, nm, t))
        else:
            row.ids.chat_row.opacity = 0
            row.ids.chat_row.disabled = True

        is_proposed = trade.status == TradeStatus.PROPOSED
        can_respond = is_proposed and trade.proposer_id != local_id
        row.ids.accept_btn.opacity = row.ids.decline_btn.opacity = 1 if can_respond else 0
        row.ids.accept_btn.disabled = row.ids.decline_btn.disabled = not can_respond
        row.ids.accept_btn.bind(on_release=lambda *_a, t=trade: self._accept(t))
        row.ids.decline_btn.bind(on_release=lambda *_a, t=trade: self._decline(t))

        self._wire_delivery_flow(row, trade, is_proposer, offered, requested, other_name_str)

        # Only the trade's own proposer can withdraw it, and only before
        # anything physical has actually happened (nothing dropped off yet)
        # — once it's IN_ESCROW, Reject above is the equivalent unwind path.
        can_cancel = (
            trade.proposer_id == config.LOCAL_USER_ID
            and trade.status in (TradeStatus.PROPOSED, TradeStatus.AWAITING_DROPOFF)
        )
        row.ids.cancel_row.opacity = 1 if can_cancel else 0
        row.ids.cancel_row.disabled = not can_cancel
        row.ids.cancel_btn.bind(on_release=lambda *_a, t=trade: self._cancel(t))
        return row

    def _wire_delivery_flow(self, row, trade, is_proposer, offered, requested, other_name: str) -> None:
        local_id = config.LOCAL_USER_ID
        local_delivered = trade.proposer_delivered if is_proposer else trade.owner_delivered
        bot_delivered = trade.owner_delivered if is_proposer else trade.proposer_delivered
        local_listing = offered if is_proposer else requested
        is_local_service = bool(local_listing and local_listing.kind == ListingKind.SERVICE)

        is_awaiting = trade.status == TradeStatus.AWAITING_DROPOFF
        gated = is_awaiting and not is_local_service and not bot_delivered

        row.ids.dropoff_row.opacity = 1 if (is_awaiting and not local_delivered) else 0
        row.ids.dropoff_row.disabled = not is_awaiting or local_delivered
        row.ids.dropoff_btn.disabled = gated
        row.ids.dropoff_btn.text = (
            f"Waiting for {other_name} to drop off their side..." if gated
            else "Mark Service Done + Add Proof" if is_local_service
            else "Mark as Dropped Off at Hub"
        )
        row.ids.dropoff_btn.bind(on_release=lambda *_a, t=trade, svc=is_local_service: self._dropoff(t, svc))

        if is_awaiting and not bot_delivered and trade.id not in self._bot_timers_pending:
            self._bot_timers_pending.add(trade.id)
            Clock.schedule_once(lambda *_a, t=trade: self._bot_deliver(t), random.uniform(2.5, 4.5))

        is_escrow = trade.status == TradeStatus.IN_ESCROW
        row.ids.verify_row.opacity = 1 if is_escrow else 0
        row.ids.verify_row.disabled = not is_escrow
        row.ids.approve_btn.bind(on_release=lambda *_a, t=trade: self._verify(t, True))
        row.ids.reject_btn.bind(on_release=lambda *_a, t=trade: self._report_problem(t))

    def _report_problem(self, trade) -> None:
        from ui.widgets.confirm_popup import open_confirm

        open_confirm(
            title="Report a problem with this trade?",
            message="This flags the trade and returns both sides' items. "
                    "Only do this if the other trader didn't actually deliver.",
            confirm_text="Report It",
            on_confirm=lambda: self._verify(trade, False),
        )

    def _bot_deliver(self, trade) -> None:
        self._bot_timers_pending.discard(trade.id)
        fresh = next((t for t in storage.load_trades() if t.id == trade.id), None)
        if not fresh or fresh.status != TradeStatus.AWAITING_DROPOFF:
            return
        escrow.bot_auto_deliver(fresh, config.LOCAL_USER_ID)
        show_toast("The other trader dropped off their side — your turn!", kind="info")
        self.refresh()

    def _apply_status_display(self, row: "TradeRow", status_value: str, is_service: bool, kind_clr) -> None:
        """Sets the friendly status name/explanation/progress dots for a
        trade row, picking goods- or service-flavored wording for the
        same underlying TradeStatus and coloring dots by trade type."""
        name, explanation, step = trade_status_display(status_value, is_service)
        row.ids.status_label.text = name
        row.ids.status_label.color = kind_clr if step >= 0 else theme.ACCENT_RED
        row.ids.status_explanation_label.text = explanation

        from kivy.animation import Animation as _Anim
        dots_row = row.ids.progress_dots_row
        dots_row.clear_widgets()
        if step >= 0:
            dots_row.opacity = 1
            for i in range(TRADE_STATUS_TOTAL_STEPS):
                dot = ProgressDot(active=i <= step, color_rgb=list(kind_clr))
                dots_row.add_widget(dot)
            # Pulse the leading active dot when trade is still in-progress
            if 0 <= step < TRADE_STATUS_TOTAL_STEPS - 1:
                lead_dot = list(reversed(dots_row.children))[step]
                def _pulse(d=lead_dot):
                    if not d.parent:
                        return
                    pulse = (_Anim(pop_scale=1.35, d=0.55, t="in_out_sine")
                              + _Anim(pop_scale=1.0, d=0.55, t="in_out_sine"))
                    pulse.repeat = True
                    pulse.start(d)
                from kivy.clock import Clock as _Clk
                _Clk.schedule_once(lambda *_: _pulse(), 0.3)
        else:
            dots_row.opacity = 0


    def _accept(self, trade) -> None:
        from ui.widgets.delivery_choice_popup import open_delivery_choice

        def on_choice(method: str) -> None:
            updated = escrow.respond_to_trade(trade, True, delivery_method=method)
            show_toast(f"Trade accepted! Deposit at: {updated.escrow_hub}", kind="success", duration=4.5)
            self.refresh()

        open_delivery_choice(on_choice)

    def _other_user_id(self, trade, listings_by_id) -> str | None:
        """Return the UID of whoever the local user is trading *with*."""
        uid = config.LOCAL_USER_ID
        if trade.proposer_id != uid:
            return trade.proposer_id
        requested = listings_by_id.get(trade.requested_listing_id)
        if requested and requested.owner_id != uid:
            return requested.owner_id
        if trade.legs:
            for leg in trade.legs:
                if leg.giver_id != uid:
                    return leg.giver_id
                if leg.receiver_id != uid:
                    return leg.receiver_id
        return None

    def _open_chat(self, other_uid: str, other_name: str, trade) -> None:
        from kivy.app import App
        from core.storage import trade_thread_key
        listing_id = trade.requested_listing_id or trade.offered_listing_id or ""
        thread_key = trade_thread_key(config.LOCAL_USER_ID, other_uid, listing_id)
        app = App.get_running_app()
        app.switch_screen("messages")
        app.root.ids.screen_manager.get_screen("messages").open_thread(
            other_uid, other_name, thread_key)

    def _decline(self, trade) -> None:
        from ui.widgets.confirm_popup import open_confirm

        def _do_decline() -> None:
            escrow.respond_to_trade(trade, False)
            show_toast("Trade declined.", kind="info")
            self.refresh()

        open_confirm(
            title="Decline this trade?",
            message="The other trader will be notified. This can't be undone.",
            confirm_text="Decline",
            on_confirm=_do_decline,
        )

    def _cancel(self, trade) -> None:
        from ui.widgets.confirm_popup import open_confirm

        def _do_cancel() -> None:
            escrow.respond_to_trade(trade, False)
            show_toast("Trade canceled — your item is back in your Backpack.", kind="info")
            self.refresh()

        open_confirm(
            title="Cancel this trade?",
            message="The other trader will be notified and your item goes "
                    "back to available. This can't be undone.",
            confirm_text="Cancel Trade",
            on_confirm=_do_cancel,
        )

    def _dropoff(self, trade, is_service: bool = False) -> None:
        if is_service:
            self._prompt_proof_photo(trade)
            return
        escrow.mark_delivered(trade, config.LOCAL_USER_ID)
        show_toast("Marked as dropped off.", kind="info")
        self.refresh()

    def _prompt_proof_photo(self, trade) -> None:
        from kivy.uix.button import Button
        from kivy.uix.filechooser import FileChooserIconView
        from kivy.uix.popup import Popup

        def _finish(photo_path: str = "") -> None:
            escrow.mark_delivered(trade, config.LOCAL_USER_ID, photo_path)
            show_toast("Service marked done." + (" Proof attached." if photo_path else ""), kind="info")
            self.refresh()

        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(14))
        chooser = FileChooserIconView(filters=["*.png", "*.jpg", "*.jpeg"])
        box.add_widget(chooser)
        footer = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
        popup = Popup(title="Attach proof you completed this service (optional)",
                      content=box, size_hint=(0.8, 0.8))
        skip_btn = Button(text="Skip — Mark Done")
        skip_btn.bind(on_release=lambda *_a: (popup.dismiss(), _finish()))
        footer.add_widget(skip_btn)
        box.add_widget(footer)

        def _choose(_inst, selection, _touch):
            if selection:
                popup.dismiss()
                _finish(selection[0])

        chooser.bind(on_submit=_choose)
        popup.open()

    def _verify(self, trade, approved: bool) -> None:
        escrow.verify_trade(trade, approved)
        if approved and not trade.legs:
            # Trigger trade-complete cutscene then refresh
            all_listings = storage.load_listings()
            by_id = {l.id: l for l in all_listings}
            gave = by_id.get(trade.offered_listing_id)
            got  = by_id.get(trade.requested_listing_id)
            from ui.utils.photo_urls import photo_url_for
            from ui.widgets.trade_animation_overlay import show_trade_complete
            show_trade_complete(
                gave_name=gave.name           if gave else "Item",
                gave_img=photo_url_for(gave.name, gave.category) if gave else "",
                gave_category=gave.category   if gave else "misc",
                received_name=got.name        if got  else "Item",
                received_img=photo_url_for(got.name, got.category) if got  else "",
                received_category=got.category if got  else "misc",
                on_done=self.refresh,
            )
        elif approved and trade.legs:
            # Loop trade completed
            all_listings = storage.load_listings()
            by_id = {l.id: l for l in all_listings}
            names = [by_id[leg.listing_id].name for leg in trade.legs if leg.listing_id in by_id]
            from ui.widgets.trade_animation_overlay import show_loop_complete
            show_loop_complete(item_names=names, on_done=self.refresh)
        else:
            escrow.flag_dispute(trade, "Marked as not delivered during verification.")
            show_toast("Reported — trade returned and flagged.", kind="error")
            self.refresh()

    # ── Demo buttons ─────────────────────────────────────────────────────────

    def demo_trade_animation(self) -> None:
        from ui.utils.photo_urls import photo_url_for
        from ui.widgets.trade_animation_overlay import show_trade_complete
        show_trade_complete(
            gave_name="Acoustic Guitar",
            gave_img=photo_url_for("Acoustic Guitar", "music"),
            gave_category="music",
            received_name="Noise-Cancelling Headphones",
            received_img=photo_url_for("Noise-Cancelling Headphones", "electronics"),
            received_category="electronics",
        )

    def demo_backpack_animation(self) -> None:
        from ui.utils.photo_urls import photo_url_for
        from ui.widgets.trade_animation_overlay import show_add_to_backpack
        show_add_to_backpack(
            item_name="Ergonomic Office Chair",
            item_img=photo_url_for("Ergonomic Office Chair", "misc"),
        )

    def demo_loop_animation(self) -> None:
        from ui.widgets.trade_animation_overlay import show_loop_complete
        show_loop_complete(item_names=[
            "Acoustic Guitar", "Mountain Bike", "Camping Tent", "Vinyl Records",
        ])
