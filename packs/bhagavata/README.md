# Bhāgavata Purāṇa

Follow bhakti through the Bhāgavata's dialogue and narratives, and trace its people and teachings back to their Sanskrit passages.

## Witness and coverage

The primary text is Sanskrit Wikisource's Śrīmadbhāgavatapurāṇam, traditionally attributed to Vyāsa. The wiki transcription and its adaptations are attributed to Sanskrit Wikisource contributors under CC BY-SA 4.0. The graph data uses CC BY 4.0. The source registry records the revision permalink and SHA-256 for every chapter, including both parts of the tenth skandha. [Sanskrit Wikisource index](https://sa.wikisource.org/w/index.php?oldid=372616) · [Pinned source registry](source-revisions.json) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

Loci use `bhag:<skandha>.<adhyāya>.<numbered passage>`. The preparation script strips markup and colophons, recognizes speaker markers, and compares each wiki passage at the same numeric address with the GRETIL reference entered by Ulrich Stiehl. It preserves the wiki reading after a normalized character comparison and withholds uncertain alignments for collation. The reference is marked CC BY-NC-SA 4.0 and is used for comparison only. [GRETIL reference and attribution](https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_bhAgavatapurANa.htm)

The chapter inventory spans all twelve skandhas. Some passages remain unresolved where source numbering diverges, a marker cannot be parsed, or the text comparison falls short. The repair inventory lists withheld reference addresses and wiki-only marker candidates by chapter. It records collation work independently of graph review. The separate Māhātmyas and English translations are outside the current scope. [Repair inventory](TODO_REPAIR.json)

## Graph scope

The pack includes lexical mentions, speaker turns and reviewed extraction from the opening two chapters. Name matches that require further identity work remain in review, while verified Bhāgavata members use identifying verses as provenance. A quote-checked editorial resonance connects its teaching on devotion with Bhagavad Gītā 12.2. Contextual review across the rest of the text remains open.

## Rebuild

```powershell
$env:PYTHONUTF8 = "1"
uv run python pipeline/scripts/prepare_bhagavata.py
uv run visvarupa new-text bhagavata --refresh
uv run visvarupa build-bridges
uv run visvarupa validate packs/bhagavata --human
uv run visvarupa validate bridges
```
