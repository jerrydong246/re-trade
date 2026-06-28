"""Function-calling tools the AI assistant can invoke to ground its answers
in the real catalog instead of guessing. GPT calls these directly via
OpenAI tool-calling; the Qwen fallback runs the same search heuristically
(see qwen_provider.py) since small local models can't reliably emit
structured tool calls."""
from __future__ import annotations

import config
from core import matching
from core.eligibility import annotate_listings
from core.models import CATEGORY_KEYS, Listing, ListingKind
from core.points import value_for
from core.storage import load_backpack, load_listings

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_marketplace",
            "description": (
                "Search Re-Trade's marketplace listings. Set "
                "only_compatible_with_my_backpack=true when the user asks what "
                "they could get for stuff they already own, or what trades are "
                "actually possible right now — that is this app's core feature."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Free-text search, e.g. an item name or keyword."},
                    "category": {"type": "string", "enum": CATEGORY_KEYS},
                    "kind": {"type": "string", "enum": ["good", "service"]},
                    "only_compatible_with_my_backpack": {
                        "type": "boolean",
                        "description": (
                            "If true, only return items the user could trade for "
                            "right now (directly, or via a multi-party trade loop) "
                            "using what's already in their backpack."
                        ),
                    },
                    "limit": {"type": "integer", "description": "Max results, default 8."},
                },
            },
        },
    }
]


def _my_listings(all_listings: list[Listing]) -> list[Listing]:
    my_ids = {b.listing_id for b in load_backpack()}
    return [l for l in all_listings if l.owner_id == config.LOCAL_USER_ID or l.id in my_ids]


def run_tool(name: str, arguments: dict) -> dict:
    if name != "search_marketplace":
        return {"error": f"unknown tool '{name}'"}

    listings = load_listings()
    kind = ListingKind(arguments["kind"]) if arguments.get("kind") else None

    results = matching.search_listings(
        listings,
        query=arguments.get("query") or "",
        kind=kind,
        category=arguments.get("category") or None,
        exclude_owner=config.LOCAL_USER_ID,
        max_results=60,
    )

    eligibility_notes: dict[str, str] = {}
    if arguments.get("only_compatible_with_my_backpack"):
        eligibility = annotate_listings(results, _my_listings(listings), listings)
        results = [e.listing for e in eligibility.values() if e.can_trade_now]
        eligibility_notes = {lid: e.badge_text for lid, e in eligibility.items()}

    limit = int(arguments.get("limit") or 8)
    results = results[:limit]

    return {
        "results": [
            {
                "id": l.id,
                "name": l.name,
                "category": l.category,
                "kind": l.kind.value,
                "tags": l.tags,
                "wants": l.wants,
                "estimated_value_points": value_for(l),
                "eligibility": eligibility_notes.get(l.id, ""),
            }
            for l in results
        ]
    }
