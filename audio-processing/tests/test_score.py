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


def test_a_transposed_copy_is_scored_apart():
    def knows_only_a(recording, track):
        contour = track(recording)
        maqam = "Rast" if contour.hz[0] == 220 else "Sikah"
        return Identification((Candidate(maqam, 220.0, 1.0),), contour)

    answers = [score.answer(recording(), knows_only_a)]
    assert "| 100% (21%–100%) | 0% (0%–79%) |" in score.summary(answers)


def test_transposes_by_up_to_half_an_octave():
    heard = []

    def listen(recording, track):
        heard.append(track(recording).hz[0])
        return Identification((), track(recording))

    for number in range(50):
        score.answer(replace(recording(), id=str(number)), listen)
    moved = 1200 * np.log2(np.array(heard[1::2]) / 220)
    assert 300 < abs(moved).max() <= 600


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
