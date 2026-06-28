"""Stub for the Claude API backend. Fill in api_key (see config.py) and this
becomes a drop-in replacement for QwenProvider in chat_manager.py."""
from __future__ import annotations

from ai.base_provider import AIProvider, AIReply
from core.models import ChatMessage

SYSTEM_PROMPT = (
    "You are the research assistant inside Re-Trade, a barter exchange "
    "app where people trade goods and services without money. Help the "
    "user research items and find good matches in their trade. Be concise."
)


class ClaudeProvider(AIProvider):
    name = "claude"

    def __init__(self, api_key: str | None = None, model: str = "claude-sonnet-4-6"):
        self.api_key = api_key
        self.model = model

    def is_available(self) -> bool:
        return bool(self.api_key)

    def chat(self, history: list[ChatMessage], user_message: str) -> AIReply:
        if not self.api_key:
            return AIReply(text="[claude] No API key configured. Set CLAUDE_API_KEY in .env.")

        # When ready: `pip install anthropic` and uncomment below.
        # from anthropic import Anthropic
        # client = Anthropic(api_key=self.api_key)
        # messages = [{"role": m.role, "content": m.content} for m in history]
        # messages.append({"role": "user", "content": user_message})
        # response = client.messages.create(
        #     model=self.model,
        #     system=SYSTEM_PROMPT,
        #     messages=messages,
        #     max_tokens=1024,
        # )
        # return AIReply(text=response.content[0].text)

        return AIReply(text="[claude] Provider stub not wired up yet — see ai/claude_provider.py.")
