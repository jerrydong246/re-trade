# Visual Design

Futuristic, dark, neon-glass trading-platform look — but laid out like a
desktop trading *website*, not a phone app: a persistent top header instead
of a bottom tab bar, denser product-grid cards, and a default window sized
for landscape desktop use (still freely resizable down to phone-ish widths).

## Palette (`ui/styles/theme.py`)

| Token | Use |
|---|---|
| `BG_DEEP` | App background, near-black |
| `BG_PANEL` / `BG_PANEL_LIGHT` / `BG_PANEL_ELEVATED` | Card, button, and modal/popup surfaces |
| `ACCENT_CYAN` | Primary accent — buttons, titles, active nav state |
| `ACCENT_MAGENTA` | Tags, secondary highlights |
| `ACCENT_GREEN` | Positive/confirmation states (favorited, accepted, completed) |
| `ACCENT_GOLD` | Points, ratings, "deals"/eligibility-via-loop |
| `ACCENT_RED` | Errors, declined, returned |
| `TEXT_PRIMARY` / `TEXT_SECONDARY` | Body text hierarchy |
| `STATUS_COLORS` | Trade/escrow status -> color, shared by badges and timelines |

Cards use `RoundedRectangle` + a thin glowing `Line` border instead of flat
panels, consistent with the original sketch's circuit-board feel.

## Layout decisions

- **TopBar (`ui/widgets/top_bar.py`) replaces both the old bottom tab bar and
  the floating AI button.** It's persistent across every screen: logo, primary
  nav links (collapse on narrow windows), a search bar that doubles as the
  AI assistant's entry point (type a question, hit enter), alerts, and account.
- **Every grid screen is responsive** via `theme.grid_columns(width)` —
  1 column on phone-narrow widths, up to 4 on wide desktop windows — instead
  of a fixed column count.
- **The AI's results render as real tappable cards** (`ChatItemCard`) inline
  in the conversation, not just text — this is what "the AI can directly
  link to objects" means in practice.
- **Trade loops render as an actual node graph** (`TradeLoopGraph`): circles
  for each item in the cycle, connected by directional arrows, instead of a
  flat text list.

This is still a first pass on visual polish — easy to iterate on once you
point at what to change.
