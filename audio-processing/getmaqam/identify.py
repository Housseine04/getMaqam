"""The one interface to identification (ADR 0001)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from . import catalogue, notes
from .contour import Contour
from .match import match

MAQAMAT = catalogue.load()


@dataclass(frozen=True)
class Candidate:
    maqam: str
    tonic: float  # Hz
    score: float  # the scores of an identification add up to 1


@dataclass(frozen=True)
class Identification:
    candidates: tuple[Candidate, ...]  # each maqam on its best tonic, best first; empty when no pitch is heard
    contour: Contour

    @property
    def tuning_offset(self) -> float | None:
        """How far the performer's notes sit from A440 quarter tones, in cents."""
        return notes.offset(self.candidates[0].tonic) if self.candidates else None


def identify(recording: Any, track: Callable[[Any], Contour]) -> Identification:
    """Name the maqam of a recording. `track` turns the recording into a contour."""
    contour = track(recording)
    return Identification(tuple(Candidate(*found) for found in match(contour, MAQAMAT)), contour)
