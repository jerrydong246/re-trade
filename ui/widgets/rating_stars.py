from pathlib import Path

from kivy.lang import Builder
from kivy.properties import NumericProperty
from kivy.uix.label import Label

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class RatingStars(Label):
    rating = NumericProperty(0.0)
    count = NumericProperty(0)

    def on_rating(self, *_args) -> None:
        self._refresh()

    def on_count(self, *_args) -> None:
        self._refresh()

    def _refresh(self) -> None:
        full = max(0, min(5, int(round(self.rating))))
        stars = "*" * full + "-" * (5 - full)
        suffix = f" ({self.count})" if self.count else " (no ratings yet)"
        self.text = f"{stars}{suffix}"
