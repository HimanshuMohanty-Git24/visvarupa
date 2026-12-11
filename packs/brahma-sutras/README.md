# Brahma Sūtras

Read Bādarāyaṇa's sūtras beside the Upaniṣadic passages they interpret and trace concepts such as Brahman, Ātman and Prāṇa across the canon.

## Witness and numbering

The pack publishes the Sanskrit root text from the four chapters of Sanskrit Wikisource's Vedāntadarśanam, attributed to its contributors under CC BY-SA 4.0. The graph data uses CC BY 4.0. The preparation script records each raw revision's SHA-256, strips wiki markup and colophons, joins wrapped lines, and normalizes the printed numbering. The importer derives IAST and Devanāgarī by deterministic transliteration.

- Adhyāya 1 · [revision 200276](https://sa.wikisource.org/w/index.php?oldid=200276)
- Adhyāya 2 · [revision 200282](https://sa.wikisource.org/w/index.php?oldid=200282)
- Adhyāya 3 · [revision 200283](https://sa.wikisource.org/w/index.php?oldid=200283)
- Adhyāya 4 · [revision 200284](https://sa.wikisource.org/w/index.php?oldid=200284)

Loci use `bs:<adhyāya>.<pāda>.<sūtra>`, which matches the namespace reserved by the existing UpaSārathi candidates. All locus addresses agree with the GRETIL witness extracted from Śaṅkara's commentary. The wiki's second printed 1.2.28 is assigned 1.2.29, as the Ratnaprabhā witness numbers it. Apart from formatting and this address correction, the pack retains the Wikisource readings. [GRETIL address witness](https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_bAdarAyaNa-brahmasUtra-alt.htm) · [Ratnaprabhā reference](https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_bAdarAyaNa-brahmasUtra-subcomm.htm) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

The reference witness is credited to the Sansknet Project and published by GRETIL under CC BY-NC-SA 4.0. It was used for comparison only. The downloaded GRETIL HTML had SHA-256 `1156a8ca3a5b72fb396c6af99e5d2725b6b41b92760b8fd33541b4c69748f3a2`. [GRETIL credits and terms](https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_bAdarAyaNa-brahmasUtra-alt.htm)

## Graph scope

The pack includes lexical mentions and reviewed extractions from pādas 1.1 and 3.3. The inherited Upaniṣad candidates connect their source loci to matching sūtra addresses as editorial reading links marked for review. The Bādarāyaṇa–Vyāsa hub link also remains in review because the identification is traditional. Sanskrit commentary, English glosses, and a full collation of readings across editions are outside the current scope. [Repair inventory](TODO_REPAIR.json)

## Rebuild

```powershell
$env:PYTHONUTF8 = "1"
uv run python pipeline/scripts/prepare_brahma_sutras.py
uv run visvarupa new-text brahma-sutras --refresh
uv run visvarupa build-bridges
uv run visvarupa validate packs/brahma-sutras --human
uv run visvarupa validate bridges
```
