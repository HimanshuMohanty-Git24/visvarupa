"""Fetch revision-pinned Harivaṃśa wikitext and extract its numbered readings."""

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urlencode

from visvarupa.newtext import HEAD, clean_wikitext
from visvarupa.util import read_json, read_jsonl, repo_root, write_json, write_jsonl

HOST = "https://sa.wikisource.org"
ROOT = "हरिवंशपुराणम्"
PARVANS = ("हरिवंशपर्व", "विष्णुपर्व", "भविष्यपर्व")
LENGTHS = (55, 128, 135)
ANOMALOUS = {(1, 46, 554), (2, 12, 315), (2, 121, 198), (3, 5, 97)}
TO_DEVA = str.maketrans("0123456789", "०१२३४५६७८९")
TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")
MARKER = re.compile(r"(?:[।॥|.]{1,3})[ \t]*([०-९0-9]+(?:[ \t]*\.[ \t]*[०-९0-9]+){0,2})"
                    r"[ \t]*[।॥|.]{1,3}(?=\s|$)")


def query(params, cache):
    if not cache.exists():
        parameters = {"action": "query", "prop": "revisions", "rvprop": "ids|content",
                      "rvslots": "main", "format": "json", "formatversion": 2, **params}
        payload = subprocess.check_output([
            "curl", "--fail", "--silent", "--show-error", "--location", "--retry", "4", "--max-time", "45",
            HOST + "/w/api.php?" + urlencode(parameters),
        ])
        if "query" not in json.loads(payload):
            raise ValueError(f"MediaWiki query failed for {cache.name}")
        cache.write_bytes(payload)
    return read_json(cache)["query"]["pages"]


def extract(text, book, chapter):
    poem = re.findall(r"<poem\b[^>]*>(.*?)(?:</poem>|\Z)", text, re.DOTALL | re.IGNORECASE)
    body = clean_wikitext("\n\n".join(poem) if poem else text)
    markers = []
    for match in MARKER.finditer(body):
        parts = tuple(int(p) for p in match[1].translate(TO_ASCII).split("."))
        if len(parts) == 3 and parts[:2] != (book, chapter):
            continue
        if len(parts) == 2 and parts[0] != chapter:
            continue
        if parts[-1] > 0:
            markers.append((match, parts[-1]))
    if markers:
        last, last_number = markers[-1]
        prior = markers[-2][0].end() if len(markers) > 1 else 0
        trailer = body[prior:last.start()]
        if last_number == chapter and ("हरिवंश" in trailer or "खिलभाग" in trailer) and "ध्याय" in trailer:
            markers.pop()
    multiplicity = Counter(number for _, number in markers)
    seen = {}
    anomalies = []
    start = 0
    for match, number in markers:
        group = body[start:match.start()].strip()
        if start == 0 and not poem:
            group = re.split(r"\n[ \t]*\n", group)[-1]
        start = match.end()
        if (book, chapter, number) in ANOMALOUS:
            anomalies.append(number)
            continue
        if multiplicity[number] > 1:
            continue
        lines = (line for line in group.splitlines() if not line.startswith(HEAD))
        cleaned = " ".join(" ".join(lines).split())
        if re.search(r"[\u0904-\u0939]", cleaned):
            seen[number] = cleaned
    return seen, sorted(n for n, count in multiplicity.items() if count > 1), sorted(set(anomalies))


