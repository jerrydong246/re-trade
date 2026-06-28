"""
Cutscene-quality overlay animations for key trade moments.

Three sequences, each triggered as a ModalView that plays then dismisses:

  play_trade_complete(gave_name, gave_img, received_name, received_img)
  play_add_to_backpack(item_name, item_img)
  play_loop_complete(item_names)

Public helpers (fire-and-forget):
  show_trade_complete(...)
  show_add_to_backpack(...)
  show_loop_complete(...)
"""

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.image import AsyncImage
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget

import ui.styles.theme as theme


# ── Canvas helpers ───────────────────────────────────────────────────────────

def _draw_glass(w: Widget) -> None:
    """(Re)draw glass-card background on w.canvas.before."""
    w.canvas.before.clear()
    with w.canvas.before:
        Color(*theme.BG_PANEL)
        RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(theme.RADIUS_XL)])
        Color(*theme.BORDER_SOFT)
        Line(
            rounded_rectangle=(w.x, w.y, w.width, w.height, dp(theme.RADIUS_XL)),
            width=0.8,
        )


def _bind_glass(w: Widget) -> Widget:
    w.bind(pos=lambda i, _v: _draw_glass(i), size=lambda i, _v: _draw_glass(i))
    return w


def _draw_mini_card_bg(w: Widget, cat_color=None) -> None:
    if cat_color is None:
        cat_color = theme.CATEGORY_COLORS["misc"]
    w.canvas.before.clear()
    with w.canvas.before:
        # Shadow
        Color(0, 0, 0, 0.28)
        RoundedRectangle(pos=(w.x, w.y - dp(5)), size=w.size, radius=[dp(theme.RADIUS_LG)])
        # Surface
        Color(*theme.BG_PANEL)
        RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(theme.RADIUS_LG)])
        # Glass sheen on upper half
        Color(1, 1, 1, 0.03)
        RoundedRectangle(
            pos=(w.x, w.center_y), size=(w.width, w.height * 0.5),
            radius=[dp(theme.RADIUS_LG), dp(theme.RADIUS_LG), 0, 0],
        )
        # Category border
        Color(cat_color[0], cat_color[1], cat_color[2], 0.32)
        Line(
            rounded_rectangle=(w.x, w.y, w.width, w.height, dp(theme.RADIUS_LG)),
            width=0.9,
        )
        # Top highlight bar in category color
        Color(cat_color[0], cat_color[1], cat_color[2], 0.20)
        RoundedRectangle(
            pos=(w.x + dp(4), w.y + w.height - dp(2.5)),
            size=(w.width - dp(8), dp(2.5)),
            radius=[dp(theme.RADIUS_LG), dp(theme.RADIUS_LG), 0, 0],
        )


# ── Mini card widget (shared across animation types) ────────────────────────

class _MiniCard(FloatLayout):
    """Simplified collectible card for use inside animation overlays."""

    def __init__(self, role: str, name: str, img_url: str = "",
                 role_color=None, category: str = "misc", **kwargs):
        super().__init__(**kwargs)
        if role_color is None:
            role_color = theme.TEXT_SECONDARY

        cat_color = theme.category_color(category)

        def _redraw(inst, _v=None):
            _draw_mini_card_bg(inst, cat_color)

        self.bind(pos=_redraw, size=_redraw)

        # Role chip
        role_lbl = Label(
            text=role.upper(), color=role_color, bold=True,
            font_size="10sp",
            size_hint=(1, None), height=dp(18),
            pos_hint={"x": 0, "top": 1},
            halign="center", valign="middle",
        )
        role_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(role_lbl)

        # Image or placeholder
        if img_url:
            img_widget = AsyncImage(
                source=img_url,
                size_hint=(1, None), height=dp(140),
                pos_hint={"x": 0, "top": 0.88},
                allow_stretch=True, keep_ratio=True,
            )
        else:
            img_widget = Label(
                text="No Photo", color=theme.BG_PANEL,
                font_size="48sp",
                size_hint=(1, None), height=dp(140),
                pos_hint={"x": 0, "top": 0.88},
                halign="center",
            )
        self.add_widget(img_widget)

        # Name
        name_short = name if len(name) <= 22 else name[:20] + "..."
        name_lbl = Label(
            text=name_short, color=theme.TEXT_PRIMARY, bold=True,
            font_size=theme.FONT_SIZE_SMALL,
            size_hint=(1, None), height=dp(36),
            pos_hint={"x": 0, "y": 0},
            halign="center", valign="middle",
        )
        name_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(name_lbl)


