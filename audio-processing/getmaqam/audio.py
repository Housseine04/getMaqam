"""Reads the sound of a recording, whatever its format."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO

import av
import numpy as np

LONGEST = 5 * 60  # seconds
FASTEST = 1_000_000  # samples a second: a few bytes can claim a billion, which takes gigabytes to convert
FORMATS = "wav,mp3,ogg,webm,mp4"  # the decoder knows hundreds more, some of which open other files or addresses


class Unreadable(ValueError):
    """Not a recording in one of the FORMATS."""


class TooLong(ValueError):
    """Lasts more than LONGEST."""


def load(recording: str | Path | BinaryIO, rate: int) -> np.ndarray:
    """One channel, `rate` samples a second."""
    parts, length = [], 0
    try:
        with av.open(recording, "r", options={"format_whitelist": FORMATS}) as container:
            for part in _parts(container, rate):
                parts.append(part)
                length += len(part)
                if length > LONGEST * rate:
                    raise TooLong
    except (av.FFmpegError, IndexError) as problem:  # IndexError: a video without sound
        raise Unreadable from problem
    if not parts:
        raise Unreadable
    return np.concatenate(parts)


def _parts(container: av.container.InputContainer, rate: int) -> Iterator[np.ndarray]:
    resamplers = {}
    for packet in container.demux(audio=0):
        try:
            frames = packet.decode()
        except av.InvalidDataError:
            continue  # one damaged moment does not spoil the rest
        for frame in frames:
            if frame.sample_rate > FASTEST:
                raise Unreadable
            # Damage can change the format midway, which a resampler refuses
            kind = (frame.format.name, frame.layout.name, frame.sample_rate)
            if kind not in resamplers:
                # With more threads it is slower, and they outlive the recording
                resamplers[kind] = av.AudioResampler("flt", "mono", rate, threads=1)
            for part in resamplers[kind].resample(frame):
                yield part.to_ndarray()[0]
