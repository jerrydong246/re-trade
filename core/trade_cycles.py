"""Multi-party barter cycle detection: finds closed loops like
A -> B -> C -> A where each person gives up exactly the item they listed and
receives something that satisfies what they asked for in return — so trades
no longer need two people to want each other's exact item directly.

Graph: one node per available Listing. A directed edge listing_u -> listing_v
exists when listing_v would satisfy what listing_u's owner is asking for (v's
tags intersect u's wants_tags), and the two listings have different owners —
a listing is never matched against its own owner's wants.

Cycle search over an arbitrary graph is combinatorially expensive in the
worst case, so this is deliberately pruned to stay fast on a large catalog:
  - only listings that actually specified wants_tags become graph nodes
  - branching factor per node is capped (top `MAX_FANOUT` matches by tag
    overlap, not every match)
  - search depth is capped at `MAX_CYCLE_LEN`
  - total loops returned is capped at `max_results`

`find_loops_from` searches outward from a specific set of listings (e.g. "my
backpack") rather than sweeping the whole graph — on a densely-tagged
catalog the global sweep can hit its result cap before ever reaching a
particular node, which would silently starve exactly the listings callers
care most about. Targeted search is both more correct and cheaper."""
from __future__ import annotations

from dataclasses import dataclass, field

from core.models import Listing, ListingStatus, TradeLeg

MAX_CYCLE_LEN = 6
MAX_FANOUT = 5
DEFAULT_MAX_RESULTS = 20


@dataclass
class TradeLoop:
    listing_ids: list[str] = field(default_factory=list)  # in cycle order
    legs: list[TradeLeg] = field(default_factory=list)

    @property
    def size(self) -> int:
        return len(self.listing_ids)


def _build_graph(listings: list[Listing]) -> dict[str, list[str]]:
    graph: dict[str, list[str]] = {}
    for u in listings:
        if not u.wants_tags:
            continue
        wanted = {t.lower() for t in u.wants_tags}
        scored = []
        for v in listings:
            if v.id == u.id or v.owner_id == u.owner_id:
                continue
            overlap = len(wanted & {t.lower() for t in v.tags})
            if overlap > 0:
                scored.append((overlap, v.id))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        graph[u.id] = [vid for _, vid in scored[:MAX_FANOUT]]
    return graph


def _canonical(path: list[str]) -> tuple:
    """Rotate the cycle so it starts at its lexicographically smallest node.
    Dedupes the same cycle found from each of its own nodes as a DFS start,
    while still treating a cycle and its reverse as distinct (they imply
    different givers/receivers)."""
    start = min(range(len(path)), key=lambda i: path[i])
    return tuple(path[start:] + path[:start])


def _search(graph: dict[str, list[str]], by_id: dict[str, Listing], start_nodes: list[str], max_results: int) -> list[TradeLoop]:
    found: list[TradeLoop] = []
    seen: set[tuple] = set()

    def dfs(start: str, current: str, path: list[str], visited: set[str]) -> None:
        if len(found) >= max_results:
            return
        for nxt in graph.get(current, []):
            if len(found) >= max_results:
                return
            if nxt == start and len(path) >= 2:
                signature = _canonical(path)
                if signature not in seen:
                    seen.add(signature)
                    found.append(_build_loop(path, by_id))
                continue
            if nxt in visited or len(path) >= MAX_CYCLE_LEN:
                continue
            visited.add(nxt)
            path.append(nxt)
            dfs(start, nxt, path, visited)
            path.pop()
            visited.discard(nxt)

    for node in start_nodes:
        if len(found) >= max_results:
            break
        if node in graph:
            dfs(node, node, [node], {node})

    return found


def find_trade_loops(listings: list[Listing], max_results: int = DEFAULT_MAX_RESULTS) -> list[TradeLoop]:
    """Sweep the whole graph for loops. On a dense/large catalog this can hit
    `max_results` without ever visiting every node — prefer `find_loops_from`
    when you care about specific listings (e.g. one user's backpack)."""
    available = [l for l in listings if l.status == ListingStatus.AVAILABLE]
    by_id = {l.id: l for l in available}
    graph = _build_graph(available)
    return _search(graph, by_id, list(graph.keys()), max_results)


def find_loops_from(start_listing_ids: list[str], listings: list[Listing], max_results: int = DEFAULT_MAX_RESULTS) -> list[TradeLoop]:
    """Loops reachable starting specifically from `start_listing_ids` —
    guarantees those listings actually get searched instead of competing
    with the rest of the catalog for a shared result cap."""
    available = [l for l in listings if l.status == ListingStatus.AVAILABLE]
    by_id = {l.id: l for l in available}
    graph = _build_graph(available)
    return _search(graph, by_id, start_listing_ids, max_results)


def _build_loop(listing_ids: list[str], by_id: dict[str, Listing]) -> TradeLoop:
    n = len(listing_ids)
    legs = []
    for i, lid in enumerate(listing_ids):
        giver = by_id[lid].owner_id
        predecessor = by_id[listing_ids[(i - 1) % n]]
        legs.append(TradeLeg(giver_id=giver, receiver_id=predecessor.owner_id, listing_id=lid))
    return TradeLoop(listing_ids=list(listing_ids), legs=legs)


def loops_involving_user(listings: list[Listing], user_id: str, max_results: int = DEFAULT_MAX_RESULTS) -> list[TradeLoop]:
    """Loops where at least one leg touches this user — what My Trades shows."""
    my_listing_ids = [l.id for l in listings if l.owner_id == user_id]
    return find_loops_from(my_listing_ids, listings, max_results=max_results)
