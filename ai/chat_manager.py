"""Single point of contact between the UI and whichever AI backend is active.
Swapping Qwen for Claude/GPT later means changing PROVIDER_ORDER, nothing in
the UI layer."""
from __future__ import annotations

import config
from ai.base_provider import AIProvider, UnavailableProvider
from ai.claude_provider import ClaudeProvider
from ai.gpt_provider import GPTProvider
from ai.qwen_provider import QwenProvider
from core.app_context import build_context_summary
from core.models import ChatMessage
from core.storage import append_chat_message, load_chat_history

# Tried in order; the first available() provider wins. GPT comes first once
# an OPENAI_API_KEY is set (see .env) since it's the only one that can
# actually call search_marketplace; Qwen is the fully-offline fallback.
PROVIDER_ORDER: list[AIProvider] = [
    GPTProvider(api_key=config.OPENAI_API_KEY, model=config.OPENAI_MODEL),
    ClaudeProvider(api_key=config.CLAUDE_API_KEY),
    QwenProvider(base_url=config.OLLAMA_URL, model=config.QWEN_MODEL),
]


def get_active_provider() -> AIProvider:
    for provider in PROVIDER_ORDER:
        if provider.is_available():
            return provider
    return UnavailableProvider(
        "No AI backend reachable. Local Qwen via Ollama is the default — "
        "install Ollama and run `ollama pull qwen2.5:0.5b`."
    )


def send_message(user_message: str) -> ChatMessage:
    """Persist the user's message, get a reply from the active provider,
    persist that too, and return it for the UI to render."""
    history = load_chat_history()
    append_chat_message(ChatMessage(role="user", content=user_message))

    context_msg = ChatMessage(role="system", content=build_context_summary())
    provider = get_active_provider()
    ai_reply = provider.chat([context_msg] + history, user_message)

    reply = ChatMessage(role="assistant", content=ai_reply.text, listing_refs=ai_reply.listing_refs)
    append_chat_message(reply)
    return reply
