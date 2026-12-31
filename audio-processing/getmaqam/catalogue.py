"""The maqamat the app knows, read from catalogue.json.

There, ajnas are in cents above their first note. "Hijaz on 5" starts a jins on the maqam's fifth degree.
Each list under "upper" is one way to complete the octave. Rast and Sikah include the ways of Suznak and Huzam,
which have no entry of their own yet (#10).

The middle step of Hijaz is notated 300 cents but played smaller (https://www.maqamworld.com/en/jins/hijaz.php).
The page gives no size: 270 scored best on the recordings the weights were chosen on.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

FILE = Path(__file__).with_name("catalogue.json")


@dataclass(frozen=True)
class Maqam:
    """Notes are in cents above the tonic."""

    name: str
    lower: str  # the jins that gives the family
    ghammaz: int  # where the first upper jins starts
    scales: tuple[tuple[int, ...], ...]  # from the tonic to the octave, one for each way to complete it


def load(path: Path = FILE) -> tuple[Maqam, ...]:
    written = json.loads(path.read_text("utf-8"))
    return tuple(_maqam(name, entry, written["ajnas"]) for name, entry in written["maqamat"].items())


def _maqam(name: str, entry: dict, ajnas: dict[str, list[int]]) -> Maqam:
    lower = ajnas[entry["lower"]]
    scales = []
    for way in entry["upper"]:
        notes = list(lower)
        for upper in way:
            jins, degree = upper.rsplit(" on ", 1)
            start = notes[int(degree) - 1]
            placed = [start + note for note in ajnas[jins]]
            notes += placed[len(notes) - int(degree) + 1 :]  # only the degrees above those already there
        scales.append(tuple(note for note in notes if note < 1200))
    first = entry["upper"][0][0].rsplit(" on ", 1)[1]
    return Maqam(name, entry["lower"], lower[int(first) - 1], tuple(scales))
