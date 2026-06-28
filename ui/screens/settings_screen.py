from pathlib import Path

from kivy.lang import Builder
from kivy.uix.screenmanager import Screen

import config
from core import storage
from ui.widgets.animated_button import AnimatedButton  # noqa: F401 — registers <AnimatedButton>
from ui.widgets.back_button import BackButton  # noqa: F401 — registers <BackButton>
from ui.widgets.toast import show_toast

from ui.widgets.bouncy_scroll import BouncyScrollView  # noqa: F401 — registers <BouncyScrollView>

Builder.load_file(str(Path(__file__).with_suffix(".kv")))

BOOLEAN_PREFS = {
    "sound_effects_enabled": True,
    "notif_trade_status": True,
    "notif_points": True,
    "notif_marketing": False,
    "show_profile_public": True,
    "show_points_public": False,
    "reduce_motion": False,
}


class SettingsScreen(Screen):
    """Account, AI assistant, trade preferences, notifications, privacy,
    appearance, and data management — the brainstormed settings list."""

    def on_pre_enter(self, *args) -> None:
        self.refresh()

    def refresh(self) -> None:
        user = storage.ensure_local_user()
        self.ids.name_input.text = user.display_name
        self.ids.bio_input.text = user.bio
        self.ids.skills_input.text = ", ".join(user.skills)
        self.ids.looking_for_input.text = user.looking_for
        self.ids.offering_input.text = user.offering
        self.ids.social_links_input.text = user.social_links
        self.ids.ai_prefs_input.text = user.ai_preferences

        for key, default in BOOLEAN_PREFS.items():
            switch_id = f"switch_{key}"
            if switch_id in self.ids:
                self.ids[switch_id].active = bool(user.preferences.get(key, default))

        self.ids.delivery_spinner.text = user.preferences.get("default_delivery_method", "Hand off (free)")
        self.ids.accent_spinner.text = user.preferences.get("accent_color", "Cyan")
        self.ids.text_size_spinner.text = user.preferences.get("text_size", "Medium")
        self.ids.sort_spinner.text = user.preferences.get("default_sort", "Relevance")
        self.ids.language_spinner.text = user.preferences.get("language", "English")

        self._render_ai_status()

    def _render_ai_status(self) -> None:
        from ai import chat_manager

        provider = chat_manager.get_active_provider()
        self.ids.ai_status_label.text = f"Active assistant right now: {provider.name}"
        gpt = "configured" if config.OPENAI_API_KEY else "not configured — add OPENAI_API_KEY to .env"
        claude = "configured" if config.CLAUDE_API_KEY else "not configured"
        self.ids.gpt_status_label.text = f"GPT: {gpt}"
        self.ids.claude_status_label.text = f"Claude: {claude}"
        self.ids.qwen_status_label.text = f"Local Qwen (Ollama): model {config.QWEN_MODEL}"

    def save_profile(self) -> None:
        user = storage.ensure_local_user()
        user.display_name = self.ids.name_input.text.strip() or "You"
        user.bio = self.ids.bio_input.text.strip()
        user.skills = [s.strip() for s in self.ids.skills_input.text.split(",") if s.strip()]
        user.looking_for = self.ids.looking_for_input.text.strip()
        user.offering = self.ids.offering_input.text.strip()
        user.social_links = self.ids.social_links_input.text.strip()
        user.ai_preferences = self.ids.ai_prefs_input.text.strip()
        storage.upsert_user(user)
        show_toast("Profile saved.", kind="success")

    def open_about(self) -> None:
        from ui.widgets.about_popup import open_about_popup
        open_about_popup()

    def toggle_pref(self, key: str, value: bool) -> None:
        if key == "sound_effects_enabled":
            from ui import sound
            sound.set_sounds_enabled(value)
            return
        storage.set_preference(config.LOCAL_USER_ID, key, value)

    def set_choice_pref(self, key: str, value: str) -> None:
        storage.set_preference(config.LOCAL_USER_ID, key, value)
        if key == "language":
            from kivy.app import App
            from ui import i18n
            i18n.set_lang(value)
            app = App.get_running_app()
            if app and app.root and "sidebar" in app.root.ids:
                app.root.ids.sidebar._build_nav()

    def reset_demo_data(self) -> None:
        from ui.widgets.confirm_popup import open_confirm

        def _do_reset() -> None:
            import importlib

            import data.seed_mock_data as seed
            importlib.reload(seed)
            seed.main()
            show_toast("Demo data reset — everything you added is gone too.", kind="success")
            self.refresh()

        open_confirm(
            title="Reset all demo data?",
            message="Every item, trade, and message you've added gets "
                    "wiped and replaced with the starting demo set. This can't be undone.",
            confirm_text="Reset Everything",
            on_confirm=_do_reset,
        )

    def export_data(self) -> None:
        import json
        from time import strftime

        from core.storage import DATA_DIR

        bundle = {
            "profile": storage.ensure_local_user().to_dict(),
            "listings": [l.to_dict() for l in storage.load_listings()],
            "trades": [t.to_dict() for t in storage.load_trades()],
            "points_ledger": [p.to_dict() for p in storage.load_points_ledger()],
        }
        out_path = DATA_DIR / f"export_{strftime('%Y%m%d_%H%M%S')}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(bundle, f, indent=2, ensure_ascii=False)
        show_toast(f"Exported to data/{out_path.name}", kind="success")

    def go_back(self) -> None:
        from kivy.app import App
        App.get_running_app().switch_screen("home")
