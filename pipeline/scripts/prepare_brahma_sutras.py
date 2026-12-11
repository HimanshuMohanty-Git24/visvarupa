"""Normalize pinned Sanskrit Wikisource chapters for visvarupa new-text."""

import hashlib
import re
import urllib.request
from pathlib import Path

from visvarupa.newtext import HEAD, clean_wikitext
from visvarupa.util import repo_root

REVISIONS = (
    (200276, "43fe05ecb22ce55d46b6ca034f00746405d3598d5ea90974819945be81fa93d7"),
    (200282, "ed8bbb609ce8c5366e547155bfbda794a8bd4023d6053a2607fff41239a6c51a"),
    (200283, "54b2bcead1eb0804a67fac57d3021da6028c5b1a9770f340335c9e3adc094847"),
    (200284, "ca42d6c132589cf5929042b0911fbe7e5e354898b67dbdab14395d7515a34e24"),
)
COUNTS = ((31, 32, 43, 28), (37, 45, 53, 22), (27, 41, 66, 52), (19, 21, 16, 22))
MARKER = re.compile(r"(.+?)\s+([०-९]+)$")


def read_revision(directory: Path, revision: int, digest: str) -> str:
    path = directory / f"{revision}.wiki"
    if not path.exists():
        request = urllib.request.Request(
            f"https://sa.wikisource.org/w/index.php?oldid={revision}&action=raw",
            headers={"User-Agent": "Visvarupa Brahma Sutras source preparation"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read()
    else:
        payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError(f"Unexpected wikitext digest for revision {revision}")
    if not path.exists():
        path.write_bytes(payload)
    return payload.decode("utf-8")


def parse_chapter(raw: str, chapter: int) -> list[str]:
    units: list[list[str]] = []
    fragments: list[str] = []
    for line in clean_wikitext(raw).splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(HEAD):
            if fragments:
                raise ValueError(f"Unfinished sūtra at a pāda boundary in chapter {chapter}")
            units.append([])
            continue
        if line.startswith("इति "):
            if fragments:
                raise ValueError(f"Unfinished sūtra before a colophon in chapter {chapter}")
            continue
        match = MARKER.fullmatch(line)
        if not match:
            fragments.append(line)
            continue
        text, printed = match.groups()
        pada = len(units)
        number = len(units[-1]) + 1
        # The pinned witness prints 28 twice. The second reading is 1.2.29
        # in the Ratnaprabhā witness indexed by GRETIL.
        expected = 28 if (chapter, pada, number) == (1, 2, 29) else number
        if int(printed) != expected:
            raise ValueError(f"Unexpected marker {printed} at {chapter}.{pada}.{number}")
        text = re.sub(r"-\s+", "", " ".join([*fragments, text]))
        if not re.fullmatch(r"[\u0900-\u0963\u0964\u0965\s]+", text):
            raise ValueError(f"Unexpected characters at {chapter}.{pada}.{number}")
        units[-1].append(f"{chapter}.{pada}.{number}\t{text}")
        fragments.clear()
    if fragments or tuple(map(len, units)) != COUNTS[chapter - 1]:
        raise ValueError(f"Unexpected pāda coverage in chapter {chapter}")
    return [row for unit in units for row in unit]


def main() -> None:
    directory = repo_root() / "data/raw/brahma-sutras"
    directory.mkdir(parents=True, exist_ok=True)
    rows = [
        row
        for chapter, (revision, digest) in enumerate(REVISIONS, 1)
        for row in parse_chapter(read_revision(directory, revision, digest), chapter)
    ]
    output = directory / "wikisource-numbered.tsv"
    output.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"Prepared {len(rows)} sūtras in {sum(map(len, COUNTS))} pādas")


if __name__ == "__main__":
    main()
