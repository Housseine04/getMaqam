# [GetMaqam: AI-Powered Arabic Maqam Analyzer](https://get-maqam.vercel.app/)

GetMaqam is an advanced, full-stack audio analysis engine designed to detect and classify Middle Eastern Maqamat (musical modes) from raw audio recordings. Built for both solo instrumentals and complex polyphonic orchestrations, this system identifies musical structures by scanning for relative microtonal intervals rather than relying on fixed absolute pitches.

## System Architecture

The project is divided into a high-performance mathematical processing backend and a sleek, modern user interface.

* **Backend API (Python):** Powered by PyTorch and the CREPE neural network, the backend extracts raw frequencies from audio files and processes them through a custom deterministic music-theory algorithm. The API is designed to be served via Uvicorn/FastAPI.
* **Frontend Dashboard (React & Tailwind CSS):** A highly responsive, stateful web interface. It allows users to upload or record audio, displays loading skeletons during server processing, and renders the extracted Maqamat and Solfège roots using dynamic, glassmorphism-styled UI cards.

## Core Features

* **Neural Pitch Extraction:** Utilizes the CREPE convolutional neural network to bypass polyphonic interference, accordion "wet tuning" shimmer, and orchestral noise, successfully isolating pure microtonal frequencies.
* **Transposition Agnostic:** The engine does not guess absolute root notes. It uses a "Sliding Window DNA Scanner" to search for relative interval patterns (Ajnas), so a Maqam can start on any note.
* **Non-Maximum Suppression (NMS) Filtering:** A custom "Janitor" algorithm that cleans up the raw audio data, eliminating vibrato bleed and grouping frequencies into a structurally perfect 24-tone equal temperament (24-TET) array.
* **Proportional Confidence Scoring:** Results are aggregated and normalized using a proportional probability distribution, providing a clean percentage breakdown of all detected Maqamat.
* **Human-Readable Outputs:** Translates complex Modulo-24 integer logic into standard Solfège notation (e.g., "Mi ½♭", "Ré") for an intuitive user experience.

### **N.B:** *For more details about the music detection algorithm, please refer to the markdown file under /audio-processing/algo_theory.md*

## The Analysis Pipeline

1. **Extraction:** A 16kHz audio sample is passed through the PyTorch CREPE model.
2. **De-clustering:** The NMS filter trims the acoustic fat, returning a maximum of 11 core structural notes.
3. **DNA Scanning:** The engine scans adjacent notes for recognized Tetrachord/Trichord intervals (e.g., `3, 3, 4` for Bayati).
4. **Resolution Scoring:** A "Human Listener" heuristic applies a heavy multiplier if the musician intentionally resolves their phrase on the root of the detected DNA.
5. **JSON Delivery:** The data is normalized and sent to the React frontend for visualization.

## Accuracy

Measured on real recordings whose maqam is known, with 95% intervals:

<!-- scores -->

| Corpus | Recordings | Right maqam | Right once transposed | Right maqam and tonic | No answer |
|---|---|---|---|---|---|
| Quran recitation | 478 | 33% (29%–38%) | 31% (27%–35%) | – | 91 |
| Cairo Congress 1932 | 97 | 33% (24%–43%) | 28% (20%–37%) | 25% (16%–38%) | 2 |
| Songs and instrumental pieces | 1260 | 32% (29%–35%) | 27% (25%–30%) | – | 204 |

<!-- /scores -->

* Only recordings in one of the eight maqamat the app knows are scored: 97 of the 258 labelled Cairo recordings and 1,260 of the 1,511 songs and pieces.
* Solo oud is not scored yet.
* The scores start from published pitch data. Only the songs were tracked with CREPE, as the app does.
* The Quran recitations come from two reciters. The tonic is annotated in 56 of the Cairo recordings.

[Scores and confusions for each maqam](audio-processing/benchmark/scores.md)

To reproduce them:

```bash
cd audio-processing
pip install -r requirements-dev.txt
python -m pytest           # sung test melodies, no download
python -m benchmark        # downloads 220 MB of pitch data once
python -m benchmark --save # after changing identification: updates the committed scores
```

## Deployment Roadmap

* **Backend:** Dockerized PyTorch/Uvicorn environment optimized for CPU execution, and querying from Java SpringBoot API hosted on VPS.
* **Database:** PostgreSQL hosted on Neon Cloud.
* **Frontend:** Vite-optimized React build, styled with Tailwind CSS, deployed for public access.

## Resources

Every dataset, paper and pretrained model used to build, train or measure getMaqam, with its repository. No model is trained here so far: CREPE is used as published.

| Resource | Used for | Terms |
|---|---|---|
| [CREPE](https://github.com/marl/crepe), by Kim, Salamon, Li and Bello ([paper](https://arxiv.org/abs/1802.06182)), through [torchcrepe](https://github.com/maxrmorrison/torchcrepe), by Morrison | Pretrained pitch tracker | MIT |
| [MaqamNet](https://github.com/Music-Intelligence-Lab/maqamnet), by Bakarji, Allami, El Asal and Abou Jaoude ([paper](https://doi.org/10.5281/zenodo.25466508)) | Source of the pitch data for the corpora below | Code: MIT. Pitch data: none stated |
| [Maqam-478](https://figshare.com/articles/dataset/Maqam478_Qur_anic_Recitations_in_8_different_Maqams/13489359), by Shahriar and Tariq ([paper](https://ieeexplore.ieee.org/document/9496604)) | Benchmark: Quran recitation, pitch tracked with pYIN | None stated |
| [ORD-CC32](https://doi.org/10.5281/zenodo.15682346), by Bozkurt ([paper](https://arxiv.org/abs/2506.14503)) | Benchmark: Cairo Congress 1932, pitch tracked with the predominant melody method of Atlı and others (2014) | CC BY-NC 4.0 |
| [OCMR](https://doi.org/10.5281/zenodo.21660004), by Traver, Sidiq, Rowe and Eisenberg ([paper](https://doi.org/10.5281/zenodo.25466478)) | Benchmark: songs and instrumental pieces, pitch tracked with CREPE | CC BY-NC 4.0 |
| 104 oud improvisations collected by the authors of MaqamNet, as pitch profiles | Measurements in [ADR 0002](docs/adr/0002-match-whole-pitch-profile.md) | None stated. The recordings are commercial |

No recording or pitch data is redistributed here. The benchmark downloads it from its source.
