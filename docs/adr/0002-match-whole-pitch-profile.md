---
status: accepted
date: 2026-12-31
---

# Identify the maqam from the whole pitch profile

V1 rounds pitches to A440 quarter tones, then searches them for lower-jins intervals. V2 compares the whole pitch profile with each maqam's profile at every transposition, so tuning needs no correction and the upper jins counts.

| Real recordings, correct maqam | Recitation (478) | Oud (96) |
|---|---|---|
| V1 interval search | 37% | not measurable |
| Profiles from theory | 63% | 58% |
| Nearest labelled recordings, same corpora | 93% | 65% |
| Nearest labelled recordings, trained on the other corpus | 55% | 49% |

Measured on the pitch data published with [MaqamNet](https://github.com/Music-Intelligence-Lab/maqamnet). The oud data has no note order, which V1 needs.

## Considered options

- **Patch the interval search.** Rejected: fixing tuning and pitch noise still left it at about half on synthetic clips, and it ignores the upper jins.
- **Classify audio features with a neural network**, as in [Shahriar and Tariq, 2021](https://ieeexplore.ieee.org/document/9496604), who report 95.7% on Quran recitation. Rejected for now: in their dataset each maqam sits near one absolute pitch. A classifier we trained on absolute pitch got 80%, and 21% once the same recitations were transposed. It also gives no tonic.
- **Learn on top of the profiles**, as MaqamNet does, reporting about 80% across three corpora. Deferred: it fits behind the same interface once we have enough labelled recordings.

## Consequences

- Twins have identical profiles, so the tonic needs separate evidence such as resting notes. The last note is a weak hint only: recordings often stop mid-phrase.
- Every published score states whether training and test recordings came from the same corpus.
