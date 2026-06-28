from pathlib import Path

from kivy.graphics import Color, RoundedRectangle
from kivy.lang import Builder
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

import config
import ui.styles.theme as theme
from core import points, storage
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.widgets.h_scroll import HWheelForwardScroll  # noqa: F401 - registers <HWheelForwardScroll>
from ui.widgets.toast import show_toast

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))


class PointsScreen(Screen):
    """Balance + ledger history, and the points store. Buying is a mocked
    credit — no payment processor is wired up, by design (the flow exists,
    charging a card does not)."""

    def on_pre_enter(self, *args) -> None:
        self.refresh()

    def refresh(self) -> None:
        user = storage.ensure_local_user()
        self.ids.balance_label.text = f"{user.points_balance} pts"
        self._render_history()
        self._render_packages()

    def _render_history(self) -> None:
        box = self.ids.history_box
        box.clear_widgets()
        history = storage.points_history_for(config.LOCAL_USER_ID)
        if not history:
            box.add_widget(Label(text="No points activity yet.", color=theme.TEXT_SECONDARY, size_hint_y=None, height=30))
            return
        for entry in history[:40]:
            row = BoxLayout(size_hint_y=None, height=28, spacing=10)
            sign = "+" if entry.amount >= 0 else ""
            color = theme.ACCENT_GREEN if entry.amount >= 0 else theme.ACCENT_RED
            amount_label = Label(text=f"{sign}{entry.amount}", color=color, bold=True,
                                  size_hint_x=None, width=70, halign="left", valign="middle")
            amount_label.text_size = amount_label.size
            reason_label = Label(text=entry.reason.replace("_", " ").title(), color=theme.TEXT_SECONDARY,
                                  halign="left", valign="middle")
            reason_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            row.add_widget(amount_label)
            row.add_widget(reason_label)
            box.add_widget(row)

    def _render_packages(self) -> None:
        row = self.ids.packages_row
        row.clear_widgets()
        for package in points.POINT_PACKAGES:
            card = BoxLayout(orientation="vertical", size_hint=(None, None), size=(180, 190), padding=14, spacing=6)
            with card.canvas.before:
                Color(*theme.BG_PANEL)
                rect = RoundedRectangle(pos=card.pos, size=card.size, radius=[theme.RADIUS_MD])
            card.bind(
                pos=lambda _inst, val, r=rect: setattr(r, "pos", val),
                size=lambda _inst, val, r=rect: setattr(r, "size", val),
            )

            total = package["points"] + package.get("bonus", 0)
            card.add_widget(Label(text=package["label"], bold=True, color=theme.ACCENT_CYAN, font_size=theme.FONT_SIZE_BODY))
            card.add_widget(Label(text=f"{total} pts", bold=True, color=theme.ACCENT_GOLD, font_size=theme.FONT_SIZE_TITLE))
            card.add_widget(Label(
                text=f"(+{package['bonus']} bonus)" if package.get("bonus") else " ",
                color=theme.ACCENT_GREEN, font_size=theme.FONT_SIZE_SMALL,
            ))
            buy_btn = Button(text="Buy (demo)", size_hint_y=None, height=40, background_normal="",
                              background_color=theme.ACCENT_CYAN, color=theme.BG_DEEP, bold=True)
            buy_btn.bind(on_release=lambda _b, key=package["key"]: self._buy(key))
            card.add_widget(buy_btn)
            row.add_widget(card)

    def _buy(self, package_key: str) -> None:
        gained = points.buy_points(config.LOCAL_USER_ID, package_key)
        show_toast(f"+{gained} points added — demo purchase, no real payment taken.", kind="success")
        self.refresh()

    def open_convert(self) -> None:
        from kivy.app import App
        show_toast("Open any of your items and use 'Convert to Points'.", kind="info")
        App.get_running_app().switch_screen("backpack")

    def go_back(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("home")
