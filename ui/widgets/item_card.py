from pathlib import Path

from kivy.animation import Animation
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, ObjectProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout

import config
import ui.styles.theme as theme
from core.models import category_label
from ui.widgets.rating_stars import RatingStars  # noqa: F401 — registers <RatingStars>
from ui.widgets.rounded_image import RoundedImageArea  # noqa: F401 — registers <RoundedImageArea>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

_HOVER_GLOW_IDLE = 0.0
_HOVER_GLOW_ACTIVE = 0.45


class ItemCard(ButtonBehavior, BoxLayout):
    """Collectible-style item card — used across Backpack, Discover, Home.
    Single primary CTA; match glow only when a live trade exists. The whole
    card is tappable (opens item detail), so clicking the name or
    description works too, not just the photo and the CTA button —
    ButtonBehavior only fires when no child (photo, CTA button) has already
    consumed the touch, so those keep their own distinct actions."""

    listing          = ObjectProperty(None)
    name             = StringProperty("")
    description      = StringProperty("")
    photo_source     = StringProperty("")
    kind_label       = StringProperty("")
    category_text    = StringProperty("")
    condition_text   = StringProperty("")
    tags_label       = StringProperty("")
    wants_text       = StringProperty("")
    is_favorite      = BooleanProperty(False)
    rating_avg       = NumericProperty(0.0)
    rating_count     = NumericProperty(0)
    value_points     = NumericProperty(0)

    # Match / eligibility
    eligibility_text  = StringProperty("")
    eligibility_color = ObjectProperty(theme.ACCENT_GREEN)
    is_matched        = BooleanProperty(False)
    match_count_text  = StringProperty("")

    # Single CTA label — set contextually in set_listing()
    cta_text = StringProperty("Preview")

    # Category accent — drives card frame color, pill tint, top highlight
    cat_color = ListProperty(list(theme.CATEGORY_COLORS["misc"]))

    # Goods = orange, Services = light blue
    kind_color = ListProperty(list(theme.TYPE_GOODS))

    # Card state chip — MATCH FOUND / IN TRADE / READY / LOOP KEY / ""
    card_state       = StringProperty("")
    card_state_text  = StringProperty("")
    card_state_color = ListProperty(list(theme.TEXT_DISABLED))

    # Hover glow — repurposes the existing category-aura layer (item_card.kv
    # Layer 4) as an animated value instead of a hardcoded alpha. Only set
    # hover_enabled=True on bounded-count grids — binding Window.mouse_pos
    # on every card in an unbounded 200+ result grid would be a real
    # per-frame cost for no real benefit there.
    cat_glow_alpha = NumericProperty(_HOVER_GLOW_IDLE)
    hover_enabled  = BooleanProperty(False)
    _hovered       = False

    def on_hover_enabled(self, _inst, enabled: bool) -> None:
        if enabled:
            Window.bind(mouse_pos=self._on_mouse_pos)
        else:
            Window.unbind(mouse_pos=self._on_mouse_pos)
            self._hovered = False
            self.cat_glow_alpha = _HOVER_GLOW_IDLE

    def _on_mouse_pos(self, _window, pos) -> None:
        if not self.get_root_window():
            return
        inside = self.collide_point(*self.to_widget(*pos))
        if inside and not self._hovered:
            self._hovered = True
            Animation.cancel_all(self, "cat_glow_alpha")
            Animation(cat_glow_alpha=_HOVER_GLOW_ACTIVE, d=0.14, t="out_cubic").start(self)
        elif not inside and self._hovered:
            self._hovered = False
            Animation.cancel_all(self, "cat_glow_alpha")
            Animation(cat_glow_alpha=_HOVER_GLOW_IDLE, d=0.20, t="out_cubic").start(self)

    def _press_pulse(self) -> None:
        """Quick opacity dip + recovery on tap — a lighter-weight stand-in
        for a true press-scale transform (which would need to wrap both
        this card's own canvas AND every child widget's separate canvas in
        a PushMatrix/Scale, risking subtle clipping bugs with the rounded
        image stencil added for Phase 2b). Same idiom as AnimatedButton."""
        Animation.cancel_all(self, "opacity")
        (
            Animation(opacity=0.85, d=0.06, t="out_quad") +
            Animation(opacity=1.0, d=0.14, t="out_back")
        ).start(self)

    def set_listing(self, listing, eligibility=None) -> None:
        from core.models import ListingStatus
        from core.points import value_for
        from ui.utils.photo_urls import resolve_photo

        self.listing      = listing
        self.name         = listing.name
        self.description  = listing.description
        self.photo_source = resolve_photo(listing.photo_path or "", listing.name, listing.category)
        self.kind_label   = (listing.kind.value.upper()
                             if hasattr(listing.kind, "value") else str(listing.kind).upper())
        self.kind_color   = list(theme.kind_color(listing.kind))
        self.category_text = category_label(listing.category)
        condition = (listing.condition.value
                     if hasattr(listing.condition, "value") else str(listing.condition))
        self.condition_text = condition.replace("_", " ").title()
        self.tags_label   = "  ".join(f"#{t}" for t in listing.tags)
        self.wants_text   = listing.wants.strip()
        self.is_favorite  = listing.favorite
        self.rating_avg   = listing.rating_avg
        self.rating_count = listing.rating_count
        self.value_points = value_for(listing)

        # Category accent color
        self.cat_color = list(theme.category_color(listing.category))

        if eligibility is not None and eligibility.can_trade_now:
            self.eligibility_text  = eligibility.badge_text
            self.eligibility_color = (theme.ACCENT_GREEN
                                      if eligibility.direct_offers else theme.ACCENT_GOLD)
            self.is_matched       = True
            count = len(eligibility.direct_offers)
            self.match_count_text = f"{count} match{'es' if count != 1 else ''}"
            self.cta_text         = "View Trade"
            self.card_state       = "match_found"
            self.card_state_text  = "MATCH FOUND"
            self.card_state_color = list(theme.ACCENT_CYAN)
        else:
            self.eligibility_text = ""
            self.is_matched       = False
            self.match_count_text = ""
            is_own = listing.owner_id == config.LOCAL_USER_ID
            self.cta_text = "Find Matches" if is_own else "View Trade"
            # State chip based on listing status
            status_val = listing.status.value if hasattr(listing.status, "value") else ""
            if status_val not in ("available", ""):
                self.card_state      = "in_trade"
                self.card_state_text = "IN TRADE"
                self.card_state_color = list(theme.ACCENT_VIOLET)
            elif is_own:
                self.card_state      = "ready"
                self.card_state_text = "READY"
                self.card_state_color = list(theme.ACCENT_GREEN)
            else:
                self.card_state      = ""
                self.card_state_text = ""
                self.card_state_color = list(theme.TEXT_DISABLED)

        # Fade in once, the first time this card gets real content — grids
        # that clear_widgets()+rebuild on every refresh would otherwise pop
        # every card in instantly, which reads as a flicker on each refresh.
        if not getattr(self, "_faded_in", False):
            self._faded_in = True
            self.opacity = 0
            Animation(opacity=1, d=0.18, t="out_quad").start(self)

    # ── Actions ──────────────────────────────────────────────────────────────

    def on_press_primary(self) -> None:
        self._press_pulse()
        if self.is_matched:
            self.on_press_propose()
        else:
            self.on_press_card()

    def on_press_card(self) -> None:
        self._press_pulse()
        from kivy.app import App
        App.get_running_app().open_item_detail(self.listing)

    def on_press_favorite(self) -> None:
        from kivy.app import App
        App.get_running_app().toggle_favorite(self.listing)
        self.is_favorite = not self.is_favorite

    def on_press_propose(self) -> None:
        from ui.widgets.trade_proposal_popup import open_trade_proposal
        open_trade_proposal(self.listing)
