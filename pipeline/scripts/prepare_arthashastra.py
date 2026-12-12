"""Extract Kangle passage groups from the pinned SARIT TEI edition."""

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from urllib.request import urlopen

from visvarupa.util import read_json, repo_root, write_json

REVISION = "1eac9ee0b055c8d11147edac4a75c76008ccc363"
URL = f"https://raw.githubusercontent.com/sarit/SARIT-corpus/{REVISION}/kautalyarthasastra.xml"
SHA256 = "9eed724dd0bc803e9d32fb8032aa432c352f53d0bb5355fb22a8767d7415e1d2"
TEI = "{http://www.tei-c.org/ns/1.0}"
LABEL = re.compile(r"KAZ([0-9OU]\d)\.(\d+)\.(\d+)([a-z]*)", re.IGNORECASE)
EXCLUDED = {f"{TEI}{tag}" for tag in ("label", "note", "pb")}


def reading(element: ET.Element) -> str:
    parts = [element.text or ""]
    for child in element:
        if child.tag not in EXCLUDED:
            parts.append(reading(child))
        parts.append(child.tail or "")
    return "".join(parts)


def extract(payload: bytes) -> tuple[dict, list, list, list]:
    root = ET.fromstring(payload)
    books = root.findall(f".//{TEI}body/{TEI}div")
    if [int(book.attrib["n"]) for book in books] != list(range(1, 16)):
        raise ValueError("Unexpected SARIT book inventory")
    groups = defaultdict(list)
    unnumbered = []
    empty = []
    withheld = []
    chapters = 0
    for book in books:
        for chapter in book.findall(f"{TEI}div"):
            chapters += 1
            unit = (int(book.attrib["n"]), int(chapter.attrib["n"]))
            for block in chapter:
                if block.tag not in (f"{TEI}p", f"{TEI}lg"):
                    continue
                lines = list(block) if block.tag == f"{TEI}lg" else [block]
                for line in lines:
                    if line.tag not in (f"{TEI}l", f"{TEI}p"):
                        continue
                    label = line.findtext(f"{TEI}label")
                    text = " ".join(reading(line).split())
                    if label is None:
                        if text:
                            unnumbered.append(unit)
                        continue
                    match = LABEL.fullmatch(label.strip())
                    if not match:
                        raise ValueError(f"Unexpected source label: {label!r}")
                    b, c, n, suffix = match.groups()
                    # In book 2, some labels have a nonnumeric leading zero.
                    address = (int(re.sub("[OU]", "0", b.upper())), int(c), int(n))
                    if label.strip() == "KAZ04.4.46" and unit == (5, 1):
                        withheld.append(label.strip())
                        continue
                    if address[:2] != unit:
                        raise ValueError(f"Address mismatch at {label.strip()} in chapter {unit}")
                    if not text:
                        empty.append(label.strip())
                        continue
                    groups[address].append((suffix, text))
    if chapters != 150:
        raise ValueError(f"Unexpected chapter inventory: {chapters}")
    return groups, unnumbered, empty, withheld


def main() -> None:
    directory = repo_root() / "data/raw/arthashastra"
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / f"{REVISION}.xml"
    if source.exists():
        payload = source.read_bytes()
    else:
        with urlopen(URL, timeout=90) as response:
            payload = response.read()
    if hashlib.sha256(payload).hexdigest() != SHA256:
        raise ValueError("SARIT source digest mismatch")
    if not source.exists():
        source.write_bytes(payload)
    groups, unnumbered, empty, withheld = extract(payload)
    output = directory / "sarit-numbered.tsv"
    written = 0
    with output.open("w", encoding="utf-8", newline="\n") as writer:
        for address, parts in sorted(groups.items()):
            labels = [suffix for suffix, _ in parts]
            if address == (14, 3, 85) and labels == ["", ""]:
                withheld.append("KAZ14.3.85")
                continue
            if labels != sorted(set(labels)):
                raise ValueError(f"Unordered or duplicate segments at {address}: {labels}")
            writer.write(f"{'.'.join(map(str, address))}\t{' '.join(text for _, text in parts)}\n")
            written += 1
    print(f"{written} numbered passages across {len({x[:2] for x in groups})} chapters")
    print(f"Unnumbered body blocks: {unnumbered}")
    print(f"Empty source labels: {empty}")
    print(f"Withheld labels: {withheld}")


def curate_mentions() -> None:
    """Apply contextual decisions to the lexicon output after new-text."""
    pack = repo_root() / "packs/arthashastra"
    edges = pack / "edges/mentions.jsonl"
    nodes = pack / "nodes/hub-linked.jsonl"
    # Keep the positively identified instances of these ambiguous words.
    retained = {
        "person/agni": {"ka:1.21.5", "ka:4.3.5"},
        "person/ambarisha": {"ka:1.6.12"},
        "person/indra": {"ka:1.13.10", "ka:1.15.55"},
        "person/krishna": {"ka:14.3.44"},
        "person/parashurama": {"ka:1.6.12"},
    }
    # These hits refer to other figures or common nouns in this edition.
    rejected = {
        "person/arjuna", "person/dushana", "person/kapila", "person/kardama",
        "person/khara", "person/nishada", "person/sampati", "person/vibhishana",
        "person/vyasa", "place/anga", "place/matsya", "place/vanaprastha",
    }
    by_node = defaultdict(list)
    kept_edges = []
    for line in edges.read_text(encoding="utf-8").splitlines():
        edge = json.loads(line)
        member = edge["t"].removeprefix("artha:")
        if member in rejected or (member in retained and edge["s"] not in retained[member]):
            continue
        by_node[edge["t"]].append(edge)
        kept_edges.append(edge)
    kept_nodes = []
    for line in nodes.read_text(encoding="utf-8").splitlines():
        node = json.loads(line)
        mentions = by_node[node["id"]]
        if mentions:
            node["prov"] = mentions[0]["prov"]
            node["props"]["mentions"] = len(mentions)
            kept_nodes.append(node)
    for path, records in ((edges, kept_edges), (nodes, kept_nodes)):
        path.write_text(
            "".join(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                    for record in records),
            encoding="utf-8", newline="\n",
        )
    registry = pack / "alias_registry.json"
    aliases = read_json(registry)
    aliases["entities"] = [
        entity for entity in aliases["entities"] if entity["id"].removeprefix("artha:") not in rejected
    ]
    write_json(registry, aliases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curate-mentions", action="store_true")
    if parser.parse_args().curate_mentions:
        curate_mentions()
    else:
        main()
