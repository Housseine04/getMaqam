# How getMaqam names a maqam

## What it listens for

A **maqam** starts from a resting note, the **tonic**, and is built from **ajnas** (singular: jins), groups of three to five neighbouring notes. A jins is known by the steps between its notes, not by the notes themselves. Bayati begins with two steps of three quarter tones and one of four, whether it starts on Do or on Sol.

Steps are measured in **cents**: 100 to a semitone, 50 to a quarter tone.

| Lower jins | Notes, in cents above the tonic |
|---|---|
| Rast | 0, 200, 350, 500, 700 |
| Bayati | 0, 150, 300, 500 |
| Hijaz | 0, 115, 385, 500 |
| Nahawand | 0, 200, 300, 500, 700 |

The middle step of Hijaz is notated 300 cents but [played smaller](https://www.maqamworld.com/en/jins/hijaz.php). The page gives no size: 270 scored best on the recordings the weights were chosen on. The full list, with the upper ajnas that complete each octave, is in [catalogue.json](getmaqam/catalogue.json).

## 1. Follow the melody

[CREPE](https://github.com/marl/crepe), a neural network trained to hear pitch, gives the pitch of the melody 31 times a second. Moments it is unsure about count as silence.

## 2. Measure the time spent on each note

With octaves merged, the time spent on each pitch draws the recording's **pitch profile**: peaks on the notes of the maqam, valleys between them. Nothing is rounded to a piano key or a quarter tone, so a singer who is not in tune with A440 loses nothing.

## 3. Try every maqam on every tonic

Theory predicts a profile for each maqam: the tonic most prominent, then the **ghammaz**, where the upper jins starts, then the other notes. getMaqam slides each one along the 120 possible tonics, 10 cents apart, and measures how well it agrees with the recording.

## 4. Tell twins apart

Rast on Do, Bayati on Ré and Sikah on Mi ½♭ use the same notes, so their profiles agree almost equally well. Two habits of melodies help:

- **Register**: a melody stays between just below its tonic and about an octave and a half above it.
- **Rest**: phrases often end on the tonic, sometimes on the ghammaz. It weighs little and settles close calls only.

## 5. Score the candidates

Each maqam becomes a candidate on its best tonic. The scores add up to 100%.
