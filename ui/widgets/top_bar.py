from pathlib import Path

from kivy.animation import Animation
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout

import config
from core.storage import get_user, unread_notification_count
from ui.widgets.icon import Icon  # noqa: F401 — registers <Icon>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

BRAND_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "images" / "brand"


class TopBar(BoxLayout):
    """Persistent top bar: logo, 5-item primary nav, compact AI search, notification badge."""

    active_screen  = StringProperty("home")
    unread_count   = NumericProperty(0)
    points_balance = NumericProperty(0)
    is_narrow      = BooleanProperty(False)
    logo_source    = StringProperty(str(BRAND_DIR / "logo_topbar.png"))
    sidebar_expanded = BooleanProperty(True)
    padding_left = NumericProperty(dp(20))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Window.bind(size=self._on_window_resize)
        self._on_window_resize(Window, Window.size)
        self.refresh_badges()
        self.refresh_points()

    def on_sidebar_expanded(self, _inst, expanded: bool) -> None:
        # Same duration/easing as Sidebar.toggle()'s width animation, so the
        # logo slides left in step with the sidebar instead of snapping.
        target = dp(20) if expanded else dp(4)
        Animation.cancel_all(self, "padding_left")
        Animation(padding_left=target, d=0.22, t="out_cubic").start(self)

    def _on_window_resize(self, _window, size) -> None:
        self.is_narrow = size[0] < config.BREAKPOINT_MEDIUM

    def refresh_badges(self) -> None:
        try:
            self.unread_count = unread_notification_count(config.LOCAL_USER_ID)
        except Exception:
            self.unread_count = 0

    def refresh_points(self) -> None:
        try:
            user = get_user(config.LOCAL_USER_ID)
            self.points_balance = user.points_balance if user else 0
        except Exception:
            self.points_balance = 0

    def go(self, screen_name: str) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen(screen_name)
        self.active_screen = screen_name

    def go_profile(self) -> None:
        """Navigate to the local user's own profile."""
        from kivy.app import App
        app = App.get_running_app()
        app.open_profile(config.LOCAL_USER_ID)
        self.active_screen = "profile"

    def on_search_text(self, text: str) -> None:
        from kivy.app import App
        App.get_running_app().on_topbar_search_text(text)

    def on_search_submit(self, text: str) -> None:
        if not text.strip():
            return
        from kivy.app import App
        App.get_running_app().route_topbar_query(text.strip())
        self.ids.search_input.text = ""
