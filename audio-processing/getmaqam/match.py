"""Compares a contour with every maqam on every possible tonic (ADR 0002).

Three kinds of evidence are added up:
- scale: how well the time spent on each note fits the maqam's notes;
- register: melodies stay between just below their tonic and about an octave and a half above it;
- rest: phrases often end on the tonic, sometimes on the ghammaz.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .catalogue import Maqam
from .contour import Contour

BIN = 10  # cents
OCTAVE = 1200 // BIN

# How prominent a note is, by its role
TONIC, GHAMMAZ, OTHER = 1.0, 0.9, 0.6

# How usual it is to find the melody at a distance above its tonic, on a logarithmic scale
REGISTER = (
    (-7200, -1200, -300, -120, -50, 700, 1200, 1900, 2400, 3600, 7200),
    (-6, -4, -3, -1.5, 0, 0, -0.7, -2, -3, -5, -6),
)

REGISTER_WEIGHT, REST_WEIGHT = 0.2, 0.05
SHARPNESS = 20  # turns evidence into shares that match how often such answers are right from 30 seconds

PAUSE = 0.25  # seconds of silence that end a phrase
ENDING = 0.2  # seconds a phrase's last note is held for, about one swing of a vibrato


def match(contour: Contour, maqamat: Sequence[Maqam]) -> list[tuple[str, float, float]]:
    """(maqam, tonic in Hz, share) for each maqam on its best tonic, best first. The shares add up to 1."""
    heard = contour.hz[~np.isnan(contour.hz)]
    if not len(heard):
        return []
    middle = np.median(heard)  # pitches are measured from here, so that transposing changes nothing
    cents = np.round(1200 * np.log2(contour.hz / middle), 3)  # or rounding errors choose between two bins

    bins = np.round(cents[~np.isnan(cents)] / BIN).astype(int)
    lowest = bins.min()
    time = np.bincount(bins - lowest) / len(bins)

    register, octave = _register(time, lowest)
    evidence = (
        _scale(time, lowest, maqamat) + REGISTER_WEIGHT * register + REST_WEIGHT * _rest(cents, contour.step, maqamat)
    )

    tonics = evidence.argmax(axis=1)
    best = evidence.max(axis=1)
    shares = np.exp(SHARPNESS * (best - best.max()))
    shares /= shares.sum()
    hz = middle * 2 ** (BIN * (tonics + OCTAVE * octave[tonics]) / 1200)
    return [(maqamat[i].name, float(hz[i]), float(shares[i])) for i in np.argsort(-shares, kind="stable")]


def _scale(time: np.ndarray, lowest: int, maqamat: Sequence[Maqam]) -> np.ndarray:
    """Correlation of the pitch profile with each maqam's own, for each tonic: (maqam, tonic)."""
    profile = np.bincount((np.arange(len(time)) + lowest) % OCTAVE, weights=time, minlength=OCTAVE)
    blur = np.array([_near(BIN * bin, 10) for bin in range(OCTAVE)])
    profile = _standard((blur @ profile) ** 0.4)  # the power keeps a drone from hiding the other notes
    templates = _standard(np.array([_template(maqam) for maqam in maqamat]))
    return templates @ profile[_ABOVE].T


def _template(maqam: Maqam) -> np.ndarray:
    """The pitch profile theory predicts: the average of the maqam's scales."""
    weight = {0: TONIC, maqam.ghammaz: GHAMMAZ}
    return np.mean([sum(weight.get(note, OTHER) * _near(note, 20) for note in scale) for scale in maqam.scales], axis=0)


def _register(time: np.ndarray, lowest: int) -> tuple[np.ndarray, np.ndarray]:
    """For each tonic, how well the melody's register fits, in the octave where it fits best, and that octave."""
    octaves = np.arange(lowest // OCTAVE - 1, (lowest + len(time)) // OCTAVE + 1)
    tonics = np.arange(OCTAVE) + OCTAVE * octaves[:, None]
    above = BIN * (np.arange(len(time)) + lowest - tonics[:, :, None])
    fit = np.interp(above, *REGISTER) @ time
    return fit.max(axis=0), octaves[fit.argmax(axis=0)]


def _rest(cents: np.ndarray, step: float, maqamat: Sequence[Maqam]) -> np.ndarray:
    """The share of phrases that end on each tonic, and in part those on the ghammaz: (maqam, tonic)."""
    rests = np.zeros((len(maqamat), OCTAVE))
    ends = _phrase_ends(cents, step)
    for end in ends:
        rests += [_near(end, 30) + 0.4 * _near(end - maqam.ghammaz, 30) for maqam in maqamat]
    return rests / max(len(ends), 1)


def _phrase_ends(cents: np.ndarray, step: float) -> list[float]:
    """The note held at the end of each phrase that has one."""
    voiced = np.flatnonzero(~np.isnan(cents))
    last = voiced[np.append(np.diff(voiced) * step >= PAUSE, True)]
    held = max(round(ENDING / step), 1)
    notes = [np.median(cents[end + 1 - held : end + 1]) for end in last if end + 1 >= held]
    return [float(note) for note in notes if not np.isnan(note)]


_ABOVE = (np.arange(OCTAVE)[:, None] + np.arange(OCTAVE)) % OCTAVE  # [tonic, distance above it] -> pitch class


def _near(cents: float, width: float) -> np.ndarray:
    """How near each pitch class is to a note, from 1 on the note to 0."""
    gap = (BIN * np.arange(OCTAVE) - cents + 600) % 1200 - 600
    return np.exp(-0.5 * (gap / width) ** 2)


def _standard(profiles: np.ndarray) -> np.ndarray:
    profiles = profiles - profiles.mean(axis=-1, keepdims=True)
    return profiles / np.linalg.norm(profiles, axis=-1, keepdims=True)
