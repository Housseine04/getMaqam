"""The app's pitch tracker: the CREPE neural network."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .contour import Contour

RATE = 16000  # Hz, the rate CREPE was trained on
HOP = 512  # samples between two pitches
LOWEST, HIGHEST = 65.4, 1046.5  # Do 2 to Do 6
SURE = 0.5  # frames less certain than this count as silence


def track(recording: str | Path) -> Contour:
    # Imported here so that tests and the benchmark need no neural network
    import librosa
    import torch
    import torchcrepe

    audio, _ = librosa.load(recording, sr=RATE)
    hz, confidence = torchcrepe.predict(
        torch.tensor(audio).unsqueeze(0),
        RATE,
        hop_length=HOP,
        fmin=LOWEST,
        fmax=HIGHEST,
        model="full",
        batch_size=2048,
        device="cpu",
        return_harmonicity=True,
    )
    hz, confidence = hz.squeeze(0).numpy(), confidence.squeeze(0).numpy()
    return Contour(np.where(confidence > SURE, hz, np.nan), HOP / RATE)