# ── Main overlay ─────────────────────────────────────────────────────────────

class TradeAnimationOverlay(ModalView):
    """Full-screen cinematic overlay. Call play_* then the overlay manages itself."""

    def __init__(self, on_done=None, **kwargs):
        super().__init__(
            background_color=(0.016, 0.020, 0.035, 0.92),
            auto_dismiss=False,
            **kwargs
        )
        self._clocks: list = []
        self._on_done = on_done

    # ── Lifecycle ────────────────────────────────────────────────────────────

    def dismiss(self, *args, **kwargs):
        for ev in self._clocks:
            ev.cancel()
        self._clocks.clear()
        super().dismiss(*args, **kwargs)
        if self._on_done:
            self._on_done()

    def _after(self, delay: float, fn) -> None:
        ev = Clock.schedule_once(fn, delay)
        self._clocks.append(ev)

    # ── Layout helpers ───────────────────────────────────────────────────────

    def _panel(self, height: float) -> BoxLayout:
        """Centered glass card that holds animation content."""
        p = BoxLayout(
            orientation="vertical",
            size_hint=(0.88, None),
            height=dp(height),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            padding=[dp(28), dp(22), dp(28), dp(22)],
            spacing=dp(14),
            opacity=0,
        )
        _bind_glass(p)
        return p

    def _title_lbl(self, text: str, color=None) -> Label:
        if color is None:
            color = theme.ACCENT_GREEN
        lbl = Label(
            text=text, bold=True, color=color, font_size="20sp",
            size_hint_y=None, height=dp(34),
            halign="center", valign="middle",
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        return lbl

    def _body_lbl(self, text: str, color=None, opacity: float = 0) -> Label:
        if color is None:
            color = theme.TEXT_SECONDARY
        lbl = Label(
            text=text, color=color, font_size=theme.FONT_SIZE_BODY,
            size_hint_y=None, height=dp(26),
            halign="center", valign="middle", opacity=opacity,
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        return lbl

    def _action_btn(self, text: str = "Continue") -> Button:
        btn = Button(
            text=text,
            background_normal="", background_color=(0, 0, 0, 0),
            color=theme.BG_DEEP, bold=True, font_size=theme.FONT_SIZE_BODY,
            size_hint_y=None, height=dp(44), opacity=0,
        )

        def _redraw_btn(inst, _v=None):
            inst.canvas.before.clear()
            with inst.canvas.before:
                Color(*theme.ACCENT_CYAN)
                RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(theme.RADIUS_MD)])

        btn.bind(pos=_redraw_btn, size=_redraw_btn)
        btn.bind(on_release=lambda *_: self.dismiss())
        return btn

    # ════════════════════════════════════════════════════════════════════════
    # Animation 1 — Trade Complete (direct swap)
    # ════════════════════════════════════════════════════════════════════════

    def play_trade_complete(self,
                            gave_name: str = "Item",
                            gave_img: str = "",
                            received_name: str = "Item",
                            received_img: str = "",
                            gave_category: str = "misc",
                            received_category: str = "misc") -> None:
        self.clear_widgets()

        panel = self._panel(510)

        # Title
        panel.add_widget(self._title_lbl("Trade Complete", theme.ACCENT_GREEN))

        # Two cards row — FloatLayout so we can animate card.x freely
        row = FloatLayout(size_hint_y=None, height=dp(290))

        gave_card = _MiniCard(
            "You give", gave_name, gave_img, theme.TEXT_SECONDARY,
            category=gave_category,
            size_hint=(0.44, 1.0),
            pos_hint={"x": 0.02, "y": 0},
            opacity=0,
        )
        arrow_lbl = Label(
            text="<->", color=list(theme.ACCENT_CYAN),
            font_size="22sp",
            size_hint=(None, None), size=(dp(36), dp(36)),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            opacity=0,
        )
        got_card = _MiniCard(
            "You get", received_name, received_img, theme.ACCENT_CYAN,
            category=received_category,
            size_hint=(0.44, 1.0),
            pos_hint={"x": 0.54, "y": 0},
            opacity=0,
        )

        row.add_widget(gave_card)
        row.add_widget(arrow_lbl)
        row.add_widget(got_card)
        panel.add_widget(row)

        # Success line
        success_lbl = self._body_lbl(
            f'"{received_name}" is now in your Backpack.',
            color=theme.ACCENT_GREEN,
        )
        panel.add_widget(success_lbl)

        btn = self._action_btn("Done")
        panel.add_widget(btn)

        self.add_widget(panel)
        self.open()

        # ── Sequence ──────────────────────────────────────────────────────
        # 0.15s  panel slides in
        self._after(0.15, lambda dt: Animation(opacity=1, d=0.45, t="out_cubic").start(panel))

        # 0.55s  left card fades in from left
        self._after(0.55, lambda dt: Animation(opacity=1, d=0.40, t="out_cubic").start(gave_card))

        # 0.82s  right card + arrow fade in
        self._after(0.82, lambda dt: (
            Animation(opacity=1, d=0.36, t="out_cubic").start(got_card),
            Animation(opacity=1, d=0.28).start(arrow_lbl),
        ))

        # 1.45s  swap nudge — captures real pixel x after layout settles
        self._after(1.45, lambda dt: self._run_swap(gave_card, got_card, row))

        # 2.05s  success line
        self._after(2.05, lambda dt: Animation(opacity=1, d=0.40).start(success_lbl))

        # 2.45s  button
        self._after(2.45, lambda dt: Animation(opacity=1, d=0.35).start(btn))

    def _run_swap(self, gave: Widget, got: Widget, row: Widget) -> None:
        """Nudge cards toward center then spring back — swap feel."""
        gx, ggx = gave.x, got.x
        dx = dp(18)
        (
            Animation(x=gx + dx, d=0.22, t="in_out_cubic") +
            Animation(x=gx - dp(4), d=0.12, t="out_cubic") +
            Animation(x=gx, d=0.10, t="in_out_cubic")
        ).start(gave)
        (
            Animation(x=ggx - dx, d=0.22, t="in_out_cubic") +
            Animation(x=ggx + dp(4), d=0.12, t="out_cubic") +
            Animation(x=ggx, d=0.10, t="in_out_cubic")
        ).start(got)

    # ════════════════════════════════════════════════════════════════════════
    # Animation 2 — Add to Backpack
    # ════════════════════════════════════════════════════════════════════════

    def play_add_to_backpack(self,
                              item_name: str = "Item",
                              item_img: str = "") -> None:
        self.clear_widgets()

        panel = self._panel(440)
        panel.add_widget(self._title_lbl("Added to Backpack", theme.ACCENT_CYAN))

        # Item image, large
        img_container = BoxLayout(size_hint_y=None, height=dp(210))
        if item_img:
            img_w = AsyncImage(
                source=item_img,
                allow_stretch=True, keep_ratio=True,
                opacity=0,
            )
        else:
            img_w = Label(
                text="No Photo", color=theme.BG_PANEL_LIGHT,
                font_size="20sp", halign="center", opacity=0,
            )
        img_container.add_widget(img_w)
        panel.add_widget(img_container)

        # Item name
        name_lbl = Label(
            text=item_name, color=theme.TEXT_PRIMARY, bold=True,
            font_size=theme.FONT_SIZE_SUBTITLE,
            size_hint_y=None, height=dp(32),
            halign="center", valign="middle", opacity=0,
        )
        name_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        panel.add_widget(name_lbl)

        # Backpack label
        bp_lbl = self._body_lbl("Ready to trade with others.")
        panel.add_widget(bp_lbl)

        btn = self._action_btn("Open Backpack")
        panel.add_widget(btn)

        self.add_widget(panel)
        self.open()

        # ── Sequence ──────────────────────────────────────────────────────
        self._after(0.15, lambda dt: Animation(opacity=1, d=0.40, t="out_cubic").start(panel))
        self._after(0.50, lambda dt: Animation(opacity=1, d=0.40, t="out_cubic").start(img_w))
        # Pulse the image: scale via opacity flash
        self._after(0.70, lambda dt: (
            Animation(opacity=0.75, d=0.12, t="in_out_cubic") +
            Animation(opacity=1.0, d=0.18, t="out_cubic")
        ).start(img_w))
        self._after(0.95, lambda dt: Animation(opacity=1, d=0.35).start(name_lbl))
        self._after(1.20, lambda dt: Animation(opacity=1, d=0.30).start(bp_lbl))
        self._after(1.55, lambda dt: Animation(opacity=1, d=0.35).start(btn))

    # ════════════════════════════════════════════════════════════════════════
    # Animation — Points Converted (count-up)
    # ════════════════════════════════════════════════════════════════════════

    def play_points_converted(self, item_name: str = "Item", item_img: str = "",
                              net_points: int = 0) -> None:
        self.clear_widgets()

        panel = self._panel(420)
        panel.add_widget(self._title_lbl("Converted to Points", theme.ACCENT_GOLD))

        img_container = BoxLayout(size_hint_y=None, height=dp(160))
        if item_img:
            img_w = AsyncImage(source=item_img, allow_stretch=True, keep_ratio=True, opacity=0)
        else:
            img_w = Label(text="No Photo", color=theme.BG_PANEL_LIGHT, font_size="14sp",
                          halign="center", opacity=0)
        img_container.add_widget(img_w)
        panel.add_widget(img_container)

        name_lbl = Label(
            text=item_name, color=theme.TEXT_SECONDARY, font_size=theme.FONT_SIZE_BODY,
            size_hint_y=None, height=dp(24), halign="center", valign="middle", opacity=0,
        )
        name_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        panel.add_widget(name_lbl)

        count_lbl = Label(
            text="+0 pts", bold=True, color=theme.ACCENT_GOLD, font_size="30sp",
            size_hint_y=None, height=dp(44), halign="center", valign="middle", opacity=0,
        )
        panel.add_widget(count_lbl)

        btn = self._action_btn("Nice")
        panel.add_widget(btn)

        self.add_widget(panel)
        self.open()

        self._after(0.15, lambda dt: Animation(opacity=1, d=0.40, t="out_cubic").start(panel))
        self._after(0.45, lambda dt: Animation(opacity=1, d=0.35, t="out_cubic").start(img_w))
        self._after(0.55, lambda dt: Animation(opacity=1, d=0.30).start(name_lbl))
        self._after(0.65, lambda dt: Animation(opacity=1, d=0.20).start(count_lbl))

        # Count up from 0 to net_points over ~0.6s using small Clock ticks.
        steps = max(1, min(24, net_points))
        step_delay = 0.6 / steps if steps else 0
        for i in range(1, steps + 1):
            value = round(net_points * i / steps)

            def _tick(dt, v=value):
                count_lbl.text = f"+{v} pts"

            self._after(0.65 + i * step_delay, _tick)

        self._after(0.65 + steps * step_delay + 0.10, lambda dt: setattr(count_lbl, "text", f"+{net_points} pts"))
        self._after(0.65 + steps * step_delay + 0.30, lambda dt: Animation(opacity=1, d=0.35).start(btn))

    # ════════════════════════════════════════════════════════════════════════
    # Animation 3 — Trade Loop Complete (sequential node lighting)
    # ════════════════════════════════════════════════════════════════════════

    def play_loop_complete(self, item_names: list[str] | None = None) -> None:
        if not item_names:
            item_names = ["Your Item", "Their Item", "Third Item"]

        n = min(len(item_names), 6)
        names = item_names[:n]
        panel_h = 420 + max(0, n - 3) * 16
        self.clear_widgets()

        panel = self._panel(panel_h)
        panel.add_widget(self._title_lbl("Loop Completed", theme.ACCENT_VIOLET))

        sub = self._body_lbl(f"{n}-way trade — everyone gets what they wanted.")
        panel.add_widget(sub)

        # ── Node chain row ─────────────────────────────────────────────────
        # Use a horizontal BoxLayout for the chain: [Node] → [Node] → ... ↩
        chain = BoxLayout(
            orientation="horizontal",
            size_hint_y=None, height=dp(96),
            spacing=0,
        )
        node_labels: list[Label] = []
        arrow_labels: list[Label] = []

        _dim = list(theme.TEXT_DISABLED)
        _cyan = list(theme.ACCENT_CYAN)

        for i, name in enumerate(names):
            short = name if len(name) <= 13 else name[:11] + "..."

            node_box = BoxLayout(orientation="vertical", spacing=dp(4))

            # Circle indicator
            dot = Widget(size_hint_y=None, height=dp(28))

            def _draw_dot(inst, _v=None, active=False):
                inst.canvas.clear()
                cx = inst.center_x
                cy = inst.center_y
                r = dp(10)
                with inst.canvas:
                    Color(*(list(theme.ACCENT_CYAN) if active else _dim))
                    Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))

            dot.bind(
                pos=lambda i, v: _draw_dot(i),
                size=lambda i, v: _draw_dot(i),
            )
            _draw_dot(dot)
            node_box.add_widget(dot)

            node_lbl = Label(
                text=short, color=_dim[:], bold=True,
                font_size="10sp",
                size_hint_y=None, height=dp(34),
                halign="center", valign="top",
            )
            node_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
            node_box.add_widget(node_lbl)
            node_labels.append(node_lbl)
            node_box._dot = dot          # keep reference for animation
            node_labels[-1]._dot = dot

            chain.add_widget(node_box)

            if i < n - 1:
                arr = Label(
                    text="->", color=_dim[:],
                    font_size="13sp",
                    size_hint=(None, None),
                    size=(dp(20), dp(96)),
                )
                chain.add_widget(arr)
                arrow_labels.append(arr)

        # Close-loop arrow
        loop_close = Label(
            text=" (loop)", color=_dim[:],
            font_size="13sp",
            size_hint=(None, None),
            size=(dp(24), dp(96)),
        )
        chain.add_widget(loop_close)

        panel.add_widget(chain)

        # ── Progress bar ───────────────────────────────────────────────────
        prog_bar = BoxLayout(size_hint_y=None, height=dp(4))

        def _draw_bar(inst, progress=0.0):
            inst.canvas.before.clear()
            with inst.canvas.before:
                Color(*theme.BG_PANEL_LIGHT)
                RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(2)])
                if progress > 0:
                    Color(*theme.ACCENT_CYAN)
                    RoundedRectangle(
                        pos=inst.pos,
                        size=(inst.width * progress, inst.height),
                        radius=[dp(2)],
                    )

        prog_bar.bind(
            pos=lambda i, _v: _draw_bar(i, getattr(i, "_prog", 0)),
            size=lambda i, _v: _draw_bar(i, getattr(i, "_prog", 0)),
        )
        prog_bar._prog = 0.0
        panel.add_widget(prog_bar)

        # ── Success + button ───────────────────────────────────────────────
        success_lbl = self._body_lbl(
            "Everyone got something they wanted.",
            color=theme.ACCENT_GREEN,
        )
        panel.add_widget(success_lbl)

        btn = self._action_btn("View Trades")
        panel.add_widget(btn)

        self.add_widget(panel)
        self.open()

        # ── Sequence ──────────────────────────────────────────────────────
        self._after(0.15, lambda dt: Animation(opacity=1, d=0.40, t="out_cubic").start(panel))
        self._after(0.55, lambda dt: Animation(opacity=1, d=0.30).start(sub))

        # Build interleaved list: node0, arrow0, node1, arrow1, ..., nodeN
        elements: list = []
        for i in range(n):
            elements.append(("node", node_labels[i]))
            if i < len(arrow_labels):
                elements.append(("arrow", arrow_labels[i]))

        step = 0.30
        base = 0.80
        total_steps = len(elements)

        for idx, (kind, elem) in enumerate(elements):
            progress = (idx + 1) / total_steps
            delay = base + idx * step
            if kind == "node":
                dot = elem._dot

                def _activate_node(dt, lbl=elem, d=dot, p=progress):
                    lbl.color = _cyan[:]
                    d.canvas.clear()
                    cx = d.center_x
                    cy = d.center_y
                    r = dp(10)
                    with d.canvas:
                        Color(*theme.ACCENT_CYAN)
                        Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
                    prog_bar._prog = p
                    _draw_bar(prog_bar, p)

                self._after(delay, _activate_node)
            else:
                self._after(delay, lambda dt, e=elem: setattr(e, "color", _cyan[:]))

        # Close the loop
        loop_delay = base + total_steps * step
        self._after(loop_delay, lambda dt: setattr(loop_close, "color", list(theme.ACCENT_VIOLET)))

        # All nodes turn green — victory
        win_delay = loop_delay + 0.35
        def _victory(dt):
            _green = list(theme.ACCENT_GREEN)
            for lbl in node_labels:
                Animation(color=_green, d=0.25).start(lbl)
            prog_bar._prog = 1.0
            _draw_bar(prog_bar, 1.0)

        self._after(win_delay, _victory)
        self._after(win_delay + 0.15, lambda dt: Animation(opacity=1, d=0.40).start(success_lbl))
        self._after(win_delay + 0.55, lambda dt: Animation(opacity=1, d=0.35).start(btn))


