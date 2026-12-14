# New pack: Śrī Gurucaritra (Marathi, 52 adhyāyas, Dattātreya tradition)

## Text

**Śrī Gurucaritra** — a Marathi ovi poem in **52 adhyāyas**, framed as the dialogue of Siddha Muni and
Nāmadhāraka, narrating the two Dattātreya incarnations (Śrīpāda Śrīvallabha and Nṛsiṃha Sarasvatī).
Attributed to Sarasvatī Gaṅgādhar; some printed editions name Parashuram Kavi.

| field | value |
| --- | --- |
| slug | `guru-charitra` |
| id | `gurucar` |
| corpus | `gc` |
| levels | `adhyaya,ovi` |
| tradition | `dattatreya-bhakti` |
| loci | `gc:<adhyaya>.<ovi>` |
| passages | 7,174 across 52 adhyāyas |

## Why it belongs

The canon holds only **three Mahābhārata verses for Dattātreya** (`mbh:13.91.4`, `mbh:13.91.5`,
`mbh:13.137.5`), and `compare_concept("Dattatreya")` reports *no cross-text hub* joining him. The Guru
Charitra is the central Dattātreya text of the Marathi tradition and the natural bridge to a later
Śrīpāda Śrīvallabha Caritāmṛta pack (same figure, two texts).

## Source and licence

**Marathi Wikibooks**, `गुरूचरित्र`, 52 subpages — <https://mr.wikibooks.org/wiki/गुरूचरित्र>.

- The index page carries `{{प्रताधिकार मुक्त साहित्य}}` and the category `प्रताधिकार मुक्त साहित्य-भारत`
  (public domain in India); the work is pre-1700. The wiki text itself is CC BY-SA 4.0, which this repo
  already accepts for Wikisource sources.
- 52 chapters, **7,174 ovis**. Forty-nine chapters print an `ओवीसंख्या` footer; those footers are recorded
  but not reliable (29 agree with the parsed count, 17 are off by 1–2, one by 23, and chapter 25 prints 180
  against 79 numbered ovis), so the completeness check is the witness comparison below.
- Chapter order is taken from the `मागील`/`पुढील` links of each page header, not from the headings: the wiki
  spells some ordinals two ways and one `पुढील` link is misspelled (`अकारावा` for `अकरावा`). Pageids, revids,
  timestamps and per-chapter hashes are in `reports/wikibooks-import.json`.

### Verification

Checked chapter by chapter against an independent 53-chapter transcription (SUVRATSUT upload on archive.org),
including the neighbouring chapters so that a chapter in the wrong slot cannot pass:

```
chapters 52   mean self-coverage 0.962   flagged []
lowest chapter 0.930 (adhyāya 36)   off-diagonal 0.02–0.13
ovi counts vs witness: −2 … +4
```

Full table: `reports/wikibooks-verify.json`.

### Why not the archive.org scans

Four sources were tested first; none could ship (numbers from `tools/coverage.py`, table in
`reports/FINDINGS.md`):

| source | complete | clean (mean 8-gram) | redistributable |
| --- | --- | --- | --- |
| `ramchandra_20190516` (no licence) | no — adhyāyas 12, 29, 48 damaged | 0.716 | no |
| `144.gurucharitramarathi` (SUVRATSUT) | yes | 1.000 (witness) | no — CC BY-ND 3.0 |
| `ncgl…Kamat` (CC0) | yes | 0.470 + page furniture | yes |
| `GWvA…Chitrashala` (CC0) | probably | 0.372 + ṭīkā interleaved | yes |

Stripping the page furniture from the CC0 scans keeps 91–96 % of their Devanagari but does not raise coverage,
so the damage is letter-level OCR error inside the verses. Hence the switch to the wiki transcription.

## English gloss — none (G10)

Every English version located is a modern copyrighted edition: the Namdhari eLibrary OCR (no translator,
date or licence, unreadable), Ashok 2019 (“Simplified & Edited”, no licence), `saibaba.us` and
`saishiridi.com` (modern translations), Ekkirala Bharadwaja (20th c.), and `PKetkarGC` (an audiobook,
CC BY-NC-ND). Gate G10 admits none. The pack ships without `passage.en`; a Viśvarūpa study rendering is
permitted later and is labelled as such.

## What is in the branch

- `corpus/gc/*.jsonl` — 7,174 passages, `locus`, `dev`, `quality: {"dev": "mr.wikibooks"}`.
- `corpus/gc.structure.json` — 52 adhyāyas with verse counts and colophon names.
- `nodes/curated-figures.jsonl` — Dattātreya, Śrīpāda Śrīvallabha, Nṛsiṃha Sarasvatī, Siddha Muni,
  Nāmadhāraka, Gaṇagāpura.
- `edges/curated-mentions.jsonl` — 346 `MENTIONS` edges, quote = the verbatim pada that names the figure.
- `alias_registry.json`, `TODO_REPAIR.json` — the registry entries and the known gaps.
- `manifest.json` — one primary source (`redistribute: true`) and three reference sources (`false`).
- `tools/`: `import_wikibooks.py`, `verify_wikibooks.py`, `build_pack.py`, plus the audit tools
  (`build_spine.py`, `order_chapters.py`, `coverage.py`, `clean_scan.py`).
- `reports/`: import, verification, chapter order, coverage, findings, figure tagging.
- `tools/check_pack.py` — dependency-free pre-check (spine counts, ids, endpoints, ontology, provenance,
  verbatim grounding). Clean on this pack and on `packs/yoga-sutras`, used as calibration.

## Known limits

- It is a **transcription, not a critical edition**. A verse-by-verse collation against a printed edition is
  the next scholarly step; it does not block the graph.
- Chapter 48's colophon repeats chapter 47's name (`शूद्रवरप्रदानं`) in this transcription; recorded as
  printed, not silently corrected.
- Loci are positional inside an adhyāya because the edition's own ovi numbers restart mid-chapter
  (chapter 1 runs 1–100 and then 1–49).

## Graph seed

`tools/tag_figures.py` matches a small curated Marathi lexicon against the committed corpus and writes one
node per figure plus one `MENTIONS` edge per verse that names them, with the pada as a verbatim quote
(benediction formulae such as `श्रीगुरुदत्तात्रेयार्पणमस्तु` are excluded). Deterministic, offline, and
re-runnable; the lexical hub layer and speaker turns belong to `new-text --refresh`.

## Hubs it can join

`canon:concept/{avatara,bhakti,guru,moksha,yoga,shakti}`, `canon:person/{vishnu,shiva,krishna,narada}`.
Dattātreya itself has **no hub**, so Śrīpāda and Nṛsiṃha enter as new entities until a bridge is curated.
