"""Merge deterministic mention provenance into an existing extracted mention.

Run after promotion. Extracted review/confidence decisions remain authoritative;
only exact (s,p,t) duplicates in mentions.jsonl are removed.
"""

import json
from pathlib import Path

from visvarupa.util import read_jsonl, write_jsonl


def main():
    edges = Path(__file__).parent/'edges'
    extracted = {}
    by_file = {}
    for path in sorted(edges.glob('extracted-*.jsonl')):
        rows = list(read_jsonl(path))
        by_file[path] = rows
        for row in rows:
            extracted[(row['s'], row['p'], row['t'])] = row
    path = edges/'mentions.jsonl'
    keep, merged = [], 0
    for row in read_jsonl(path):
        target = extracted.get((row['s'], row['p'], row['t']))
        if target is None:
            keep.append(row)
            continue
        provenance = {json.dumps(p, sort_keys=True, ensure_ascii=False): p
                      for p in target['prov'] + row['prov']}
        target['prov'] = [provenance[key] for key in sorted(provenance)]
        merged += 1
    write_jsonl(path, keep, sort_key='id')
    for path, rows in by_file.items():
        write_jsonl(path, rows, sort_key='id')
    print({'duplicate_mentions_merged': merged, 'mentions_retained': len(keep)})


if __name__ == '__main__':
    main()
