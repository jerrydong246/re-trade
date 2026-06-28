"""Popup opened from the TopBar's ACCOUNT button. Kivy has no built-in
anchored dropdown, so a small centered Popup stands in for one."""
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.popup import Popup

import ui.styles.theme as theme


def open_account_menu(app) -> None:
    box = BoxLayout(orientation="vertical", spacing=8, padding=12, size_hint_y=None, height=280)
    popup = Popup(title="Account", size_hint=(None, None), size=(260, 320),
                   separator_color=theme.ACCENT_CYAN)

    def add_link(label_text: str, screen_name: str) -> None:
        btn = Button(text=label_text, size_hint_y=None, height=44,
                     background_normal="", background_color=theme.BG_PANEL_LIGHT,
                     color=theme.TEXT_PRIMARY)

        def _go(_instance):
            popup.dismiss()
            app.switch_screen(screen_name)

        btn.bind(on_release=_go)
        box.add_widget(btn)

    add_link("My Profile", "profile")
    add_link("Settings", "settings")
    add_link("Points & Buy Points", "points")
    add_link("Notifications", "notifications")

    sign_out = Button(text="Sign out (single-account demo)", size_hint_y=None, height=44,
                       background_normal="", background_color=theme.BG_PANEL_LIGHT,
                       color=theme.ACCENT_RED, disabled=True)
    box.add_widget(sign_out)

    popup.content = box
    popup.open()
