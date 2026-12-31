"""HTTP entry point: a recording in, its identification out."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import BinaryIO

import numpy as np
from fastapi import FastAPI, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from getmaqam import Identification, audio, crepe, identify, notes

SHORTEST = 5  # seconds of clear pitch
WORKERS, QUEUE = 2, 4  # recordings analysed at the same time, recordings waiting for their turn
RETRY = 10  # seconds

# The code is for programs, the message for the listener
REFUSALS = {
    "unreadable": (415, "This file could not be read. WAV, MP3, OGG, WebM and MP4 recordings can."),
    "too_long": (413, f"Too long. A recording can last {audio.LONGEST // 60} minutes."),
    "too_short": (422, f"Too short. Record at least {SHORTEST} seconds of melody."),
    "silent": (422, f"Under {SHORTEST} seconds of clear pitch. Sing longer, louder or closer to the microphone."),
    "busy": (503, "Too many recordings at once. Try again in a moment."),
    "failed": (500, "Something went wrong on the server. Try again in a moment."),
}

app = FastAPI(title="Maqam Audio Processor")

# The frontend is served from another address
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], expose_headers=["Retry-After"]
)

workers = ThreadPoolExecutor(WORKERS)
places = asyncio.Semaphore(WORKERS + QUEUE)


@app.get("/")
async def root():
    return {"status": "online", "message": "Maqam Audio Processor is live! Visit /docs for interactive documentation."}


@app.post("/analyze-audio")
async def analyze_audio(file: UploadFile):
    if places.locked():
        return refuse("busy", {"Retry-After": str(RETRY)})
    async with places:
        try:
            return await asyncio.get_running_loop().run_in_executor(workers, analyze, file.file)
        except Exception:  # FastAPI's own answer would lack the header that lets the page read it
            logging.exception("An analysis failed")
            return refuse("failed")


def analyze(recording: BinaryIO) -> dict | JSONResponse:
    try:
        identification = identify(recording, track=crepe.track)
    except audio.Unreadable:
        return refuse("unreadable")
    except audio.TooLong:
        return refuse("too_long")
    heard = ~np.isnan(identification.contour.hz)
    if heard.sum() * identification.contour.step < SHORTEST:
        return refuse("too_short" if heard.mean() > 0.5 else "silent")
    return respond(identification)


def refuse(code: str, headers: dict[str, str] | None = None) -> JSONResponse:
    status, message = REFUSALS[code]
    return JSONResponse({"status": "error", "code": code, "message": message}, status, headers)


def respond(identification: Identification) -> dict:
    return {
        "status": "success",
        "candidates": [
            {"maqam": c.maqam, "tonic": notes.name(c.tonic), "tonic_hz": round(c.tonic, 2), "score": round(c.score, 3)}
            for c in identification.candidates
        ],
        "tuning_offset": round(identification.tuning_offset),
        # What the frontend still reads, until #13
        "matches_found": len(identification.candidates),
        "results": [
            {
                "base_jins": c.maqam,
                "possible_maqamat": [{"name": c.maqam, "familyName": c.maqam}],
                "hypothesized_tonic_id": notes.quarter_tone(c.tonic),
                "root_solfege": notes.name(c.tonic),
                "confidence_score": round(100 * c.score, 1),
            }
            for c in identification.candidates
        ],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
