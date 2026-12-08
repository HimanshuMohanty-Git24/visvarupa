"""Prepare the pinned Sanskrit Wikisource witness for the Sacred Text importer."""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

from visvarupa.newtext import clean_wikitext
from visvarupa.util import write_json

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/shiva-purana"
PACK = ROOT / "packs/shiva-purana"
API = "https://sa.wikisource.org/w/api.php"
DIGITS = "0-9०-९"
NUMBER = re.compile(rf"[{DIGITS}]+")
CHAPTER = re.compile(rf"/अध्याय[^/]*?\s+([{DIGITS}]+)$")
FENCE = r"(?:॥|।{1,3})"
PART = rf"[{DIGITS}]+(?:\s*[.,:：\-‐‑–]\s*[{DIGITS}]+)*"
MARKER = re.compile(rf"{FENCE}\s*({PART})\s*(?:{FENCE})?\s*$")
BARE = re.compile(rf"\s+({PART})\s*{FENCE}\s*$")
SPEAKER = re.compile(r"^(?:[।॥\s]*)([\u0900-\u097f ]{1,45}(?:उवाच|ऊचुः|ऊचु:))[।॥\s]*$")
COLOPHON = re.compile(r"^[।॥\s]*इति\s*(?:श्री|शैव|शिव|महापुराण)")

def numbers(text):
    return tuple(map(int, NUMBER.findall(text)))


def chapter_path(title):
    chapter = CHAPTER.search(title)
    section = re.search(rf"/संहिता\s+([{DIGITS}]+)", title)
    if not chapter or not section:
        return None
    book = int(section[1])
    khanda = re.search(rf"/खण्डः\s+([{DIGITS}]+)", title)
    part = int(khanda[1]) if khanda else 2 if "/उत्तर भागः" in title else 1
    return book, part, int(chapter[1])


def fetch(records):
    RAW.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(records), 25):
        chunk = records[start:start + 25]
        ids = [str(r["revision"]) for r in chunk]
        if all((RAW / f"{i}.wiki").exists() for i in ids):
            continue
        url = (f"{API}?action=query&format=json&formatversion=2&prop=revisions"
               f"&rvprop=ids%7Ccontent&rvslots=main&revids={'%7C'.join(ids)}")
        result = subprocess.run(
            ["curl", "-fLsS", "--retry", "3", "--max-time", "60",
             "-A", "Visvarupa sacred-text source audit", url], check=True, capture_output=True,
        )
        pages = json.loads(result.stdout)["query"]["pages"]
        actual = {
            str(rev["revid"]): rev["slots"]["main"]["content"].encode("utf-8")
            for page in pages for rev in page["revisions"]
        }
        if set(actual) != set(ids):
            raise ValueError("MediaWiki omitted a requested revision")
        for revision, raw in actual.items():
            (RAW / f"{revision}.wiki").write_bytes(raw)
        time.sleep(1.5)


def extract(raw, path):
    lines = clean_wikitext(raw).splitlines()
    repeated = path[0] in (1, 7) and any(
        (m := MARKER.search(line)) and (
            "," in m[1] or not line.rstrip().endswith(("।", "॥"))
        ) for line in lines
    )
    candidates = defaultdict(list)
    pending = []
    speaker = None
    current = None
    stats = Counter()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("\x01") or COLOPHON.match(line):
            pending.clear()
            current = None
            continue
        if match := SPEAKER.fullmatch(line):
            speaker = match[1]
            continue
        marker = MARKER.search(line) or BARE.search(line)
        if not marker:
            if not repeated and re.search(r"[\u0904-\u0939]", line) and line.endswith(("।", "॥")):
                part = line.strip(" ।॥")
                if part and not part.endswith(("नमः", "प्रारभ्यते")) and not line.startswith(("।।", "॥")):
                    pending.append(part)
            continue
        printed = numbers(marker[1])
        number = printed[-1]
        prefix = path if path[0] in (2, 7) else (path[0], path[-1])
        if len(printed) > 1 and printed[:-1] != prefix:
            stats["conflicting_marker"] += 1
            pending.clear()
            current = None
            continue
        fragment = line[:marker.start()].strip(" ।॥")
        if not fragment or not re.search(r"[\u0904-\u0939]", fragment) or not number:
            continue
        if repeated and current == number and candidates[number]:
            candidates[number][-1][0].append(fragment)
        else:
            candidates[number].append(([*pending, fragment], speaker))
            speaker = None
        pending.clear()
        current = number if repeated else None
    verses = {}
    order = list(candidates)
    for index, (number, entries) in enumerate(candidates.items()):
        # A local spike, such as 9, 100, 11, is a suspect address. Preserve the
        # gap rather than moving the text to the expected verse number.
        if 0 < index < len(order) - 1 and order[index + 1] - order[index - 1] == 2:
            if number != order[index - 1] + 1:
                stats["out_of_sequence_marker"] += 1
                continue
        if len(entries) != 1:
            stats["duplicate_marker"] += 1
            continue
        fragments, speaker = entries[0]
        if not 1 <= len(fragments) <= 4:
            stats["uncertain_segmentation"] += 1
            continue
        if any(NUMBER.search(fragment) for fragment in fragments):
            # A remaining numeral can be a missed verse boundary or an
            # apparatus reference. Keep it out of the reading text.
            stats["embedded_numeral"] += 1
            continue
        verses[number] = (" । ".join(fragments), speaker)
    return verses, dict(stats)


def prepare(records):
    output = []
    coverage = []
    for record in records:
        raw = (RAW / f"{record['revision']}.wiki").read_bytes()
        if hashlib.sha256(raw).hexdigest() != record["sha256"]:
            raise ValueError(f"Source digest differs for revision {record['revision']}")
        path = tuple(record["chapter"])
        verses, stats = extract(raw.decode("utf-8"), path)
        for number, (text, speaker) in verses.items():
            if speaker:
                output.append(speaker)
            address = ".".join(map(str, (*path, number)))
            output.append(f"{text} ॥ {address} ॥")
        missing = set(range(1, max(verses, default=0) + 1)) - verses.keys()
        coverage.append({"chapter": record["chapter"], "verses": len(verses),
                         "numbering_gaps": sorted(missing), "warnings": stats})
    (RAW / "wikisource-numbered.txt").write_text("\n".join(output) + "\n", encoding="utf-8", newline="\n")
    write_json(RAW / "coverage.json", coverage)
    print(json.dumps({"source_chapters": len(records),
                      "chapters_with_verses": sum(bool(row["verses"]) for row in coverage),
                      "verses": sum(row["verses"] for row in coverage),
                      "numbering_gaps": sum(len(row["numbering_gaps"]) for row in coverage)}))


def main():
    records = json.loads((PACK / "source-revisions.json").read_text(encoding="utf-8"))
    paths = [tuple(record["chapter"]) for record in records]
    if paths != sorted(set(paths)):
        raise ValueError("Source chapters must be unique and ordered")
    for record, path in zip(records, paths):
        if chapter_path(record["title"]) != path:
            raise ValueError(f"Source title and chapter disagree for revision {record['revision']}")
    fetch(records)
    prepare(records)


if __name__ == "__main__":
    main()
