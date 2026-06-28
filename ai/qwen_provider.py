"""Local small-Qwen-model backend, talking to a local Ollama server.

Ollama (https://ollama.com) is the easiest way to run a small Qwen model
fully offline: `ollama pull qwen2.5:0.5b` then `ollama serve` (or it's
already running as a background service after install). This provider just
calls its HTTP API — no GPU/transformers wiring required.

A model this small can't reliably emit structured tool calls the way GPT
does, so instead of asking it to call search_marketplace itself, every reply
is paired with a deterministic local keyword search (see `_related_listings`)
run independently of the model's text — the user still gets tappable item
results even when the only available backend is the tiny offline model."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

import config
from ai.base_provider import AIProvider, AIReply
from core.matching import search_listings
from core.models import ChatMessage
from core.storage import load_backpack, load_listings

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:0.5b"

SYSTEM_PROMPT = (
    "You are the research assistant inside Re-Trade, a barter exchange "
    "app where people trade goods and services with no money involved. Your "
    "core job is helping the user figure out what they could actually trade "
    "for using only what's already in their backpack — directly, or through "
    "a multi-party trade loop (A gives to B, B gives to C, ... back to A). "
    "Ground every answer in the app-data summary you're given, never invent "
    "listings, and refer to items by their exact name. Be concise."
)


class QwenProvider(AIProvider):
    name = "qwen-local"

    def __init__(self, base_url: str = DEFAULT_OLLAMA_URL, model: str = DEFAULT_MODEL, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def is_available(self) -> bool:
        try:
            req = urllib.request.Request(f"{self.base_url}/api/tags")
            with urllib.request.urlopen(req, timeout=2) as resp:
                return resp.status == 200
        except (urllib.error.URLError, OSError):
            return False

    def chat(self, history: list[ChatMessage], user_message: str) -> AIReply:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for m in history:
            messages.append({"role": m.role, "content": m.content})
        messages.append({"role": "user", "content": user_message})

        payload = json.dumps({
            "model": self.model,
            "messages": messages,
            "stream": False,
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        refs = _related_listings(user_message)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                text = body.get("message", {}).get("content", "").strip() or "(empty response)"
                return AIReply(text=text, listing_refs=refs)
        except (urllib.error.URLError, OSError) as exc:
            return AIReply(text=(
                f"[qwen-local] Could not reach Ollama at {self.base_url} ({exc}).\n"
                f"Start it with `ollama serve` and make sure `{self.model}` is pulled."
            ))


def _related_listings(user_message: str, limit: int = 4) -> list[str]:
    listings = load_listings()
    my_ids = {b.listing_id for b in load_backpack()}
    my_listings = [l for l in listings if l.owner_id == config.LOCAL_USER_ID or l.id in my_ids]

    results = search_listings(listings, query=user_message, exclude_owner=config.LOCAL_USER_ID, max_results=limit)
    if results:
        return [l.id for l in results]

    # No keyword hit — fall back to "what can I trade for right now" so the
    # chat still surfaces something actionable instead of an empty result.
    if my_listings:
        from core.eligibility import annotate_listings
        eligibility = annotate_listings(
            search_listings(listings, exclude_owner=config.LOCAL_USER_ID, max_results=30),
            my_listings, listings,
        )
        tradeable = [e.listing.id for e in eligibility.values() if e.can_trade_now]
        return tradeable[:limit]
    return []
