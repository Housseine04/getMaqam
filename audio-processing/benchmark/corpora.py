"""Reference recordings, read from the pitch data published with MaqamNet.

The data is downloaded and never committed: most of it has no stated licence.
"""

from __future__ import annotations

import csv
import pickle
import subprocess
import unicodedata
import zlib
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from getmaqam import Contour

DATA = Path(__file__).parent / "data"
SOURCE = "https://github.com/Music-Intelligence-Lab/maqamnet.git"
COMMIT = "a6554e4f4cfa0ed741fffddfb6b7ccdc291ba5e8"  # git checks the content against this hash

PYIN_STEP = 256 / 22050
CAIRO_STEP = 0.01  # from the paper of the original dataset; MaqamNet reads these files with the pYIN step

# Every spelling of the maqamat in the catalogue. Other labels are left out and counted.
MAQAMAT = {
    "ajam": "Ajam",
    "ajam ushayran": "Ajam",
    "bayat": "Bayati",
    "bayati": "Bayati",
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


def fetch(data: Path = DATA) -> Path:
    """Download the corpora once, about 70 MB."""
    target = data / COMMIT
    if not target.exists():
        partial = data / "partial"  # so that an interrupted download is never taken for a complete one
        partial.mkdir(parents=True, exist_ok=True)

        def git(*args: str) -> None:
            subprocess.run(["git", "-C", str(partial), *args], check=True)

        git("init", "--quiet")
        git("fetch", "--quiet", "--depth", "1", SOURCE, COMMIT)
        git("checkout", "--quiet", "--force", "FETCH_HEAD")
        partial.rename(target)
    return target / "data"


def load(source: Path, names: Iterable[str]) -> tuple[list[Reference], Counter]:
    """The reference recordings of these corpora, and how many were left out for each unknown label."""
    references, left_out = [], Counter()
    for corpus in names:
        for name, label, contour, tonic in READERS[corpus](source):
            maqam = MAQAMAT.get(label.lower())
            if maqam:
                references.append(Reference(corpus, name, maqam, contour, tonic))
            else:
                left_out[label] += 1
    return references, left_out


Row = tuple[str, str, Contour, float | None]  # name, label, contour, tonic in Hz


def recitation(source: Path) -> Iterator[Row]:
    """Maqam-478: Quran recitation by two reciters."""
    for path in sorted((source / "maqam478/pitch_cache").glob("*.npy")):
        yield path.stem, path.stem.split("_")[0], _contour(np.load(path, allow_pickle=False), PYIN_STEP), None


def cairo(source: Path) -> Iterator[Row]:
    """Cairo Congress 1932: singers and ensembles, some with an annotated tonic."""
    folder = source / "cairo_congress"
    # The table and the file names encode accents differently
    files = {_name(p.relative_to(folder).with_suffix("")): p for p in folder.rglob("*.pickle")}
    with open(folder / "allfiles_metadata.csv", encoding="utf-8", newline="") as table:
        for row in csv.DictReader(table):
            path = files.get(_name(row["path"]))
            if path:
                hz = read_pickle(path)["pitch_makam"]
                tonic = float(row["tonic_Hz"]) if row["tonic_Hz"].strip() else None
                yield _name(row["path"]), row["mode"], _contour(hz, CAIRO_STEP), tonic


def oud(source: Path) -> Iterator[Row]:
    """Solo oud improvisations, published as pitch profiles only.

    Their notes are drawn from the profile of each fortieth of the recording. The order of notes inside
    a fortieth is unknown, so phrase endings carry no information here.
    """
    for path in sorted((source / "arabic_oud/histograms").glob("*.npz")):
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
        yield path.stem, path.stem.split("--")[0], Contour(55 * 2 ** (np.concatenate(windows) / 1200), PYIN_STEP), None


READERS = {"recitation": recitation, "cairo": cairo, "oud": oud}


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
