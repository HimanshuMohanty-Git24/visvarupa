"""`visvarupa export-gloss`: public-domain Indian English glosses → committed packs (so `compile` never needs data/).

packs/mahabharata/gloss/kmg/<parvan>.jsonl  K.M. Ganguli sections {ref, title, upaparvan, ce:[chapters], text}
packs/ramayana/gloss/mnd/<kanda>.jsonl     M.N. Dutt sections   {ref, title, sarga, name_overlap, quality, text}
Both translations are public domain (1883–96 / 1891–94). Glosses orient readers; they are never provenance.
"""

from __future__ import annotations

from collections import defaultdict

from ..util import repo_root, write_jsonl
from .stage import connect


def export_gloss() -> dict:
    con = connect(read_only=True)
    out = {}
    root = repo_root() / "packs"
    ce = defaultdict(list)
    for gref, b, c in con.execute("""SELECT DISTINCT gloss_ref, book, chapter FROM concordance
                                     WHERE src='brodbeck-black' AND chapter IS NOT NULL""").fetchall():
        ce[gref].append(f"{b}.{c}")
    by_book = defaultdict(list)
    for ref, b, sec, title, upa, text in con.execute(
            "SELECT ref, book, section, title, upaparvan, text FROM gloss WHERE gloss_corpus='mbh-kmg'").fetchall():
        by_book[b].append({"ref": ref, "section": sec, "title": title, "upaparvan": upa or None,
                           "ce": sorted(set(ce.get(ref, [])), key=lambda x: tuple(int(p) for p in x.split("."))),
                           "text": text, "src": "src:kmg-en"})
    d = root / "mahabharata/gloss/kmg"
    for f in d.glob("*.jsonl") if d.exists() else []:
        f.unlink()
    for b, recs in by_book.items():
        recs.sort(key=lambda r: r["section"])
        write_jsonl(d / f"{b:02d}.jsonl", [{k: v for k, v in r.items() if v not in (None, [])} for r in recs])
    out["mahabharata"] = {"sections": sum(len(v) for v in by_book.values()), "books": len(by_book)}

    score = {a: (b, s) for a, b, s in con.execute(
        "SELECT a_ref, b_ref, score FROM align WHERE kind='mnd-vr'").fetchall()}
    by_k = defaultdict(list)
    for ref, k, sec, title, text, q in con.execute(
            "SELECT ref, book, section, title, text, quality FROM gloss WHERE gloss_corpus='vr-mnd'").fetchall():
        sarga, sc = score.get(ref, (None, None))
        by_k[k].append({"ref": ref, "section": sec, "title": title, "sarga": sarga.split(":")[1] if sarga else None,
                        "name_overlap": sc, "quality": q, "text": text, "src": "src:mnd-ram-en"})
    d = root / "ramayana/gloss/mnd"
    for f in d.glob("*.jsonl") if d.exists() else []:
        f.unlink()
    for k, recs in by_k.items():
        recs.sort(key=lambda r: r["section"])
        write_jsonl(d / f"{k}.jsonl", [{kk: v for kk, v in r.items() if v is not None} for r in recs])
    out["ramayana"] = {"sections": sum(len(v) for v in by_k.values()), "kandas": len(by_k)}
    con.close()
    return out
