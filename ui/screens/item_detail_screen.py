from pathlib import Path

from kivy.lang import Builder
from kivy.properties import BooleanProperty
from kivy.uix.screenmanager import Screen

import config
from core import storage
from core.matching import related_listings
from core.models import Listing, category_label
from core.points import value_for
from ui.utils.photo_urls import resolve_avatar, resolve_photo
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.widgets.h_scroll import HWheelForwardScroll  # noqa: F401 - registers <HWheelForwardScroll>
from ui.widgets.item_action_bar import ItemActionBar  # noqa: F401 - registers <ItemActionBar>
from ui.widgets.item_card import ItemCard
from ui.widgets.rounded_image import RoundedImageArea  # noqa: F401 — registers <RoundedImageArea>

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class ItemDetailScreen(Screen):
    listing: Listing | None = None
    is_own_listing = BooleanProperty(False)

    def show_listing(self, listing: Listing) -> None:
        is_revisit = self.listing is not None and self.listing.id == listing.id
        self.listing = listing
        if not is_revisit:
            listing.view_count += 1
            storage.update_listing(listing)

        self.ids.photo_main.source = resolve_photo(listing.photo_path or "", listing.name, listing.category)
        self._render_thumbnails(listing)

        self.ids.name_label.text = listing.name
        self.ids.kind_label.text = listing.kind.value.upper() if hasattr(listing.kind, "value") else str(listing.kind)
        self.ids.category_label.text = category_label(listing.category)
        condition = listing.condition.value if hasattr(listing.condition, "value") else str(listing.condition)
        self.ids.condition_label.text = condition.replace("_", " ").title()
        self.ids.description_label.text = listing.description
        self.ids.tags_label.text = "  ".join(f"#{t}" for t in listing.tags)
        self.ids.value_label.text = f"Estimated value: {value_for(listing)} pts"
        self.ids.quantity_label.text = f"Qty: {listing.quantity}" if listing.quantity != 1 else ""
        self.ids.rating_stars.rating = listing.rating_avg
        self.ids.rating_stars.count = listing.rating_count
        self.ids.wants_label.text = f"Wants in return: {listing.wants}" if listing.wants else "Open to offers."
        self.ids.requirements_label.text = f"Requirements: {listing.requirements}" if listing.requirements else ""
        self.ids.requirements_label.height = 22 if listing.requirements else 0

        self.is_own_listing = listing.owner_id == config.LOCAL_USER_ID
        self._render_seller(listing)
        self._update_favorite_label()
        self._render_related(listing)

    def _render_thumbnails(self, listing: Listing) -> None:
        from kivy.factory import Factory

        row = self.ids.thumb_row
        row.clear_widgets()
        for raw_path in listing.photo_paths or [listing.photo_path]:
            if not raw_path:
                continue
            path = resolve_photo(raw_path, listing.name, listing.category)
            area = Factory.RoundedImageArea(size_hint=(None, None), size=(64, 64), radius=12)
            thumb = Factory.ClickableThumb(allow_stretch=True, keep_ratio=True, source=path,
                                            size=area.size, pos=area.pos)
            area.bind(size=lambda _i, v, t=thumb: setattr(t, "size", v),
                      pos=lambda _i, v, t=thumb: setattr(t, "pos", v))
            thumb.bind(on_release=lambda _b, p=path: setattr(self.ids.photo_main, "source", p))
            area.add_widget(thumb)
            row.add_widget(area)

    def _render_seller(self, listing: Listing) -> None:
        seller = storage.get_user(listing.owner_id)
        name = seller.display_name if seller else listing.owner_id
        self.ids.seller_name.text = ("You" if self.is_own_listing else name)
        self.ids.seller_avatar.source = resolve_avatar(seller.avatar_path if seller else "", name)
        self.ids.seller_rating.rating = seller.rating_avg if seller else 0
        self.ids.seller_rating.count = seller.rating_count if seller else 0
        self.ids.action_bar.update_for(listing, self.is_own_listing)

    def _render_related(self, listing: Listing) -> None:
        all_listings = storage.load_listings()
        grid = self.ids.related_row
        grid.clear_widgets()
        for related in related_listings(listing, all_listings, limit=6):
            card = ItemCard()
            card.set_listing(related)
            card.size_hint_x = None
            card.width = 220
            grid.add_widget(card)

    def _update_favorite_label(self) -> None:
        self.ids.favorite_btn.text = "Favorited" if self.listing.favorite else "+ Add to Favorites"

    def toggle_favorite(self) -> None:
        self.listing.favorite = not self.listing.favorite
        storage.update_listing(self.listing)
        self._update_favorite_label()
        if self.listing.favorite:
            self._play_favorite_pop()

    def _play_favorite_pop(self) -> None:
        from kivy.animation import Animation

        btn = self.ids.favorite_btn
        Animation.cancel_all(btn, "font_size")
        base = btn.font_size
        (Animation(font_size=base + 5, d=0.09, t="out_quad")
         + Animation(font_size=base, d=0.18, t="out_back")).start(btn)

    def open_seller_profile(self) -> None:
        if not self.listing:
            return
        from kivy.app import App
        App.get_running_app().open_profile(self.listing.owner_id)

