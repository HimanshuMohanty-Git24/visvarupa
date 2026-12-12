"""Fetch and process the Sanskrit Wikisource Nāṭyaśāstra chapter witnesses."""

import argparse
import hashlib
import re
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urlencode

from visvarupa.newtext import HEAD, clean_wikitext
from visvarupa.util import read_json, read_jsonl, repo_root, write_json, write_jsonl

HOST = "https://sa.wikisource.org"
TITLE = "नाट्यशास्त्रम्"
TO_DEVA = str.maketrans("0123456789", "०१२३४५६७८९")
TO_ARABIC = str.maketrans("०१२३४५६७८९", "0123456789")
END = re.compile(r"(?:[|।॥.]{1,3}[ \t]*(?P<closed>[०-९0-9]+)[ \t]*[|।॥.]{1,3}(?=[ \t]|$)"
                 r"|(?:॥|\.\.)[ \t]*(?P<open>[०-९0-9]+)[ \t]*$)", re.MULTILINE)


def fetch(url, path):
    if not path.exists():
        body = subprocess.check_output(
            ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "4", "--max-time", "30", url]
        )
        path.write_bytes(body)
    return path.read_bytes()


def chapter_source(chapter, directory, recorded):
    title = f"{TITLE}/अध्यायः_{str(chapter).translate(TO_DEVA)}"
    url = f"{HOST}/wiki/{quote(title)}"
    if recorded:
        revision = recorded["oldid"]
    else:
        html = fetch(url, directory / f"ch{chapter:02}.html")
        match = re.search(rb'"wgRevisionId":(\d+)', html)
        if not match:
            raise ValueError(f"No page revision for chapter {chapter}")
        revision = int(match[1])
    raw = f"{HOST}/w/index.php?" + urlencode({"title": title, "oldid": revision, "action": "raw"})
    payload = fetch(raw, directory / f"ch{chapter:02}-{revision}.wiki")
    digest = hashlib.sha256(payload).hexdigest()
    if recorded and digest != recorded["sha256"]:
        raise ValueError(f"Source digest mismatch for chapter {chapter}")
    return {"chapter": chapter, "url": url, "oldid": revision, "sha256": digest}, payload


def reading(payload, chapter):
    text = clean_wikitext(payload.decode("utf-8-sig"))
    matches = list(END.finditer(text))
    def printed_number(match):
        return int((match["closed"] or match["open"]).translate(TO_ARABIC))

    counts = Counter(map(printed_number, matches))
    anomalous = {1655} if chapter == 8 else set()
    last = max(counts.keys() - anomalous, default=0)
    previous = 0
    records = {}
    for match in matches:
        number = printed_number(match)
        block = text[previous:match.start()].strip()
        if previous == 0:
            # The first marker follows titles and, where present, a speaker cue.
            block = re.split(r"\n[ \t]*\n", block)[-1]
        previous = match.end()
        if number < 1 or counts[number] > 1 or number in anomalous:
            continue
        # Preserve the source group leading to each printed marker, including
        # unnumbered prose between markers. Imported loci cite these groups.
        lines = (line for line in block.splitlines() if not line.startswith(HEAD))
        passage = " ".join(" ".join(lines).split())
        if re.search(r"[\u0904-\u0939]", passage):
            records[number] = passage
    return records, {
        "duplicate_numbers": sorted(n for n, count in counts.items() if count > 1),
        "missing_numbers": sorted(set(range(1, last + 1)) - counts.keys()),
        "numbered_records": len(records),
        "last_marker": last,
        "anomalous_markers": sorted(anomalous & counts.keys()),
    }


def main():
    root = repo_root()
    directory = root / "data/raw/natyashastra"
    directory.mkdir(parents=True, exist_ok=True)
    register = root / "packs/natyashastra/source-witnesses.json"
    recorded = {r["chapter"]: r for r in read_json(register)["chapters"]} if register.exists() else {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        witnesses = list(pool.map(lambda n: chapter_source(n, directory, recorded.get(n)), range(1, 38)))
    lines = []
    for record, payload in witnesses:
        records, inventory = reading(payload, record["chapter"])
        record.update(inventory)
        lines.extend(f"{record['chapter']}.{n}\t{text}\n" for n, text in sorted(records.items()))
        print(f"Chapter {record['chapter']}: {inventory}")
    write_json(directory / "chapter-revisions.json", {"chapters": [record for record, _ in witnesses]})
    (directory / "wikisource-numbered.tsv").write_text("".join(lines), encoding="utf-8", newline="\n")
    print(f"Extracted {len(lines)} numbered groups from {len(witnesses)} revision-pinned chapters")


def curate_mentions() -> None:
    """Retain lexical candidates only where the selected evidence supports the sense."""
    from visvarupa.bridges import NATYA_MEMBERS

    pack = repo_root() / "packs/natyashastra"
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
    inspected = {(node, locus) for _, node, locus, _, _ in NATYA_MEMBERS}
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
