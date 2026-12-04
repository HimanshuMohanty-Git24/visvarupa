# Śrī Gurucaritra

> **Thesis:** The Guru Charitra tells the two Dattātreya incarnations — Śrīpāda Śrīvallabha and Nṛsiṃha
> Sarasvatī — as the dialogue of Siddha Muni and Nāmadhāraka, and teaches that the guru's grace is the means
> to every human end.

Tradition Pack `gurucar` (folder `packs/guru-charitra/`, corpus `gc`, loci `gc:<adhyaya>.<ovi>`).

**Status: text complete and checked; graph layer still to come.**

| | |
| --- | --- |
| adhyāyas | 52 |
| ovis | 7,174 |
| text | Marathi, Devanāgarī, one ovi per passage |
| source | Marathi Wikibooks transcription (`src:mr-wikibooks-gc`) |
| licence | work public domain (pre-1700, PD-India); transcription CC BY-SA 4.0 |
| verification | 8-gram coverage 0.962 mean, 0.930 lowest, against an independent 53-chapter transcription; ovi counts within −2/+4 |
| English | none — no Indian public-domain translation exists (gate G10) |
| graph | 6 figures/place, 346 `MENTIONS` edges, all quotes verbatim |

## Scope

- **Text:** `corpus/gc/<adhyaya>.jsonl`, 7,174 passages, loci `gc:<adhyaya>.<ovi>` with the ovi index
  positional inside the adhyāya. The edition's own numbering restarts mid-chapter (chapter 1 runs 1–100 and
  then 1–49), so it cannot serve as a stable address and is not stored.
- **Why Wikibooks:** the cleanest complete scans are either unlicensed or CC BY-ND, and both CC0 scans are
  OCR-damaged (0.37–0.47 coverage). The Wikibooks transcription is the only complete, clean, redistributable
  witness found. The audit that led there — including the rejected candidates — is in `reports/FINDINGS.md`
  and `NOTES-AUDIT.md`.
- **Verification:** every chapter was checked against the SUVRATSUT transcription, including its neighbours,
  so a chapter filed in the wrong slot would show up. `reports/wikibooks-verify.json` holds the table;
  `reports/wikibooks-import.json` holds pageids, revids, timestamps and per-chapter hashes.
- **English:** none. Every English version located is a modern copyrighted edition; the pack ships without
  `passage.en`. A Viśvarūpa study rendering (CC BY 4.0, `status: review`) is permitted later and would be
  labelled as such.
- **Graph, seed layer:** `nodes/curated-figures.jsonl` and `edges/curated-mentions.jsonl` carry the five
  narrative figures and the holy place, each `MENTIONS` edge grounded in the pada that names them — 346
  edges, no benediction formulae. `tools/tag_figures.py` regenerates both from the committed corpus, so the
  layer is deterministic. The *lexical* hub layer (`guru`, `bhakti`, `avatara`, …) and the speaker turns are
  left to `new-text --refresh`: they need `indic-transliteration`, which an offline checkout does not have.
  Dattātreya has **no canon hub** (only `mbh:person/dattatreya` with three Mahābhārata verses), so Śrīpāda
  and Nṛsiṃha stay pack-local until a bridge is curated.

## Pipeline

```sh
# 1. fetch the wiki pages (see FETCH.md for the exact API URLs)
# 2. wikitext -> one ovi per line
python3 packs/guru-charitra/tools/import_wikibooks.py
# 3. check every chapter against the independent witness
python3 packs/guru-charitra/tools/verify_wikibooks.py
# 4. write corpus/gc/*.jsonl + corpus/gc.structure.json
python3 packs/guru-charitra/tools/build_pack.py
# 5. the seed graph (deterministic, offline)
python3 packs/guru-charitra/tools/tag_figures.py
# 6. dependency-free pre-check, then the real gates
python3 packs/guru-charitra/tools/check_pack.py
uv run visvarupa validate packs/guru-charitra
```

`check_pack.py` re-checks spine↔passage counts, ids, endpoints, duplicates, ontology kinds/predicates,
provenance and verbatim grounding. It is not a gate implementation — `validate` stays authoritative — but it
runs here, and on `packs/yoga-sutras` it reports the same clean result (302 nodes, 862 edges, 1,203 grounded
quotes), which is how it was calibrated.

## Tooling kept from the source audit

The pack also contains the audit tools, because they are what proved the other sources unusable and they
run against any new scan:

| tool | purpose |
| --- | --- |
| `build_spine.py` | segments an OCR scan into ovis (writes only to gitignored `data/`) |
| `order_chapters.py` | identifies each scan segment's adhyāya against a clean witness |
| `coverage.py` | measures which chapters a transcription actually contains (8-gram) |
| `clean_scan.py` | strips running heads, stamps, bands and footnotes from a scan |
| `verify_wikibooks.py` | per-chapter check of the imported text, including neighbours |

## Known limits

- The Wikibooks text is a **transcription, not a critical edition**. It contains the edition's own slips; a
  verse-by-verse collation against a printed edition is the next scholarly step, not a blocker for the graph.
- Chapter 48's colophon repeats chapter 47's name (`शूद्रवरप्रदानं`) in this transcription; it is recorded as
  printed, not silently corrected.
- The SUVRATSUT witness divides adhyāyas 47–52 differently (53 units), which is why the neighbour check shows
  cross-coverage of 0.47/0.48 exactly there. The committed numbering follows the 52-chapter work.
