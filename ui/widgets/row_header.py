from pathlib import Path

from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import ListProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout

import ui.styles.theme as theme

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class RowHeader(BoxLayout):
    """Small colored accent bar + title, used above every horizontal item
    row (Available Trades, Discover) so the row's type/category reads at a
    glance. accent/title are real typed properties (not kv-auto-created
    ones) so their default is never None before a child's canvas binds."""

    accent = ListProperty(list(theme.ACCENT_CYAN))
    title = StringProperty("")


Factory.register("RowHeader", cls=RowHeader)
