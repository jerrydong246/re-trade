from pathlib import Path

from kivy.lang import Builder
from kivy.properties import ListProperty
from kivy.uix.label import Label

import ui.styles.theme as theme

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class Badge(Label):
    """Small pill/chip — used for eligibility flags, trade-status, category
    tags, condition labels, anywhere a short colored label is reused."""

    bg_color = ListProperty(theme.BG_PANEL_LIGHT)
    text_color = ListProperty(theme.ACCENT_CYAN)
