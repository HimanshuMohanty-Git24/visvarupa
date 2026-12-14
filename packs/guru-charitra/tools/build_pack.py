#!/usr/bin/env python3
"""Build the `gc` corpus and spine from the imported Wikibooks chapters.

Input: one plain-text file per chapter (`data/raw/guru-charitra/wikibooks/<n>.txt`,
one ovi per line) plus the import report with the chapter names and revisions.

Output:
  `packs/guru-charitra/corpus/gc/<n>.jsonl`   passages, `gc:<adhyaya>.<ovi>`
  `packs/guru-charitra/corpus/gc.structure.json`  52 units

Loci are positional within the adhyāya (1..n). The edition's own ovi numbers
restart mid-chapter (chapter 1 runs 1–100 and then 1–49), so they cannot serve as
a stable address; they are not stored.

The text may be redistributed: the work is public domain and the transcription is
the Wikibooks one (CC BY-SA 4.0). See `NOTES-AUDIT.md`.

Usage
-----
    python3 packs/guru-charitra/tools/build_pack.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import re

VERSE_MARK = re.compile(r"॥\s*[०-९]{1,3}\s*॥")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--texts", default="data/raw/guru-charitra/wikibooks")
    ap.add_argument("--report", default="packs/guru-charitra/reports/wikibooks-import.json")
    ap.add_argument("--pack", default="packs/guru-charitra")
    args = ap.parse_args()

    pack = Path(args.pack)
    texts = Path(args.texts)
    meta = json.loads(Path(args.report).read_text(encoding="utf-8"))
    names = {r["chapter"]: r.get("name") for r in meta["rows"]}

    outdir = pack / "corpus" / "gc"
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("*.jsonl"):
        old.unlink()

    units = []
    total = 0
    for n in range(1, 53):
        path = texts / f"{n}.txt"
        if not path.exists():
            raise SystemExit(f"missing chapter text: {path}")
        ovis = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        lines = []
        for k, ovi in enumerate(ovis, 1):
            lines.append(
                json.dumps(
                    {
                        "locus": f"gc:{n}.{k}",
                        "dev": ovi,
                        "quality": {"dev": "mr.wikibooks"},
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        (outdir / f"{n}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        units.append({"n": len(ovis), "name": names.get(n) or f"Adhyāya {n}", "path": str(n)})
        total += len(ovis)

    struct = {"books": {}, "corpus": "gc", "levels": ["adhyaya", "ovi"], "sections": [], "units": units}
    (pack / "corpus" / "gc.structure.json").write_text(
        json.dumps(struct, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    digest = hashlib.sha256(
        "\n".join((texts / f"{n}.txt").read_text(encoding="utf-8") for n in range(1, 53)).encode("utf-8")
    ).hexdigest()
    print(f"chapters {len(units)}  passages {total}")
    print(f"bundle sha256 {digest}")


if __name__ == "__main__":
    main()
