"""Prepare the pinned Wikisource transcription without retyping Sanskrit.

Run from the repository root with ``uv run python packs/lalita-sahasranama/prepare_source.py``.
The fetched original and derived ingest file remain in gitignored data/raw/.
Only the explicitly numbered hymn is ingested; marginal variants and the
unnumbered concluding half-verse are outside this edition's addressable spine.
"""

import hashlib
import re
from pathlib import Path

from visvarupa.newtext import clean_wikitext, parse_source


def main():
    directory = Path("data/raw/lalita-sahasranama")
    source = directory / "wikisource-32228.wiki"
    raw = source.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "3506192e31d7a4c00ba5060bfd21952874f6612258363bf6476295527209b6a4"
    ), "Fetch the pinned revision 32228, not the current page"
    lines = clean_wikitext(raw.decode("utf-8")).splitlines()
    first = next(i for i, line in enumerate(lines) if re.search(r"॥\s*१\s*॥", line))
    # The first numbered verse has two padas on two consecutive source lines.
    start = first - 1
    while not lines[start].strip():
        start -= 1
    prepared = []
    for line in lines[start:]:
        marker = re.search(r"॥\s*[०-९0-9]+\s*॥", line)
        if marker:
            line = line[:marker.end()]
        line = re.sub(r"\s+ओर्\s+.*$", "", line)
        prepared.append(line)
        if marker and re.search(r"॥\s*१८२\s*॥", line):
            break
    text = "\n".join(prepared) + "\n"
    parsed = parse_source(text, "txt")
    assert [v.path for v in parsed.verses] == [(i,) for i in range(1, 183)]
    destination = directory / "numbered-hymn.txt"
    destination.write_text(text, encoding="utf-8")
    print({"source_sha256": hashlib.sha256(raw).hexdigest(),
           "prepared_sha256": hashlib.sha256(text.encode()).hexdigest(),
           "verses": len(parsed.verses), "destination": str(destination)})


if __name__ == "__main__":
    main()
