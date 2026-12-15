"""Fetch revision-pinned Sanskrit Wikisource pages; never print corpus text.

Run from the repository root: uv run python packs/brahmanda-purana/fetch_sources.py
Raw downloads and the machine-readable receipt remain under gitignored data/raw/.
"""

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

TITLE = "ब्रह्माण्डपुराणम्"
BASE = "https://sa.wikisource.org"
RAW = Path("data/raw/brahmanda-purana")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.titles = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag != "a" or "new" in attrs.get("class", "").split():
            return
        path = urllib.parse.unquote(urllib.parse.urlsplit(attrs.get("href", "")).path)
        if path.startswith("/wiki/" + TITLE + "/"):
            self.titles.add(path[6:].replace("_", " "))


def get(url, dest):
    if dest.exists():
        return dest.read_bytes()
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "visvarupa-source/0.1 (Sanskrit research)"})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
            dest.write_bytes(data)
            time.sleep(0.25)
            return data
        except urllib.error.HTTPError as error:
            if error.code in (403, 404) or attempt == 2:
                raise
            time.sleep(2 ** attempt)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    inventory = Path(__file__).with_name("SOURCES.json")
    if inventory.exists():
        pinned = json.loads(inventory.read_text(encoding="utf-8"))
        source = pinned["wikisource"]
        for page in source["pages"]:
            data = get(page["raw_url"], RAW / page["file"])
            assert hashlib.sha256(data).hexdigest() == page["sha256"], page["file"]
        (RAW / "FETCH.json").write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        gretil = []
        for reference in pinned["references"]:
            data = get(reference["url"], RAW / reference["file"])
            assert hashlib.sha256(data).hexdigest() == reference["sha256"], reference["file"]
            if reference.get("part"):
                gretil.append({"part": reference["part"], "url": reference["url"],
                               "bytes": len(data), "sha256": reference["sha256"]})
        (RAW / "GRETIL_FETCH.json").write_text(json.dumps({
            "licence": pinned["references"][0]["licence"], "redistribute": False,
            "files": gretil}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"pinned_pages": len(source["pages"]), "reference_files": len(pinned["references"])}))
        return
    queue = deque([TITLE])
    seen = set()
    pages = []
    receipt = RAW / "FETCH.json"
    while queue:
        title = queue.popleft()
        if title in seen:
            continue
        seen.add(title)
        assert len(seen) <= 400, "Unexpected namespace expansion: inspect the source index"
        key = hashlib.sha256(title.encode("utf-8")).hexdigest()[:16]
        url = BASE + "/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
        html = get(url, RAW / f"page-{key}.html").decode("utf-8")
        revision = int(re.search(r'"wgRevisionId"\s*:\s*(\d+)', html).group(1))
        raw_url = BASE + f"/w/index.php?oldid={revision}&action=raw"
        filename = f"ws-{revision}.wiki"
        data = get(raw_url, RAW / filename)
        pages.append({"title": title, "revision": revision, "url": BASE + f"/w/index.php?oldid={revision}",
                      "raw_url": raw_url, "file": filename, "sha256": hashlib.sha256(data).hexdigest(),
                      "bytes": len(data)})
        parser = Links()
        parser.feed(html)
        queue.extend(sorted(parser.titles - seen))
        receipt.write_text(json.dumps({"retrieved": date.today().isoformat(),
            "licence": "CC BY-SA 4.0 (Sanskrit Wikisource transcription); underlying Sanskrit public domain",
            "licence_url": "https://creativecommons.org/licenses/by-sa/4.0/", "redistribute": True,
            "author": "Sanskrit Wikisource contributors", "pages": sorted(pages, key=lambda p: p["title"])},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"pages_fetched": len(pages), "pending_links": len(queue)}, ensure_ascii=False), flush=True)
    print(json.dumps({"pages": len(pages), "receipt": str(receipt)}), flush=True)


if __name__ == "__main__":
    main()
