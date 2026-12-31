"""Turns identifications of reference recordings into scores."""

from __future__ import annotations

import csv
import io
import math
import random
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from getmaqam import Contour, Identification, apart, identify

from .corpora import Reference

TONIC_TOLERANCE = 50  # cents
EXCERPT = 30  # seconds
CORPORA = {
    "recitation": "Quran recitation",
    "cairo": "Cairo Congress 1932",
    "oud": "Oud solos",
    "ocmr": "Songs and instrumental pieces",
}


@dataclass(frozen=True)
class Answer:
    """What identification said about one reference recording."""

    corpus: str
    id: str
    maqam: str  # the right one
    said: str  # the first candidate, or "" when there was none
    excerpt: str  # the first candidate for an excerpt cut anywhere in the recording
    tonic: str  # "right", "wrong", or "" when the tonic is not annotated

    @property
    def right(self) -> bool:
        return self.said == self.maqam


def answer(reference: Reference, identify: Callable[..., Identification] = identify) -> Answer:
    def first(contour: Contour):
        found = identify(contour, track=lambda stored: stored).candidates
        return found[0] if found else None

    best = first(reference.contour)
    clip = first(excerpt(reference.contour, random.Random(reference.id)))
    tonic = ""
    if reference.tonic:
        tonic = "right" if best and apart(best.tonic, reference.tonic) <= TONIC_TOLERANCE else "wrong"
    return Answer(
        reference.corpus,
        reference.id,
        reference.maqam,
        best.maqam if best else "",
        clip.maqam if clip else "",
        tonic,
    )


def excerpt(contour: Contour, chance: random.Random) -> Contour:
    """What someone submits who records part of a performance."""
    length = round(EXCERPT / contour.step)
    start = chance.randint(0, max(len(contour.hz) - length, 0))
    return replace(contour, hz=contour.hz[start : start + length])


def summary(answers: Iterable[Answer]) -> str:
    """One line per corpus."""
    lines = [
        f"| Corpus | Recordings | Right maqam | Right from {EXCERPT} seconds | Right maqam and tonic | No answer |",
        "|---|---|---|---|---|---|",
    ]
    for corpus, group in _by_corpus(answers):
        annotated = [a for a in group if a.tonic]
        lines.append(
            f"| {CORPORA[corpus]} | {len(group)} | {_share(sum(a.right for a in group), len(group))} "
            f"| {_share(sum(a.excerpt == a.maqam for a in group), len(group))} "
            f"| {_share(sum(a.right and a.tonic == 'right' for a in annotated), len(annotated))} "
            f"| {sum(not a.said for a in group)} |"
        )
    return "\n".join(lines) + "\n"


def by_maqam(answers: Iterable[Answer]) -> str:
    """How often each maqam is found, and what it is mistaken for."""
    parts = []
    for corpus, group in _by_corpus(answers):
        parts += [
            f"### {CORPORA[corpus]}\n",
            "| Maqam | Recordings | Right | Most often mistaken for |",
            "|---|---|---|---|",
        ]
        for maqam in sorted({a.maqam for a in group}):
            own = [a for a in group if a.maqam == maqam]
            wrong = Counter(a.said or "no answer" for a in own if not a.right).most_common(3)
            parts.append(
                f"| {maqam} | {len(own)} | {_share(sum(a.right for a in own), len(own), interval=False)} "
                f"| {', '.join(f'{name} {n}' for name, n in wrong)} |"
            )
        parts.append("")
    return "\n".join(parts)


def compare(before: Iterable[Answer], after: Iterable[Answer]) -> str:
    """Which recordings a change fixed and broke, and whether that could be luck."""
    old = {(a.corpus, a.id): a for a in before}
    lines = []
    for corpus, group in _by_corpus(after):
        pairs = [(old[a.corpus, a.id], a) for a in group if (a.corpus, a.id) in old]
        if not pairs:
            continue
        fixed = sum(b.right and not a.right for a, b in pairs)
        broken = sum(a.right and not b.right for a, b in pairs)
        lines.append(f"{CORPORA[corpus]}: {fixed} fixed, {broken} broken (p = {sign_test(fixed, broken):.2g})")
    return "\n".join(lines)


def sign_test(wins: int, losses: int) -> float:
    """How likely a split at least this uneven is if the change makes no difference."""
    n = wins + losses
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n)


def _by_corpus(answers: Iterable[Answer]):
    answers = list(answers)
    for corpus in dict.fromkeys(a.corpus for a in answers):
        yield corpus, [a for a in answers if a.corpus == corpus]


def _share(part: int, whole: int, interval: bool = True) -> str:
    """A percentage with its 95% Wilson interval."""
    if not whole:
        return "–"
    p, z = part / whole, 1.96
    if not interval:
        return f"{p:.0%}"
    centre = p + z * z / (2 * whole)
    spread = z * math.sqrt(p * (1 - p) / whole + z * z / (4 * whole * whole))
    scale = 1 + z * z / whole
    return f"{p:.0%} ({(centre - spread) / scale:.0%}–{(centre + spread) / scale:.0%})"


def dump(answers: Iterable[Answer]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(Answer.__dataclass_fields__)
    writer.writerows([getattr(a, field) for field in Answer.__dataclass_fields__] for a in answers)
    return out.getvalue()


def parse(text: str) -> list[Answer]:
    """Answers saved before a column existed have it empty."""
    fields = Answer.__dataclass_fields__
    return [Answer(*[row.get(field, "") for field in fields]) for row in csv.DictReader(io.StringIO(text))]
