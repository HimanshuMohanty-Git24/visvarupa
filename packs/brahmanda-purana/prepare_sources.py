"""Normalize source numbering and transliterate fetched Sanskrit, never rewrite it.

The Wikisource table of contents has three bhagas; their chapter and verse
numbers are retained as bhaga.numbering_run.adhyaya.shloka. The explicit
editorial run axis disambiguates printed counter restarts without renumbering.
Alternate root-level chapter aliases are excluded from the primary spine.
"""

import argparse
import hashlib
import html
import json
import re
from collections import Counter
from pathlib import Path

from visvarupa.newtext import HEAD, _is_colophon, _path_of, _speaker, _to_iast, clean_wikitext, parse_source
from visvarupa.translit import sa_norm

RAW = Path("data/raw/brahmanda-purana")
BHAGAS = {"पूर्वभागः": 1, "मध्यभागः": 2, "उत्तरभागः": 3}
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
END = re.compile(r"(?P<body>.*?)(?:[।॥|/]+\s*)?(?P<number>[०-९0-9]+(?:[.,][०-९0-9]+)*)\s*[।॥|/]*\s*$")


def scanned_adjustments(text, page, adjustments):
    """Apply only byte-pinned, visually evidenced marker/heading adjustments."""
    edits = []
    applied = []
    for adjustment in adjustments:
        if adjustment["source"]["file"] != page["file"]:
            continue
        assert adjustment["source"]["sha256"] == page["sha256"]
        kind = adjustment["kind"]
        if kind == "insert-source-marker-from-print":
            offset = adjustment["raw_character_offset_0based"]
            edits.append((offset, offset, f" // {adjustment['canonical_number']} //\n"))
            applied.append(kind)
        elif kind.startswith("exclude-"):
            for span in adjustment.get("ranges", [adjustment.get("range")]):
                if span:
                    start, end = span["raw_character_offsets_0based_half_open"]
                    edits.append((start, end, ""))
                    applied.append(kind)
        elif kind == "correct-source-marker-from-print":
            start, end = adjustment["range"]["raw_character_offsets_0based_half_open"]
            segment = text[start:end]
            marker = list(re.finditer(r"[०-९0-9]+", segment))[-1]
            assert int(marker[0].translate(DIGITS)) == adjustment["source_printed_number"]
            segment = segment[:marker.start()] + str(adjustment["canonical_number"]) + segment[marker.end():]
            edits.append((start, end, segment))
            applied.append(kind)
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text, applied


