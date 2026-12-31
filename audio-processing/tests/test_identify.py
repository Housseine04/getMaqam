"""What anyone who submits a recording can rely on."""

import numpy as np
import pytest

from getmaqam import Contour, apart, catalogue, identify

from .singer import SCALES, play, sing

DO, SOL = 261.63, 392.0


def hear(contour):
    return identify(contour, track=lambda stored: stored)


def named(**how):
    """What each maqam is called when it is sung this way."""
    return {maqam: hear(sing(maqam, **how)).candidates[0].maqam for maqam in SCALES}


def right():
    return {maqam: maqam for maqam in SCALES}


@pytest.mark.parametrize("off", [-25, 0, 10, 25])
def test_a_singer_need_not_match_a440(off):
    assert named(tonic=DO * 2 ** (off / 1200)) == right()


def test_vibrato_does_not_change_the_answer():
    assert named(tonic=DO, vibrato=40) == right()


def test_a_recording_may_stop_mid_phrase():
    assert named(tonic=DO, stop_early=True) == right()


@pytest.mark.parametrize("maqam, scale", [(maqam.name, scale) for maqam in catalogue.load() for scale in maqam.scales])
def test_names_a_scale_played_up_and_down(maqam, scale):
    assert hear(play(scale)).candidates[0].maqam == maqam


def test_finds_the_tonic():
    for maqam in SCALES:
        assert apart(hear(sing(maqam, tonic=SOL)).candidates[0].tonic, SOL) <= 15, maqam


@pytest.mark.parametrize("by", [-1733.3, -4.9, 7.7, 350, 1200])
def test_transposing_moves_the_tonic_and_nothing_else(by):
    sung = [sing(maqam, vibrato=30, stop_early=True) for maqam in SCALES]
    played = [play(scale) for maqam in catalogue.load() for scale in maqam.scales]
    for contour in sung + played:
        before, after = hear(contour), hear(contour.transposed(by))
        assert [c.maqam for c in after.candidates] == [c.maqam for c in before.candidates]
        assert [c.score for c in after.candidates] == pytest.approx([c.score for c in before.candidates])
        moved = [1200 * np.log2(a.tonic / b.tonic) for a, b in zip(after.candidates, before.candidates, strict=True)]
        assert moved == pytest.approx([by] * len(moved))


def test_measures_the_tuning_offset():
    assert hear(sing("Rast", tonic=DO * 2 ** (20 / 1200))).tuning_offset == pytest.approx(20, abs=10)


def test_every_maqam_is_a_candidate_and_the_scores_add_up():
    candidates = hear(sing("Hijaz")).candidates
    assert {c.maqam for c in candidates} == set(SCALES)
    assert sum(c.score for c in candidates) == pytest.approx(1)
    assert [c.score for c in candidates] == sorted((c.score for c in candidates), reverse=True)


def test_the_same_recording_gives_the_same_answer():
    contour = sing("Bayati", vibrato=30)
    assert len({hear(contour).candidates for _ in range(5)}) == 1


def test_silence_has_no_maqam():
    silence = hear(Contour(np.full(500, np.nan), 0.01))
    assert silence.candidates == () and silence.tuning_offset is None


def test_a_single_note_is_not_an_error():
    assert hear(Contour(np.full(500, 220.0), 0.01)).candidates
