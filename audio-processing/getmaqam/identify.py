"""The one interface to identification (ADR 0001). main.py still calls V1 directly until #8."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from . import v1
from .contour import Contour


@dataclass(frozen=True)
class Candidate:
    maqam: str
    tonic: float  # Hz, in any octave: compare it with apart()
    score: float


@dataclass(frozen=True)
class Identification:
    candidates: tuple[Candidate, ...]  # best first; empty when no maqam fits
    contour: Contour


def identify(recording: Any, track: Callable[[Any], Contour]) -> Identification:
    """Name the maqam of a recording. `track` turns the recording into a contour."""
    contour = track(recording)
    found = v1.search(contour)
    return Identification(tuple(Candidate(*c) for c in found), contour)
