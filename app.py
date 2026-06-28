"""Re-Trade — entry point.

Run with: python app.py
Override the local Qwen model: python app.py --qwen-model qwen2.5:1.5b
"""
import argparse
import os

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.app import App
from kivy.config import Config

import config
import ui.styles.theme as theme

parser = argparse.ArgumentParser(description=config.APP_NAME)
parser.add_argument("--qwen-model", default=None, help="Ollama model name for the local AI assistant (default: qwen2.5:0.5b)")
args, _unknown = parser.parse_known_args()
if args.qwen_model:
    config.QWEN_MODEL = args.qwen_model

Config.set("graphics", "width", str(config.WINDOW_WIDTH))
Config.set("graphics", "height", str(config.WINDOW_HEIGHT))
Config.set("graphics", "resizable", "1")
# Without this, Kivy treats right/middle-click as a simulated second
# touch point (for multitouch testing) and draws a red dot at the click —
# this is a desktop app with a real single mouse, so turn that off.
Config.set("input", "mouse", "mouse,disable_multitouch")

from kivy.animation import Animation
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.screenmanager import NoTransition, ScreenManager

Window.minimum_width = config.MIN_WINDOW_WIDTH
Window.minimum_height = config.MIN_WINDOW_HEIGHT

from core.storage import ensure_local_user
from ui.screens.add_item_screen import AddItemScreen
from ui.screens.backpack_screen import BackpackScreen
from ui.screens.chat_screen import ChatScreen
from ui.screens.favorites_screen import FavoritesScreen
from ui.screens.home_screen import HomeScreen
from ui.screens.item_detail_screen import ItemDetailScreen
from ui.screens.messages_screen import MessagesScreen
from ui.screens.my_trades_screen import MyTradesScreen
from ui.screens.notifications_screen import NotificationsScreen
from ui.screens.points_screen import PointsScreen
from ui.screens.profile_screen import ProfileScreen
from ui.screens.search_screen import SearchScreen
from ui.screens.settings_screen import SettingsScreen
from ui.widgets.sidebar import Sidebar
from ui.widgets.top_bar import TopBar

Builder.load_string(
    """
<RootLayout>:
    BoxLayout:
        orientation: "horizontal"
        size_hint: 1, 1
        Sidebar:
            id: sidebar
        BoxLayout:
            orientation: "vertical"
            TopBar:
                id: top_bar
                size_hint_y: None
                height: dp(64)
                sidebar_expanded: sidebar.expanded
            ScreenManager:
                id: screen_manager

    # Floats above everything (drawn last) so it can slide left far enough
    # to actually cover the collapsed sidebar — a child of TopBar can never
    # render further left than TopBar's own x, which sits at sidebar.width
    # at the closest, never overlapping it. Backed by a NAV_BG rect (same
    # color as both Sidebar and TopBar) sized to its full bounding box —
    # keep_ratio letterboxes the logo image inside that box, and without
    # an opaque backing the transparent letterbox margin lets whatever's
    # underneath bleed through inconsistently depending on exact position.
    #
    # While collapsed this overlay sits directly on top of Sidebar's own
    # toggle button (FloatLayout gives later-added children first dibs on
    # touches), silently swallowing the click meant to re-expand it — so
    # when collapsed, tapping the logo re-expands the sidebar instead of
    # navigating home; once expanded it sits clear of the sidebar again
    # and goes back to being a normal "go home" brand mark.
    ClickableLogoOverlay:
        id: logo_overlay
        size_hint: None, None
        size: dp(150), dp(64)
        y: root.height - dp(64)
        source: top_bar.logo_source
        allow_stretch: True
        keep_ratio: True
        on_release: sidebar.go("home") if sidebar.expanded else sidebar.toggle()
        canvas.before:
            Color:
                rgba: theme.NAV_BG
            Rectangle:
                pos: self.pos
                size: self.size
"""
)


class ClickableLogoOverlay(ButtonBehavior, Image):
    pass


class RootLayout(FloatLayout):
    def on_kv_post(self, _base_widget) -> None:
        self.ids.sidebar.bind(expanded=self._animate_logo)
        self._animate_logo(self.ids.sidebar, self.ids.sidebar.expanded, instant=True)

    def _animate_logo(self, _sidebar, expanded: bool, instant: bool = False) -> None:
        # Sidebar's own width (theme.SIDEBAR_*_WIDTH) is already a raw pixel
        # value, not dp-wrapped (see Sidebar.toggle()) — match that here so
        # the logo's target lines up with where the sidebar actually ends.
        target_x = (theme.SIDEBAR_EXPANDED_WIDTH + dp(4)) if expanded else dp(4)
        logo = self.ids.logo_overlay
        Animation.cancel_all(logo, "x")
        if instant:
            logo.x = target_x
        else:
            Animation(x=target_x, d=0.22, t="out_cubic").start(logo)


