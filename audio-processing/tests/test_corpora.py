import csv
import hashlib
import io
import os
import pickle
import unicodedata
import urllib.error
import zipfile

import numpy as np
import pytest

from benchmark import corpora


@pytest.fixture
def data(tmp_path):
    """What the downloads leave behind, with one or two recordings per corpus."""
    maqamnet = tmp_path / corpora.COMMIT / "data"
    recitation = maqamnet / "maqam478/pitch_cache"
    recitation.mkdir(parents=True)
    np.save(recitation / "Seka_Seka_00.npy", np.array([0.0, 220.0, 221.0]))

    disc = maqamnet / "cairo_congress/CD 1"
    disc.mkdir(parents=True)
    on_disk = unicodedata.normalize("NFD", "01. Mélodie")
    with open(disc / f"{on_disk}.pickle", "wb") as file:
        pickle.dump({"pitch_makam": np.array([np.nan, 135.0])}, file, protocol=4)  # as the corpus does
    with open(maqamnet / "cairo_congress/allfiles_metadata.csv", "w", encoding="utf-8", newline="") as file:
        table = csv.writer(file)
        table.writerow(["path", "mode", "tonic_Hz"])
        table.writerow([unicodedata.normalize("NFC", "CD 1/01. Mélodie"), "bayati", "135.2"])
        table.writerow(["CD 1/02. Not published", "NA", ""])

    oud = maqamnet / "arabic_oud/histograms"
    oud.mkdir(parents=True)
    wide = np.zeros((40, 240), np.float32)
    wide[:, 60] = 5  # an octave above 55 Hz
    fine = np.zeros(240, np.float32)
    fine[2] = 200  # 10 to 15 cents above it
    np.savez(oud / "hijazkar--Someone--Taqsim.npz", window_hist_unwrapped=wide, pc_hist_240=fine)
    np.savez(oud / "rast--Someone--Taqsim.npz", window_hist_unwrapped=wide, pc_hist_240=fine)

    songs = tmp_path / "ocmr"
    songs.mkdir()
    repeated = min(corpora.OCMR_REPEATS)
    with open(songs / corpora.OCMR_TABLE, "w", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows([["id", "maqam"], ["ocmr-0001", "Bayyati"], [repeated, "Kurd"]])
    with zipfile.ZipFile(songs / corpora.OCMR_PITCH, "w") as pitch:
        pitch.writestr("pitch_crepe/Bayyati/ocmr-0001.pitch", "220.0 0.9\n300.0 0.2\n")
        pitch.writestr(f"pitch_crepe/Kurd/{repeated}.pitch", "220.0 0.9\n")
    return tmp_path


def load_one(data, corpus):
    [reference], _ = corpora.load([corpus], data)
    return reference


def test_spellings_become_catalogue_names_and_the_rest_is_counted(data):
    references, left_out = corpora.load(corpora.READERS, data)
    found = [(r.corpus, r.maqam) for r in references]
    assert found == [("recitation", "Sikah"), ("cairo", "Bayati"), ("oud", "Rast"), ("ocmr", "Bayati")]
    assert left_out == {"hijazkar": 1}


def test_unvoiced_frames_have_no_pitch(data):
    recitation = load_one(data, "recitation")
    assert np.isnan(recitation.contour.hz[0]) and recitation.contour.hz[1] == 220


def test_uncertain_frames_have_no_pitch(data):
    song = load_one(data, "ocmr")
    assert song.contour.hz[0] == 220 and np.isnan(song.contour.hz[1])


def test_cairo_files_are_found_whatever_the_accent_encoding(data):
    cairo = load_one(data, "cairo")
    assert cairo.tonic == 135.2


def test_oud_contours_keep_the_published_profile_and_no_steady_note(data):
    pitch, silence = load_one(data, "oud").contour.hz.reshape(-1, 2).T
    assert len(pitch) == 200
    assert 1200 * np.log2(pitch / 110) == pytest.approx(12.5)
    assert np.isnan(silence).all()


def test_a_busy_server_is_asked_again_after_the_wait_it_wants(tmp_path, monkeypatch):
    waits = []
    replies = [urllib.error.HTTPError("", 429, "", {"Retry-After": "7"}, None), io.BytesIO(b"pitch")]

    def reply(*_, **__):
        answer = replies.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(corpora.urllib.request, "urlopen", reply)
    monkeypatch.setattr(corpora.time, "sleep", waits.append)
    corpora._download("https://example.org/pitch", hashlib.sha256(b"pitch").hexdigest(), tmp_path / "data/pitch")
    assert waits == [7]
    assert (tmp_path / "data/pitch").read_bytes() == b"pitch"


def test_a_changed_file_is_refused(tmp_path):
    (tmp_path / "published").write_bytes(b"other pitch")
    with pytest.raises(ValueError, match="has changed"):
        url = (tmp_path / "published").as_uri()
        corpora._download(url, hashlib.sha256(b"pitch").hexdigest(), tmp_path / "data/pitch")
    assert not (tmp_path / "data/pitch").exists()


def test_refuses_a_pickle_that_runs_code(tmp_path):
    class Attack:
        def __reduce__(self):
            return os.system, (f"touch {tmp_path / 'ran'}",)

    path = tmp_path / "attack.pickle"
    path.write_bytes(pickle.dumps({"pitch_makam": Attack()}))
    with pytest.raises(pickle.UnpicklingError, match="refused"):
        corpora.read_pickle(path)
    assert not (tmp_path / "ran").exists()
