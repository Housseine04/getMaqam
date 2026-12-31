"""Reference recordings, read from published pitch data.

The data is downloaded and never committed: its terms are in the README's Resources.
"""

from __future__ import annotations

import csv
import hashlib
import pickle
import shutil
import subprocess
import time
import unicodedata
import urllib.error
import urllib.request
import zipfile
import zlib
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from getmaqam import Contour

DATA = Path(__file__).parent / "data"

MAQAMNET = "https://github.com/Music-Intelligence-Lab/maqamnet.git"
COMMIT = "a6554e4f4cfa0ed741fffddfb6b7ccdc291ba5e8"  # git checks the content against this hash
PYIN_STEP = 256 / 22050
CAIRO_STEP = 0.01  # from the paper of the original dataset; MaqamNet reads these files with the pYIN step

OCMR = "https://zenodo.org/records/21660004/files"
OCMR_TABLE, OCMR_PITCH = "metadata.csv", "ocmr_pitch_crepe.zip"
OCMR_SHA256 = {
    OCMR_TABLE: "ab89c6cdfd2a0c1da40bbd4f4f02dc122bc33e61077e4b8711d0f9537d4e3c23",
    OCMR_PITCH: "7e790914182058bfc5f28c13b60c254428a42c82608b6332fdef56db7bf5f38e",
}
OCMR_STEP = 0.01
OCMR_REPEATS = {f"ocmr-{number:04}" for number in (*range(939, 948), 767, 768)}  # published twice in OCMR
OCMR_REPEATS |= {"ocmr-0291", "ocmr-0292", "ocmr-0293"}  # also among the oud solos

# Every spelling of the maqamat in the catalogue. Other labels are left out and counted.
MAQAMAT = {
    "ajam": "Ajam",
    "ajam ushayran": "Ajam",
    "bayat": "Bayati",
    "bayati": "Bayati",
    "bayyati": "Bayati",
    "hijaz": "Hijaz",
    "kurd": "Kurd",
    "nahawand": "Nahawand",
    "rast": "Rast",
    "saba": "Saba",
    "segah": "Sikah",
    "seka": "Sikah",
    "sikah": "Sikah",
}


@dataclass(frozen=True)
class Reference:
    """A recording whose maqam is known."""

    corpus: str
    id: str
    maqam: str
    contour: Contour
    tonic: float | None = None  # Hz


def load(names: Iterable[str], data: Path = DATA) -> tuple[list[Reference], Counter]:
    """The reference recordings of these corpora, and how many were left out for each unknown label.

    What is not in `data` yet is downloaded.
    """
    references, left_out = [], Counter()
    for corpus in names:
        for name, label, contour, tonic in READERS[corpus](data):
            maqam = MAQAMAT.get(label.lower())
            if maqam:
                references.append(Reference(corpus, name, maqam, contour, tonic))
            else:
                left_out[label] += 1
    return references, left_out


Row = tuple[str, str, Contour, float | None]  # name, label, contour, tonic in Hz


def recitation(data: Path) -> Iterator[Row]:
    """Maqam-478: Quran recitation by two reciters."""
    for path in sorted((_maqamnet(data) / "maqam478/pitch_cache").glob("*.npy")):
        yield path.stem, path.stem.split("_")[0], _contour(np.load(path, allow_pickle=False), PYIN_STEP), None


def cairo(data: Path) -> Iterator[Row]:
    """Cairo Congress 1932: singers and ensembles, some with an annotated tonic."""
    folder = _maqamnet(data) / "cairo_congress"
    # The table and the file names encode accents differently
    files = {_name(p.relative_to(folder).with_suffix("")): p for p in folder.rglob("*.pickle")}
    with open(folder / "allfiles_metadata.csv", encoding="utf-8", newline="") as table:
        for row in csv.DictReader(table):
            path = files.get(_name(row["path"]))
            if path:
                hz = read_pickle(path)["pitch_makam"]
                tonic = float(row["tonic_Hz"]) if row["tonic_Hz"].strip() else None
                yield _name(row["path"]), row["mode"], _contour(hz, CAIRO_STEP), tonic


