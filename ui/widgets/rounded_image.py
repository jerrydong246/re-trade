from pathlib import Path

from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import NumericProperty
from kivy.uix.floatlayout import FloatLayout

import ui.styles.theme as theme

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class RoundedImageArea(FloatLayout):
    """Clips its children to its own rounded shape — AsyncImage/Image have
    no native clip, so without this any image whose aspect ratio doesn't
    match its box bleeds past the rounded corners into square ones."""

    radius = NumericProperty(theme.RADIUS_LG)


Factory.register("RoundedImageArea", cls=RoundedImageArea)
