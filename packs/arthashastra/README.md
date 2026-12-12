# Kauṭilya’s Arthaśāstra

The graph follows how the disciplines of learning connect to government, economic life and the conduct of rulers. Passage addresses follow the Kangle edition as encoded by SARIT. The reader displays Sanskrit in IAST and in programmatically generated Devanāgarī.

## Edition and attribution

R. P. Kangle, *The Kauṭilīya Arthaśāstra*, Part I, Sanskrit Text, second edition, University of Bombay, 1969. Sanskrit digital text by Muneo Tokunaga and collaborators. The SARIT edition (0.1_005) credits Richard Mahoney for TEI conversion and Jinkyoung Choi for updating the markup. The Sanskrit reading and transliteration retain the source’s CC BY-SA 3.0 Unported licence. [Pinned SARIT edition](https://github.com/sarit/SARIT-corpus/blob/1eac9ee0b055c8d11147edac4a75c76008ccc363/kautalyarthasastra.xml) · [Licence](https://creativecommons.org/licenses/by-sa/3.0/)

Original XML SHA-256 is `9eed724dd0bc803e9d32fb8032aa432c352f53d0bb5355fb22a8767d7415e1d2`. The manifest records the normalized TSV SHA-256.

## Coverage and relationship evidence

The spine has 5,395 numbered Sanskrit passages, including prose and verse, in 150 chapters across all 15 books. Alphabetic segments share one numeric locus. The importer omits editorial notes, strips page and label markup and normalizes whitespace. It reads the leading letter O or U as a zero in affected book 2 labels, checking the resulting address against the enclosing chapter. The repair inventory records one unnumbered source block and two label anomalies.

The graph includes corpus-wide lexicon-derived mentions with source loci and verbatim matched tokens. Contextual checks corrected several person and place names before bridge generation. The scoped extraction of all 12 sūtras of book 1, chapter 2 adds 18 relationships and five concepts. Contextual extraction across the remaining chapters is pending.

## Reproduce the source import

```powershell
$env:PYTHONUTF8 = "1"
uv run python pipeline/scripts/prepare_arthashastra.py
```

The script checks the original XML digest and produces the same TSV passed to `new-text`. For a fresh scaffold, apply the contextual lexicon corrections with `--curate-mentions` after importing. The committed pack also contains the gated contextual extraction described in [EXTRACTION_SPEC.md](../../workqueue/EXTRACTION_SPEC.md).
