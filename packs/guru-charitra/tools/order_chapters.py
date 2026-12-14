#!/usr/bin/env python3
"""Order the OCR chapter units against a clean structural witness.

The source text (`ramchandra_20190516`) is an OCR scan whose pages were bound or
imaged out of order: some chapter units sit in the wrong place, and 13 colophons
were destroyed by OCR, so the chapter number is unreadable for them.

This script does **not** guess. It matches every OCR unit to a chapter of a clean
transcription of the same work (the SUVRATSUT 2017 upload on archive.org), using
4-gram text similarity, and it accepts a match only when two conditions hold:

* similarity >= ``--min-sim`` (0.30), and
* the best chapter beats the runner-up by >= ``--min-margin`` (0.08).

A chapter claimed by more than one unit keeps its best unit; the others are
reported as duplicates. A unit that clears neither test is reported as
unmatched. Nothing is forced into a slot to make the numbers look complete.

The witness is used for **structure only** — no text is copied out of it — and it
is never redistributed (CC BY-ND 3.0).

Outputs
-------
``reports/chapter-order.json``
    Per unit: accepted chapter, similarity, runner-up, margin, and whether the
    unit's own surviving colophon agrees.

``--structure``
    Rewrites ``corpus/gc.structure.json`` to list the accepted chapters in
    canonical order (metadata only, no verses).

``--apply``
    Additionally writes ``corpus/gc/<chapter>.jsonl``. Refused unless every
    chapter 1..52 is covered exactly once, because a partial spine must not be
    mistaken for a complete one.

Usage
-----
    python3 packs/guru-charitra/tools/order_chapters.py
    python3 packs/guru-charitra/tools/order_chapters.py --structure
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_spine import INVOC, parse  # noqa: E402

DEV_ONLY = re.compile(r"[^\u0900-\u097F]+")


def fingerprint(text: str) -> set[str]:
    """4-gram set over Devanagari-only text; robust to OCR letter swaps."""
    s = DEV_ONLY.sub("", text)
    return {s[i : i + 4] for i in range(len(s) - 3)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def witness_chapters(text: str) -> list[dict]:
    """Split the clean witness on its chapter invocations, in file order.

    The witness prints each chapter with the invocation ``श्रीगणेशाय नमः``, which
    is a more reliable separator than its ordinals (`अडतीसावा` / `अडतिसावा` are
    both used for adhyāya 38).
    """
    starts = [m.start() for m in INVOC.finditer(text)]
    chapters = []
    for i, (a, b) in enumerate(zip(starts, starts[1:] + [len(text)]), 1):
        heading = re.search(r"अध्याय\s+([\u0900-\u097F]{2,25})\s*$", text[max(0, a - 80) : a])
        body = text[a:b]
        chapters.append(
            {
                "n": i,
                "ordinal": heading.group(1) if heading else None,
                "text": body,
                "markers": len(re.findall(r"॥\s*[०-९]{1,4}\s*॥", body)),
            }
        )
    return chapters


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/guru-charitra/ramchandra_20190516_djvu.txt")
    ap.add_argument("--witness", default="data/raw/guru-charitra/144_suvratsut_ccbynd_djvu.txt")
    ap.add_argument("--pack", default="packs/guru-charitra")
    ap.add_argument("--min-sim", type=float, default=0.30)
    ap.add_argument("--min-margin", type=float, default=0.08)
    ap.add_argument("--structure", action="store_true", help="write corpus/gc.structure.json")
    ap.add_argument("--apply", action="store_true", help="also write corpus/gc/<chapter>.jsonl (needs full coverage)")
    args = ap.parse_args()

    pack = Path(args.pack)
    ocr_text = Path(args.raw).read_text(encoding="utf-8")
    wit_text = Path(args.witness).read_text(encoding="utf-8")

    units, dropped = parse(ocr_text)
    chapters = witness_chapters(wit_text)

    def unit_body(u: dict) -> str:
        return u["preamble"] + "\n" + "\n".join(v["body"] for v in u["verses"])

    unit_fp = {u["segment"]: fingerprint(unit_body(u)) for u in units}
    chap_fp = {c["n"]: fingerprint(c["text"]) for c in chapters}
    scores = {s: {n: round(jaccard(unit_fp[s], chap_fp[n]), 4) for n in chap_fp} for s in unit_fp}

    # Ranked candidates per unit, with the acceptance gate.
    ranked_by_seg = {
        seg: sorted(row.items(), key=lambda kv: kv[1], reverse=True) for seg, row in scores.items()
    }

    accepted: dict[int, int] = {}  # chapter -> segment
    rows = []
    for seg in sorted(scores):
        ranked = ranked_by_seg[seg]
        best_n, best = ranked[0]
        second_n, second = ranked[1]
        margin = best - second
        row = {
            "segment": seg,
            "verses": len(next(u for u in units if u["segment"] == seg)["verses"]),
            "colophon_index": next(u for u in units if u["segment"] == seg)["colophon_index"],
            "best_chapter": best_n,
            "similarity": best,
            "margin": margin,
            "runner_up": second_n,
            "runner_up_similarity": second,
            "status": "unmatched",
            "chapter": None,
        }
        if best >= args.min_sim and margin >= args.min_margin:
            row["status"] = "candidate"
        rows.append(row)

    # Resolve duplicate claims: highest similarity wins.
    for row in sorted([r for r in rows if r["status"] == "candidate"], key=lambda r: -r["similarity"]):
        ch = row["best_chapter"]
        if ch in accepted:
            row["status"] = f"duplicate_of_segment_{accepted[ch]}"
            continue
        accepted[ch] = row["segment"]
        row["status"] = "accepted"
        row["chapter"] = ch

    by_seg = {r["segment"]: r for r in rows}
    out_rows = []
    for ch in sorted(accepted):
        r = by_seg[accepted[ch]]
        r["colophon_agrees"] = None if r["colophon_index"] is None else r["colophon_index"] == ch
        out_rows.append(r)

    orphans = [r for r in rows if r["status"] not in ("accepted",) and not str(r["status"]).startswith("duplicate")]
    missing = [n for n in range(1, max(c["n"] for c in chapters) + 1) if n not in accepted]

    report = {
        "ocr": str(args.raw),
        "witness": str(args.witness),
        "gate": {"min_similarity": args.min_sim, "min_margin": args.min_margin},
        "units": len(units),
        "witness_chapters": len(chapters),
        "accepted": len(accepted),
        "colophons_readable": sum(1 for r in out_rows if r["colophon_index"] is not None),
        "colophons_agreeing": sum(1 for r in out_rows if r["colophon_agrees"]),
        "missing_chapters": missing,
        "unmatched_segments": [r["segment"] for r in orphans],
        "dropped_raw_segments": dropped,
        "rows": out_rows,
        "rejected": [r for r in rows if r["segment"] not in accepted.values()],
    }
    (pack / "reports").mkdir(exist_ok=True)
    (pack / "reports" / "chapter-order.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"units {len(units)}  witness chapters {len(chapters)}  accepted {len(accepted)}")
    print(f"readable colophons {report['colophons_readable']}  agreeing {report['colophons_agreeing']}")
    print(f"missing chapters: {missing}")
    for r in rows:
        if r["status"] != "accepted":
            print(f"  segment {r['segment']:>2}: {r['status']} (best ch {r['best_chapter']} sim {r['similarity']:.3f} margin {r['margin']:.3f})")

    if not (args.structure or args.apply):
        return

    if args.apply and missing:
        print("refusing --apply: coverage is incomplete; a partial spine would look complete.", file=sys.stderr)
        raise SystemExit(2)

    units_by_seg = {u["segment"]: u for u in units}
    struct_units = []
    outdir = pack / "corpus" / "gc"
    if args.apply:
        outdir.mkdir(parents=True, exist_ok=True)
        for old in outdir.glob("*.jsonl"):
            old.unlink()

    for ch in sorted(accepted):
        u = units_by_seg[accepted[ch]]
        name = u["name"] if not str(u["name"]).startswith("Adhyāya") else f"Adhyāya {ch}"
        struct_units.append({"n": len(u["verses"]), "name": name, "path": str(ch)})
        if args.apply:
            lines = [
                json.dumps(
                    {"locus": f"gc:{ch}.{k}", "dev": v["body"], "printed": v["printed"], "quality": {"dev": "ocr"}},
                    ensure_ascii=False,
                )
                for k, v in enumerate(u["verses"], 1)
            ]
            (outdir / f"{ch}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    struct = {"books": {}, "corpus": "gc", "levels": ["adhyaya", "ovi"], "sections": [], "units": struct_units}
    (pack / "corpus" / "gc.structure.json").write_text(
        json.dumps(struct, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"structure: {len(struct_units)} chapters -> {pack / 'corpus' / 'gc.structure.json'}")


if __name__ == "__main__":
    main()
