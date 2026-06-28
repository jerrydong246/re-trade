"""Common interface every chat/research backend must implement, so the UI
never needs to know whether it's talking to a local Qwen model, Claude, or
GPT — swapping providers is a one-line change in chat_manager.py."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from core.models import ChatMessage


@dataclass
class AIReply:
    """A provider's answer plus the listing IDs it grounded that answer in,
    so the chat UI can render them as tappable cards instead of plain text."""

    text: str
    listing_refs: list[str] = field(default_factory=list)


class AIProvider(ABC):
    name: str = "base"

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this provider is reachable/configured right now."""

    @abstractmethod
    def chat(self, history: list[ChatMessage], user_message: str) -> AIReply:
        """Send the conversation + new message, return the assistant's reply."""


class UnavailableProvider(AIProvider):
    """Fallback used when no real backend is reachable, so the chat screen
    always has something to call instead of crashing."""

    name = "unavailable"

    def __init__(self, reason: str = "No AI backend is configured."):
        self.reason = reason

    def is_available(self) -> bool:
        return False

    def chat(self, history: list[ChatMessage], user_message: str) -> AIReply:
        return AIReply(text=(
            f"[{self.name}] {self.reason}\n"
            "Set up a local Qwen model (see ai/qwen_provider.py) or add an "
            "API key for Claude/GPT in .env."
        ))
