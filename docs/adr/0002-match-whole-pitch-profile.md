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

Measured by a prototype, before the benchmark existed, on the pitch data published with [MaqamNet](https://github.com/Music-Intelligence-Lab/maqamnet). The benchmark reads the same data slightly differently: its scores are below. The oud data has no note order, which V1 needs.

## As built

Each maqam has one profile, from theory. Profiles alone often confuse twins. Two more kinds of evidence point to the tonic: the register of the melody, and the notes its phrases rest on. Scored with the benchmark:

| Right maqam | Recitation (478) | Cairo (97) | Oud (96) | Songs (1,260) |
|---|---|---|---|---|
| V1 | 33% | 33% | not measurable | 32% |
| Profile | 73% | 46% | 77% | 53% |
| + register | 90% | 55% | 78% | 58% |
| + resting notes | 91% | 55% | 78% | 58% |

Resting notes fix 20 real recordings and break 19. They stay because without them one sung test Sikah in five is called Bayati.

The weights were chosen on 1,365 recordings. On the 566 set aside until then: 93%, 55%, 67% and 52%. All 53 songs without a clear pitch are among those; without them the songs reach 61%.

## Considered options

- **Patch the interval search.** Rejected: fixing tuning and pitch noise still left it at about half on synthetic clips, and it ignores the upper jins.
- **Classify audio features with a neural network**, as in [Shahriar and Tariq, 2021](https://ieeexplore.ieee.org/document/9496604), who report 95.7% on Quran recitation. Rejected for now: in their dataset each maqam sits near one absolute pitch. A classifier we trained on absolute pitch got 80%, and 21% once the same recitations were transposed. It also gives no tonic.
- **Learn on top of the profiles**, as MaqamNet does, reporting about 80% across three corpora. Deferred: it fits behind the same interface once we have enough labelled recordings. Profiles we learned lost about three points on corpora they had not seen, and learned weights gained nothing.
- **More kinds of evidence**: steady moments weighing more than glides, the last ten seconds counted twice, a penalty for Saba with a perfect fourth. Left out: each adds half a point or less, and together two to three on whole recordings but nothing clear on 30-second excerpts.
- **The order of notes, or a vote between sections of the recording.** Rejected: no gain over one profile.

## Consequences

- The last note alone is a weak hint: recordings often stop mid-phrase.
- Every published score states whether training and test recordings came from the same corpus.
