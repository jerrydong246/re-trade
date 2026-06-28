from pathlib import Path

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

import config
import ui.copy as ui_copy
import ui.styles.theme as theme
from core import matching, storage
from core.eligibility import annotate_listings
from core.models import CATEGORIES, ListingKind, category_label
from core.points import value_for
from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>
from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>
from ui.widgets.h_scroll import HWheelForwardScroll  # noqa: F401 — registers <HWheelForwardScroll>
from ui.widgets.icon import Icon  # noqa: F401 — registers <Icon>
from ui.widgets.item_card import ItemCard
from ui.widgets.row_header import RowHeader  # noqa: F401 — registers <RowHeader>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

_DISCOVER_ROW_CAP = 6
_MAX_DISCOVER_ROWS = 4


class HomeScreen(Screen):
    """Trading command center: hero, Available Trades (point/object/service
    exchange), Backpack preview, and Discover (real items by category)."""

    def on_pre_enter(self, *args) -> None:
        self._load_data()

    def _load_data(self) -> None:
        self._all_listings = storage.load_listings()
        backpack_ids = {b.listing_id for b in storage.load_backpack()}
        self._my_listings = [
            l for l in self._all_listings
            if l.owner_id == config.LOCAL_USER_ID or l.id in backpack_ids
        ]
        browsable = matching.search_listings(
            self._all_listings, exclude_owner=config.LOCAL_USER_ID, max_results=500
        )
        self._eligibility = annotate_listings(browsable, self._my_listings, self._all_listings)
        self._browsable = browsable

        self._render_backpack_preview()
        self._render_available_trades()
        self._render_discover()

    # ── Section renderers ─────────────────────────────────────────────────────

    def _new_card(self, listing, hover: bool = True) -> ItemCard:
        card = ItemCard()
        card.set_listing(listing, self._eligibility.get(listing.id))
        card.size_hint_x = None
        card.width = dp(210)
        card.hover_enabled = hover
        return card

    def _fill_row(self, row, listings, empty_text: str) -> None:
        row.clear_widgets()
        if not listings:
            lbl = Label(
                text=empty_text, color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_BODY,
                halign="left", valign="middle", size_hint_x=None, width=dp(420),
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
            row.add_widget(lbl)
            return
        for listing in listings:
            row.add_widget(self._new_card(listing))

    def _render_available_trades(self) -> None:
        """Available Trades splits into 3 plain, honest buckets so a user
        can tell at a glance what kind of exchange each card is: pay with
        points (always available), a direct object-for-object match, or a
        direct service-for-service match."""
        eligible_now = [
            l for l in self._browsable
            if self._eligibility.get(l.id) and self._eligibility[l.id].can_trade_now
        ]
        by_points = sorted(self._browsable, key=lambda l: -value_for(l))[:8]
        objects = [l for l in eligible_now if l.kind == ListingKind.GOOD][:8]
        services = [l for l in eligible_now if l.kind == ListingKind.SERVICE][:8]

        self._fill_row(self.ids.points_trade_row, by_points,
                        "No listings available right now.")
        self._fill_row(self.ids.object_trade_row, objects,
                        "No direct object matches yet — add more items to My Items to unlock some.")
        self._fill_row(self.ids.service_trade_row, services,
                        "No direct service matches yet — add a service to My Items to unlock some.")

    def _render_discover(self) -> None:
        """Netflix-style rows of real items, grouped by category — replaces
        the old icon-only category chips, which opened a popup with no
        items and nothing to show until you clicked through."""
        container = self.ids.discover_rows
        container.clear_widgets()

        by_category: dict[str, list] = {}
        for listing in self._browsable:
            by_category.setdefault(listing.category, []).append(listing)

        eligible_ids = {
            l.id for l in self._browsable
            if self._eligibility.get(l.id) and self._eligibility[l.id].can_trade_now
        }
        recommended = [l for l in self._browsable if l.id not in eligible_ids][:_DISCOVER_ROW_CAP]
        if recommended:
            container.add_widget(self._build_discover_row(
                "Recommended for you", theme.ACCENT_MAGENTA, recommended, None))

        shown = 0
        for cat in CATEGORIES:
            if shown >= _MAX_DISCOVER_ROWS:
                break
            items = by_category.get(cat["key"], [])
            if not items:
                continue
            shown += 1
            container.add_widget(self._build_discover_row(
                category_label(cat["key"]), theme.category_color(cat["key"]),
                items[:_DISCOVER_ROW_CAP], cat["key"]))

        if not container.children:
            container.add_widget(Label(
                text="Nothing to discover yet — listings will show up here once people start adding items.",
                color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_BODY,
                size_hint_y=None, height=dp(40),
            ))
        # Stagger fade-in for each category row
        for i, child in enumerate(reversed(container.children)):
            child.opacity = 0
            delay = i * 0.06
            Clock.schedule_once(
                lambda *_, w=child: Animation(opacity=1, d=0.22, t="out_cubic").start(w),
                delay,
            )

    def _build_discover_row(self, title: str, accent, listings: list, category_key: str) -> BoxLayout:
        wrapper = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
        wrapper.bind(minimum_height=wrapper.setter("height"))

        header = Factory.RowHeader(title=title, accent=accent)
        see_all = Factory.SeeAllLink(text="See all ->")
        see_all.bind(on_release=lambda _b, key=category_key: self.open_category(key))
        header.add_widget(see_all)
        wrapper.add_widget(header)

        scroller = Factory.HWheelForwardScroll(size_hint_y=None, height=dp(298), do_scroll_y=False)
        row = BoxLayout(size_hint_x=None, spacing=dp(14))
        row.bind(minimum_width=row.setter("width"))
        for listing in listings:
            row.add_widget(self._new_card(listing))
        scroller.add_widget(row)
        wrapper.add_widget(scroller)
        return wrapper

    def _render_backpack_preview(self) -> None:
        row = self.ids.backpack_preview_row
        row.clear_widgets()
        my_items = [
            l for l in self._my_listings if l.owner_id == config.LOCAL_USER_ID
        ][:6]

        if not my_items:
            lbl = Label(
                text=ui_copy.HOME_EMPTY_BACKPACK,
                color=theme.TEXT_SECONDARY,
                font_size=theme.FONT_SIZE_BODY,
                halign="center",
                valign="middle",
                size_hint_x=None,
                width=dp(420),
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
            row.add_widget(lbl)
            return

        for listing in my_items:
            card = ItemCard()
            card.set_listing(listing)
            card.size_hint_x = None
            card.width = dp(210)
            card.hover_enabled = True
            row.add_widget(card)

    # ── Navigation helpers ────────────────────────────────────────────────────

    def open_add_item(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("add_item")

    def open_discover(self) -> None:
        from kivy.app import App
        App.get_running_app().open_search()

    def open_chat(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("chat")

    def open_backpack(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("backpack")

    def open_category(self, category_key: str) -> None:
        from kivy.app import App
        App.get_running_app().open_search(category=category_key)

    def open_about(self) -> None:
        from ui.widgets.about_popup import open_about_popup
        open_about_popup()

    # Kept for top-bar live-search delegation
    def on_search_text(self, text: str) -> None:
        pass

    # Legacy alias
    def open_browse_all(self) -> None:
        self.open_discover()
