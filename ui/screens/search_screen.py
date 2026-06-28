from pathlib import Path

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

import config
import ui.styles.theme as theme
from core import matching, storage
from core.eligibility import annotate_listings
from core.models import CATEGORIES, ListingKind, category_label
from ui.widgets.item_card import ItemCard

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

CATEGORY_LABELS = ["All Categories"] + [c["label"] for c in CATEGORIES]
SORT_LABELS = {
    "Relevance":        matching.SORT_RELEVANCE,
    "Newest":           matching.SORT_NEWEST,
    "Value: High -> Low":matching.SORT_VALUE_HIGH,
    "Value: Low -> High":matching.SORT_VALUE_LOW,
    "Top Rated":        matching.SORT_RATING,
}


class SearchScreen(Screen):
    """Discover screen — curated trade opportunities first, full catalog below."""

    _initialized = False
    _query = ""
    _kind  = None

    def on_pre_enter(self, *args) -> None:
        if not self._initialized:
            self._initialized = True
            self.ids.category_spinner.values = CATEGORY_LABELS
            self.ids.category_spinner.text   = "All Categories"
            self.ids.sort_spinner.values     = list(SORT_LABELS.keys())
            self.ids.sort_spinner.text       = "Relevance"
        self._reload_base_data()
        self.refresh()

    def show(self, category: str | None = None, query: str = "") -> None:
        self.on_pre_enter()
        self._query = query
        self.ids.category_spinner.text = category_label(category) if category else "All Categories"
        self.refresh()

    def _reload_base_data(self) -> None:
        self._all_listings = storage.load_listings()
        backpack_ids = {b.listing_id for b in storage.load_backpack()}
        self._my_listings = [
            l for l in self._all_listings
            if l.owner_id == config.LOCAL_USER_ID or l.id in backpack_ids
        ]

    def refresh(self, *_args) -> None:
        category = None
        if self.ids.category_spinner.text != "All Categories":
            category = next(
                (c["key"] for c in CATEGORIES if c["label"] == self.ids.category_spinner.text),
                None,
            )
        sort = SORT_LABELS.get(self.ids.sort_spinner.text, matching.SORT_RELEVANCE)

        results = matching.search_listings(
            self._all_listings, query=self._query, kind=self._kind, category=category,
            exclude_owner=config.LOCAL_USER_ID, sort=sort, max_results=60,
        )
        eligibility = annotate_listings(results, self._my_listings, self._all_listings)

        self._render_opportunities(results, eligibility)
        self._render_grid(results, eligibility)

        count = len(results)
        suffix = f' for "{self._query}"' if self._query else ""
        self.ids.result_count.text = f"{count} item{'s' if count != 1 else ''} found{suffix}"

    def _render_opportunities(self, results, eligibility) -> None:
        grid    = self.ids.for_you_grid
        section = self.ids.for_you_section
        grid.clear_widgets()

        matched = [
            l for l in results
            if eligibility.get(l.id) and eligibility[l.id].can_trade_now
        ][:8]

        if not matched:
            section.height  = 0
            section.opacity = 0
            return

        for listing in matched:
            card = ItemCard()
            card.set_listing(listing, eligibility.get(listing.id))
            grid.add_widget(card)

        section.opacity = 1
        section.height  = section.minimum_height

    def _render_grid(self, results, eligibility) -> None:
        grid = self.ids.results_grid
        grid.clear_widgets()

        # Don't repeat already-featured matched items in the main grid
        matched_ids = {
            l.id for l in results
            if eligibility.get(l.id) and eligibility[l.id].can_trade_now
        }
        remaining = [l for l in results if l.id not in matched_ids]

        if not remaining and not matched_ids:
            grid.add_widget(Label(
                text="No items match these filters.",
                color=theme.TEXT_SECONDARY,
                font_size=theme.FONT_SIZE_BODY,
                size_hint_y=None,
                height=44,
            ))
            return

        for i, listing in enumerate(remaining[:200]):
            card = ItemCard()
            card.set_listing(listing, eligibility.get(listing.id))
            card.opacity = 0
            grid.add_widget(card)
            # Stagger fade-in for the first ~20 visible results
            if i < 20:
                delay = i * 0.025
                Clock.schedule_once(
                    lambda *_, c=card: Animation(opacity=1, d=0.18, t="out_cubic").start(c),
                    delay,
                )
            else:
                card.opacity = 1

    def on_search_text(self, text: str) -> None:
        self._query = text
        self.refresh()

    def set_kind_filter(self, kind_str: str) -> None:
        self._kind = {"All": None, "Good": ListingKind.GOOD, "Service": ListingKind.SERVICE}[kind_str]
        self.refresh()

    def go_back(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("home")
