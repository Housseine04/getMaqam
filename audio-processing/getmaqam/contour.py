"""The pitch of the melody over time."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class Contour:
    hz: np.ndarray  # NaN where no pitch is heard
    step: float  # seconds between two values

    def transposed(self, by: float) -> Contour:
        """The same melody, `by` cents higher."""
        return replace(self, hz=self.hz * 2 ** (by / 1200))
