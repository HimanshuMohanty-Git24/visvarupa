#!/usr/bin/env python3
"""Strip page furniture from an OCR scan of the Guru Charitra.

The CC0 scans (Kamat, Chitrashala) carry a page frame that is not part of the
poem: running heads (`श्रीगुरुचरित्र … अध्याय १ ला`), the eGangotri licence
stamp, decorative bands of isolated consonants (`ॐ मर न मः …`), page numbers and
footnote blocks. Those lines break the Devanagari byte stream wherever they sit,
which is why an 8-gram coverage test scores the raw scan at 0.47 while the same
chapters are plainly present.

This script classifies every line with explicit, inspectable rules and writes
three files:

* `<stem>.clean.txt` — the kept lines, one per source line
* `<stem>.dropped.txt` — the dropped lines, so a human can audit the rules
* `reports/clean-<stem>.json` — counts per rule

It does not cut verses; `build_spine.py` does that. Nothing here invents text: a
line is either kept as OCR'd or dropped.

Usage
-----
    python3 packs/guru-charitra/tools/clean_scan.py data/raw/guru-charitra/kamat_cc0_djvu.txt
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

DEV = re.compile(r"[\u0900-\u097F]")
MATRA = re.compile(r"[\u093E-\u094C\u0962\u0963]")
DEV_TOKEN = re.compile(r"[\u0900-\u097F]+")

# Licence / provenance stamps and collection labels.
FURNITURE = re.compile(
    r"CC-0|eGangotri|Sarayu|RajGuru|IKS-MoE|Mumukshu|Digitized by|Collection|Public Domain",
    re.IGNORECASE,
)
# Running head: the work title plus a chapter marker, or a bare chapter marker.
RUNNING_HEAD = re.compile(r"अध्याय\s*[०-९०-९\d]|श्रीगुरुचरित्र|गुरुचरित्र.*अध्याय")
# A page number alone (Devanagari or ASCII) at either end of the line.
PAGE_NO = re.compile(r"^\s*[०-९\d]{1,4}\s*$")
# Footnote block: several "number. gloss" pairs.
FOOTNOTE = re.compile(r"(?:^|\s)[०-९\d]{1,3}\s*[.)।]\s*[^\s]")
# Latin letters, including the diacritics the scanner emits for missing glyphs.
LATIN = re.compile(r"[A-Za-zÀ-ÿŠšŽžÇç]")


def matra_ratio(line: str) -> float:
    letters = DEV.findall(line)
    if not letters:
        return 0.0
    return len(MATRA.findall(line)) / len(letters)


def classify(line: str) -> str:
    s = line.strip()
    if not s:
        return "blank"
    if FURNITURE.search(s):
        return "furniture"
    if PAGE_NO.match(s):
        return "page-number"
    if RUNNING_HEAD.search(s) and len(s) < 90:
        return "running-head"
    if len(FOOTNOTE.findall(s)) >= 3:
        return "footnote"
    devalpha = DEV.findall(s)
    if not devalpha:
        return "no-devanagari"
    if LATIN.search(s) and len(LATIN.findall(s)) > len(devalpha) / 4:
        return "latin-noise"
    tokens = DEV_TOKEN.findall(s)
    # A decorative band is a long run of one- or two-letter "words" with almost no matras.
    if len(tokens) >= 8 and sum(1 for t in tokens if len(t) <= 2) / len(tokens) > 0.6:
        return "decorative-band"
    if len(s) >= 40 and matra_ratio(s) < 0.12:
        return "decorative-band"
    return "keep"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--out-dir", default="data/raw/guru-charitra")
    ap.add_argument("--report-dir", default="packs/guru-charitra/reports")
    args = ap.parse_args()

    src = Path(args.source)
    out_dir = Path(args.out_dir)
    text = src.read_text(encoding="utf-8")

    counts: dict[str, int] = {}
    kept: list[str] = []
    dropped: list[str] = []
    for block in re.split(r"\n", text):
        label = classify(block)
        counts[label] = counts.get(label, 0) + 1
        (kept if label == "keep" else dropped).append(block)

    stem = src.stem.replace("_djvu", "")
    clean = out_dir / f"{stem}.clean.txt"
    drop = out_dir / f"{stem}.dropped.txt"
    clean.write_text("\n".join(kept) + "\n", encoding="utf-8")
    drop.write_text("\n".join(dropped) + "\n", encoding="utf-8")

    dev_kept = len(DEV.findall("\n".join(kept)))
    dev_all = len(DEV.findall(text))
    report = {
        "source": str(src),
        "lines": sum(counts.values()),
        "counts": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
        "dev_chars_kept": dev_kept,
        "dev_chars_total": dev_all,
        "dev_share_kept": round(dev_kept / dev_all, 4) if dev_all else 0.0,
        "kept": str(clean),
        "dropped": str(drop),
    }
    rd = Path(args.report_dir)
    rd.mkdir(parents=True, exist_ok=True)
    (rd / f"clean-{stem}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"{src.name}: {report['lines']} lines, kept {counts.get('keep', 0)}")
    for k, v in report["counts"].items():
        print(f"  {k:16} {v:>6}")
    print(f"  Devanagari kept: {dev_kept} / {dev_all} ({report['dev_share_kept']:.1%})")


if __name__ == "__main__":
    main()
