import io
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import av
import numpy as np
import pytest
from fastapi.testclient import TestClient

import main
from getmaqam import Contour, audio

from .singer import STEP, record, sing, voice, wav

BAYATI = record(sing("Bayati", tonic=146.83 * 2 ** (20 / 1200)))


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as client:
        yield client


def submit(client, recording: bytes):
    """As the page does, from another address."""
    return client.post("/analyze-audio", files={"file": ("recording", recording)}, headers={"Origin": "https://page"})


def test_answers_with_ranked_candidates_and_the_tuning_offset(client):
    answer = submit(client, BAYATI).json()
    best = answer["candidates"][0]
    assert (best["maqam"], best["tonic"]) == ("Bayati", "Ré")
    assert best["tonic_hz"] == pytest.approx(148.5, abs=1)
    assert sum(candidate["score"] for candidate in answer["candidates"]) == pytest.approx(1, abs=0.01)
    assert answer["tuning_offset"] == pytest.approx(20, abs=10)


def test_keeps_the_fields_the_frontend_reads(client):
    answer = submit(client, record(sing("Hijaz", tonic=146.83))).json()
    first = answer["results"][0]
    assert answer["status"] == "success"
    assert first["possible_maqamat"][0] == {"name": "Hijaz", "familyName": "Hijaz"}
    assert (first["hypothesized_tonic_id"], first["root_solfege"]) == (4, "Ré")
    assert sum(result["confidence_score"] for result in answer["results"]) == pytest.approx(100, abs=1)


@pytest.mark.parametrize("tonic", [98, 440], ids=["low", "high"])
def test_hears_low_and_high_voices(client, tonic):
    best = submit(client, record(sing("Bayati", tonic=tonic))).json()["candidates"][0]
    assert (best["maqam"], best["tonic_hz"]) == ("Bayati", pytest.approx(tonic, rel=0.01))


SABA, HUSH = voice(sing("Saba")), voice(sing("Saba"), loudness=0.003)
NOISE = np.random.default_rng(0).normal(0, 0.2, len(SABA))


@pytest.mark.parametrize(
    "recording",
    [wav(HUSH), wav(0 * SABA, SABA), wav(HUSH + 0.2), wav(0.4 * SABA + NOISE)],
    ids=["quiet", "on one side only", "a microphone with an offset", "a noisy room"],
)
def test_hears_a_voice_in_poor_conditions(client, recording):
    best = submit(client, recording).json()["candidates"][0]
    assert (best["maqam"], best["tonic_hz"]) == ("Saba", pytest.approx(220, rel=0.01))


def test_reads_the_longest_take_the_page_makes():
    take = Contour(np.full(round(299.9 / STEP), np.nan), STEP)
    assert len(audio.load(io.BytesIO(record(take, rate=8000)), 8000)) == round(299.9 * 8000)


def test_six_seconds_of_melody_are_enough_and_two_in_a_minute_are_not(client):
    melody = sing("Bayati").hz
    melody = melody[~np.isnan(melody)]
    assert submit(client, record(Contour(melody[:600], STEP))).status_code == 200
    minute = Contour(np.append(melody[:200], np.full(5800, np.nan)), STEP)
    assert submit(client, record(minute)).json()["code"] == "silent"


def test_the_same_recording_always_gets_the_same_answer(client):
    assert submit(client, BAYATI).json() == submit(client, BAYATI).json()


@pytest.mark.parametrize(
    ("container", "codec"),
    [("webm", "libopus"), ("ogg", "libopus"), ("mp4", "aac"), ("mp3", "libmp3lame")],
    ids=["Chrome and Firefox", "ogg", "Safari", "mp3"],
)
def test_reads_what_browsers_record_and_people_upload(client, container, codec):
    assert submit(client, encode(BAYATI, container, codec)).json()["candidates"][0]["maqam"] == "Bayati"


@pytest.mark.parametrize(
    ("recording", "status", "code"),
    [
        (b"not a recording", 415, "unreadable"),
        (wav(np.zeros(500), rate=1_500_000_000), 415, "unreadable"),
        (record(Contour(np.full(round(301 / STEP), np.nan), STEP), rate=8000), 413, "too_long"),
        (record(Contour(np.full(300, 220.0), STEP)), 422, "too_short"),
        (record(Contour(np.full(1000, np.nan), STEP)), 422, "silent"),
    ],
    ids=["unreadable", "too fast", "too long", "too short", "silent"],
)
def test_says_why_it_refuses_a_recording(client, recording, status, code):
    answer = submit(client, recording)
    assert (answer.status_code, answer.json()["code"]) == (status, code)
    assert answer.json()["message"]
    assert answer.headers["Access-Control-Allow-Origin"] == "*"


def test_an_unexpected_error_is_an_answer_too_and_gives_its_place_back(client, monkeypatch):
    def broken(recording):
        raise RuntimeError

    with monkeypatch.context() as broken_tracker:
        broken_tracker.setattr(main.crepe, "track", broken)
        for _ in range(main.WORKERS + main.QUEUE):
            answer = submit(client, BAYATI)
            assert (answer.status_code, answer.json()["code"]) == (500, "failed")
            assert answer.headers["Access-Control-Allow-Origin"] == "*"
    assert submit(client, BAYATI).status_code == 200


def test_the_pitch_tracker_reports_to_no_one(tmp_path):
    """ONNX Runtime keeps an identifier in the home folder when it does."""
    folder = Path(main.__file__).parent
    subprocess.run([sys.executable, "-c", "import getmaqam.crepe"], cwd=folder, env={"HOME": str(tmp_path)}, check=True)
    assert list(tmp_path.iterdir()) == []


def test_a_damaged_moment_does_not_spoil_a_recording(client):
    damaged = bytearray(encode(BAYATI, "mp3", "libmp3lame"))
    damaged[50_000:50_400] = bytes(400)
    assert submit(client, bytes(damaged)).json()["candidates"][0]["maqam"] == "Bayati"


def test_answers_others_during_analyses_and_refuses_when_the_queue_is_full(client, monkeypatch):
    places = main.WORKERS + main.QUEUE
    finish, waiting = threading.Event(), threading.Semaphore(0)

    def slow(recording):
        waiting.release()
        finish.wait(20)
        return sing("Rast")

    monkeypatch.setattr(main.crepe, "track", slow)
    with ThreadPoolExecutor(places) as listeners:
        answers = [listeners.submit(submit, client, b"") for _ in range(places)]
        try:
            assert all(waiting.acquire(timeout=10) for _ in range(main.WORKERS))
            assert client.get("/").status_code == 200
            deadline = time.monotonic() + 10
            while not main.places.locked():
                assert time.monotonic() < deadline
            refused = submit(client, b"")
        finally:
            finish.set()
    assert (refused.status_code, refused.json()["code"]) == (503, "busy")
    assert 0 < int(refused.headers["Retry-After"]) <= 60
    assert "Retry-After" in refused.headers["Access-Control-Expose-Headers"]
    assert {answer.result().status_code for answer in answers} == {200}


def encode(recording: bytes, container: str, codec: str) -> bytes:
    file = io.BytesIO()
    with av.open(io.BytesIO(recording)) as source, av.open(file, "w", format=container) as target:
        stream = target.add_stream(codec, rate=48000)
        for frame in source.decode(audio=0):
            target.mux(stream.encode(frame))
        target.mux(stream.encode(None))
    return file.getvalue()
