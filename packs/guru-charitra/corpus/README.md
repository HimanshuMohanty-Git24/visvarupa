# Corpus — `gc`

```
gc.structure.json   52 adhyāyas: verse counts, colophon names, paths 1–52
gc/1.jsonl … 52.jsonl   7,174 passages
```

Loci are `gc:<adhyaya>.<ovi>`, the ovi index positional inside the adhyāya. The edition's own numbering
restarts mid-chapter (chapter 1 runs 1–100 and then 1–49), so it cannot be a stable address and is not stored.

A passage is minimal by design:

```json
{"dev": "…", "locus": "gc:1.2", "quality": {"dev": "mr.wikibooks"}}
```

No `en`, because no Indian public-domain translation exists (G10). No `sa`: the text is Marathi, not Sanskrit.

## Rebuilding

```sh
python3 packs/guru-charitra/tools/import_wikibooks.py   # wikitext -> one ovi per line
python3 packs/guru-charitra/tools/verify_wikibooks.py   # per-chapter check vs witness
python3 packs/guru-charitra/tools/build_pack.py         # -> corpus/gc/*.jsonl + structure
```

`build_pack.py` deletes and rewrites `gc/*.jsonl`; the structure file is regenerated from the same source, so
counts can never drift from the text. Import, verify and build all report their own numbers — do not hand-type
counts into docs.
