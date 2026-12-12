"""Collect numbered Tamil couplets from the Tamil Wikisource source edition."""

import hashlib
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin

from visvarupa.util import repo_root

INDEX = "https://ta.wikisource.org/wiki/திருக்குறள்,_மூலம்"
MADURAI = "https://projectmadurai.org/pm_etexts/utf8/pmuni0001.html"
TSV_SHA256 = "5e6e7a3a94434e1a99b57bf532ca37a2e81f48fd00cdc624d01b0b3ecefe4b60"
COUPLET = re.compile(
    r"(?:^|\n)[ \t]*([^\n]+)\n([^\n]+?)\s*\{\{(?:pline|float_right)\s*\|\s*(\d+)\s*(?:\|[^}\n]+)?\}\}",
    re.IGNORECASE,
)


class EditionHTML(HTMLParser):
    def __init__(self, payload: bytes):
        super().__init__()
        self.links = []
        self.poems = []
        self.feed(payload.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        if "poem" in attributes.get("class", "").split() and attributes.get("data-mw"):
            self.poems.append(json.loads(attributes["data-mw"])["body"]["extsrc"])


def fetch(url: str, path: Path) -> bytes:
    if not path.exists():
        payload = subprocess.check_output(
            ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "3", "--max-time", "35", url]
        )
        path.write_bytes(payload)
    return path.read_bytes()


def main():
    raw = repo_root() / "data/raw/tirukkural"
    raw.mkdir(parents=True, exist_ok=True)
    index = fetch(INDEX, raw / "wiki-main.html")
    links = sorted({
        urljoin(INDEX, link) for link in EditionHTML(index).links
        if unquote(link).split("#", 1)[0].split("?")[0].startswith((
            "/wiki/திருக்குறள்,_மூலம்/", INDEX + "/",
        )) and "#" not in link and "?" not in link
    })

    def chapter(item):
        index, url = item
        payload = fetch(url, raw / f"chapter-{index:03}.html")
        revision = re.search(rb'"wgRevisionId":(\d+)', payload)
        texts = EditionHTML(payload).poems
        verses = []
        for poem in texts:
            for match in COUPLET.finditer(poem):
                first, second, number = match.groups()
                verses.append((int(number), " ".join(first.split()) + " " + " ".join(second.split())))
        if not verses:
            for paragraph in re.findall(r"<p\b[^>]*>(.*?)</p>", payload.decode("utf-8"), re.DOTALL):
                marker = re.search(r'<span[^>]*id="line(\d+)">\1</span>', paragraph)
                if marker and "<br" in paragraph:
                    text = unescape(re.sub(r"<[^>]+>", " ", paragraph[:marker.start()])).replace("\u2060", "")
                    verses.append((int(marker[1]), " ".join(text.split())))
        if [n for n, _ in verses] == [71, 71, *range(73, 81)]:
            # The Wikisource chapter prints the 72nd couplet with its preceding number.
            verses[1] = (72, verses[1][1])
        if any(not re.fullmatch(r"[\u0b80-\u0bff\s.,;?!:’'\-]+", text) for _, text in verses):
            raise ValueError(f"Unexpected characters in extracted text: {url}")
        return url, int(revision[1]) if revision else None, hashlib.sha256(payload).hexdigest(), verses

    print(f"Chapter links: {len(links)}", flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        pages = list(pool.map(chapter, enumerate(links, 1)))
    verses = sorted(row for _, _, _, rows in pages for row in rows)
    counts = {n for n, _ in verses}
    print(f"Numbered records: {len(verses)}, distinct: {len(counts)}")
    print("Missing numbers:", sorted(set(range(1, 1331)) - counts))
    for url, rev, _, rows in pages:
        if len(rows) != 10 or rev is None:
            print("Chapter exception:", url, rev, [n for n, _ in rows])
    (raw / "chapter-revisions.json").write_text(
        json.dumps([{"url": url, "oldid": rev, "html_sha256": sha, "verses": [n for n, _ in rows]}
                    for url, rev, sha, rows in sorted(pages, key=lambda page: page[3])],
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    if [n for n, _ in verses] != list(range(1, 1331)):
        raise ValueError("The source does not resolve to one text for each numbered couplet")
    output = "".join(
        f"{1 if n <= 380 else 2 if n <= 1080 else 3}.{(n - 1) // 10 + 1}.{(n - 1) % 10 + 1}\t{text}\n"
        for n, text in verses
    ).encode("utf-8")
    digest = hashlib.sha256(output).hexdigest()
    if digest != TSV_SHA256:
        raise ValueError(f"Wikisource text differs from the recorded edition: {digest}")
    madurai = fetch(MADURAI, raw / "pm0001.html").decode("utf-8-sig")
    comparator = re.findall(
        r"<tr\b[^>]*>\s*<td[^>]*>(.*?)<td valign=bottom>\s*(\d+)", madurai, re.DOTALL | re.IGNORECASE
    )
    misnumbered = {i: int(label) for i, (_, label) in enumerate(comparator, 1) if int(label) != i}
    if len(comparator) != len(verses) or misnumbered != {72: 71, 753: 752, 781: 7811, 1293: 12983}:
        raise ValueError("Unexpected Project Madurai row numbering")
    def tamil_letters(text):
        return re.sub(r"[^\u0b80-\u0bff]", "", re.sub(r"<[^>]+>", "", text))

    differing = [number for number, text in verses if tamil_letters(text) != tamil_letters(comparator[number - 1][0])]
    if 72 in differing:
        raise ValueError("Project Madurai no longer corroborates the corrected couplet 72")
    (raw / "wikisource-numbered.tsv").write_bytes(output)
    print("Normalized TSV SHA-256:", digest)
    print("Project Madurai Tamil-letter matches:", len(verses) - len(differing))
    (raw / "edition-variants.json").write_text(json.dumps(differing) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
