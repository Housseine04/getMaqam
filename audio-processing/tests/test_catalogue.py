import json

import numpy as np
import pytest

from getmaqam import catalogue

from .singer import SCALES


def test_knows_the_eight_maqamat():
    assert {maqam.name for maqam in catalogue.load()} == set(SCALES)


@pytest.mark.parametrize("maqam", catalogue.load(), ids=lambda maqam: maqam.name)
def test_agrees_with_the_sung_scales(maqam):
    notes, ghammaz = SCALES[maqam.name]
    assert maqam.ghammaz == notes[ghammaz]
    assert any(np.allclose(scale, notes, atol=20) for scale in maqam.scales)


def test_an_upper_jins_starts_on_its_degree_and_stops_at_the_octave(tmp_path):
    written = {
        "ajnas": {"Saba": [0, 150, 300, 400], "Hijaz": [0, 115, 385, 500], "Ajam": [0, 200, 400, 500, 700]},
        "maqamat": {"Saba": {"lower": "Saba", "upper": [["Hijaz on 3", "Ajam on 6"], ["Ajam on 3"]]}},
    }
    (tmp_path / "catalogue.json").write_text(json.dumps(written))
    [saba] = catalogue.load(tmp_path / "catalogue.json")
    assert saba.ghammaz == 300
    assert saba.scales == ((0, 150, 300, 400, 685, 800, 1000), (0, 150, 300, 400, 700, 800, 1000))
