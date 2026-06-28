from pathlib import Path

from kivy.lang import Builder
from kivy.uix.screenmanager import Screen

from core import storage
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.widgets.item_card import ItemCard

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class FavoritesScreen(Screen):
    def on_pre_enter(self, *args) -> None:
        self.refresh()

    def refresh(self) -> None:
        grid = self.ids.favorites_grid
        grid.clear_widgets()
        listings = [l for l in storage.load_listings() if l.favorite]
        self.ids.empty_label.opacity = 0 if listings else 1
        for listing in listings:
            card = ItemCard()
            card.set_listing(listing)
            grid.add_widget(card)
