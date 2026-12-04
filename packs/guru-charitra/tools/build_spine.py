#!/usr/bin/env python3
"""Draft verse spine for the Śrī Gurucaritra pack (`gc`).

Reads the OCR text of the 2019 archive.org transcription
(`data/raw/guru-charitra/ramchandra_20190516_djvu.txt`) and writes a *draft*
spine: one JSONL per scan segment under `data/raw/guru-charitra/draft-spine/gc/`
(gitignored — the scan is not redistributable) plus a QA report under
`reports/spine-report.json`. The chapter *identity* of each segment comes from
`order_chapters.py`, which also writes the structure file.

The OCR has two defects that this script handles and reports:

1. **Duplicate column scans.** Some page blocks were scanned twice (identical
   head text). The second copy is dropped.
2. **Cut-off invocation fragments.** A stray `श्रीगणेशाय नम…` line sometimes
   opens a few verses and then breaks off. Segments under 1000 characters are
   dropped as fragments.

What it does NOT fix, and no script should pretend to: the scan's page order is
scrambled in places (e.g. adhyāya 30 appears after 31), and pages are missing
entirely (adhyāyas 12, 14, 29 and the start of 48 — see `reports/FINDINGS.md`).
Loci here are positional (`gc:<segment>.<ovi>`), not the edition's numbering.

Usage:
    python3 packs/guru-charitra/tools/build_spine.py
    python3 packs/guru-charitra/tools/build_spine.py --raw <path> --text-out <dir>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

DEV = "०१२३४५६७८९"
VERSE = re.compile(r"॥\s*([०-९]{1,4})\s*॥")
INVOC = re.compile(r"श्रीगणेशाय\s*नम")
COLO_NAME = re.compile(r"([^\s।॥]{2,40})\s*नाम\s+[^\s।॥]*ध्याय")


def dev_int(s: str) -> int:
    return int("".join(str(DEV.index(c)) for c in s))


def clean(s: str) -> str:
    """Light OCR tidy-up only. Quotes must still be re-checked against a scan."""
    s = s.replace("|", "।")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{2,}", "\n", s)
    return s.strip()


def colophon_index(seg: str) -> int | None:
    """Chapter number stated by the closing colophon, if the OCR preserved it."""
    tail = seg[-450:]
    for m in re.finditer(r"ध्याय", tail):
        mm = re.search(r"॥\s*([०-९]{1,2})\s*॥", tail[m.start() : m.start() + 45])
        if mm:
            return dev_int(mm.group(1))
    return None


def chapter_name(seg: str, n: int) -> str:
    m = COLO_NAME.search(seg)
    return m.group(1) if m else f"Adhyāya {n}"


def parse(text: str) -> tuple[list[dict], list[dict]]:
    starts = [m.start() for m in INVOC.finditer(text)]
    if not starts:
        raise SystemExit("no chapter invocations (श्रीगणेशाय नम) found")
    segs = [text[a:b] for a, b in zip(starts, starts[1:] + [len(text)])]

    kept: list[dict] = []
    dropped: list[dict] = []
    seen: dict[str, int] = {}

    for i, seg in enumerate(segs, 1):
        head = hashlib.sha1(seg[100:600].encode("utf-8")).hexdigest()
        if len(seg) < 1000:
            dropped.append({"segment": i, "reason": "fragment", "chars": len(seg)})
            continue
        if head in seen:
            dropped.append({"segment": i, "reason": f"duplicate_of_segment_{seen[head]}", "chars": len(seg)})
            continue
        seen[head] = i
        kept.append({"segment": i, "text": seg})

    chapters = []
    for pos, item in enumerate(kept, 1):
        seg = item["text"]
        markers = list(VERSE.finditer(seg))
        preamble = clean(seg[: markers[0].start()]) if markers else clean(seg)
        verses = []
        for j, m in enumerate(markers):
            end = markers[j + 1].start() if j + 1 < len(markers) else len(seg)
            verses.append({"printed": dev_int(m.group(1)), "body": clean(seg[m.end() : end])})
        chapters.append(
            {
                "index": pos,
                "segment": item["segment"],
                "colophon_index": colophon_index(seg),
                "name": chapter_name(seg, pos),
                "raw_len": len(seg),
                "preamble": preamble,
                "marker_count": len(markers),
                "verses": verses,
            }
        )
    return chapters, dropped


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/guru-charitra/ramchandra_20190516_djvu.txt")
    ap.add_argument("--pack", default="packs/guru-charitra")
    ap.add_argument(
        "--text-out",
        default="data/raw/guru-charitra/draft-spine/gc",
        help="where the passage JSONL go; kept outside the pack because the scan is not redistributable",
    )
    args = ap.parse_args()

    raw = Path(args.raw)
    pack = Path(args.pack)
    text = raw.read_text(encoding="utf-8")
    sha = hashlib.sha256(raw.read_bytes()).hexdigest()

    chapters, dropped = parse(text)
    outdir = Path(args.text_out)
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("*.jsonl"):
        old.unlink()

    report = {
        "raw": str(raw),
        "sha256": sha,
        "chapters": len(chapters),
        "total_markers": sum(c["marker_count"] for c in chapters),
        "dropped": dropped,
        "colophon_order": [c["colophon_index"] for c in chapters],
        "units": [],
    }

    for c in chapters:
        lines = [
            json.dumps(
                {
                    "locus": f"gc:{c['index']}.{k}",
                    "dev": v["body"],
                    "printed": v["printed"],
                    "quality": {"dev": "ocr"},
                },
                ensure_ascii=False,
            )
            for k, v in enumerate(c["verses"], 1)
        ]
        (outdir / f"{c['index']}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

        report["units"].append(
            {
                "index": c["index"],
                "segment": c["segment"],
                "colophon_index": c["colophon_index"],
                "name": c["name"],
                "verses": len(c["verses"]),
                "chars": c["raw_len"],
                "preamble": c["preamble"][:80],
            }
        )

    (pack / "reports").mkdir(exist_ok=True)
    (pack / "reports" / "spine-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"chapters: {report['chapters']}  markers: {report['total_markers']}  dropped: {len(dropped)}")
    for d in dropped:
        print(f"  DROP segment {d['segment']}: {d['reason']} ({d['chars']} chars)")
    missing = [n for n in range(1, 53) if n not in report["colophon_order"]]
    print(f"colophon numbers not seen: {missing}")


if __name__ == "__main__":
    main()
