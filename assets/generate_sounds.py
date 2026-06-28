"""Generates every UI sound effect as a short synthesized WAV — no external
sound assets/network access needed. Pure stdlib (wave + struct + math).
Re-run after changing any of the tone definitions below:
    python assets/generate_sounds.py
"""
import math
import struct
import wave
from pathlib import Path

OUT_DIR = Path(__file__).parent / "sounds"
RATE = 44100


def _tone(freq: float, duration: float, vol: float = 0.25, fade: float = 0.02) -> list[float]:
    n = int(RATE * duration)
    fade_n = max(1, int(RATE * fade))
    samples = []
    for i in range(n):
        t = i / RATE
        amp = vol
        if i < fade_n:
            amp *= i / fade_n
        elif i > n - fade_n:
            amp *= (n - i) / fade_n
        samples.append(amp * math.sin(2 * math.pi * freq * t))
    return samples


def _mix(*parts: list[float]) -> list[float]:
    """Concatenates sequential parts (each its own short tone) into one clip."""
    out: list[float] = []
    for p in parts:
        out.extend(p)
    return out


def _write(name: str, samples: list[float]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}.wav"
    with wave.open(str(path), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        frames = b"".join(struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples)
        f.writeframes(frames)
    print(f"wrote {path}")


def _chord(freqs: list[float], duration: float, vol: float = 0.08, fade: float = 0.04) -> list[float]:
    """Mix several sine tones together (same length) for a warm chord."""
    n = int(RATE * duration)
    fade_n = max(1, int(RATE * fade))
    samples = [0.0] * n
    per = vol / len(freqs)
    for freq in freqs:
        for i in range(n):
            t = i / RATE
            amp = per
            if i < fade_n:
                amp *= i / fade_n
            elif i > n - fade_n:
                amp *= (n - i) / fade_n
            samples[i] += amp * math.sin(2 * math.pi * freq * t)
    return samples


def main() -> None:
    # All sounds are low-pitch, low-volume, soft — felt more than heard.
    # Lowered further still: ~30% lower pitch, ~35% quieter than before.
    # click: quick low thud, barely audible
    _write("click", _tone(125, 0.035, vol=0.05, fade=0.010))
    # toggle: slightly longer, a touch warmer
    _write("toggle", _tone(140, 0.050, vol=0.05, fade=0.012))
    # success: warm two-note chord, not bright
    _write("success", _mix(_chord([180, 230], 0.10, vol=0.065), _chord([180, 270], 0.14, vol=0.065)))
    # error: descending soft thud, low and subtle
    _write("error", _mix(_tone(98, 0.09, vol=0.06, fade=0.020), _tone(78, 0.13, vol=0.06, fade=0.030)))
    # notification: two soft low pings
    _write("notification", _mix(_tone(230, 0.07, vol=0.06, fade=0.015), _tone(270, 0.10, vol=0.05, fade=0.020)))
    # trade_complete: warm ascending chord sequence, satisfying but quiet
    _write("trade_complete", _mix(
        _chord([137, 180], 0.09, vol=0.06),
        _chord([154, 205], 0.09, vol=0.06),
        _chord([180, 230], 0.09, vol=0.06),
        _chord([180, 270, 365], 0.20, vol=0.07),
    ))


if __name__ == "__main__":
    main()
