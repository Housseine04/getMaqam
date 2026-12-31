"""The pitch of the melody over time."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np


def apart(a: float, b: float) -> float:
    """Distance in cents between two notes in Hz, whatever their octaves."""
    gap = 1200 * math.log2(a / b) % 1200
    return min(gap, 1200 - gap)


@dataclass(frozen=True)
class Contour:
    hz: np.ndarray  # NaN where no pitch is heard
    step: float  # seconds between two values

    def transposed(self, by: float) -> Contour:
        """The same melody, `by` cents higher."""
        return replace(self, hz=self.hz * 2 ** (by / 1200))
