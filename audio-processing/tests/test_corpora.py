import csv
import os
import pickle
import unicodedata

import numpy as np
import pytest

from benchmark import corpora


@pytest.fixture
def source(tmp_path):
    """The published layout, with one or two recordings per corpus."""
    recitation = tmp_path / "maqam478/pitch_cache"
    recitation.mkdir(parents=True)
    np.save(recitation / "Seka_Seka_00.npy", np.array([0.0, 220.0, 221.0]))

    disc = tmp_path / "cairo_congress/CD 1"
    disc.mkdir(parents=True)
    on_disk = unicodedata.normalize("NFD", "01. Mélodie")
    with open(disc / f"{on_disk}.pickle", "wb") as file:
        pickle.dump({"pitch_makam": np.array([np.nan, 135.0])}, file)
    with open(tmp_path / "cairo_congress/allfiles_metadata.csv", "w", encoding="utf-8", newline="") as file:
        table = csv.writer(file)
        table.writerow(["path", "mode", "tonic_Hz"])
        table.writerow([unicodedata.normalize("NFC", "CD 1/01. Mélodie"), "bayati", "135.2"])
        table.writerow(["CD 1/02. Not published", "NA", ""])

    oud = tmp_path / "arabic_oud/histograms"
    oud.mkdir(parents=True)
    wide = np.zeros((40, 240), np.float32)
    wide[:, 60] = 5  # an octave above 55 Hz
    fine = np.zeros(240, np.float32)
    fine[2] = 200  # 10 to 15 cents above it
    np.savez(oud / "hijazkar--Someone--Taqsim.npz", window_hist_unwrapped=wide, pc_hist_240=fine)
    np.savez(oud / "rast--Someone--Taqsim.npz", window_hist_unwrapped=wide, pc_hist_240=fine)
    return tmp_path


def load_one(source, corpus):
    [reference], _ = corpora.load(source, [corpus])
    return reference


def test_spellings_become_catalogue_names_and_the_rest_is_counted(source):
    references, left_out = corpora.load(source, corpora.READERS)
    assert [(r.corpus, r.maqam) for r in references] == [("recitation", "Sikah"), ("cairo", "Bayati"), ("oud", "Rast")]
    assert left_out == {"hijazkar": 1}


def test_unvoiced_frames_have_no_pitch(source):
    recitation = load_one(source, "recitation")
    assert np.isnan(recitation.contour.hz[0]) and recitation.contour.hz[1] == 220


def test_cairo_files_are_found_whatever_the_accent_encoding(source):
    cairo = load_one(source, "cairo")
    assert cairo.tonic == 135.2


def test_oud_contours_keep_the_published_profile(source):
    oud = load_one(source, "oud")
    assert len(oud.contour.hz) == 200
    assert 1200 * np.log2(oud.contour.hz / 110) == pytest.approx(12.5)


def test_refuses_a_pickle_that_runs_code(tmp_path):
    class Attack:
        def __reduce__(self):
            return os.system, (f"touch {tmp_path / 'ran'}",)

    path = tmp_path / "attack.pickle"
    path.write_bytes(pickle.dumps({"pitch_makam": Attack()}))
    with pytest.raises(pickle.UnpicklingError, match="refused"):
        corpora.read_pickle(path)
    assert not (tmp_path / "ran").exists()
