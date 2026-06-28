"""Browsing/search/filter/ranking logic over listings. Pure functions, no I/O.

Search is deliberately two-staged so it stays fast even as the catalog grows:
  1. Prefilter — cheap equality/membership checks (status, kind, category,
     owner) that throw away most of the catalog in one O(n) pass.
  2. Rank + prune — only the surviving candidates get the heavier keyword
     score, then the result is capped to `max_results` before it ever
     reaches the UI or the AI tool-call layer.
"""
from __future__ import annotations

from core.models import Listing, ListingKind, ListingStatus

SORT_RELEVANCE = "relevance"
SORT_NEWEST = "newest"
SORT_VALUE_HIGH = "value_high"
SORT_VALUE_LOW = "value_low"
SORT_RATING = "rating"
SORT_OPTIONS = [SORT_RELEVANCE, SORT_NEWEST, SORT_VALUE_HIGH, SORT_VALUE_LOW, SORT_RATING]


def _keyword_score(listing: Listing, query: str) -> float:
    q = query.lower()
    score = 0.0
    name = listing.name.lower()
    if q == name:
        score += 12
    elif q in name:
        score += 6
    if any(q in t.lower() or t.lower() in q for t in listing.tags):
        score += 4
    if q in listing.description.lower():
        score += 2
    if q in listing.category.lower():
        score += 1
    return score


def search_listings(
    listings: list[Listing],
    query: str = "",
    kind: ListingKind | None = None,
    category: str | None = None,
    tags: list[str] | None = None,
    exclude_owner: str | None = None,
    only_available: bool = True,
    sort: str = SORT_RELEVANCE,
    max_results: int = 200,
) -> list[Listing]:
    query = query.strip().lower()

    # --- stage 1: prefilter (cheap, prunes the candidate set fast) ---------
    candidates = listings
    if only_available:
        candidates = [l for l in candidates if l.status == ListingStatus.AVAILABLE]
    if kind is not None:
        candidates = [l for l in candidates if l.kind == kind]
    if category:
        candidates = [l for l in candidates if l.category == category]
    if exclude_owner is not None:
        candidates = [l for l in candidates if l.owner_id != exclude_owner]
    if tags:
        wanted = {t.lower() for t in tags}
        candidates = [l for l in candidates if wanted & {t.lower() for t in l.tags}]

    # --- stage 2: rank + prune ----------------------------------------------
    if query:
        scored = [(l, _keyword_score(l, query)) for l in candidates]
        scored = [(l, s) for l, s in scored if s > 0 or query in l.description.lower()]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        candidates = [l for l, _ in scored]
    elif sort == SORT_NEWEST or sort == SORT_RELEVANCE:
        candidates = sorted(candidates, key=lambda l: l.created_at, reverse=True)

    if sort == SORT_VALUE_HIGH:
        candidates = sorted(candidates, key=lambda l: l.value_points, reverse=True)
    elif sort == SORT_VALUE_LOW:
        candidates = sorted(candidates, key=lambda l: l.value_points)
    elif sort == SORT_RATING:
        candidates = sorted(candidates, key=lambda l: (l.rating_avg, l.rating_count), reverse=True)

    return candidates[:max_results]


def related_listings(listing: Listing, all_listings: list[Listing], limit: int = 6) -> list[Listing]:
    """'People also traded for' rail: same category, ranked by tag overlap,
    excluding the listing itself and the owner's own other listings."""
    tagset = {t.lower() for t in listing.tags}
    pool = [
        l for l in all_listings
        if l.id != listing.id
        and l.owner_id != listing.owner_id
        and l.status == ListingStatus.AVAILABLE
    ]

    def score(other: Listing) -> tuple:
        same_category = 1 if other.category == listing.category else 0
        overlap = len(tagset & {t.lower() for t in other.tags})
        return (same_category, overlap, other.created_at)

    pool.sort(key=score, reverse=True)
    return pool[:limit]


def listings_by_category(listings: list[Listing], only_available: bool = True) -> dict[str, int]:
    """Category -> count of available listings, for the home-screen rail."""
    counts: dict[str, int] = {}
    for l in listings:
        if only_available and l.status != ListingStatus.AVAILABLE:
            continue
        counts[l.category] = counts.get(l.category, 0) + 1
    return counts
