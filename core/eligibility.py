"""Per-listing trade eligibility for the browsing experience: while looking at
the marketplace, surface what you could give from your own backpack to get
each item — directly, or via a multi-party trade loop — right there on the
card/detail page, instead of only finding out after starting a manual trade
proposal."""
from __future__ import annotations

from dataclasses import dataclass, field

from core.models import Listing
from core.trade_cycles import TradeLoop, find_loops_from


@dataclass
class ListingEligibility:
    listing: Listing
    direct_offers: list[Listing] = field(default_factory=list)  # my items that satisfy their wants
    loop_options: list[TradeLoop] = field(default_factory=list)  # multi-party loops that land me this item

    @property
    def can_trade_now(self) -> bool:
        return bool(self.direct_offers or self.loop_options)

    @property
    def badge_text(self) -> str:
        if self.direct_offers:
            return "Tradeable now"
        if self.loop_options:
            shortest = min(loop.size for loop in self.loop_options)
            return f"Tradeable via {shortest}-way loop"
        return ""


def _matches(mine: Listing, theirs_wants_tags: list[str]) -> bool:
    if not theirs_wants_tags:
        return False
    wanted = {t.lower() for t in theirs_wants_tags}
    return bool(wanted & {t.lower() for t in mine.tags})


def direct_offers_for(listing: Listing, my_listings: list[Listing]) -> list[Listing]:
    """Which of my backpack items satisfy what `listing`'s owner is asking for."""
    return [m for m in my_listings if m.owner_id != listing.owner_id and _matches(m, listing.wants_tags)]


def eligibility_for(
    listing: Listing,
    my_listings: list[Listing],
    all_listings: list[Listing],
    precomputed_loops: list[TradeLoop] | None = None,
) -> ListingEligibility:
    direct = direct_offers_for(listing, my_listings)
    if precomputed_loops is not None:
        loops = precomputed_loops
    else:
        loops = find_loops_from([m.id for m in my_listings], all_listings, max_results=40)
    my_ids = {m.id for m in my_listings}
    # A loop only "gets me" this listing if one of *my* items is also a node
    # in it — otherwise it's just some unrelated cycle that happens to pass
    # through this listing, which I have no way to actually trigger.
    relevant_loops = [
        loop for loop in loops
        if listing.id in loop.listing_ids and my_ids & set(loop.listing_ids)
    ]
    return ListingEligibility(listing=listing, direct_offers=direct, loop_options=relevant_loops)


def annotate_listings(
    listings: list[Listing], my_listings: list[Listing], all_listings: list[Listing]
) -> dict[str, ListingEligibility]:
    """Batch version for a browse grid — computes the trade-loop graph once
    (searching outward from *my* backpack, not the whole catalog) and reuses
    it across every card instead of recomputing per item."""
    loops = find_loops_from([m.id for m in my_listings], all_listings, max_results=60)
    return {
        l.id: eligibility_for(l, my_listings, all_listings, precomputed_loops=loops)
        for l in listings
    }
