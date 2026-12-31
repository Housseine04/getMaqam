"""HTTP entry point: a recording in, its identification out."""

import os
import shutil
import tempfile
from contextlib import asynccontextmanager

import numpy as np
import soundfile as sf
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from getmaqam import Identification, crepe, identify, notes


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Loads the neural network now, so that the first listener does not wait for it
    with tempfile.NamedTemporaryFile(suffix=".wav") as silence:
        sf.write(silence, np.zeros(crepe.RATE), crepe.RATE)
        silence.flush()
        crepe.track(silence.name)
    yield


app = FastAPI(lifespan=lifespan, title="Maqam Audio Processor")

# The frontend is served from another address
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/")
async def root():
    return {"status": "online", "message": "Maqam Audio Processor is live! Visit /docs for interactive documentation."}


@app.post("/analyze-audio")
async def analyze_audio(file: UploadFile = File(...)):
    if not file.filename.endswith((".wav", ".mp3", ".ogg", ".webm")):
        raise HTTPException(status_code=400, detail="Invalid audio format")

    temp_file_path = f"temp_{file.filename}"
    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        return respond(identify(temp_file_path, track=crepe.track))
    except Exception as e:
        print(f"Error analyzing audio: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)


def respond(identification: Identification) -> dict:
    if not identification.candidates:
        message = "No clear pitch detected. Please try recording closer to the microphone or singing louder."
        return {"status": "error", "message": message}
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
