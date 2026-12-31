"""V1's interval search, callable on a contour so that the benchmark can score it. Removed by #8."""

from __future__ import annotations

import contextlib
import io

import numpy as np

import analyzer

from .contour import Contour

STEP = 512 / 16000  # V1 reads one pitch every 32 ms
LOWEST, HIGHEST = 65.4, 1046.5  # and only between C2 and C6

# The rows V1 loads from the Java service, where each maqam has the name of its lower jins.
AJNAS = {
    "4,3,3": "Rast",
    "3,3,4": "Bayati",
    "2,6,2": "Hijaz",
    "4,2,4": "Nahawand",
    "4,4,2": "Ajam",
    "2,4,4": "Kurd",
    "3,3,2": "Saba",
    "3,4": "Sikah",
}


def search(contour: Contour) -> list[tuple[str, float, float]]:
    """(maqam, tonic in Hz, score) for each match, best first."""
    analyzer.AJNAS_CACHE.update({intervals: {"id": name, "name": name} for intervals, name in AJNAS.items()})
    hz = contour.hz[np.arange(0, len(contour.hz), STEP / contour.step).astype(int)]
    hz = hz[(hz >= LOWEST) & (hz <= HIGHEST)]
    if not len(hz):
        return []
    with contextlib.redirect_stdout(io.StringIO()):
        found = analyzer.analyze_audio_pipeline(hz)
    return [
        (match["base_jins"], 440 * 2 ** ((match["hypothesized_tonic_id"] / 2 - 9) / 12), match["confidence_score"])
        for match in found.get("results", [])
    ]
