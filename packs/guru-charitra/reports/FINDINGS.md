# Findings — chapter order and completeness of the Guru Charitra sources

**Resolved.** This report established that none of the four archive.org sources could ship: the cleanest text
is unlicensed and incomplete, the cleanest complete text is CC BY-ND, and both CC0 scans are OCR-damaged.
The pack is now built from the **Marathi Wikibooks** transcription instead — complete, clean and CC BY-SA 4.0,
verified at 0.962 mean 8-gram coverage. See `NOTES-AUDIT.md`, "Resolution". The measurements below are kept as
the evidence for that decision and as the reason the audit tools still ship with the pack.

Date: 2026-12-04. All numbers below are produced by the scripts in `tools/` and stored in
`reports/chapter-order.json` and `reports/coverage.json`. Nothing here is estimated.

## 1. Chapter order (adhyāya identification)

`tools/order_chapters.py` matches each OCR unit against the clean SUVRATSUT transcription with 4-gram
similarity and accepts a match only at **similarity ≥ 0.30 and margin ≥ 0.08** over the runner-up.

```
units 52   witness chapters 53   accepted 47   (6,407 ovis)
readable colophons 39          agreeing 37   (95 %)
```

Two colophons disagree with their content, both OCR damage rather than content:

| unit | colophon read as | content matches | verdict |
| --- | --- | --- | --- |
| 38 | 18 | adhyāya 34 (0.62) | colophon misread |
| 55 | 75 | adhyāya 51 (0.61) | colophon garbage |

The scan is genuinely out of order — unit 34 holds adhyāya 30 and is followed by adhyāya 31 — and the
similarity match corrects it without using the colophons. That the two independent signals agree on 37 of
39 readable colophons is what makes the ordering trustworthy.

### Rejected units

| unit | verdict | best chapter | similarity | margin | why |
| --- | --- | --- | --- | --- | --- |
| 15 | duplicate of unit 12 | 13 | 0.572 | 0.416 | rescan of the same page block |
| 16 | duplicate of unit 12 | 13 | 0.549 | 0.396 | rescan of the same page block |
| 17 | duplicate of unit 12 | 13 | 0.479 | 0.288 | 353 verses: scan merged the ch13 tail with later pages |
| 22 | unmatched | 18 | 0.416 | 0.026 | adhyāya 18 sits between two chapters with identical openings; cannot be separated on content |
| 52 | duplicate of unit 53 | 49 (witness) | 0.520 | 0.362 | colophon says 48, content is the ch48/49 block (see below) |

## 2. Completeness (8-gram coverage against a clean transcription)

`tools/coverage.py` measures the fraction of each chapter's Devanagari 8-grams that occur anywhere in a
source. A present chapter scores high even with OCR noise; an absent one collapses. Bold = clearly damaged.

| adhyāya | ramchandra | kamat | chitrashala |
| --- | --- | --- | --- |
| 1 | 0.76 | 0.41 | 0.30 |
| 2 | 0.73 | 0.44 | 0.39 |
| 3 | 0.75 | 0.44 | 0.41 |
| 4 | 0.76 | 0.42 | 0.40 |
| 5 | 0.80 | 0.45 | 0.38 |
| 6 | 0.78 | 0.37 | 0.38 |
| 7 | 0.75 | 0.40 | 0.37 |
| 8 | 0.77 | 0.43 | 0.42 |
| 9 | 0.79 | 0.43 | 0.42 |
| 10 | 0.80 | 0.42 | 0.41 |
| 11 | 0.72 | 0.59 | 0.35 |
| 12 | **0.26** | 0.61 | 0.36 |
| 13 | 0.80 | 0.61 | 0.33 |
| 14 | 0.71 | 0.67 | 0.38 |
| 15 | 0.70 | 0.60 | 0.33 |
| 16 | 0.71 | 0.59 | 0.31 |
| 17 | 0.78 | 0.61 | 0.32 |
| 18 | 0.77 | 0.60 | 0.33 |
| 19 | 0.73 | 0.60 | 0.31 |
| 20 | 0.74 | 0.59 | 0.32 |
| 21 | 0.80 | 0.43 | 0.39 |
| 22 | 0.73 | 0.47 | 0.42 |
| 23 | 0.79 | 0.43 | 0.41 |
| 24 | 0.79 | 0.44 | 0.43 |
| 25 | 0.77 | 0.42 | 0.39 |
| 26 | 0.79 | 0.39 | 0.41 |
| 27 | 0.80 | 0.46 | 0.42 |
| 28 | 0.74 | 0.34 | 0.37 |
| 29 | **0.18** | 0.51 | **0.26** |
| 30 | 0.79 | 0.51 | **0.25** |
| 31 | 0.73 | 0.31 | 0.40 |
| 32 | 0.77 | 0.38 | 0.36 |
| 33 | 0.78 | 0.41 | 0.37 |
| 34 | 0.77 | 0.39 | 0.39 |
| 35 | 0.76 | 0.32 | 0.37 |
| 36 | 0.73 | 0.34 | 0.35 |
| 37 | 0.73 | 0.37 | 0.36 |
| 38 | 0.73 | 0.56 | 0.37 |
| 39 | 0.71 | 0.58 | 0.34 |
| 40 | 0.71 | 0.39 | 0.36 |
| 41 | 0.69 | 0.43 | 0.44 |
| 42 | 0.67 | 0.39 | 0.41 |
| 43 | 0.74 | 0.59 | 0.33 |
| 44 | 0.72 | 0.56 | **0.28** |
| 45 | 0.73 | 0.64 | 0.35 |
| 46 | 0.74 | 0.61 | 0.34 |
| 47 | 0.72 | 0.62 | 0.31 |
| 48 | 0.47 | 0.40 | 0.43 |
| 49 | 0.84 | 0.43 | 0.44 |
| 50 | 0.73 | 0.40 | 0.43 |
| 51 | 0.75 | 0.43 | 0.44 |
| 52 | 0.74 | **0.20** | 0.46 |
| mean | **0.716** | 0.470 | 0.372 |

