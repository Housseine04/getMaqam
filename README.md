# [GetMaqam: AI-Powered Arabic Maqam Analyzer](https://get-maqam.vercel.app/)

GetMaqam names the Arabic maqam a recording suggests, whether it is Quran recitation, singing or an instrument. It compares the whole melody with each maqam on every possible tonic, so the performer can start on any note and need not be in tune with A440.

## System Architecture

The project is divided into a high-performance mathematical processing backend and a sleek, modern user interface.

* **Backend API (Python):** Powered by the CREPE neural network in ONNX Runtime, the backend extracts raw frequencies from audio files and compares them with a catalogue of maqamat written from music theory. The API is designed to be served via Uvicorn/FastAPI.
* **Frontend (React):** Records audio in the browser and shows the maqam, its tonic and the other candidates.

## Core Features

* **Neural Pitch Extraction:** The CREPE neural network follows the pitch of one melody at a time. With accompaniment it can lose the melody.
* **Any Tonic, Any Tuning:** Every maqam is compared with the recording on 120 possible tonics, 10 cents apart.
* **Whole Maqam, Not Fragments:** The comparison covers the lower and upper ajnas together.
* **Ranked Candidates:** Each maqam gets a score on its best tonic, and the scores add up to 100%.
* **Human-Readable Outputs:** Tonics are named in Solfège (e.g., "Mi ½♭", "Ré").

### **N.B:** *For more details about the music detection algorithm, please refer to the markdown file under /audio-processing/algo_theory.md*

## The Analysis Pipeline

1. **Contour:** CREPE gives the pitch of the melody 31 times a second.
2. **Pitch profile:** The time spent on each pitch, with octaves merged.
3. **Matching:** The profile is compared with the one theory predicts for each maqam, on every tonic.
4. **Ranking:** Register settles maqamat that share the same notes, such as Rast and Sikah, with a small say for resting notes.

## Accuracy

Measured on real recordings whose maqam is known, with 95% intervals:

<!-- scores -->

| Corpus | Recordings | Right maqam | Right from 30 seconds | Right maqam and tonic | No answer |
|---|---|---|---|---|---|
| Quran recitation | 478 | 91% (89%–94%) | 82% (78%–85%) | – | 0 |
| Cairo Congress 1932 | 97 | 55% (45%–64%) | 44% (35%–54%) | 59% (46%–71%) | 0 |
| Oud solos | 96 | 78% (69%–85%) | 53% (43%–63%) | – | 0 |
| Songs and instrumental pieces | 1260 | 58% (55%–60%) | 36% (34%–39%) | – | 53 |

<!-- /scores -->

* Only recordings in one of the eight maqamat the app knows are scored: 97 of the 258 labelled Cairo recordings, 96 of the 104 oud solos and 1,260 of the 1,511 songs and pieces.
* "From 30 seconds" is the answer for an excerpt cut anywhere in the recording. A quarter of the songs give none, as CREPE is sure of no pitch there. The last column counts whole recordings. The app also refuses those with less than 5 seconds of clear pitch: 8% of the songs, a third of their excerpts.
* The weights of the matcher were chosen on 1,365 of these recordings. On the 566 others it names 124 of 134 recitations, 17 of 31 Cairo recordings, 18 of 27 oud solos and 195 of 374 songs.
* The scores start from published pitch data. Only the songs were tracked with CREPE, in its full size. The app uses the smallest, which names 61 of 64 recitations right where the full size names 60. The order of notes is not published for the oud, so its phrases have no known ending.
* The Quran recitations come from two reciters. The tonic is annotated in 56 of the Cairo recordings, and only those count for maqam and tonic.

[Scores and confusions for each maqam](audio-processing/benchmark/scores.md)

To reproduce them:

```bash
cd audio-processing
pip install -r requirements-dev.txt
python -m pytest           # sung test melodies, no download
python -m benchmark        # downloads 165 MB of pitch data once
python -m benchmark --save # after changing identification: updates the committed scores
```

## Deployment Roadmap

* **Backend:** Docker image without GPU libraries, hosted on a VPS.
* **Database:** PostgreSQL hosted on Neon Cloud.
* **Frontend:** Vite-optimized React build, deployed for public access.

## Resources

Every dataset, paper and pretrained model used to build, train or measure getMaqam, with its repository. No model is trained here so far: CREPE is used as published, the maqamat come from theory, and the weights of the matcher were chosen on recordings of the four corpora below.

| Resource | Used for | Terms |
|---|---|---|
| [CREPE](https://github.com/marl/crepe), by Kim, Salamon, Li and Bello ([paper](https://arxiv.org/abs/1802.06182)), through [torchcrepe](https://github.com/maxrmorrison/torchcrepe), by Morrison | Pretrained pitch tracker. Its smallest version, converted to ONNX, is [in this repository](audio-processing/getmaqam/crepe-tiny.onnx) | [MIT](audio-processing/getmaqam/crepe-tiny.LICENSE.txt) |
| [MaqamNet](https://github.com/Music-Intelligence-Lab/maqamnet), by Bakarji, Allami, El Asal and Abou Jaoude ([paper](https://doi.org/10.5281/zenodo.25466508)) | Source of the pitch data for the corpora below, except OCMR | Code: MIT. Pitch data: none stated |
| [Maqam-478](https://figshare.com/articles/dataset/Maqam478_Qur_anic_Recitations_in_8_different_Maqams/13489359), by Shahriar and Tariq ([paper](https://ieeexplore.ieee.org/document/9496604)) | Benchmark and choice of weights: Quran recitation, pitch tracked with pYIN. The audio of 64 recitations, to choose the pitch tracker | None stated |
| [ORD-CC32](https://doi.org/10.5281/zenodo.15682346), by Bozkurt ([paper](https://arxiv.org/abs/2506.14503)) | Benchmark and choice of weights: Cairo Congress 1932, pitch tracked with the predominant melody method of Atlı and others (2014) | CC BY-NC 4.0 |
| [OCMR](https://doi.org/10.5281/zenodo.21660004), by Traver, Sidiq, Rowe and Eisenberg ([paper](https://doi.org/10.5281/zenodo.25466478)) | Benchmark and choice of weights: songs and instrumental pieces, pitch tracked with CREPE | CC BY-NC 4.0 |
| 104 oud improvisations collected by the authors of MaqamNet, as pitch profiles | Benchmark and choice of weights: oud solos, pitch tracked with pYIN | None stated. The recordings are commercial |
| [MaqamWorld](https://www.maqamworld.com/en/index.php), by Farraj | The ajnas and how they combine, in the [catalogue](audio-processing/getmaqam/catalogue.json) | All rights reserved |

No recording or pitch data is redistributed here. The benchmark downloads it from its source.
