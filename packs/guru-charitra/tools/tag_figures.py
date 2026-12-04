#!/usr/bin/env python3
"""Tag the Guru Charitra's five narrative figures and its holy place into the graph.

This is the deterministic seed of layer L2: a curated Marathi lexicon is matched
against the committed corpus, and every hit becomes

* a node (`gurucar:person/…`, `gurucar:place/…`), and
* a `MENTIONS` edge from the verse locus to that node,

with a **verbatim** quote taken from the passage itself (the pada that contains
the name), so gate G6 can ground it without fuzzy matching.

It is a local stand-in for the hub tagging that `visvarupa new-text` performs:
that path needs `indic-transliteration` and the whole pipeline, which cannot run
in an offline checkout. The output shape follows `new-text.tag_hubs` — same
`basis: derived`, `status: auto`, `props.layer: structural` — and the files are
named `curated-*` so a later `new-text --refresh` can write its own
`hub-linked.jsonl` / `mentions.jsonl` without a collision.

The lexicon is deliberately small and precise. It does **not** try to tag common
nouns like `गुरु` or `भक्ति`; those belong to the lexical hub pass.

Usage
-----
    python3 packs/guru-charitra/tools/tag_figures.py
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

# (kind, slug, IAST label, Devanagari patterns). Longest/most specific first.
FIGURES = [
    ("person", "nrisimha-sarasvati", "Nṛsiṃha Sarasvatī", [r"नृसिंह\s*सरस्वती", r"नृसिंहसरस्वती"]),
    ("person", "sripada-srivallabha", "Śrīpāda Śrīvallabha", [r"श्रीपाद\s*श्रीवल्लभ", r"श्रीपाद"]),
    ("person", "dattatreya", "Dattātreya", [r"दत्तात्रेय", r"दत्तात्रेया"]),
    ("person", "siddha-muni", "Siddha Muni", [r"सिद्ध\s*मुनी", r"सिद्धमुनी", r"सिद्धमुनि"]),
    ("person", "namadharaka", "Nāmadhāraka", [r"नामधारक", r"नामकरणी"]),
    ("place", "ganagapura", "Gaṇagāpura", [r"गाणगापूर", r"गाणगापुर", r"गाणगाभुवन", r"गाणगापुरी"]),
]

PADA = "।॥"
# Dedication formulae ("… dattātreyārpaṇam astu") appear at the end of most chapters; they name the
# figure but carry no narrative, so they are not turned into MENTIONS edges.
DEDICATION = re.compile(r"र्पणमस्तु|र्पितमस्तु|दत्तात्रेयार्पण|दत्तात्रेयार्पित")


def pada_around(text: str, start: int, end: int) -> str:
    """The danda-delimited pada containing [start, end) — an exact substring."""
    left = max(text.rfind(ch, 0, start) for ch in PADA)
    right = min((text.find(ch, end) for ch in PADA if text.find(ch, end) != -1), default=len(text) - 1)
    quote = text[left + 1 : right + 1].strip()
    return quote or text.strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", default="packs/guru-charitra")
    ap.add_argument("--corpus", default="corpus/gc")
    ap.add_argument("--report", default="packs/guru-charitra/reports/figure-tagging.json")
    args = ap.parse_args()

    pack = Path(args.pack)
    patterns = [
        (kind, slug, label, [re.compile(p) for p in pats]) for kind, slug, label, pats in FIGURES
    ]

    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    counts: Counter = Counter()
    first: dict[str, tuple[str, str]] = {}

    for f in sorted((pack / args.corpus).glob("*.jsonl"), key=lambda p: int(p.stem)):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            locus, text = rec["locus"], rec["dev"]
            for kind, slug, label, pats in patterns:
                hit = None
                quote = None
                for pat in pats:
                    for m in pat.finditer(text):
                        q = pada_around(text, m.start(), m.end())
                        if DEDICATION.search(q):
                            continue
                        hit, quote = m, q
                        break
                    if hit:
                        break
                if not hit:
                    continue
                nid = f"gurucar:{kind}/{slug}"
                counts[nid] += 1
                first.setdefault(nid, (locus, quote))
                edges.append(
                    {
                        "s": locus,
                        "p": "MENTIONS",
                        "t": nid,
                        "basis": "derived",
                        "status": "auto",
                        "prov": [{"locus": locus, "quote": quote, "by": "tag-figures"}],
                        "props": {"layer": "structural", "method": "curated-lexicon"},
                    }
                )

    for kind, slug, label, _ in FIGURES:
        nid = f"gurucar:{kind}/{slug}"
        if nid not in first:
            print(f"WARNING: no hit for {nid}")
            continue
        locus, quote = first[nid]
        nodes[nid] = {
            "id": nid,
            "kind": kind,
            "label": label,
            "basis": "text",
            "prov": [{"locus": locus, "quote": quote, "by": "tag-figures"}],
            "props": {"layer": "structural", "method": "curated-lexicon", "mentions": counts[nid]},
        }

    nodes_dir = pack / "nodes"
    edges_dir = pack / "edges"
    nodes_dir.mkdir(exist_ok=True)
    edges_dir.mkdir(exist_ok=True)
    (nodes_dir / "curated-figures.jsonl").write_text(
        "".join(json.dumps(n, ensure_ascii=False, sort_keys=True) + "\n" for n in nodes.values()),
        encoding="utf-8",
    )
    edges.sort(key=lambda e: (int(e["s"].split(":")[1].split(".")[0]), int(e["s"].split(".")[1]), e["t"]))
    (edges_dir / "curated-mentions.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in edges), encoding="utf-8"
    )

    registry = {
        "contract": "visvarupa.aliases/1",
        "entities": [
            {"id": n["id"], "label": n["label"], "kind": n["kind"], "aliases": []}
            for n in nodes.values()
        ],
    }
    (pack / "alias_registry.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    report = {
        "lexicon": [{"id": f"gurucar:{k}/{s}", "label": lab, "patterns": p} for k, s, lab, p in FIGURES],
        "nodes": len(nodes),
        "edges": len(edges),
        "mentions": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
    }
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"nodes {len(nodes)}  MENTIONS edges {len(edges)}")
    for nid, c in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {nid:38} {c:>5}")


if __name__ == "__main__":
    main()