def oud(data: Path) -> Iterator[Row]:
    """Solo oud improvisations, published as pitch profiles only.

    Their pitches are drawn from the profile of each fortieth of the recording. Their order inside a fortieth is
    unknown, so each stands alone between silences: nothing passes for a steady note.
    """
    for path in sorted((_maqamnet(data) / "arabic_oud/histograms").glob("*.npz")):
        with np.load(path, allow_pickle=False) as profile:
            wide = profile["window_hist_unwrapped"].astype(int)  # 40 windows x 240 steps of 20 cents from 55 Hz
            fine = profile["pc_hist_240"].reshape(60, 4) + 1e-9  # the same 20 cents in 5-cent steps, octaves merged
        rng = np.random.default_rng(zlib.crc32(path.stem.encode()))
        windows = []
        for counts in wide:
            steps = rng.permutation(np.repeat(np.arange(240), counts))
            shares = np.cumsum(fine[steps % 60], axis=1)
            within = (rng.random(len(steps))[:, None] * shares[:, -1:] > shares).sum(axis=1)
            windows.append(20 * steps + 5 * within + 2.5)
        hz = 55 * 2 ** (np.concatenate(windows) / 1200)
        alone = np.stack([hz, np.full(len(hz), np.nan)], axis=1).ravel()
        yield path.stem, path.stem.split("--")[0], Contour(alone, PYIN_STEP / 2), None


def ocmr(data: Path) -> Iterator[Row]:
    """Open Corpus for Arabic Maqam Recognition: commercial songs and instrumental pieces, most with accompaniment."""
    folder = data / "ocmr"
    for name, sha256 in OCMR_SHA256.items():
        if not (folder / name).exists():
            _download(f"{OCMR}/{name}", sha256, folder / name)
    with (
        zipfile.ZipFile(folder / OCMR_PITCH) as pitch,
        open(folder / OCMR_TABLE, encoding="utf-8", newline="") as table,
    ):
        files = {Path(name).stem: name for name in pitch.namelist()}
        for row in csv.DictReader(table):
            if row["id"] not in OCMR_REPEATS:
                frames = np.fromstring(pitch.read(files[row["id"]]), sep=" ")
                hz, confidence = frames.reshape(-1, 2).T
                yield row["id"], row["maqam"], _contour(np.where(confidence > 0.5, hz, 0), OCMR_STEP), None


READERS = {"recitation": recitation, "cairo": cairo, "oud": oud, "ocmr": ocmr}


def _maqamnet(data: Path) -> Path:
    """The folder with MaqamNet's pitch data, about 70 MB."""
    target = data / COMMIT
    if not target.exists():
        partial = data / "partial"  # so that an interrupted download is never taken for a complete one
        partial.mkdir(parents=True, exist_ok=True)

        def git(*args: str) -> None:
            subprocess.run(["git", "-C", str(partial), *args], check=True)

        git("init", "--quiet")
        git("fetch", "--quiet", "--depth", "1", MAQAMNET, COMMIT)
        git("checkout", "--quiet", "--force", "FETCH_HEAD")
        partial.rename(target)
    return target / "data"


def _download(url: str, sha256: str, target: Path, tries: int = 30) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    for left in reversed(range(tries)):
        try:
            with urllib.request.urlopen(url, timeout=60) as source, open(partial, "wb") as file:
                shutil.copyfileobj(source, file)
            break
        except urllib.error.HTTPError as refused:
            if refused.code != 429 or not left:
                raise
            wait = int(refused.headers.get("Retry-After") or 120)
            print(f"Zenodo is busy. Trying {target.name} again in {wait} s.")
            time.sleep(wait)
    if hashlib.sha256(partial.read_bytes()).hexdigest() != sha256:
        raise ValueError(f"{url} has changed since the committed scores")
    partial.rename(target)


def _contour(hz: np.ndarray, step: float) -> Contour:
    hz = np.asarray(hz, dtype=float)
    return Contour(np.where(hz > 0, hz, np.nan), step)


def _name(path: Path | str) -> str:
    return unicodedata.normalize("NFC", str(path))


class _ArraysOnly(pickle.Unpickler):
    """A pickle can run code. This reads those that hold numpy arrays, and refuses anything else."""

    ALLOWED = {
        ("numpy", "ndarray"),
        ("numpy", "dtype"),
        ("numpy.core.multiarray", "_reconstruct"),
        ("numpy._core.multiarray", "_reconstruct"),  # its name since numpy 2
    }

    def find_class(self, module: str, name: str):
        if (module, name) not in self.ALLOWED:
            raise pickle.UnpicklingError(f"refused {module}.{name}")
        return super().find_class(module, name)


def read_pickle(path: Path) -> dict[str, np.ndarray]:
    with open(path, "rb") as file:
        return _ArraysOnly(file).load()
