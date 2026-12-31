import io
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

import main
from getmaqam import Contour

from .singer import sing


@pytest.fixture
def submit(monkeypatch):
    """Submits a recording that the pitch tracker hears as this contour."""

    def submit(contour):
        def track(path):
            assert Path(path).read_bytes()
            return contour

        monkeypatch.setattr(main.crepe, "track", track)
        with TestClient(main.app) as client:
            return client.post("/analyze-audio", files={"file": ("clip.webm", io.BytesIO(b"audio"))}).json()

    return submit


def test_answers_with_ranked_candidates_and_the_tuning_offset(submit):
    answer = submit(sing("Bayati", tonic=146.83 * 2 ** (20 / 1200)))
    best = answer["candidates"][0]
    assert (best["maqam"], best["tonic"]) == ("Bayati", "Ré")
    assert best["tonic_hz"] == pytest.approx(148.5, abs=1)
    assert answer["tuning_offset"] == pytest.approx(20, abs=10)


def test_keeps_the_fields_the_frontend_reads(submit):
    answer = submit(sing("Hijaz", tonic=146.83))
    first = answer["results"][0]
    assert answer["status"] == "success"
    assert first["possible_maqamat"][0] == {"name": "Hijaz", "familyName": "Hijaz"}
    assert (first["hypothesized_tonic_id"], first["root_solfege"]) == (4, "Ré")
    assert sum(result["confidence_score"] for result in answer["results"]) == pytest.approx(100, abs=1)


def test_silence_is_an_error_with_a_message(submit):
    answer = submit(Contour(np.full(100, np.nan), 0.032))
    assert answer["status"] == "error" and "No clear pitch" in answer["message"]
