#!/usr/bin/env python3
"""Per-chapter coverage of a Guru Charitra transcription, measured with 8-grams.

The point of this script is to answer one question honestly: *which* chapters of
a given OCR text are actually present? Chapter headings and colophons are the
least reliable part of an OCR scan, so they cannot be trusted as a completeness
check. Instead the script takes a clean transcription as a content witness,
splits it into chapters, and measures what fraction of each chapter's Devanagari
8-grams occur anywhere in the source text.

8-grams are long enough that a chapter which is absent scores near zero, while a
chapter that is present but OCR-damaged still scores high, because most grams
survive the noise.

Usage
-----
    python3 packs/guru-charitra/tools/coverage.py \
        data/raw/guru-charitra/chitrashala_cc0_djvu.txt
    python3 packs/guru-charitra/tools/coverage.py --all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from order_chapters import witness_chapters  # noqa: E402

DEV_ONLY = re.compile(r"[^\u0900-\u097F]+")
N = 8


def norm(text: str) -> str:
    return DEV_ONLY.sub("", text)


def grams(s: str, n: int = N) -> set[str]:
    return {s[i : i + n] for i in range(len(s) - n + 1)}


def coverage(source_text: str, witness_text: str) -> dict:
    src = grams(norm(source_text))
    chapters = witness_chapters(witness_text)
    rows = []
    for c in chapters:
        g = grams(norm(c["text"]))
        hit = len(g & src)
        rows.append(
            {"chapter": c["n"], "ordinal": c["ordinal"], "markers": c["markers"], "coverage": round(hit / len(g), 4) if g else 0.0}
        )
    total = sum(r["coverage"] for r in rows) / len(rows) if rows else 0.0
    return {"mean_coverage": round(total, 4), "chapters": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("sources", nargs="*")
    ap.add_argument("--witness", default="data/raw/guru-charitra/144_suvratsut_ccbynd_djvu.txt")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default="packs/guru-charitra/reports/coverage.json")
    args = ap.parse_args()

    if args.all:
        args.sources = sorted(str(p) for p in Path("data/raw/guru-charitra").glob("*_djvu.txt"))

    witness_text = Path(args.witness).read_text(encoding="utf-8")
    result = {"witness": args.witness, "n": N, "sources": {}}
    for src in args.sources:
        text = Path(src).read_text(encoding="utf-8")
        result["sources"][Path(src).name] = coverage(text, witness_text)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for name, r in result["sources"].items():
        weak = [c["chapter"] for c in r["chapters"] if c["coverage"] < 0.5]
        print(f"{name:42} mean {r['mean_coverage']:.3f}  chapters<50%: {weak}")


if __name__ == "__main__":
    main()
