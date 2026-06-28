from pathlib import Path

from kivy.lang import Builder
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

import config
import ui.styles.theme as theme
from core import storage
from core.models import ListingStatus
from ui.utils.photo_urls import resolve_avatar
from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>
from ui.widgets.item_card import ItemCard

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class ProfileScreen(Screen):
    """Any trader's public profile. Own profile adds quick links to Saved,
    Trade Points, and Notifications."""

    user_id: str = ""

    def show_profile(self, user_id: str) -> None:
        self.user_id = user_id
        user    = storage.get_user(user_id) or storage.ensure_local_user()
        is_self = user_id == config.LOCAL_USER_ID

        self.ids.avatar.source     = resolve_avatar(user.avatar_path or "", user.display_name)
        self.ids.name_label.text   = user.display_name + (" (you)" if is_self else "")
        self.ids.bio_label.text    = user.bio or "No bio yet."
        self.ids.rating_stars.rating = user.rating_avg
        self.ids.rating_stars.count  = user.rating_count
        self.ids.verified_label.text = "Verified trader" if user.verified else ""
        self.ids.skills_label.text = (
            "Skills: " + ", ".join(user.skills) if user.skills else ""
        )
        self.ids.looking_for_label.text = f"Looking for: {user.looking_for}" if user.looking_for else ""
        self.ids.offering_label.text = f"Usually offers: {user.offering}" if user.offering else ""
        self.ids.social_links_label.text = f"Contact: {user.social_links}" if user.social_links else ""

        self.ids.points_label.text    = f"{user.points_balance} Trade Points" if is_self else ""
        self.ids.points_label.opacity = 1 if is_self else 0
        self.ids.edit_btn.opacity     = 1 if is_self else 0
        self.ids.edit_btn.disabled    = not is_self

        # Show quick-link row only for own profile
        ql = self.ids.quick_links_row
        ql.opacity  = 1 if is_self else 0
        ql.disabled = not is_self

        self._render_listings(user_id)

    def _render_listings(self, user_id: str) -> None:
        grid = self.ids.listings_grid
        grid.clear_widgets()
        listings = [
            l for l in storage.load_listings()
            if l.owner_id == user_id and l.status == ListingStatus.AVAILABLE
        ]
        if not listings:
            grid.add_widget(Label(
                text="No active items.", color=theme.TEXT_SECONDARY,
                font_size=theme.FONT_SIZE_BODY, size_hint_y=None, height=44,
            ))
            return
        for listing in listings:
            card = ItemCard()
            card.set_listing(listing)
            grid.add_widget(card)

    def open_settings(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("settings")

    def open_saved(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("favorites")

    def open_points(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("points")

    def open_notifications(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("notifications")

    def go_back(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("home")
