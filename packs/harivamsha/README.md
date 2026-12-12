# Harivaṃśa

Follow the epic’s narrators into the genealogy, Kṛṣṇa’s childhood in Vraja, and the Yādavas’ journey to Puṣkara.

## Sanskrit sources

- The text is the [Sanskrit Wikisource Harivaṃśapurāṇam](https://sa.wikisource.org/wiki/हरिवंशपुराणम्?oldid=407060), traditionally attributed to Vyāsa, with transcription by Sanskrit Wikisource contributors. The digital three-parvan recension is distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The underlying print edition is unidentified. `source-witnesses.json` pins each chapter URL, revision ID, raw wikitext SHA-256, and numbering exceptions. Append `?oldid=<oldid>` to a chapter URL to see its pinned revision.
- P. L. Vaidya’s 1969 Bhandarkar Oriental Research Institute critical edition is listed as an independent bibliographic witness. The [GRETIL electronic edition](https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_harivaMza.htm) is labelled CC BY-NC-SA 4.0. The pack redistributes Sanskrit Wikisource readings only. Devanāgarī is accompanied by deterministic IAST.

## Coverage

| Parvan | Chapters | Numbered readings |
| --- | ---: | ---: |
| Harivaṃśaparvan | 55 | 2,977 |
| Viṣṇuparvan | 128 | 7,690 |
| Bhaviṣyaparvan | 135 | 5,119 |
| Total | 318 | 15,786 |

Addresses use `hv:<parvan>.<chapter>.<number>`. A record can include adjacent unnumbered lines and a speaker cue within the source number's bounds. The witness register records 301 gaps in the retained ranges, including repeated labels withheld where a unique reading could not be assigned. Four anomalous markers (554 in 1.46, 315 in 2.12, 198 in 2.121, and 97 in 3.5) are recorded separately. Numbering and unassigned text await collation. Chapter colophons with chapter-number markers are excluded.

The graph covers chapters 1.1, 2.7, and 3.120. It contains 37 entities and 142 relationships with exact provenance and six curated `SAME_AS` links to shared hubs. The Dāmodara episode distinguishes the Arjuna trees from the epic warrior. Later graph coverage remains open.

## Reproduce the text

Run from the repository root.

```sh
uv run python pipeline/scripts/prepare_harivamsha.py
uv run visvarupa new-text harivamsha --refresh --from-text data/raw/harivamsha/wikisource-numbered.tsv
uv run python pipeline/scripts/prepare_harivamsha.py --curate-mentions
uv run visvarupa build-bridges
uv run visvarupa validate packs/harivamsha
uv run visvarupa validate bridges
```
