# Future Trade

A barter exchange desktop app — trade goods and services with other people,
no money involved. Built with [Kivy](https://kivy.org); designed and sized
like a desktop trading website rather than a phone app.

## Setup

```
pip install -r requirements.txt
python data/seed_mock_data.py   # generates the mock catalog, traders, photos, avatars
python app.py
```

## What's in here

- **Browse**: category rail, a personalized "tradeable for you right now"
  rail, and a full filterable/sortable search (`Browse All`).
- **AI assistant**: the top search bar doubles as the AI's entry point — type
  a question and hit enter, or open the Chat screen directly. It can call
  `search_marketplace` (see `ai/tools.py`) to ground its answers in the real
  catalog and your real backpack, including multi-party trade loops.
- **Item Detail**: multi-photo gallery, seller card linking to their profile,
  ratings, related items, and a working **Propose Trade** action right there
  (no separate flow required) — or **Convert to Points** if it's your own
  listing.
- **Backpack / Favorites**: what you own and what you've starred.
- **My Trades**: proposals, accept/decline, a delivery-vs-handoff choice,
  simulated escrow/verification, and discovered multi-party trade loops
  rendered as an actual node graph.
- **Points**: balance, ledger history, and a Buy Points store (UI only — no
  real payment processor is wired up anywhere in this app, by design).
- **Profile / Settings / Notifications**: view any trader's public profile;
  manage your own bio, skills, AI preferences, notification/privacy toggles,
  and data export/reset.

## Wiring up the AI assistant

Local secrets live in `.env` (already gitignored) — never put API keys
directly in source. By default Future Trade tries, in order: GPT, Claude,
then a fully-offline local Qwen model via Ollama.

```
# .env
OPENAI_API_KEY=sk-...
CLAUDE_API_KEY=sk-ant-...   # optional
```

For the offline fallback:

```
ollama pull qwen2.5:0.5b
ollama serve
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the pieces fit
together, and [docs/ROADMAP.md](docs/ROADMAP.md) for what's next.
