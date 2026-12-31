"""What anyone who submits a recording can rely on."""

import numpy as np
import pytest

from getmaqam import Contour, apart, identify

from .singer import SCALES, sing

DO, SOL = 261.63, 392.0
v1_fails = pytest.mark.xfail(strict=True, raises=AssertionError, reason="V1 search, replaced by #8")


def name(contour):
    found = identify(contour, track=lambda stored: stored).candidates
    return found[0].maqam if found else None


def named(**how):
    """What each maqam is called when it is sung this way."""
    return {maqam: name(sing(maqam, **how)) for maqam in SCALES}


def right():
    return {maqam: maqam for maqam in SCALES}


def test_names_every_maqam():
    assert named(tonic=DO) == right()


@pytest.mark.parametrize("off", [pytest.param(-25, marks=v1_fails), -10, 10, pytest.param(25, marks=v1_fails)])
def test_a_singer_need_not_match_a440(off):
    assert named(tonic=DO * 2 ** (off / 1200)) == right()


@v1_fails
def test_vibrato_does_not_change_the_answer():
    assert named(tonic=DO, vibrato=40) == right()


@v1_fails
def test_a_recording_may_stop_mid_phrase():
    assert named(tonic=DO, stop_early=True) == right()


@v1_fails
def test_finds_the_tonic():
    for maqam in SCALES:
        best = identify(sing(maqam, tonic=SOL), track=lambda stored: stored).candidates[0]
        assert apart(best.tonic, SOL) <= 50, maqam


def test_the_same_recording_gives_the_same_answer():
    contour = sing("Bayati", vibrato=30)
    answers = {identify(contour, track=lambda stored: stored).candidates for _ in range(5)}
    assert len(answers) == 1


def test_silence_has_no_maqam():
    assert name(Contour(np.full(500, np.nan), 0.01)) is None
