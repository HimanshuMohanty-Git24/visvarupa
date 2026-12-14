#!/usr/bin/env python3
"""Check the Wikibooks transcription against an independent witness, chapter by chapter.

The point is to catch two different failures:

* **wrong text** — a chapter that does not match its witness chapter;
* **wrong number** — a chapter that matches its neighbour better than its own slot.

For every chapter *n* the script reports 8-gram coverage against witness *n*,
*n-1* and *n+1*. A clean transcription shows a high diagonal (~0.95+) and a
clearly lower off-diagonal. Anything else is a finding, not a rounding error.

Usage
-----
    python3 packs/guru-charitra/tools/verify_wikibooks.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coverage import grams, norm  # noqa: E402
from order_chapters import witness_chapters  # noqa: E402


def cov(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a) if a else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--texts", default="data/raw/guru-charitra/wikibooks")
    ap.add_argument("--witness", default="data/raw/guru-charitra/144_suvratsut_ccbynd_djvu.txt")
    ap.add_argument("--out", default="packs/guru-charitra/reports/wikibooks-verify.json")
    args = ap.parse_args()

    witness = witness_chapters(Path(args.witness).read_text(encoding="utf-8"))
    wg = {c["n"]: grams(norm(c["text"])) for c in witness}

    rows = []
    for n in range(1, 53):
        path = Path(args.texts) / f"{n}.txt"
        if not path.exists():
            rows.append({"chapter": n, "error": "missing file"})
            continue
        g = grams(norm(path.read_text(encoding="utf-8")))
        ovis = len(path.read_text(encoding="utf-8").splitlines())
        wm = next((c["markers"] for c in witness if c["n"] == n), None)
        row = {
            "chapter": n,
            "ovis": ovis,
            "witness_markers": wm,
            "delta_vs_witness": (ovis - wm) if wm is not None else None,
            "self": round(cov(g, wg.get(n, set())), 4),
            "prev": round(cov(g, wg.get(n - 1, set())), 4) if n > 1 else None,
            "next": round(cov(g, wg.get(n + 1, set())), 4) if n < 52 else None,
        }
        row["verdict"] = (
            "ok"
            if row["self"] >= 0.85 and (row["prev"] is None or row["self"] > row["prev"] + 0.2)
            else "check"
        )
        rows.append(row)

    scored = [r for r in rows if "self" in r]
    mean = sum(r["self"] for r in scored) / len(scored) if scored else 0.0
    flagged = [r["chapter"] for r in scored if r["verdict"] != "ok"]
    deltas = [(r["chapter"], r["delta_vs_witness"]) for r in scored if r["delta_vs_witness"] is not None]
    worst = sorted(deltas, key=lambda kv: -abs(kv[1]))[:6]
    report = {
        "witness": args.witness,
        "texts": args.texts,
        "mean_self": round(mean, 4),
        "flagged": flagged,
        "worst_count_deltas": worst,
        "rows": rows,
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"chapters {len(scored)}  mean self-coverage {mean:.3f}  flagged {flagged}")
    print(f"largest ovi-count gaps vs witness: {worst}")
    for r in rows:
        if r.get("error"):
            print(f"  {r['chapter']:>2}  MISSING")
            continue
        mark = "  <-- check" if r["verdict"] != "ok" else ""
        print(
            f"  {r['chapter']:>2}  {r['ovis']:>3} ovis (witness {r['witness_markers']}, Δ{r['delta_vs_witness']:+d})"
            f"  self {r['self']:.3f}  prev {str(r['prev']):>5}  next {str(r['next']):>5}{mark}"
        )


if __name__ == "__main__":
    main()
