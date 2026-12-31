"""Notes in Hz, in cents and by name."""

from __future__ import annotations

import math

A440_ABOVE_DO = 900  # cents

# One name for each quarter tone from Do
NAMES = (
    *("Do", "Do ½♯", "Do ♯", "Ré ½♭", "Ré", "Ré ½♯", "Ré ♯", "Mi ½♭"),
    *("Mi", "Mi ½♯", "Fa", "Fa ½♯", "Fa ♯", "Sol ½♭", "Sol", "Sol ½♯"),
    *("Sol ♯", "La ½♭", "La", "La ½♯", "Si ♭", "Si ½♭", "Si", "Do ½♭"),
)


def apart(a: float, b: float) -> float:
    """Distance in cents between two notes in Hz, whatever their octaves."""
    gap = 1200 * math.log2(a / b) % 1200
    return min(gap, 1200 - gap)


def quarter_tone(hz: float) -> int:
    """The nearest quarter tone above Do, from 0 to 23."""
    return round(_above_do(hz) / 50) % 24


def name(hz: float) -> str:
    """The name of the nearest quarter tone."""
    return NAMES[quarter_tone(hz)]


def offset(hz: float) -> float:
    """Cents between a note and the nearest quarter tone, positive when the note is higher."""
    above = _above_do(hz)
    return above - 50 * round(above / 50)


def _above_do(hz: float) -> float:
    return 1200 * math.log2(hz / 440) + A440_ABOVE_DO
