# Architecture

```
app.py                  Entry point. Root layout = persistent TopBar (logo,
                         nav, search-as-AI-entry, alerts, account) + a
                         ScreenManager. No bottom nav, no floating button —
                         navigation is website-style, all through the header.
config.py               Settings: branding, breakpoints, points/escrow
                         constants, AI provider keys (loaded from .env).

core/                    Pure domain logic. No Kivy imports here.
  models.py              Listing, Trade(+TradeLeg), UserProfile,
                         PointsTransaction, Review, Notification, ChatMessage.
  storage.py             JSON-file persistence (data/*.json) + CRUD for every
                         entity above.
  matching.py            Two-stage search: cheap prefilter, then a capped
                         keyword-ranked pass. Shared by the search bar, the
                         Search screen, and the AI tool.
  eligibility.py         Per-listing "can I get this right now" — direct
                         backpack matches + multi-party loops, for the
                         browsing experience (item cards, item detail).
  trade_cycles.py        The actual graph algorithm: directed graph of
                         listings (edge = "this would satisfy that owner's
                         wants"), pruned DFS cycle search. `find_loops_from`
                         searches outward from specific listings (e.g. one
                         user's backpack) instead of sweeping the whole
                         catalog, so dense graphs can't starve the listings
                         that matter most.
  points.py              Valuation heuristic, convert-to-points (with
                         platform fee), spend/buy (buy is mocked — no real
                         payment processor exists anywhere in this app).
  escrow.py               Trade lifecycle: propose -> accept/decline ->
                         deliver-or-handoff -> escrow -> verify -> settle
                         ownership. Fake hub addresses, no real shipping.

ai/                      Chat backends behind one interface (ai/base_provider.AIProvider).
  tools.py               search_marketplace — the function-calling tool that
                         lets the AI ground answers in the real catalog/backpack.
  gpt_provider.py        Real OpenAI tool-calling implementation.
  qwen_provider.py       Local Ollama model; pairs every reply with a
                         deterministic local search since small models can't
                         reliably emit structured tool calls.
  claude_provider.py     Stub (no key configured by default).
  chat_manager.py        Picks the first available() provider in PROVIDER_ORDER.

ui/
  screens/               One Screen subclass + matching .kv per screen:
                         home, search, item_detail, profile, backpack,
                         favorites, add_item, my_trades, points, settings,
                         notifications, chat.
  widgets/               TopBar, ItemCard, ItemActionBar, TradeLoopGraph
                         (the node-graph visualization), TradeProposalPopup,
                         DeliveryChoicePopup, AccountMenu, Badge, RatingStars,
                         Toast, ChatItemCard.
  styles/theme.py         Colors, spacing/radius scale, and `grid_columns(width)`
                         / `is_compact(width)` — the responsive-layout helpers
                         every grid screen shares.

data/                    JSON storage + seed_mock_data.py (catalog, traders,
                         reviews, notifications, placeholder photos/avatars).
assets/images/           brand/ (logo set), mock/ (seeded photos),
                         avatars/ (seeded trader avatars), user/ (your own
                         uploaded photos).
```

## Why this split

- **core/ has zero Kivy imports.** If the UI is ever rebuilt in something
  else, none of this needs to change.
- **ai/ is provider-agnostic.** The UI only ever calls
  `chat_manager.send_message()`, which returns a `ChatMessage` whose
  `listing_refs` the chat screen renders as tappable cards.
- **Every responsive grid (`Home`, `Search`, `Backpack`, `Favorites`,
  `Profile`) calls `theme.grid_columns(self.width)`** instead of hardcoding
  a column count — resize the window and they all re-flow.
- **Single local account, simulated marketplace.** There's no real backend
  or networking; "other traders" are full `UserProfile` records with their
  own listings, ratings, and avatars, but only one of them (`local_user`) is
  actually you. `core/storage.py` is the only place that would need to
  change to swap this for a real multi-user backend later.
