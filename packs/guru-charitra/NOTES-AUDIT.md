# Guru Charitra — source audit & licence notes

Date: 2026-12-04. Scope: GRETIL, sanskritdocuments.org, both Wikisource (sa/te/mr), DCS, archive.org.
Numbers are from `tools/coverage.py` and `tools/order_chapters.py`; the raw tables are in
`reports/coverage.json` and `reports/chapter-order.json`.

## Headline (corrected)

The **work is public domain** (Sarasvatī Gaṅgādhar, pre-1700). The earlier version of this note called
`ramchandra_20190516` the best anchor. That was half right: it is the cleanest text by a wide margin, but
it is **not complete**. An 8-gram coverage test against a clean transcription puts it at 0.72 overall and
collapses on adhyāyas 12 (0.26), 29 (0.18) and 48 (0.47); adhyāya 14 survives only as a four-verse
fragment. It also states **no licence**, so it cannot ship.

There is no source that is simultaneously complete, clean and redistributable.

## Sources tested

| Source | Dev. chars | Verse markers | 52nd-adhyāya colophon | Mean 8-gram coverage | Licence |
| --- | --- | --- | --- | --- | --- |
| `ramchandra_20190516` “गुरुचरित्र संपूर्ण” | 557,394 | 7,607 | yes (`द्विपंचाशत्तमोऽध्यायः ॥५२॥`) | **0.716** | none stated |
| `144.gurucharitramarathi` (SUVRATSUT 2017) | 579,377 | 7,272 | — (53 chapter units) | 1.000 (witness) | **CC BY-ND 3.0** |
| `ncgl…Kamat` (eGangotri/Sarayu) | 793,691 | 5,038 strict | yes | 0.470 | **CC0** |
| `GWvA…Chitrashala` (with ṭīkā) | 577,957 | 5,672 (ṭīkā inflates) | no | 0.372 | **CC0** |
| `shreegurucharitramarathi`, `Gurucharitra.` | 0 | 0 | — | — | legacy encoding, unusable |
| `in.ernet.dli.2015.495060` (Nirṇayasāgar 1901) | — | — | no | — | **different work** (“परशुरामकविकृत गुरुचरित्र”) |

## Correction to an earlier assumption

The archive.org item `in.ernet.dli.2015.495060` (Nirṇayasāgar, 1901) is titled
**“परशुरामकविकृत गुरुचरित्र”** — a **different work** (Parashuram Kavi), with no “नमोजी विघ्नहरा” and no
52-adhyāya colophon. It must not be used as an anchor.

## What the numbers mean

- **ramchandra** is bimodal: 0.67–0.84 for most chapters, 0.18–0.47 for four. A present-but-noisy chapter
  does not fall to 0.18; those pages are missing or duplicated.
- **kamat** sits at a 0.40–0.45 floor with cleaner stretches at 0.59–0.67 and a hole at adhyāya 52 (0.20).
  Every page carries running heads, a decorative band (`ॐ मर न मः …`) and footnote blocks.
- **chitrashala** is flat at ~0.37. Its ṭīkā is interleaved with the verse, so verse and commentary are
  not separable without another pass.
- **Cleaning does not help the score.** `clean_scan.py` removes the page frame and keeps 91.2 %
  (Kamat) / 96.0 % (Chitrashala) of the Devanagari, yet coverage stays at 0.470 / 0.370. The damage is
  inside the verse words.

## English gloss — none usable

Gate G10 admits only Indian public-domain translators. Everything found fails:

| Version | Verdict |
| --- | --- |
| `shri-guru-charitra` (archive.org, “eng”) | Namdhari eLibrary OCR; no translator, publisher, date or licence; text unreadable → unusable |
| `shreegurucharitraenglish` (Ashok, 2019) | “Simplified & Edited by Ashok” — modern derivative, no licence → not PD |
| `saibaba.us/texts/gurucharitra`, `saishiridi.com` PDF | modern English translations, copyrighted |
| Ekkirala Bharadwaja, *Sri Guru Charitra in English* | modern (20th c.), copyrighted |
| `PKetkarGC` | an **audiobook**, CC BY-NC-ND, © Rajanikant Chandwadkar → not a text |

## Resolution (2026-12-04, later the same day)

The search continued on the wikis, which the first pass had only checked for the exact title
`गुरुचरित्र` on Wikisource. **Marathi Wikibooks** hosts the complete book as 52 subpages
(`गुरूचरित्र/अध्याय …`), moved there from Marathi Wikisource:

- index page <https://mr.wikibooks.org/wiki/गुरूचरित्र> carries `{{प्रताधिकार मुक्त साहित्य}}` and the
  category `प्रताधिकार मुक्त साहित्य-भारत` (public domain in India); the work is pre-1700;
- the wiki text itself is CC BY-SA 4.0, which this repo already accepts for Wikisource sources;
- 52 chapters, **7,174 ovis**. Forty-nine chapters print an `ओवीसंख्या` footer, but those footers are not
  reliable: 29 agree with the parsed count, 17 differ by 1–2, one by 23, and chapter 25 prints 180 against 79
  numbered ovis. They are recorded and not treated as a check. The real check is the witness comparison
  below, where the per-chapter counts agree within −2/+4;
- chapter order comes from the `मागील`/`पुढील` links, not from the headings (the wiki spells some ordinals two
  ways, and one `पुढील` link is misspelled `अकारावा` for `अकरावा`).

Verification against the independent SUVRATSUT transcription (`tools/verify_wikibooks.py`): **mean 8-gram
coverage 0.962, minimum 0.930**, and off-diagonal coverage 0.02–0.13 everywhere except the witness's own
47/48 duplication (0.47–0.48), where the witness — not the committed text — is at fault.

The pack is therefore built from `src:mr-wikibooks-gc` with `redistribute: true`. The four sources below stay
in `manifest.json` as references: the two CC0 scans remain useful as verse-level witnesses, and the SUVRATSUT
text is the structural check.

## OCR / edition defects found

- ramchandra: two page blocks scanned twice (units 12/13 and 33/35), two cut-off fragments, page order
  scrambled (unit 34 holds adhyāya 30), 13 colophons destroyed, verse numbering restarts mid-chapter.
- The SUVRATSUT edition has **53** chapter units and numbers its last one `गुरुचरित्राध्याय बावन्न`
  (adhyāya 52). The 52-chapter work and this edition divide the tail differently; units 52 and 53 both
  match its chapter 49. Resolving adhyāyas 47–52 needs a printed edition.
- Kamat ends with `द्विपंचाशत्तमोऽध्यायः` and is structurally complete, but scores 0.20 on adhyāya 52 — the
  same tail disagreement.

## Verification witnesses

- `144.gurucharitramarathi` — cleanest complete text, **structural witness only** (CC BY-ND: no
  redistribution, and no text is copied from it).
- `ncgl…Kamat` and `GWvA…Chitrashala` — **CC0**, usable to witness individual verses and, if adopted, to
  ship.

Neither CC0 scan is clean enough to be a base without collation.
