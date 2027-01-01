"""The app's pitch tracker: CREPE, a neural network, in its smallest size."""

from __future__ import annotations

import os
from pathlib import Path
from typing import BinaryIO

import numpy as np

from . import audio
from .contour import Contour

os.environ["ORT_DISABLE_TELEMETRY"] = "1"  # its official builds describe the server to Microsoft at every start
import onnxruntime  # noqa: E402

RATE = 16000  # Hz, the rate CREPE was trained on
WINDOW, HOP = 1024, 512  # samples the network sees at once, samples between two pitches
BATCH = 64  # windows
PITCHES = 1997.379 + 20 * np.arange(360)  # cents above 10 Hz, one for each output of the network
LOWEST, HIGHEST = 63, 304  # Do 2 to Do 6, as outputs of the network
SURE = 0.5  # windows less certain than this count as silence
THREADS = 2

_options = onnxruntime.SessionOptions()
_options.intra_op_num_threads = THREADS
_network = onnxruntime.InferenceSession(Path(__file__).with_name("crepe-tiny.onnx"), _options)


def track(recording: str | Path | BinaryIO) -> Contour:
    sound = np.pad(audio.load(recording, RATE), WINDOW // 2)
    windows = np.lib.stride_tricks.sliding_window_view(sound, WINDOW)[::HOP]
    certainty = np.concatenate([_listen(windows[i : i + BATCH]) for i in range(0, len(windows), BATCH)])
    certainty[:, :LOWEST] = certainty[:, HIGHEST:] = 0

    # The network answers in steps of 20 cents. The outputs around the highest one tell where in between the pitch is.
    peak = certainty.argmax(axis=1)
    around = np.clip(peak[:, None] + np.arange(-4, 5), 0, len(PITCHES) - 1)
    weights = np.take_along_axis(certainty, around, axis=1)
    cents = (weights * PITCHES[around]).sum(axis=1) / weights.sum(axis=1)
    return Contour(np.where(certainty.max(axis=1) > SURE, 10 * 2 ** (cents / 1200), np.nan), HOP / RATE)


def _listen(windows: np.ndarray) -> np.ndarray:
    windows = windows - windows.mean(axis=1, keepdims=True)
    windows /= np.maximum(windows.std(axis=1, ddof=1, keepdims=True), 1e-10)
    return _network.run(None, {"windows": windows})[0]
