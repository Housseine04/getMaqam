import pytest

from getmaqam import notes


def test_names_the_nearest_quarter_tone():
    scale = {130.8: "Do", 146.8: "Ré", 160.1: "Mi ½♭", 174.6: "Fa", 196: "Sol", 220: "La", 240: "Si ½♭"}
    assert {hz: notes.name(hz) for hz in scale} == scale


@pytest.mark.parametrize("hz, offset", [(440, 0), (445, 20), (435, -20)])
def test_the_offset_is_positive_above_the_note(hz, offset):
    assert notes.offset(hz) == pytest.approx(offset, abs=1)


def test_a_note_just_below_do_is_do():
    assert notes.name(261.6 * 2 ** (-10 / 1200)) == "Do"


@pytest.mark.parametrize("above_do", range(25, 1200, 50))
def test_halfway_between_two_notes_the_name_and_the_offset_agree(above_do):
    do = 440 * 2 ** (-900 / 1200)
    hz = do * 2 ** (above_do / 1200)
    named = do * 2 ** (50 * notes.NAMES.index(notes.name(hz)) / 1200)
    assert notes.apart(hz, named * 2 ** (notes.offset(hz) / 1200)) == pytest.approx(0, abs=1e-6)


def test_octaves_do_not_count_as_distance():
    assert notes.apart(110, 440) == 0
    assert notes.apart(220, 220 * 2 ** (1180 / 1200)) == pytest.approx(20)
