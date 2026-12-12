"""Prepare and collate the pinned Sanskrit Wikisource Bhāgavata Purāṇa."""

import hashlib
import html
import json
import re
import time
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import groupby
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from visvarupa.newtext import HEAD, _is_colophon, _is_heading, _speaker, _to_iast, clean_wikitext
from visvarupa.util import repo_root, write_json

REFERENCE = "https://gretil.sub.uni-goettingen.de/gretil/corpustei/sa_bhAgavatapurANa.xml"
REFERENCE_SHA = "5b4271b0703cb1ad21c97142e7366a61de608988c6073464eef0749bcfa20d43"
API = "https://sa.wikisource.org/w/api.php"
MARK = re.compile(r"[।॥|/]*\s*(\d+(?:[.,]\d+)*)\s*[।॥|/]*\s*$")
REF_MARK = re.compile(r"BhP_(\d+)\.(\d+)\.(\d+)(/0)?\*?")


def get(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "Visvarupa-Bhagavata/1.0 (Sanskrit source collation)"})
    with urlopen(request, timeout=90) as response:
        return response.read()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_revisions(root: Path, records: list[dict]) -> None:
    missing = [r["revision"] for r in records if not (root / f"{r['revision']}.wiki").exists()]
    for start in range(0, len(missing), 25):
        ids = missing[start:start + 25]
        url = API + "?" + urlencode({
            "action": "query", "format": "json", "formatversion": 2,
            "prop": "revisions", "rvprop": "ids|content", "rvslots": "main", "revids": "|".join(map(str, ids)),
        })
        pages = json.loads(get(url))["query"]["pages"]
        revisions = {rev["revid"]: rev["slots"]["main"]["content"] for p in pages for rev in p["revisions"]}
        if set(revisions) != set(ids):
            raise ValueError(f"MediaWiki did not return every pinned revision in batch {start}")
        for revision, content in revisions.items():
            (root / f"{revision}.wiki").write_bytes(content.encode("utf-8"))
        time.sleep(1.5)


def key(text: str) -> str:
    return "".join(c for c in text.lower().replace("ṁ", "ṃ") if c.isalpha())


def reference_text(raw: str) -> dict[tuple[int, ...], str]:
    body = raw.split("<body>", 1)[1].split("</body>", 1)[0]
    text = html.unescape(re.sub(r"<[^>]*>", "\n", body))
    boundaries = list(REF_MARK.finditer(text))
    out = {}
    pos = 0
    for mark in boundaries:
        if not mark[4]:
            address = tuple(map(int, mark.groups()[:3]))
            lines = (key(line) for line in text[pos:mark.start()].splitlines())
            # Some TEI records repeat a pāda as an adjacent <l>. Deduplicate
            # the comparison keys so that repetition does not penalize the wiki.
            out[address] = "".join(line for line, _ in groupby(filter(None, lines)))
        pos = mark.end()
    return out


def chapter_candidates(raw: str, unit: tuple[int, int]) -> dict[int, list[tuple[str, str | None]]]:
    candidates = defaultdict(list)
    lines = []
    speaker = None
    for line in clean_wikitext(raw).splitlines():
        line = line.strip()
        if not line:
            continue
        is_title = line.startswith(HEAD)
        plain = line.removeprefix(HEAD).strip(" ।॥|/\t")
        if spoken := _speaker(_to_iast(plain)):
            speaker = spoken
            continue
        transliterated = _to_iast(plain)
        if is_title or _is_colophon(transliterated) or _is_heading(transliterated):
            lines.clear()
            continue
        match = MARK.search(line)
        if not match:
            if plain:
                lines.append(line)
            continue
        address = tuple(map(int, re.split("[.,]", match[1])))
        if len(address) > 1 and address[:-1] != unit[-len(address) + 1:]:
            lines.clear()
            continue
        fragment = line[:match.start()].strip(" ।॥|/")
        if fragment:
            lines.append(fragment)
        # A missed boundary can leave non-verse material ahead of the current
        # verse. Allow a suffix only if the independent witness supports it.
        for start in range(len(lines)):
            text = _to_iast(" ".join(lines[start:])).strip(" |/")
            if text and not any(c.isdigit() for c in text):
                candidates[address[-1]].append((text, speaker))
        lines.clear()
    return candidates


def prepare(root: Path, records: list[dict], reference: dict[tuple[int, ...], str]) -> None:
    rows = []
    coverage = []
    totals = Counter()
    for record in records:
        path = tuple(record["chapter"])
        raw = (root / f"{record['revision']}.wiki").read_bytes()
        if digest(raw) != record["sha256"]:
            raise ValueError(f"Unexpected wikitext digest for revision {record['revision']}")
        options = chapter_candidates(raw.decode("utf-8"), path)
        retained = []
        last_speaker = None
        for verse, entries in sorted(options.items()):
            locus = (*path, verse)
            witness = reference.get(locus)
            if not witness:
                continue
            ranked = [(SequenceMatcher(None, key(text), witness, autojunk=False).ratio(), text, speaker)
                      for text, speaker in entries]
            score, text, speaker = max(ranked, key=lambda item: item[0])
            if score < 0.82:
                continue
            if speaker and speaker != last_speaker:
                rows.append(speaker)
                last_speaker = speaker
            rows.append(f"{text} ॥ {'.'.join(map(str, locus))} ॥")
            retained.append(verse)
            totals["normalized_exact_matches"] += score == 1
        expected = {verse for book, chapter, verse in reference if (book, chapter) == path}
        missing = sorted(expected - set(retained))
        source_only = sorted(options.keys() - expected)
        totals["accepted"] += len(retained)
        totals["withheld_reference_addresses"] += len(missing)
        totals["source_only_addresses"] += len(source_only)
        if missing or source_only:
            coverage.append({"chapter": record["chapter"], "missing": missing, "source_only": source_only})
    (root / "wikisource-numbered.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    write_json(root / "coverage.json", {"items": coverage, "count": len(coverage)})
    print(json.dumps({"source_chapters": len(records), "reference_addresses": len(reference), **totals}))


def main() -> None:
    root = repo_root()
    raw = root / "data/raw/bhagavata"
    raw.mkdir(parents=True, exist_ok=True)
    records = json.loads((root / "packs/bhagavata/source-revisions.json").read_text(encoding="utf-8"))
    chapters = [tuple(r["chapter"]) for r in records]
    if chapters != sorted(set(chapters)):
        raise ValueError("Pinned chapters must be unique and ordered")
    fetch_revisions(raw, records)
    reference = raw / "gretil.xml"
    payload = reference.read_bytes() if reference.exists() else get(REFERENCE)
    if digest(payload) != REFERENCE_SHA:
        raise ValueError("Unexpected GRETIL reference digest")
    if not reference.exists():
        reference.write_bytes(payload)
    prepare(raw, records, reference_text(payload.decode("utf-8")))


if __name__ == "__main__":
    main()
