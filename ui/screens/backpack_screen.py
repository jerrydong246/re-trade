from pathlib import Path

from kivy.lang import Builder
from kivy.uix.screenmanager import Screen

import config
import ui.styles.theme as theme
from core import storage
from core.eligibility import annotate_listings
from core.models import ListingStatus
from core.points import value_for
from core.trade_cycles import loops_involving_user
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.widgets.item_card import ItemCard

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

STATUS_LABELS = {
    ListingStatus.PENDING:  "Trade proposed",
    ListingStatus.RESERVED: "In escrow",
    ListingStatus.TRADED:   "Traded away",
}


class BackpackScreen(Screen):
    """Personal tradeable inventory — your collection of items ready to swap."""

    def on_pre_enter(self, *args) -> None:
        self.refresh()

    def refresh(self) -> None:
        grid = self.ids.backpack_grid
        grid.clear_widgets()

        all_listings = storage.load_listings()
        backpack_ids = {b.listing_id for b in storage.load_backpack()}
        listings = [
            l for l in all_listings
            if l.owner_id == config.LOCAL_USER_ID or l.id in backpack_ids
        ]

        available  = [l for l in listings if l.status == ListingStatus.AVAILABLE]
        total_pts  = sum(value_for(l) for l in available)

        # Matches
        eligibility = annotate_listings(all_listings, listings, all_listings)
        matched_count = sum(
            1 for l in available if eligibility.get(l.id) and eligibility[l.id].can_trade_now
        )

        # Loops
        loops = loops_involving_user(all_listings, config.LOCAL_USER_ID, max_results=10)
        loop_count = len(loops)

        # Progression
        lv_num, lv_name = theme.backpack_level(len(available))

        # Active trades
        trades = storage.load_trades()
        active_trades = [
            t for t in trades
            if t.proposer_id == config.LOCAL_USER_ID or
               any(l.id in (t.offered_listing_id, t.requested_listing_id) for l in listings)
        ]

        self.ids.stats_label.text = (
            f"{len(available)} item{'s' if len(available) != 1 else ''}  -  "
            f"{total_pts} TP  -  "
            f"{len(active_trades)} trade{'s' if len(active_trades) != 1 else ''}"
        )

        # Vault stat chips
        self.ids.stat_level.text    = f"Lv {lv_num}  {lv_name.upper()}"
        self.ids.stat_power.text    = f"{total_pts} Trade Power"
        self.ids.stat_matches.text  = f"{matched_count} Match{'es' if matched_count != 1 else ''}"
        self.ids.stat_loops.text    = f"{loop_count} Loop{'s' if loop_count != 1 else ''}"

        self.ids.empty_label.opacity = 0 if listings else 1

        for listing in listings:
            card = ItemCard()
            card.set_listing(listing, eligibility.get(listing.id))
            if listing.status != ListingStatus.AVAILABLE:
                card.eligibility_text  = STATUS_LABELS.get(listing.status, listing.status.value)
                card.eligibility_color = theme.ACCENT_GOLD
                card.is_matched        = False
                card.card_state        = "in_trade"
                card.card_state_text   = "IN TRADE"
                card.card_state_color  = list(theme.ACCENT_VIOLET)
            grid.add_widget(card)

    def open_add_item(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("add_item")
