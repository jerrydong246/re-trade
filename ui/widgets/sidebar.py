from pathlib import Path

from kivy.animation import Animation
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import BooleanProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.behaviors import ButtonBehavior

import config
import ui.styles.theme as theme
from core.storage import get_user
from ui.i18n import t

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

# (i18n key, icon name, screen name to switch to)
_NAV_DEFS = [
    ("nav.available_trades", "exchange",        "home"),
    ("nav.backpack",          "backpack",        "backpack"),
    ("nav.active_trades",     "exchange",        "my_trades"),
    ("nav.favorites",         "favorite_filled", "favorites"),
    ("nav.messages",          "chat",            "messages"),
    ("nav.discover",          "search",          "search"),
    ("nav.help",              "help",            "help"),
    ("nav.settings",          "settings",        "settings"),
]


def _nav_items():
    return [(t(key), icon, screen) for key, icon, screen in _NAV_DEFS]


NAV_ITEMS = _nav_items()  # kept for any legacy code that imports it


class SidebarNavItem(ButtonBehavior, BoxLayout):
    label_text = StringProperty("")
    icon_name = StringProperty("misc")
    is_active = BooleanProperty(False)
    show_label = BooleanProperty(True)


class Sidebar(BoxLayout):
    """Left collapsible nav — replaces the old top-bar nav links. Collapsed
    shows icons only; expanded shows icons + labels. Profile stays pinned
    at the top regardless of collapse state."""

    expanded = BooleanProperty(True)
    active_screen = StringProperty("home")
    user_name = StringProperty("You")
    avatar_source = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.width = theme.SIDEBAR_EXPANDED_WIDTH
        self.refresh_profile()

    def on_kv_post(self, _base_widget) -> None:
        # self.ids isn't populated until kv rules finish applying — which,
        # for a widget instantiated as a child inside another rule's tree
        # (Sidebar inside RootLayout's kv string), happens AFTER __init__
        # returns. on_kv_post fires once ids are actually ready.
        self._build_nav()

    def refresh_profile(self) -> None:
        from ui.utils.photo_urls import resolve_avatar
        try:
            user = get_user(config.LOCAL_USER_ID)
            self.user_name = user.display_name if user else "You"
            self.avatar_source = resolve_avatar(user.avatar_path if user else "", self.user_name)
        except Exception:
            self.user_name = "You"
            self.avatar_source = resolve_avatar("")

    def _build_nav(self) -> None:
        row_box = self.ids.nav_list
        row_box.clear_widgets()
        for label, icon_name, screen_name in _nav_items():
            item = SidebarNavItem(
                label_text=label, icon_name=icon_name,
                is_active=(self.active_screen == screen_name),
                show_label=self.expanded,
            )
            item.bind(on_release=lambda _w, s=screen_name: self.go(s))
            row_box.add_widget(item)

    def on_active_screen(self, *_args) -> None:
        for item, (_label, _icon, screen_name) in zip(self.ids.nav_list.children[::-1], NAV_ITEMS):
            item.is_active = (self.active_screen == screen_name)

    def toggle(self) -> None:
        from ui import sound
        sound.play("toggle")
        self.expanded = not self.expanded
        target = theme.SIDEBAR_EXPANDED_WIDTH if self.expanded else theme.SIDEBAR_COLLAPSED_WIDTH
        Animation.cancel_all(self, "width")
        Animation(width=target, d=0.22, t="out_cubic").start(self)
        for item in self.ids.nav_list.children:
            item.show_label = self.expanded
        # Profile name/edit-icon visibility is bound declaratively to
        # root.expanded in sidebar.kv — no imperative ids access needed here.

    def go(self, screen_name: str) -> None:
        from kivy.app import App
        from ui import sound
        sound.play("click")
        app = App.get_running_app()
        if screen_name == "help":
            from ui.widgets.about_popup import open_about_popup
            open_about_popup()
            return
        app.switch_screen(screen_name)
        self.active_screen = screen_name

    def open_profile(self) -> None:
        from kivy.app import App
        App.get_running_app().open_profile(config.LOCAL_USER_ID)
        self.active_screen = "profile"


Factory.register("Sidebar", cls=Sidebar)
Factory.register("SidebarNavItem", cls=SidebarNavItem)
