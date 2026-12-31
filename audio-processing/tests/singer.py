"""Sings a maqam, for tests that need a melody whose maqam is certain."""

from __future__ import annotations

import io
import wave
from collections.abc import Sequence

import numpy as np

from getmaqam import Contour

STEP = 0.01

# Cents above the tonic, and the degree where the upper jins starts
SCALES = {
    "Rast": ([0, 200, 350, 500, 700, 900, 1050], 4),
    "Bayati": ([0, 150, 300, 500, 700, 800, 1000], 3),
    "Hijaz": ([0, 100, 400, 500, 700, 800, 1000], 3),
    "Nahawand": ([0, 200, 300, 500, 700, 800, 1100], 4),
    "Ajam": ([0, 200, 400, 500, 700, 900, 1100], 4),
    "Kurd": ([0, 100, 300, 500, 700, 800, 1000], 3),
    "Sikah": ([0, 150, 350, 550, 700, 850, 1050], 2),
    "Saba": ([0, 150, 300, 400, 700, 800, 1000], 2),
}


def sing(maqam: str, tonic: float = 220.0, vibrato: float = 0, stop_early: bool = False, seed: int = 0) -> Contour:
    """Six phrases that wander stepwise above the tonic or the ghammaz, then descend and rest there.

    Like real melodies, they rarely go below the tonic.

    `vibrato` is in cents. With `stop_early` the last phrase breaks off away from the tonic.
    """
    degrees, ghammaz = SCALES[maqam]
    rng = np.random.default_rng(seed)
    pitch: list[np.ndarray] = []

    def note(degree: int, seconds: float) -> None:
        octave, step = divmod(degree, 7)
        time = np.arange(int(seconds / STEP)) * STEP
        swing = vibrato * np.sin(2 * np.pi * 5.5 * time)
        pitch.append(degrees[step] + 1200 * octave + swing + rng.normal(0, 4, len(time)))

    phrases = [0, 0, ghammaz, ghammaz, 0, 0]
    at = 0
    for number, home in enumerate(phrases):
        for _ in range(12):
            towards = np.sign(home + 3 - at) or rng.choice([-1, 1])
            at = int(np.clip(at + (towards if rng.random() < 0.45 else rng.choice([-1, 1])), -1, 8))
            note(at, rng.uniform(0.15, 0.4))
        if stop_early and number == len(phrases) - 1:
            note(1 if at in (0, 7) else at, 0.3)
            break
        while at != home:
            at += int(np.sign(home - at))
            note(at, 0.2)
        note(home, 1.2)
        pitch.append(np.full(int(0.5 / STEP), np.nan))
    return Contour(tonic * 2 ** (np.concatenate(pitch) / 1200), STEP)


def play(notes: Sequence[int], tonic: float = 220.0) -> Contour:
    """The notes up to the octave and back, each as long as the others."""
    silence = np.full(2, np.nan)
    pitch = [np.append(np.full(20, float(note)), silence) for note in [*notes, 1200, *notes[::-1]]]
    return Contour(tonic * 2 ** (np.concatenate(pitch) / 1200), STEP)


def voice(contour: Contour, rate: int = 16000, loudness: float = 0.25) -> np.ndarray:
    """The samples of the contour, sung by a plain synthetic voice."""
    hz = np.repeat(contour.hz, round(contour.step * rate))
    phase = 2 * np.pi * np.cumsum(np.nan_to_num(hz)) / rate
    return loudness * sum(np.sin(harmonic * phase) / harmonic for harmonic in range(1, 6)) * ~np.isnan(hz)


def wav(*channels: np.ndarray, rate: int = 16000) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setparams((len(channels), 2, rate, 0, "NONE", ""))
        out.writeframes((32767 * np.stack(channels, axis=1)).astype("<i2").tobytes())
    return file.getvalue()


def record(contour: Contour, rate: int = 16000, loudness: float = 0.25) -> bytes:
    return wav(voice(contour, rate, loudness), rate=rate)
