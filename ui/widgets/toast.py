"""Transient toast notifications, added straight to the OS window so any
screen or popup can call show_toast() without needing a layout reference."""
from __future__ import annotations

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.uix.label import Label

import ui.styles.theme as theme

_active: list[Label] = []

_KIND_COLORS = {
    "info": theme.ACCENT_CYAN,
    "success": theme.ACCENT_GREEN,
    "error": theme.ACCENT_RED,
}


_SOUND_FOR_KIND = {"success": "success", "error": "error", "info": "notification"}


def show_toast(text: str, kind: str = "info", duration: float = 2.5) -> None:
    accent = _KIND_COLORS.get(kind, theme.ACCENT_CYAN)

    from ui import sound
    sound.play(_SOUND_FOR_KIND.get(kind, "notification"))

    label = Label(text=text, color=theme.TEXT_PRIMARY, bold=True, size_hint=(None, None), padding=(16, 12))
    label.texture_update()
    label.size = (label.texture_size[0] + 32, label.texture_size[1] + 24)
    target_y = 24 + 56 * len(_active)
    # Start off-screen (below) then slide up
    label.pos = (Window.width / 2 - label.width / 2, target_y - 20)
    label.opacity = 0

    with label.canvas.before:
        Color(*theme.BG_PANEL_ELEVATED)
        bg = RoundedRectangle(pos=label.pos, size=label.size, radius=[10])
        Color(*accent)
        border = Line(rounded_rectangle=(label.x, label.y, label.width, label.height, 10), width=1.2)

    def _sync(*_args) -> None:
        bg.pos = label.pos
        bg.size = label.size
        border.rounded_rectangle = (label.x, label.y, label.width, label.height, 10)

    label.bind(pos=_sync, size=_sync)

    Window.add_widget(label)
    _active.append(label)

    # Entrance: slide up + fade in
    Animation(y=target_y, opacity=1, d=0.18, t="out_cubic").start(label)

    def _dismiss(*_args) -> None:
        # Fade out then remove
        def _remove(*_) -> None:
            if label in _active:
                _active.remove(label)
            if label.parent:
                label.parent.remove_widget(label)
        Animation(opacity=0, y=target_y + 8, d=0.14, t="in_cubic").start(label)
        Clock.schedule_once(_remove, 0.15)

    Clock.schedule_once(_dismiss, duration)
