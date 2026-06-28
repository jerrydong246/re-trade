"""Confirm-before-you-convert popup — converting a listing to points is
permanent (the item leaves the Backpack), so this asks first instead of
firing immediately like the old on_convert_points() did."""
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup

import ui.styles.theme as theme
from core.points import platform_fee, value_for
from ui.widgets.animated_button import AnimatedButton
from ui.utils.rounding import round_bg


def _tint_box(color) -> BoxLayout:
    box = BoxLayout(orientation="vertical", spacing=dp(12), padding=dp(18))

    def _redraw(inst, _v=None):
        inst.canvas.before.clear()
        with inst.canvas.before:
            Color(*theme.BG_PANEL_ELEVATED)
            RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(theme.RADIUS_LG)])
            Color(color[0], color[1], color[2], 0.35)
            Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(theme.RADIUS_LG)), width=1.2)

    box.bind(pos=_redraw, size=_redraw)
    return box


def open_convert_confirm(listing, on_confirm) -> None:
    value = value_for(listing)
    fee = platform_fee(value)
    net = value - fee

    box = _tint_box(theme.ACCENT_GOLD)
    popup = Popup(title="", separator_height=0, size_hint=(None, None), size=(dp(380), dp(300)),
                  background_color=(0, 0, 0, 0), auto_dismiss=False)

    header = Label(text="Convert to Trade Points?", bold=True, color=theme.ACCENT_GOLD,
                    font_size=theme.FONT_SIZE_TITLE, size_hint_y=None, height=dp(30),
                    halign="center", valign="middle")
    header.bind(size=lambda i, v: setattr(i, "text_size", v))
    box.add_widget(header)

    detail = Label(
        text=(
            f'"{listing.name}"\n\n'
            f"Estimated value:  {value} pts\n"
            f"Re-Trade fee:  -{fee} pts\n"
            f"You receive:  {net} pts"
        ),
        color=theme.TEXT_PRIMARY, font_size=theme.FONT_SIZE_BODY,
        size_hint_y=None, height=dp(108), halign="center", valign="middle",
    )
    detail.bind(size=lambda i, v: setattr(i, "text_size", v))
    box.add_widget(detail)

    warning = Label(
        text="This permanently removes the item from your Backpack.",
        color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_SMALL,
        size_hint_y=None, height=dp(34), halign="center", valign="top",
    )
    warning.bind(size=lambda i, v: setattr(i, "text_size", v))
    box.add_widget(warning)

    row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(10))

    def _cancel(_b) -> None:
        popup.dismiss()

    def _confirm(_b) -> None:
        popup.dismiss()
        on_confirm()

    cancel_btn = Button(text="Cancel", background_normal="", background_color=(0, 0, 0, 0),
                        color=theme.TEXT_PRIMARY, bold=True)
    round_bg(cancel_btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
    cancel_btn.bind(on_release=_cancel)
    row.add_widget(cancel_btn)

    confirm_btn = AnimatedButton(text=f"Convert for {net} pts", background_normal="",
                         background_color=(0, 0, 0, 0), color=theme.BG_DEEP, bold=True)
    round_bg(confirm_btn, color=theme.ACCENT_GOLD, radius=dp(theme.RADIUS_SM))
    confirm_btn.bind(on_release=_confirm)
    row.add_widget(confirm_btn)

    box.add_widget(row)

    popup.content = box
    popup.open()
