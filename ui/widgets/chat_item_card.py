from pathlib import Path

from kivy.lang import Builder
from kivy.properties import ObjectProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class ChatItemCard(BoxLayout):
    """Compact tappable row the AI assistant's replies render inline —
    the 'AI can directly link to objects' result card."""

    listing = ObjectProperty(None)
    name = StringProperty("")
    subtitle = StringProperty("")
    photo_source = StringProperty("")

    def set_listing(self, listing, badge_text: str = "") -> None:
        from core.points import value_for
        from ui.utils.photo_urls import resolve_photo

        self.listing = listing
        self.name = listing.name
        self.subtitle = f"{value_for(listing)} pts" + (f"  -  {badge_text}" if badge_text else "")
        self.photo_source = resolve_photo(listing.photo_path or "", listing.name, listing.category)

    def on_press(self) -> None:
        from kivy.app import App
        App.get_running_app().open_item_detail(self.listing)
