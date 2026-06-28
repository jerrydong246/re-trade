"""Tiny click/feedback sound layer — gated by a per-user preference
(Settings > sound effects) so it's opt-out, not forced. Sounds are
generated WAVs (see assets/generate_sounds.py), loaded once and replayed
from the start each time rather than reloaded per call."""
from pathlib import Path

from kivy.core.audio import SoundLoader

import config
from core.storage import get_preference

SOUNDS_DIR = Path(__file__).resolve().parent.parent / "assets" / "sounds"

_cache: dict = {}
_enabled: bool | None = None


def _load(name: str):
    if name not in _cache:
        path = SOUNDS_DIR / f"{name}.wav"
        _cache[name] = SoundLoader.load(str(path)) if path.exists() else None
    return _cache[name]


def sounds_enabled() -> bool:
    global _enabled
    if _enabled is None:
        _enabled = bool(get_preference(config.LOCAL_USER_ID, "sound_effects_enabled", True))
    return _enabled


def set_sounds_enabled(value: bool) -> None:
    global _enabled
    _enabled = value
    from core.storage import set_preference
    set_preference(config.LOCAL_USER_ID, "sound_effects_enabled", value)


def play(name: str) -> None:
    if not sounds_enabled():
        return
    sound = _load(name)
    if sound is not None:
        sound.stop()
        sound.play()
