"""Generic confirm-before-it-happens popup for irreversible actions —
canceling a trade, and anywhere else that shouldn't fire on a single
careless click. Same tinted rounded-card look as convert_points_popup /
delivery_choice_popup, parameterized so it isn't one-off per action."""
from kivy.animation import Animation
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup

import ui.styles.theme as theme
from ui.widgets.animated_button import AnimatedButton
from ui.utils.rounding import round_bg


def open_confirm(title: str, message: str, confirm_text: str, on_confirm, accent=None) -> None:
    accent = accent if accent is not None else theme.ACCENT_RED
    box = BoxLayout(orientation="vertical", spacing=dp(14), padding=dp(20), size_hint=(None, None),
                     size=(dp(380), dp(220)), opacity=0)

    def _redraw(inst, _v=None):
        inst.canvas.before.clear()
        with inst.canvas.before:
            Color(*theme.BG_PANEL_ELEVATED)
            RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(theme.RADIUS_LG)])
            Color(accent[0], accent[1], accent[2], 0.4)
            Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(theme.RADIUS_LG)), width=1.3)

    box.bind(pos=_redraw, size=_redraw)

    popup = Popup(title="", separator_height=0, size_hint=(None, None), size=box.size,
                  auto_dismiss=False, background="", background_color=(0, 0, 0, 0))

    header = Label(text=title, bold=True, color=accent, font_size=theme.FONT_SIZE_TITLE,
                   size_hint_y=None, height=dp(28))
    box.add_widget(header)

    body = Label(text=message, color=theme.TEXT_PRIMARY, font_size=theme.FONT_SIZE_BODY,
                 halign="center", valign="middle", size_hint_y=1)
    body.bind(size=lambda i, v: setattr(i, "text_size", v))
    box.add_widget(body)

    row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(10))

    def _cancel(_b) -> None:
        popup.dismiss()

    def _confirm(_b) -> None:
        popup.dismiss()
        on_confirm()

    back_btn = Button(text="Never mind", background_normal="", background_color=(0, 0, 0, 0),
                       color=theme.TEXT_PRIMARY, bold=True)
    round_bg(back_btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
    back_btn.bind(on_release=_cancel)
    row.add_widget(back_btn)

    confirm_btn = AnimatedButton(text=confirm_text, background_normal="", background_color=(0, 0, 0, 0),
                                  color=theme.BG_DEEP if accent != theme.ACCENT_RED else (1, 1, 1, 1), bold=True)
    round_bg(confirm_btn, color=accent, radius=dp(theme.RADIUS_SM))
    confirm_btn.bind(on_release=_confirm)
    row.add_widget(confirm_btn)

    box.add_widget(row)
    popup.content = box
    popup.open()

    # Quick fade-in instead of appearing instantly — gives the moment of
    # pausing-before-an-irreversible-action a bit of weight.
    Animation(opacity=1, d=0.16, t="out_cubic").start(box)
