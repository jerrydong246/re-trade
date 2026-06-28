from pathlib import Path

from kivy.lang import Builder
from kivy.properties import BooleanProperty, ObjectProperty
from kivy.uix.boxlayout import BoxLayout

from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class ItemActionBar(BoxLayout):
    """Item Detail's sticky action row — what you can do flips depending on
    whether you're looking at your own listing (manage it) or someone
    else's (trade for it)."""

    listing = ObjectProperty(None)
    is_own = BooleanProperty(False)

    def update_for(self, listing, is_own: bool) -> None:
        self.listing = listing
        self.is_own = is_own
        is_service = listing.kind.value == "service" if hasattr(listing.kind, "value") else str(listing.kind) == "service"

        self.ids.trade_btn.opacity = 0 if is_own else 1
        self.ids.trade_btn.disabled = is_own
        self.ids.trade_btn.text = "Request This Service" if is_service else "Propose Trade"
        # Collapse the hidden side's width too — opacity alone leaves it
        # claiming half the row, squeezing the visible button into the
        # other half with a dead gap where the hidden one used to be.
        self.ids.trade_col.size_hint_x = 0 if is_own else 1

        self.ids.points_btn.opacity = 1 if is_own else 0
        self.ids.points_btn.disabled = not is_own
        self.ids.points_col.size_hint_x = 1 if is_own else 0

    def on_trade(self) -> None:
        from ui.widgets.trade_proposal_popup import open_trade_proposal
        open_trade_proposal(self.listing)

    def on_convert_points(self) -> None:
        from ui.widgets.convert_points_popup import open_convert_confirm

        def _do_convert() -> None:
            from core.points import convert_to_points
            from ui.utils.photo_urls import resolve_photo
            from ui.widgets.trade_animation_overlay import show_points_converted

            listing = self.listing
            _listing, net = convert_to_points(listing)

            def _back_to_backpack() -> None:
                from kivy.app import App
                App.get_running_app().switch_screen("backpack")

            show_points_converted(
                item_name=listing.name,
                item_img=resolve_photo(listing.photo_path or "", listing.name, listing.category),
                net_points=net,
                on_done=_back_to_backpack,
            )

        open_convert_confirm(self.listing, _do_convert)
