from pathlib import Path

from kivy.factory import Factory
from kivy.lang import Builder
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.properties import StringProperty

import ui.styles.theme as theme

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class BackButton(ButtonBehavior, BoxLayout):
    """Small top-left chevron + label, wired to the app's nav history so
    screens reached from Profile (Favorites, My Items, Settings, etc.) or
    from an item card always have an explicit way back."""

    text = StringProperty("Back")

    def on_release(self) -> None:
        from kivy.app import App
        from ui import sound
        sound.play("click")
        App.get_running_app().go_back()


Factory.register("BackButton", cls=BackButton)
