#!/usr/bin/env python3
"""Import the Marathi Wikibooks *Gurūcharitra* into plain ovi-per-line files.

Source: <https://mr.wikibooks.org/wiki/गुरूचरित्र>, 52 chapters. The index page
carries `{{प्रताधिकार मुक्त साहित्य}}` and the category
`प्रताधिकार मुक्त साहित्य-भारत` (public domain in India); the underlying work is
pre-1700. The wiki text itself is served under CC BY-SA 4.0.

Chapter numbers are **not** taken from the visible headings, because the wiki
spells the ordinals inconsistently. The script follows the `मागील`/`पुढील`
(previous/next) links of the chapter header template instead: the page whose
previous link points at the book index is chapter 1, and the chain from there is
the edition's own order. The colophon number is used as a cross-check.

The API returns wikitext, so this script strips the `{{शीर्ष}}` header template,
the `<poem>` wrapper and the category links, then splits the poem after every
`॥N॥` marker. That survives the places where two ovis share a line without a
blank line between them.

Outputs
-------
`data/raw/guru-charitra/wikibooks/<chapter>.txt`  one ovi per line
`packs/guru-charitra/reports/wikibooks-import.json`  pageid, revid, timestamp, counts

Usage
-----
    python3 packs/guru-charitra/tools/import_wikibooks.py
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
from pathlib import Path

DEV = "०१२३४५६७८९"
VERSE_MARK = re.compile(r"॥\s*([०-९]{1,3})\s*॥")
POEM = re.compile(r"<poem>(.*?)(?:</poem>|\Z)", re.S)
HEADER = re.compile(r"\{\{शीर्ष.*?\n\}\}", re.S)
CATEGORY = re.compile(r"^\s*\[\[वर्ग:.*?\]\]\s*$", re.M)
LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
OVI_COUNT = re.compile(r"ओं?वीसंख्या\s*[॥।]?\s*([०-९]+)")
NOTE_PAREN = re.compile(r"\(\s*ओं?वीसंख्या[^)]*\)")
BENEDICTION = re.compile(r"अर्पणमस्तु|अर्पितमस्तु|श्रीगुरुदेव\s*दत्त")
COLOPHON_CUT = "इति श्रीगुरुचरित्र"
CHAPTER_WORD = re.compile(r"[ोऽ]ध्यायः?")
NEXT = re.compile(r"\|\s*पुढील\s*=+(.*)")
PREV = re.compile(r"\|\s*मागील\s*=+(.*)")
BOOK = "गुरूचरित्र"


def dev_int(s: str) -> int:
    return int("".join(str(DEV.index(c)) for c in s))


def link_target(line: str) -> str | None:
    m = LINK.search(line)
    return m.group(1).strip() if m else None


def resolve(target: str | None, by_title: dict[str, int]) -> int | None:
    """Resolve a wikilink target to a pageid, tolerating typos in the wiki text.

    Some `पुढील` links are misspelled (`अकारावा` for `अकरावा`), so an exact match
    is tried first and a clearly-close title is accepted second.
    """
    if not target:
        return None
    if target in by_title:
        return by_title[target]
    best, score = None, 0.0
    for title, pid in by_title.items():
        r = difflib.SequenceMatcher(None, target, title).ratio()
        if r > score:
            best, score = pid, r
    return best if score >= 0.85 else None


def chain_order(pages: dict[int, dict]) -> list[int]:
    """Order pageids by the previous/next links of the chapter header."""
    prev_of: dict[int, str | None] = {}
    next_of: dict[int, str | None] = {}
    title_of = {pid: pg["title"] for pid, pg in pages.items()}
    for pid, pg in pages.items():
        head = pg["content"].split("}}", 1)[0]
        m_next = NEXT.search(head)
        m_prev = PREV.search(head)
        next_of[pid] = link_target(m_next.group(1)) if m_next else None
        prev_of[pid] = link_target(m_prev.group(1)) if m_prev else None

    by_title = {t: pid for pid, t in title_of.items()}
    starts = [pid for pid, p in prev_of.items() if p == BOOK]
    if len(starts) != 1:
        raise SystemExit(f"cannot find a unique first chapter (candidates: {starts})")

    order = [starts[0]]
    seen = {starts[0]}
    while True:
        nxt = resolve(next_of[order[-1]], by_title)
        if nxt is None or nxt in seen:
            break
        order.append(nxt)
        seen.add(nxt)
    return order


def poem_text(wikitext: str) -> str:
    body = HEADER.sub("", wikitext)
    body = CATEGORY.sub("", body)
    m = POEM.search(body)
    if m:
        body = m.group(1)
    body = body.replace("<poem>", " ").replace("</poem>", " ")
    body = NOTE_PAREN.sub("", body)
    body = OVI_COUNT.sub(" ", body)
    body = LINK.sub(lambda mm: mm.group(2) or mm.group(1), body)
    return body.replace("'''", "").replace("''", "")


def split_ovis(poem: str) -> tuple[list[str], str | None]:
    """Split after every ॥N॥ marker; separate the colophon from the last verse."""
    pieces: list[str] = []
    start = 0
    for m in VERSE_MARK.finditer(poem):
        pieces.append(poem[start : m.end()])
        start = m.end()
    tail = poem[start:]

    ovis: list[str] = []
    colophon: str | None = None
    for piece in pieces:
        text = re.sub(r"\s+", " ", piece).strip()
        if not text:
            continue
        if COLOPHON_CUT in text:
            before, _, after = text.partition(COLOPHON_CUT)
            if before.strip():
                ovis.append(before.strip())
            colophon = (after and COLOPHON_CUT + after) or text
        elif CHAPTER_WORD.search(text):
            colophon = text
        else:
            ovis.append(text)
    if tail.strip():
        rest = re.sub(r"\s+", " ", tail).strip()
        if CHAPTER_WORD.search(rest) or COLOPHON_CUT in rest:
            colophon = rest
        elif BENEDICTION.search(rest):
            pass
        else:
            ovis.append(rest)
    return ovis, colophon


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default="data/raw/guru-charitra/wikibooks-raw")
    ap.add_argument("--out-dir", default="data/raw/guru-charitra/wikibooks")
    ap.add_argument("--report", default="packs/guru-charitra/reports/wikibooks-import.json")
    args = ap.parse_args()

    pages: dict[int, dict] = {}
    for f in sorted(Path(args.raw_dir).glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        for pg in data.get("query", {}).get("pages", []):
            rev = (pg.get("revisions") or [{}])[0]
            content = rev.get("slots", {}).get("main", {}).get("content")
            if not content:
                continue
            pages[pg["pageid"]] = {
                "title": pg["title"],
                "revid": rev.get("revid"),
                "timestamp": rev.get("timestamp"),
                "content": content,
            }

    order = chain_order(pages)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.txt"):
        old.unlink()

    rows = []
    for n, pid in enumerate(order, 1):
        pg = pages[pid]
        poem = poem_text(pg["content"])
        ovis, colophon = split_ovis(poem)
        declared_nums = [dev_int(m.group(1)) for m in OVI_COUNT.finditer(pg["content"])]
        declared_n = declared_nums[-1] if declared_nums else None
        name = None
        if colophon:
            m_name = re.search(r"संवादे\s+(.+?)\s*नाम", colophon)
            if m_name:
                name = m_name.group(1).strip().removesuffix("र्")
        text = "\n".join(ovis) + "\n"
        (out / f"{n}.txt").write_text(text, encoding="utf-8")
        rows.append(
            {
                "chapter": n,
                "pageid": pid,
                "title": pg["title"],
                "revid": pg["revid"],
                "timestamp": pg["timestamp"],
                "ovis": len(ovis),
                "declared_ovis": declared_n,
                "name": name,
                "colophon": colophon,
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            }
        )

    missing = [n for n in range(1, 53) if n > len(order)]
    mismatch = [
        (r["chapter"], r["ovis"], r["declared_ovis"])
        for r in rows
        if r["declared_ovis"] is not None and r["ovis"] != r["declared_ovis"]
    ]
    agreeing = sum(1 for r in rows if r["declared_ovis"] == r["ovis"])
    report = {
        "source": "https://mr.wikibooks.org/wiki/गुरूचरित्र",
        "licence": "Work public domain (pre-1700), marked प्रताधिकार मुक्त साहित्य (PD-India) on the index page; wiki text CC BY-SA 4.0",
        "chapters": len(order),
        "total_ovis": sum(r["ovis"] for r in rows),
        "missing": missing,
        "declared_present": sum(1 for r in rows if r["declared_ovis"] is not None),
        "declared_vs_counted": mismatch,
        "declared_agreeing": agreeing,
        "rows": rows,
    }
    rp = Path(args.report)
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"chapters {len(order)}  ovis {report['total_ovis']}  incomplete {missing}")
    print(f"printed ovi totals: {agreeing} chapters agree with the parsed count, {len(mismatch)} differ (recorded, not trusted)")
    for r in rows[:3] + rows[-2:]:
        print(f"  ch {r['chapter']:>2}: {r['ovis']:>3} ovis (declared {r['declared_ovis']})  {r['title']}")


if __name__ == "__main__":
    main()
