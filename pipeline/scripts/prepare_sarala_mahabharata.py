"""Index clearly marked couplets in the Mohanty edition's Odia transcription."""

import argparse
import hashlib
import re
import subprocess
from collections import Counter

from visvarupa.util import read_json, repo_root, write_json

SOURCE = "https://github.com/erc-dharma/odia-mahabharata"
REVISION = "c7aaadedad75ef84e7d19c3e1e50ec579a3303d9"
PAGE = re.compile(r"\[(MBO-\d{2}(?:\(\d+\))?)-(\d+)\]")
VERSE_END = re.compile(r"\|+\s*(\d+)\s*\|+\s*$")


def numbered_couplets(lines: list[str], edition_file: str) -> tuple[dict, Counter]:
    rows = {}
    ambiguous = set()
    stats = Counter()
    page = None
    openings = []
    previous_page = 0
    for line in lines:
        line = line.strip()
        marker = PAGE.fullmatch(line)
        if marker:
            if marker[1] != edition_file:
                stats["foreign_page_markers_withheld"] += 1
                page = None
                openings.clear()
                continue
            page = int(marker[2])
            if page <= previous_page:
                stats["nonincreasing_page_markers"] += 1
            previous_page = page
            openings.clear()
            continue
        if not line.startswith("<P>"):
            if line:
                openings.clear()
            continue
        text = line.removeprefix("<P>").strip()
        end = VERSE_END.search(text)
        if not end:
            if openings:
                stats["unpaired_opening_lines"] += 1
            openings.append(text)
            continue
        number = int(end[1])
        closing = text[:end.start()].strip()
        if not (page and number and len(openings) == 1 and openings[0] and closing):
            stats["unpaired_numbered_endings"] += 1
        else:
            key = (page, number)
            if key in rows:
                ambiguous.add(key)
            rows[key] = " ".join(f"{openings[0]} {closing}".split())
        openings.clear()
    for key in ambiguous:
        del rows[key]
    stats["ambiguous_addresses_withheld"] = len(ambiguous)
    return rows, stats


def prepare() -> None:
    directory = repo_root() / "data/raw/sarala-mahabharata"
    directory.mkdir(parents=True, exist_ok=True)
    checkout = directory / "erc"
    if not checkout.exists():
        subprocess.run(["git", "clone", SOURCE + ".git", str(checkout)], check=True)
        subprocess.run(["git", "-C", str(checkout), "checkout", "--detach", REVISION], check=True)
    source_files = sorted((checkout / "iso").glob("MBO-*.txt"))
    if len(source_files) != 22:
        raise ValueError(f"Expected 22 edition files, found {len(source_files)}")
    head = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
    if head != REVISION:
        raise ValueError(f"Expected source revision {REVISION}, found {head}")
    inventory = []
    with (directory / "mohanty-numbered.tsv").open("w", encoding="utf-8", newline="\n") as output:
        for slot, path in enumerate(source_files, 1):
            rel = path.relative_to(checkout).as_posix()
            payload = subprocess.check_output(["git", "-C", str(checkout), "show", f"{REVISION}:{rel}"])
            rows, stats = numbered_couplets(payload.decode("utf-8-sig").splitlines(), path.stem)
            for (page, number), text in sorted(rows.items()):
                output.write(f"{slot}.{page}.{number}\t{text}\n")
            inventory.append({
                "slot": slot, "file": rel, "sha256": hashlib.sha256(payload).hexdigest(),
                "printed_pages": len({page for page, _ in rows}), "couplets": len(rows), **stats,
            })
    write_json(directory / "edition-inventory.json", {"revision": REVISION, "files": inventory})
    print(f"{sum(entry['couplets'] for entry in inventory)} indexed couplets in {len(inventory)} edition files")
    for entry in inventory:
        print(entry)


def verify_evidence() -> None:
    """Check every published quotation against the pinned, locally prepared TSV."""
    from visvarupa.gates import validate_path
    from visvarupa.translit import iso_to_iast

    root = repo_root()
    pack = root / "packs/sarala-mahabharata"
    source = root / "data/raw/sarala-mahabharata/mohanty-numbered.tsv"
    payload = source.read_bytes()
    expected = read_json(pack / "manifest.json")["sources"][0]["sha256"]
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError("The local source digest differs from the registered transcription")
    verses = {}
    for line in payload.decode("utf-8").splitlines():
        path, text = line.split("\t", 1)
        verses[f"sm:{path}"] = iso_to_iast(text)
    loaded, issues, stats = validate_path(pack, pack.parent, grounding_lookup=verses.get)
    exact = 0
    for records in (loaded.nodes, loaded.edges):
        for _, _, record in records:
            for prov in record.prov:
                if prov.quote:
                    if not prov.locus or prov.quote not in verses.get(prov.locus, ""):
                        raise ValueError(f"Quotation does not occur verbatim at {prov.locus}")
                    exact += 1
    errors = [issue for issue in issues if issue.severity == "error"]
    if errors or stats["grounding"].get("unchecked"):
        raise ValueError(f"Local provenance validation failed: {errors}")
    print(f"Verified {exact} node and relationship quotations exactly; gate G6: {stats['grounding']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-evidence", action="store_true")
    if parser.parse_args().verify_evidence:
        verify_evidence()
    else:
        prepare()