Reading of the table:

- **ramchandra** is by far the best text (~0.7–0.8 everywhere) and is bimodal: adhyāyas **12, 29 and 48**
  fall off a cliff. Chapter 12 is absent (the clean transcription's opening `श्रीगुरू म्हणती जननीसी`
  occurs zero times), chapter 29 is absent, chapter 14 exists only as a 4-verse fragment, and chapter 48
  survives only in part.
- **kamat** is a noise floor around 0.40–0.45 with cleaner stretches at 0.59–0.67 and a hole at 0.20
  (adhyāya 52). Its verse text is readable, but every page carries running headers, decorative bands
  (`ॐ मर न मः …`) and footnote lines.
- **chitrashala** is flat at ~0.37: uniformly noisy, not locally broken. The ṭīkā is interleaved with the
  verse, so verse and commentary cannot be separated without another pass.

### Page furniture is not what limits the scans

`tools/clean_scan.py` drops running heads, licence stamps, page numbers, decorative bands and footnote
blocks with explicit rules. It keeps 91.2 % of the Devanagari in the Kamat scan and 96.0 % in the
Chitrashala scan — and the coverage score does not move (Kamat 0.470 → 0.470, Chitrashala 0.372 → 0.370).
The limiting factor is therefore **per-letter OCR error inside the verses**, not the page frame. Stripping
furniture is necessary for reading the scan, but it does not make it collatable automatically.

## 3. The tail (adhyāyas 47–52) is an edition-structure problem, not an OCR problem

The similarity matrix for units 51–56 against witness chapters 47–53:

| | w47 | w48 | w49 | w50 | w51 | w52 | w53 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| unit 51 | **0.57** | 0.37 | 0.12 | 0.11 | 0.13 | 0.11 | 0.09 |
| unit 52 | 0.14 | 0.14 | **0.52** | 0.15 | 0.14 | 0.12 | 0.12 |
| unit 53 | 0.12 | 0.13 | **0.59** | 0.13 | 0.13 | 0.11 | 0.11 |
| unit 54 | 0.11 | 0.11 | 0.14 | **0.60** | 0.12 | 0.11 | 0.12 |
| unit 55 | 0.13 | 0.13 | 0.14 | 0.12 | **0.61** | 0.15 | 0.11 |
| unit 56 | 0.11 | 0.11 | 0.11 | 0.11 | 0.15 | **0.63** | 0.10 |

Two OCR units (52 and 53) both match witness chapter 49, and witness chapter 48 matches no unit. Unit 52
carries the colophon `अष्टचत्वारिंशोऽध्यायः ॥४८॥`. The SUVRATSUT edition prints **53** chapter units and
its last one calls itself `गुरुचरित्राध्याय बावन्न` (adhyāya 52), so the two editions do not divide the
tail the same way. Resolving it needs a printed edition in hand; a similarity score cannot decide it, and
the script does not pretend to.

## 4. Consequence for the pack

There is **no source that is at once complete, clean and redistributable**:

| source | complete | clean | redistributable |
| --- | --- | --- | --- |
| ramchandra 2019 | no (12, 29, 48 damaged) | **yes** (~0.72) | **no** (no licence stated) |
| SUVRATSUT 2017 | yes | **yes** | **no** (CC BY-ND) |
| Kamat (CC0) | yes | no (~0.47 + page furniture) | **yes** |
| Chitrashala (CC0) | probably | no (~0.37 + ṭīkā mixed in) | **yes** |

`manifest.json` therefore declares **no `passages`**: under G10 nothing may be committed from a
`redistribute: false` source, and the draft spine is built from exactly such a source.

## Options

1. **Adopt the Kamat CC0 scan as base** (`redistribute: true`). Write a page-furniture stripper
   (running headers, decorative band, footnotes), then collate verse by verse against ramchandra where
   its coverage is > 0.7. This is the only route that ships text, and it is real work: ~7,300 verses with
   roughly half their 8-grams damaged.
2. **Find or commission a clean transcription with a usable licence** (a library digitisation with an
   explicit PD/CC0 statement, or a scholar's e-text). Then everything in `tools/` works unchanged.
3. **Cite-only pack**: keep `redistribute: false`, ship loci and short quotes, no full text. Legal today,
   but a text pack with no text is of little use to readers.

## Reproduce

```sh
python3 packs/guru-charitra/tools/build_spine.py            # 52 draft units, 7,306 markers
python3 packs/guru-charitra/tools/order_chapters.py         # chapter order + colophon check
python3 packs/guru-charitra/tools/coverage.py --all         # per-chapter 8-gram coverage
```

`data/raw/guru-charitra/` is gitignored; `FETCH.md` there has the exact URLs and sha256 sums.
