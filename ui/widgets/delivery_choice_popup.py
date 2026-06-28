"""Asked once a trade is accepted: pay a points fee and have Re-Trade
arrange pickup, or hand the item to the hub yourself for free. Either way
the same fake hub address gets assigned (see core/escrow.assign_hub).
This doubles as the trade's confirm-before-it's-final step, so it gets the
same game-like tinted-border treatment as the convert-to-points popup —
cyan here, since that's this app's established "trade" accent color."""
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup

import config
import ui.styles.theme as theme
from ui.utils.rounding import round_bg


def open_delivery_choice(on_choice) -> None:
    box = BoxLayout(orientation="vertical", spacing=12, padding=16)

    def _redraw(inst, _v=None):
        inst.canvas.before.clear()
        with inst.canvas.before:
            Color(*theme.BG_PANEL_ELEVATED)
            RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(theme.RADIUS_LG)])
            Color(*theme.ACCENT_CYAN[:3], 0.35)
            Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(theme.RADIUS_LG)), width=1.2)

    box.bind(pos=_redraw, size=_redraw)
    popup = Popup(title="", separator_height=0, size_hint=(None, None), size=(380, 240),
                  auto_dismiss=False, background="", background_color=(0, 0, 0, 0))

    header = Label(text="How will you get your item to the hub?", bold=True, color=theme.TEXT_PRIMARY,
                   font_size=theme.FONT_SIZE_BODY, size_hint_y=None, height=dp(24))
    box.add_widget(header)

    box.add_widget(Label(
        text=f"Deliver it for a {config.DELIVERY_FEE_POINTS}-point fee and we arrange pickup,\n"
             "or hand it over yourself at the hub for free.",
        color=theme.TEXT_SECONDARY, size_hint_y=None, height=60,
    ))

    def pick(method: str) -> None:
        popup.dismiss()
        on_choice(method)

    deliver_btn = Button(text=f"Deliver for {config.DELIVERY_FEE_POINTS} pts", size_hint_y=None, height=46,
                          background_normal="", background_color=(0, 0, 0, 0), color=theme.BG_DEEP, bold=True)
    round_bg(deliver_btn, color=theme.ACCENT_CYAN, radius=dp(theme.RADIUS_SM))
    deliver_btn.bind(on_release=lambda _b: pick("deliver"))
    box.add_widget(deliver_btn)

    handoff_btn = Button(text="Hand off myself (free)", size_hint_y=None, height=46,
                          background_normal="", background_color=(0, 0, 0, 0), color=theme.TEXT_PRIMARY)
    round_bg(handoff_btn, color=theme.BG_PANEL_LIGHT, radius=dp(theme.RADIUS_SM))
    handoff_btn.bind(on_release=lambda _b: pick("handoff"))
    box.add_widget(handoff_btn)

    popup.content = box
    popup.open()
