"""python -m benchmark: score identification on real recordings and compare with the committed scores."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import corpora, score

HERE = Path(__file__).parent
ANSWERS = HERE / "answers.csv"
SCORES = HERE / "scores.md"
README = HERE.parents[1] / "README.md"
SCORED = ("recitation", "cairo", "ocmr")  # V1 needs the order of notes, which the oud corpus lacks. #8 adds it.


def main() -> int:
    options = argparse.ArgumentParser(prog="python -m benchmark", description=__doc__)
    mode = options.add_mutually_exclusive_group()
    mode.add_argument("--save", action="store_true", help="commit to these scores: rewrite the scores and the README")
    mode.add_argument("--check", action="store_true", help="fail when the committed scores are out of date")
    options.add_argument("--only", nargs="+", choices=SCORED, default=SCORED, help="the others keep their answers")
    options.add_argument("--against", type=Path, default=ANSWERS, help="earlier answers to compare with")
    chosen = options.parse_args()

    references, left_out = corpora.load(chosen.only)
    scored = [score.answer(r) for r in references]
    kept = [a for a in score.parse(ANSWERS.read_text("utf-8")) if a.corpus not in chosen.only]
    answers = sorted(scored + kept, key=lambda a: SCORED.index(a.corpus))
    summary = score.summary(answers)
    files = {
        ANSWERS: score.dump(answers),
        SCORES: f"# Scores\n\nWritten by `python -m benchmark --save`.\n\n{summary}\n{score.by_maqam(answers)}",
        README: _between_markers(README.read_text(encoding="utf-8"), summary),
    }

    print(files[SCORES])
    most = ", ".join(f"{label} {n}" for label, n in left_out.most_common(5))
    print(f"{sum(left_out.values())} recordings left out, their maqam is not in the catalogue: {most}...")
    if chosen.against.exists():
        print("\nSince the earlier answers\n")
        print(score.compare(score.parse(chosen.against.read_text("utf-8")), scored) or "Nothing to compare with.")

    if chosen.save:
        for path, text in files.items():
            path.write_text(text, encoding="utf-8")
    if chosen.check:
        stale = [path.name for path, text in files.items() if not path.exists() or path.read_text("utf-8") != text]
        if stale:
            print(f"\nOut of date: {', '.join(stale)}. Run `python -m benchmark --save` and commit.", file=sys.stderr)
            return 1
    return 0


def _between_markers(text: str, table: str) -> str:
    start, end = "<!-- scores -->\n", "<!-- /scores -->"
    before, rest = text.split(start)
    _, after = rest.split(end)
    return f"{before}{start}\n{table}\n{end}{after}"


if __name__ == "__main__":
    sys.exit(main())