def numbering_witness():
    """Reference-only SANSKNET/Indian edition text stays local; return address probes."""
    witness = {}
    receipt = json.loads((RAW / "GRETIL_FETCH.json").read_text(encoding="utf-8"))
    for source in receipt["files"]:
        data = (RAW / f"gretil-part-{source['part']}.html").read_bytes()
        assert hashlib.sha256(data).hexdigest() == source["sha256"]
        text = html.unescape(re.sub(r"<[^>]+>", "", data.decode("utf-8")))
        last = 0
        for marker in re.finditer(r"//\s*BndP_([0-9,.]+)\s*//", text):
            path = _path_of(marker[1])
            body = text[last:marker.start()]
            if path[-1] == 1:
                body = "\n".join([line for line in body.splitlines() if line.strip()][-2:])
            witness.setdefault(path[:2], {})[path[-1]] = sa_norm(body)
            last = marker.end()
    return witness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chapters", help="Prepare only these known chapters for staged verification, e.g. 1.1,1.2")
    args = parser.parse_args()
    requested = {tuple(map(int, value.split("."))) for value in args.chapters.split(",")} if args.chapters else None
    manifest = json.loads((RAW / "FETCH.json").read_text(encoding="utf-8"))
    adjustments = json.loads(Path(__file__).with_name("SOURCE_ADJUSTMENTS.json").read_text(encoding="utf-8"))["adjustments"]
    selected = []
    for page in manifest["pages"]:
        parts = page["title"].split("/")
        if len(parts) != 3 or parts[1] not in BHAGAS:
            continue
        match = re.fullmatch(r"अध्यायः?\s*([०-९0-9]+)", parts[2])
        if match:
            selected.append((BHAGAS[parts[1]], int(match[1].translate(DIGITS)), page))
    if requested is not None:
        selected = [entry for entry in selected if entry[:2] in requested]
        assert {entry[:2] for entry in selected} == requested, "Unknown requested chapter"
    selected.sort(key=lambda entry: entry[:2])
    assert len({entry[:2] for entry in selected}) == len(selected), "Duplicate chapter addresses"
    output, audit, issues = [], [], []
    witness = numbering_witness()
    counts = Counter()
    for bhaga, chapter, page in selected:
        data = (RAW / page["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == page["sha256"], page["file"]
        source_text, corrections = scanned_adjustments(data.decode("utf-8"), page, adjustments)
        lines, verses = [], []
        stats = Counter()
        for line in clean_wikitext(source_text).splitlines():
            parenthetical = re.match(r"\s*\(([^)]+)\)\s*", line)
            if parenthetical and (speaker := _speaker(_to_iast(parenthetical[1]))):
                lines.append(speaker)
                line = line[parenthetical.end():]
                stats["parenthesized_speakers_separated"] += 1
                if not line.strip():
                    continue
            if line.startswith(HEAD):
                lines.append(line)
                continue
            # Colophons sometimes finish with a chapter number that looks like
            # a verse marker: remove them before the generic marker parser.
            if _is_colophon(_to_iast(line).rstrip(" |0123456789")):
                stats["colophons_removed"] += 1
                break
            marker = END.fullmatch(line.strip())
            if marker and marker["body"].strip():
                number = _path_of(marker["number"])[-1]
                line = marker["body"].rstrip(" ।॥|/") + f" // {bhaga}.{chapter}.{number} //"
                stats["numbered_lines"] += 1
            lines.append(line)
            if marker and marker["body"].strip():
                unit = parse_source("\n".join(lines), "text")
                assert len(unit.verses) == 1, page["title"]
                verses.extend(unit.verses)
                lines = []
        reference = witness.get((bhaga, chapter), {})
        if verses and verses[0].path[-1] == 1 and reference.get(1):
            first = verses[0]
            target = reference[1]
            if sa_norm(first.text) != target and sa_norm(first.text).endswith(target):
                start = next(i for i in range(len(first.text)) if sa_norm(first.text[i:]) == target)
                first.text = first.text[start:].strip()
                stats["prefatory_characters_excluded"] = start
        grouped, fragments = [], []
        for verse in verses:
            if grouped and grouped[-1].path == verse.path:
                assert verse.path == (3, 1, 185), "Unreviewed adjacent duplicate marker"
                prior = grouped[-1]
                boundary = len(prior.text)
                prior.text += " " + verse.text
                fragments.append({"printed_locus": "3.1.185", "ranges": [[0, boundary], [boundary + 1, len(prior.text)]],
                                  "status": "review", "quote_policy": "within-one-source-fragment"})
            else:
                grouped.append(verse)
        verses = grouped
        run, previous = 1, 0
        for verse in verses:
            printed = verse.path[-1]
            if printed < previous:
                assert (bhaga, chapter) == (3, 44), "Unreviewed numbering restart"
                run += 1
            verse.path = (bhaga, run, chapter, printed)
            previous = printed
        paths = [v.path for v in verses]
        assert all(v[0] == bhaga and v[2] == chapter for v in paths), page["title"]
        assert verses, f"No verses in {page['title']}"
        assert len(set(paths)) == len(paths), "Ambiguous source address remains"
        if fragments:
            issues.append({"chapter": f"{bhaga}.{chapter}", "kind": "composite-printed-number", "items": fragments})
        if run > 1:
            issues.append({"chapter": f"{bhaga}.{chapter}", "kind": "printed-numbering-restarts", "runs": run})
        if corrections:
            issues.append({"chapter": f"{bhaga}.{chapter}", "kind": "witnessed-number-corrections", "items": corrections})
        numbers = {v[-1] for v in paths}
        missing = sorted(set(range(1, max(numbers) + 1)) - numbers) if run == 1 else []
        if missing:
            issues.append({"chapter": f"{bhaga}.{chapter}", "kind": "source-number-gaps", "numbers": missing})
        for verse in sorted(verses, key=lambda v: v.path):
            if verse.speaker_raw:
                output.append(verse.speaker_raw)
            output.append(verse.text + " // " + ".".join(map(str, verse.path)) + " //")
        counts[bhaga] += len(paths)
        audit.append({**page, "bhaga": bhaga, "chapter": chapter, "verses": len(paths),
                      "paths": [".".join(map(str, v)) for v in paths],
                      "preparation": dict(stats), "corrections": corrections, "fragments": fragments})
    text = "\n".join(output) + "\n"
    prepared = RAW / ("pilot-numbered.txt" if requested is not None else "brahmanda-numbered.txt")
    report = {"chapters": len(selected), "verses": sum(counts.values()), "by_bhaga": dict(counts),
              "prepared_file": prepared.name, "prepared_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
              "pages": audit, "issues": issues}
    report_path = RAW / ("PREPARATION-pilot.json" if requested is not None else "PREPARATION.json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("pages", "issues")} | {
        "issue_counts": dict(Counter(issue["kind"] for issue in issues))}, ensure_ascii=False))
    assert not any(issue["kind"] == "unresolved-numbering" for issue in issues), "Resolve source numbering before ingestion"
    prepared.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
