"""Minimal two-language dictionary. Add keys here; call t(key) anywhere in
Python UI code. For KV files, import i18n and reference i18n.t(key) directly.

Supported: "English" (default), "Francais".
Language is read from the stored user preference on first call."""

from __future__ import annotations

_STRINGS: dict[str, dict[str, str]] = {
    # ── Navigation ───────────────────────────────────────────────────────────
    "nav.available_trades":  {"English": "Available Trades",   "Francais": "Échanges disponibles"},
    "nav.backpack":          {"English": "Backpack",            "Francais": "Sac à dos"},
    "nav.active_trades":     {"English": "Active Trades",       "Francais": "Échanges en cours"},
    "nav.favorites":         {"English": "Favorites",           "Francais": "Favoris"},
    "nav.messages":          {"English": "Messages",            "Francais": "Messages"},
    "nav.discover":          {"English": "Discover",            "Francais": "Découvrir"},
    "nav.help":              {"English": "Help / About",        "Francais": "Aide / À propos"},
    "nav.settings":          {"English": "Settings",            "Francais": "Paramètres"},
    "nav.profile":           {"English": "Profile",             "Francais": "Profil"},
    # ── Common actions ───────────────────────────────────────────────────────
    "action.add_item":       {"English": "Add item",            "Francais": "Ajouter un objet"},
    "action.propose_trade":  {"English": "Propose Trade",       "Francais": "Proposer un échange"},
    "action.favorite":       {"English": "Favorite",            "Francais": "Favori"},
    "action.search":         {"English": "Search",              "Francais": "Rechercher"},
    "action.send":           {"English": "Send",                "Francais": "Envoyer"},
    "action.cancel":         {"English": "Cancel",              "Francais": "Annuler"},
    "action.accept":         {"English": "Accept",              "Francais": "Accepter"},
    "action.decline":        {"English": "Decline",             "Francais": "Refuser"},
    "action.save":           {"English": "Save",                "Francais": "Enregistrer"},
    # ── Trade option types ───────────────────────────────────────────────────
    "trade.points":          {"English": "Exchange with points",  "Francais": "Échanger avec des points"},
    "trade.object":          {"English": "Exchange object",       "Francais": "Échanger un objet"},
    "trade.service":         {"English": "Exchange service",      "Francais": "Échanger un service"},
    "trade.special":         {"English": "Special Trade",         "Francais": "Échange spécial"},
    # ── Status labels ────────────────────────────────────────────────────────
    "status.pending":        {"English": "Pending proposal",      "Francais": "Proposition en attente"},
    "status.awaiting":       {"English": "Waiting for approval",  "Francais": "En attente d'approbation"},
    "status.arriving":       {"English": "Item arriving",         "Francais": "Objet en route"},
    "status.ready":          {"English": "Item ready",            "Francais": "Objet prêt"},
    "status.completed":      {"English": "Exchange completed",    "Francais": "Échange terminé"},
    "status.declined":       {"English": "Declined",              "Francais": "Refusé"},
    # ── Screen titles ────────────────────────────────────────────────────────
    "screen.messages":       {"English": "MESSAGES",              "Francais": "MESSAGES"},
    "screen.settings":       {"English": "SETTINGS",              "Francais": "PARAMÈTRES"},
    "screen.active_trades":  {"English": "Active Trades",         "Francais": "Échanges en cours"},
    "screen.backpack":       {"English": "My Items",              "Francais": "Mes objets"},
    "screen.favorites":      {"English": "Favorites",             "Francais": "Favoris"},
}

_lang: str | None = None


def _current_lang() -> str:
    global _lang
    if _lang is None:
        try:
            import config
            from core.storage import get_preference
            _lang = get_preference(config.LOCAL_USER_ID, "language", "English") or "English"
        except Exception:
            _lang = "English"
    return _lang


def set_lang(lang: str) -> None:
    global _lang
    _lang = lang


def t(key: str) -> str:
    lang = _current_lang()
    entry = _STRINGS.get(key, {})
    return entry.get(lang) or entry.get("English") or key
