import random
from dataclasses import replace

import numpy as np
import pytest

from benchmark import score
from benchmark.corpora import Reference
from getmaqam import Candidate, Contour, Identification


def always(maqam, tonic):
    """An identification that ignores the recording."""
    return lambda recording, track: Identification((Candidate(maqam, tonic, 1.0),), track(recording))


def recording(maqam="Rast", tonic=None):
    return Reference("cairo", "one", maqam, Contour(np.array([220.0]), 0.01), tonic)


@pytest.mark.parametrize("heard", [438.0, 442.0])
def test_a_tonic_in_another_octave_is_right(heard):
    assert score.answer(recording(tonic=220.0), always("Rast", heard)).tonic == "right"


def test_the_right_maqam_on_the_wrong_note_is_not_fully_right():
    answers = [score.answer(recording(tonic=220.0), always("Rast", 247.0))]
    assert answers[0].right and answers[0].tonic == "wrong"
    assert "| 100% (21%–100%) | 100% (21%–100%) | 0% (0%–79%) | 0 |" in score.summary(answers)


def test_no_answer_is_wrong_and_counted():
    nothing = score.answer(recording(), lambda recording, track: Identification((), track(recording)))
    assert not nothing.right
    assert score.summary([nothing]).rstrip().endswith("| – | 1 |")
    assert "no answer 1" in score.by_maqam([nothing])


def test_an_excerpt_is_scored_apart():
    def knows_only_whole_recordings(recording, track):
        contour = track(recording)
        maqam = "Rast" if len(contour.hz) == 10_000 else "Sikah"
        return Identification((Candidate(maqam, 220.0, 1.0),), contour)

    whole = replace(recording(), contour=Contour(np.full(10_000, 220.0), 0.01))
    answers = [score.answer(whole, knows_only_whole_recordings)]
    assert "| 100% (21%–100%) | 0% (0%–79%) |" in score.summary(answers)


def test_an_excerpt_is_cut_anywhere():
    contour = Contour(np.arange(10_000.0), 0.01)
    cuts = [score.excerpt(contour, random.Random(seed)).hz for seed in range(200)]
    assert {len(cut) for cut in cuts} == {3000}
    assert min(cut[0] for cut in cuts) < 500 and max(cut[-1] for cut in cuts) > 9500


def test_an_excerpt_of_a_short_recording_is_all_of_it():
    contour = Contour(np.arange(50.0), 0.01)
    assert len(score.excerpt(contour, random.Random(0)).hz) == 50


def test_an_octave_up_doubles_the_pitch():
    assert Contour(np.array([220.0]), 0.01).transposed(1200).hz[0] == pytest.approx(440)


def test_compares_recording_by_recording():
    before = [score.Answer("cairo", str(i), "Rast", "Sikah", "", "") for i in range(8)]
    after = [score.Answer("cairo", str(i), "Rast", "Rast" if i else "Sikah", "", "") for i in range(8)]
    assert score.compare(before, after) == "Cairo Congress 1932: 7 fixed, 0 broken (p = 0.016)"


def test_a_corpus_never_scored_before_is_not_compared():
    assert score.compare([], [score.Answer("cairo", "one", "Rast", "Rast", "", "")]) == ""


@pytest.mark.parametrize("wins, losses, p", [(0, 0, 1.0), (5, 5, 1.0), (10, 0, 2 / 1024)])
def test_sign_test(wins, losses, p):
    assert score.sign_test(wins, losses) == pytest.approx(p)


def test_answers_survive_being_saved():
    answers = [score.Answer("cairo", 'CD 1/02. "A", b', "Rast", "", "Saba", "wrong")]
    assert score.parse(score.dump(answers)) == answers


def test_reads_answers_saved_with_other_columns():
    [old] = score.parse("corpus,id,maqam,said,transposed,tonic\ncairo,one,Rast,Rast,Saba,right\n")
    assert old == score.Answer("cairo", "one", "Rast", "Rast", "", "right")
