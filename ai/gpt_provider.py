"""OpenAI GPT backend with function-calling — the assistant can actually
search the live marketplace and the user's backpack instead of guessing,
which is what lets it answer "what can I get with what I already have"."""
from __future__ import annotations

import json

from ai.base_provider import AIProvider, AIReply
from ai.tools import TOOL_SCHEMAS, run_tool
from core.models import ChatMessage

SYSTEM_PROMPT = (
    "You are the research assistant inside Re-Trade, a barter exchange "
    "app where people trade goods and services with no money involved. Your "
    "core job is helping the user figure out what they could actually trade "
    "for using only what's already in their backpack — directly, or through "
    "a multi-party trade loop (A gives to B, B gives to C, ... back to A).\n\n"
    "Tool usage rules — follow these exactly:\n"
    "- Whenever the user asks what they could get, what they could trade for, "
    "what's possible right now, or mentions giving up something of theirs, "
    "call search_marketplace with only_compatible_with_my_backpack=true. "
    "Leave `query` EMPTY in this case — searching by their item's own name "
    "or category will not find compatible matches, because compatibility is "
    "based on tags/wants overlap, not keyword similarity to the item itself.\n"
    "- Only set `query` to a keyword when the user is searching the catalog "
    "for something specific by name/type (e.g. 'do you have any bikes'), "
    "with only_compatible_with_my_backpack left false.\n"
    "- Always call search_marketplace before claiming something is or isn't "
    "available — never invent listings.\n"
    "- If only_compatible_with_my_backpack returns nothing, that's real "
    "information: tell the user nothing matches *yet*, and suggest what kind "
    "of item/tag/skill would unlock a trade, instead of just saying no.\n"
    "- When you mention a specific listing, use its exact plain-text name — "
    "the app automatically renders every listing from your tool results as "
    "a tappable card below your reply, so never write a URL or markdown "
    "link yourself; there is no website and fabricated links will not work.\n"
    "- Be concise and concrete."
)

MAX_TOOL_ROUNDTRIPS = 4


class GPTProvider(AIProvider):
    name = "gpt"

    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model = model

    def is_available(self) -> bool:
        return bool(self.api_key)

    def chat(self, history: list[ChatMessage], user_message: str) -> AIReply:
        if not self.api_key:
            return AIReply(text="[gpt] No API key configured. Set OPENAI_API_KEY in .env.")

        try:
            from openai import OpenAI
        except ImportError:
            return AIReply(text="[gpt] `openai` package not installed. Run: pip install openai")

        client = OpenAI(api_key=self.api_key)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for m in history:
            role = m.role if m.role in ("user", "assistant") else "user"
            messages.append({"role": role, "content": m.content})
        messages.append({"role": "user", "content": user_message})

        listing_refs: list[str] = []
        try:
            for _ in range(MAX_TOOL_ROUNDTRIPS):
                response = client.chat.completions.create(
                    model=self.model, messages=messages, tools=TOOL_SCHEMAS,
                )
                choice = response.choices[0].message
                if not choice.tool_calls:
                    return AIReply(text=choice.content or "(empty response)", listing_refs=listing_refs)

                messages.append({
                    "role": "assistant",
                    "content": choice.content or "",
                    "tool_calls": [tc.model_dump() for tc in choice.tool_calls],
                })
                for call in choice.tool_calls:
                    args = json.loads(call.function.arguments or "{}")
                    result = run_tool(call.function.name, args)
                    listing_refs.extend(item["id"] for item in result.get("results", []))
                    messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})

            return AIReply(text="That's a lot to narrow down — try being more specific?", listing_refs=listing_refs)
        except Exception as exc:
            return AIReply(text=f"[gpt] Request failed: {exc}")
