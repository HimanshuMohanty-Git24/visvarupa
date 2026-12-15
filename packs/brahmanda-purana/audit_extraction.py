"""Check explicit verse coverage and literal quotes without printing scripture.

The standard queue-completion and pack gates remain mandatory. This adds a
whole-corpus coverage check and the printed185 fragment-boundary policy.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from visvarupa.util import read_json, read_jsonl

PACK = Path("packs/brahmanda-purana")
QUEUE = Path("workqueue/brahmanda-purana")


def quoted_records(value):
    if isinstance(value, dict):
        if 'locus' in value and 'quote' in value:
            yield value
        for child in value.values():
            yield from quoted_records(child)
    elif isinstance(value, list):
        for child in value:
            yield from quoted_records(child)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    state = read_json(QUEUE / "state.json")
    passages = {row["locus"]: row["sa"] for file in (PACK / "corpus/brahmandap").glob("*.jsonl")
                for row in read_jsonl(file)}
    policy = read_json(PACK / "SOURCE_ADJUSTMENTS.json")
    fragments = {}
    for adjustment in policy["adjustments"]:
        if adjustment["kind"] == "repeated-printed-number-composite":
            bhaga, chapter, verse = adjustment["locus"].split(".")
            locus = f"brahmandap:{bhaga}.1.{chapter}.{verse}"
            fragments[locus] = [item["composite_character_range"] for item in adjustment["fragments"]]
    covered, issues = set(), []
    counts = Counter()
    for batch, entry in state["batches"].items():
        if entry["status"] != "done":
            continue
        data = read_json(entry["out"])
        counts["done_batches"] += 1
        for kind, records in (("claim", data.get("claims", [])), ("entity", data.get("new_entities", [])),
                              ("proposal", quoted_records(data.get("proposals", [])))):
            for index, record in enumerate(records):
                locus, quote = record["locus"], record.get("quote", "")
                source = passages.get(locus, "")
                issue = None
                if locus not in passages:
                    issue = "outside-committed-spine"
                elif not quote or quote not in source:
                    issue = "not-literal-committed-quote"
                elif locus in fragments and not any(quote in source[start:end] for start, end in fragments[locus]):
                    issue = "quote-crosses-original-fragment-boundary"
                elif kind == "claim" and (locus in fragments or locus == "brahmandap:2.1.10.77") and record.get("conf", 1) >= 0.75:
                    issue = "damaged-source-interpretation-needs-review"
                if issue:
                    issues.append({"batch": batch, "record": kind, "index": index, "locus": locus, "code": issue})
                else:
                    counts[f"literal_{kind}_quotes"] += 1
                    if kind == "claim":
                        covered.add(locus)
    missing = sorted(passages.keys() - covered)
    complete = counts["done_batches"] == len(state["batches"]) and not missing and not issues
    report = {"complete": complete, "source_verses": len(passages), "explicitly_covered_verses": len(covered),
              "uncovered_verses": len(missing), "batches": len(state["batches"]), "counts": dict(counts),
              "quote_errors": len(issues), "issues": issues, "uncovered_loci": missing}
    destination = Path("data/raw/brahmanda-purana/EXTRACTION_AUDIT.json")
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in ("issues", "uncovered_loci")}, ensure_ascii=False))
    if issues or (args.require_complete and not complete):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