# ── Fire-and-forget public API ───────────────────────────────────────────────

def show_trade_complete(gave_name: str, gave_img: str,
                         received_name: str, received_img: str,
                         gave_category: str = "misc",
                         received_category: str = "misc",
                         on_done=None) -> TradeAnimationOverlay:
    from ui import sound
    sound.play("trade_complete")
    ov = TradeAnimationOverlay(on_done=on_done)
    ov.play_trade_complete(gave_name, gave_img, received_name, received_img,
                           gave_category, received_category)
    return ov


def show_add_to_backpack(item_name: str, item_img: str = "",
                          on_done=None) -> TradeAnimationOverlay:
    from ui import sound
    sound.play("success")
    ov = TradeAnimationOverlay(on_done=on_done)
    ov.play_add_to_backpack(item_name, item_img)
    return ov


def show_loop_complete(item_names: list[str],
                        on_done=None) -> TradeAnimationOverlay:
    from ui import sound
    sound.play("trade_complete")
    ov = TradeAnimationOverlay(on_done=on_done)
    ov.play_loop_complete(item_names)
    return ov


def show_points_converted(item_name: str, item_img: str = "", net_points: int = 0,
                           on_done=None) -> TradeAnimationOverlay:
    from ui import sound
    sound.play("success")
    ov = TradeAnimationOverlay(on_done=on_done)
    ov.play_points_converted(item_name, item_img, net_points)
    return ov