def main():
    root = repo_root()
    raw = root / "data/raw/harivamsha"
    raw.mkdir(parents=True, exist_ok=True)
    register = root / "packs/harivamsha/source-witnesses.json"
    recorded = {(p["book"], p["chapter"]): p for p in read_json(register)["chapters"]} if register.exists() else {}
    expected = {}
    for book, (parvan, length) in enumerate(zip(PARVANS, LENGTHS, strict=True), 1):
        for chapter in range(1, length + 1):
            title = f"{ROOT}/पर्व {book} ({parvan})/अध्यायः {chapter:0{2 if book == 1 else 3}}".translate(TO_DEVA)
            expected[title] = (book, chapter)
    titles = list(expected)
    batches = [titles[i:i + 10] for i in range(0, len(titles), 10)]

    def fetch(item):
        i, names = item
        if recorded:
            ids = "|".join(str(recorded[expected[name]]["oldid"]) for name in names)
            return query({"revids": ids}, raw / f"pinned-{i:03}.json")
        return query({"titles": "|".join(names)}, raw / f"batch-{i:03}.json")

    material = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for pages in pool.map(fetch, enumerate(batches, 1)):
            for page in pages:
                title = page["title"]
                if title not in expected:
                    raise ValueError(f"Unexpected chapter title {title}")
                material[title] = page.get("revisions", [])
    if set(material) != set(expected):
        raise ValueError("The chapter inventory is incomplete")
    chapters = []
    lines = []
    for title, (book, chapter) in expected.items():
        revs = material[title]
        if not revs:
            raise ValueError(f"Missing source revision for {book}.{chapter}")
        rev = revs[0]
        text = rev["slots"]["main"]["content"]
        sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        prior = recorded.get((book, chapter))
        if prior and sha != prior["sha256"]:
            raise ValueError(f"Source digest mismatch for {book}.{chapter}")
        readings, duplicates, anomalies = extract(text, book, chapter)
        chapters.append({"book": book, "chapter": chapter, "oldid": rev["revid"], "sha256": sha,
                         "url": HOST + "/wiki/" + quote(title.replace(" ", "_")),
                         "numbered_records": len(readings), "duplicate_numbers": duplicates,
                         "anomalous_markers": anomalies,
                         "missing_numbers": sorted(set(range(1, max(readings, default=0) + 1)) - readings.keys())})
        lines.extend(f"{book}.{chapter}.{n}\t{reading}\n" for n, reading in sorted(readings.items()))
    (raw / "wikisource-numbered.tsv").write_text("".join(lines), encoding="utf-8", newline="\n")
    write_json(raw / "source-witnesses.json", {"index_revision": 407060, "parvan_index_revisions": [197169, 138723, 197170],
                                              "chapters": chapters})
    print(f"Extracted {len(lines)} numbered readings from {sum(bool(c['numbered_records']) for c in chapters)} chapters")
    print("Empty chapters:", [(c["book"], c["chapter"]) for c in chapters if not c["numbered_records"]])


def curate_mentions() -> None:
    """Retain lexical candidates only where the selected evidence supports the sense."""
    from visvarupa.bridges import HARI_MEMBERS

    pack = repo_root() / "packs/harivamsha"
    node_file = pack / "nodes/hub-linked.jsonl"
    edge_file = pack / "edges/mentions.jsonl"
    lex_nodes = {node["id"]: node for node in read_jsonl(node_file)}
    evidence = defaultdict(dict)
    contextual = set()
    for path in sorted((pack / "edges").glob("extracted-*.jsonl")):
        for edge in read_jsonl(path):
            contextual.add((edge["s"], edge["p"], edge["t"]))
            for endpoint in (edge["s"], edge["t"]):
                if endpoint in lex_nodes:
                    for provenance in edge["prov"]:
                        if provenance.get("quote") and provenance.get("locus"):
                            evidence[endpoint][provenance["locus"]] = provenance
    inspected = {(node, locus) for _, node, locus, _, _ in HARI_MEMBERS}
    retained = []
    for edge in read_jsonl(edge_file):
        node, locus = edge["t"], edge["s"]
        if (node, locus) in inspected or locus in evidence.get(node, {}):
            evidence[node][locus] = edge["prov"][0]
            if (locus, edge["p"], node) not in contextual:
                retained.append(edge)
    kept_nodes = []
    for node_id, provenance in evidence.items():
        node = lex_nodes.get(node_id)
        if node is None:
            continue
        node["prov"] = list(provenance.values())
        node["props"]["mentions"] = sum(edge["t"] == node_id for edge in retained)
        kept_nodes.append(node)
    materialized = {node["id"] for node in kept_nodes}
    for path in (pack / "nodes").glob("extracted-*.jsonl"):
        materialized.update(node["id"] for node in read_jsonl(path))
    aliases = read_json(pack / "alias_registry.json")
    aliases["entities"] = [entry for entry in aliases["entities"] if entry["id"] in materialized]
    write_json(pack / "alias_registry.json", aliases)
    write_jsonl(node_file, kept_nodes, sort_key="id")
    write_jsonl(edge_file, retained)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curate-mentions", action="store_true")
    if parser.parse_args().curate_mentions:
        curate_mentions()
    else:
        main()