class FutureTradeApp(App):
    title = config.APP_NAME

    # Short, keyword-style input from the top search bar feels like an
    # instant marketplace search ("blue jacket"); a longer, sentence-like
    # question reads as conversational and should go to the AI assistant
    # instead. Named constants (not inline magic numbers) so they're easy
    # to retune after manual testing.
    SEARCH_VS_CHAT_WORD_THRESHOLD = 6
    SEARCH_VS_CHAT_CHAR_THRESHOLD = 40

    def build(self):
        ensure_local_user()
        self._nav_history: list[str] = []
        root = RootLayout()
        sm: ScreenManager = root.ids.screen_manager
        sm.transition = NoTransition()
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(BackpackScreen(name="backpack"))
        sm.add_widget(FavoritesScreen(name="favorites"))
        sm.add_widget(MyTradesScreen(name="my_trades"))
        sm.add_widget(AddItemScreen(name="add_item"))
        sm.add_widget(ItemDetailScreen(name="item_detail"))
        sm.add_widget(ChatScreen(name="chat"))
        sm.add_widget(ProfileScreen(name="profile"))
        sm.add_widget(SearchScreen(name="search"))
        sm.add_widget(PointsScreen(name="points"))
        sm.add_widget(SettingsScreen(name="settings"))
        sm.add_widget(NotificationsScreen(name="notifications"))
        sm.add_widget(MessagesScreen(name="messages"))
        sm.current = "home"
        return root

    # -- navigation helpers used by widgets/screens --------------------

    def switch_screen(self, name: str, _record: bool = True) -> None:
        sm = self.root.ids.screen_manager
        if not sm.has_screen(name):
            return
        if _record and sm.current and sm.current != name:
            self._nav_history.append(sm.current)
        sm.current = name
        top_bar = self.root.ids.top_bar
        top_bar.active_screen = name
        top_bar.refresh_points()
        top_bar.refresh_badges()
        self.root.ids.sidebar.active_screen = name

    def go_back(self) -> None:
        """Browser-style back — used by the Back button on screens reached
        from Profile (Favorites, My Items, Settings, etc.) or item detail."""
        previous = self._nav_history.pop() if self._nav_history else "home"
        self.switch_screen(previous, _record=False)

    def open_item_detail(self, listing) -> None:
        detail: ItemDetailScreen = self.root.ids.screen_manager.get_screen("item_detail")
        detail.show_listing(listing)
        self.switch_screen("item_detail")

    def open_profile(self, user_id: str) -> None:
        profile: ProfileScreen = self.root.ids.screen_manager.get_screen("profile")
        profile.show_profile(user_id)
        self.switch_screen("profile")

    def open_search(self, category: str | None = None, query: str = "") -> None:
        search: SearchScreen = self.root.ids.screen_manager.get_screen("search")
        search.show(category=category, query=query)
        self.switch_screen("search")

    def ask_ai(self, text: str) -> None:
        chat: ChatScreen = self.root.ids.screen_manager.get_screen("chat")
        self.switch_screen("chat")
        chat.send_user_message(text)

    def route_topbar_query(self, text: str) -> None:
        """Entry point for the top-bar search/AI box: short keyword-style
        input goes straight to Search, longer questions go to the AI chat."""
        word_count = len(text.split())
        if word_count <= self.SEARCH_VS_CHAT_WORD_THRESHOLD and len(text) <= self.SEARCH_VS_CHAT_CHAR_THRESHOLD:
            self.open_search(query=text)
        else:
            self.ask_ai(text)

    def on_topbar_search_text(self, text: str) -> None:
        """Live keystroke handler. Short, search-shaped text jumps straight
        to live-filtered results as you type — no need to press Enter —
        since the top bar survives screen switches (it's a sibling of the
        ScreenManager, not inside it), so the input never loses focus.
        Longer question-like text waits for an explicit submit instead of
        spamming the AI on every keystroke."""
        sm = self.root.ids.screen_manager
        current = sm.current_screen
        stripped = text.strip()
        word_count = len(stripped.split())
        is_search_shaped = bool(stripped) and word_count <= self.SEARCH_VS_CHAT_WORD_THRESHOLD and len(stripped) <= self.SEARCH_VS_CHAT_CHAR_THRESHOLD

        if is_search_shaped and sm.current != "search":
            self.open_search(query=text)
            return

        if hasattr(current, "on_search_text"):
            current.on_search_text(text)

    def toggle_favorite(self, listing) -> None:
        from core.storage import update_listing
        listing.favorite = not listing.favorite
        update_listing(listing)


if __name__ == "__main__":
    FutureTradeApp().run()
