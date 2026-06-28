"""Builds a short text summary of the app's current data (listings, backpack,
favorites, profile) so the AI assistant can answer questions grounded in
what's actually in the app, instead of only the user's last message."""
from __future__ import annotations

import config
from core.storage import ensure_local_user, load_backpack, load_listings

# So the assistant can actually guide a confused user around the app, not
# just answer questions about marketplace data — kept here (not duplicated
# in the UI) as the one place that knows about every feature.
FEATURES_GUIDE = """
What the user can do in Re-Trade, and where:
- Home screen: tabs for Objects you can trade right now, Services you can offer right now, and Recommended picks. A "Wanna trade?" card shows one ready-made trade if one exists. A category rail at the bottom previews items by category.
- My Items (top nav): their personal inventory of goods/services available to trade, plus level/power/match/loop stats.
- Discover/Search (top nav, or just typing in the top search box): browse and filter all listings; short typed text searches live, longer questions go to this AI assistant instead.
- Favorites (top nav): saved listings, toggled from any item card or item detail page.
- Tapping any item card opens its detail page: photo, description, owner, rating, and action buttons to Propose a Trade, Convert to Points, or Favorite.
- Propose a Trade (from an item detail page): shows everything the user could offer that owner — their Goods first, then Services, then a "pay with Trade Points" option — plus a Multi-trade toggle for 3+ person loop trades, and a Chat button to message the owner directly before committing.
- Convert to Points (on the user's own items): turns an item into Trade Points (minus a small platform fee) instead of waiting for a direct trade match.
- Trades (top nav): every trade the user sent or received, plus discovered multi-trade loops, with delivery/escrow status.
- Points (top nav or the points pill in the top bar): balance, history, and packages to buy more.
- Profile (top nav): bio, skills, rating, and a link to Settings/Notifications.
- Settings (from Profile): account info, AI assistant status, and an About Re-Trade explainer.
- A Back button appears on screens reached from Profile or an item card so the user can always retrace their steps.
"""


def build_context_summary(max_listings: int = 20) -> str:
    listings = load_listings()
    backpack_ids = {b.listing_id for b in load_backpack()}
    my_items = [l for l in listings if l.owner_id == config.LOCAL_USER_ID or l.id in backpack_ids]
    marketplace = [l for l in listings if l not in my_items]
    user = ensure_local_user()

    lines = [FEATURES_GUIDE, "Current Re-Trade app data (for grounding your answers):"]

    lines.append(f"\nThe user's profile: {user.points_balance} points balance.")
    if user.skills:
        lines.append(f"Skills/competences they've listed: {', '.join(user.skills)}.")
    if user.ai_preferences:
        lines.append(f"Their stated preferences for you: {user.ai_preferences}")

    lines.append(f"\nThe user's backpack ({len(my_items)} item(s)/service(s) they're offering):")
    if my_items:
        for l in my_items[:max_listings]:
            lines.append(
                f"- {l.name} ({l.kind.value}, tags: {', '.join(l.tags) or 'none'}): "
                f"{l.description} | wants: {l.wants or 'open to offers'}"
            )
    else:
        lines.append("- (empty — they have nothing to trade yet)")

    lines.append(f"\nMarketplace listings from other traders ({len(marketplace)} total, showing up to {max_listings}):")
    for l in marketplace[:max_listings]:
        lines.append(
            f"- [{l.id}] {l.name} ({l.kind.value}, category: {l.category}, tags: {', '.join(l.tags) or 'none'}): "
            f"{l.description} | wants: {l.wants or 'open to offers'}"
        )

    lines.append(
        "\nIf nothing in the user's backpack matches what they're asking about, don't just say no — "
        "tell them what kind of item or skill would unlock a trade for it instead."
    )
    return "\n".join(lines)
