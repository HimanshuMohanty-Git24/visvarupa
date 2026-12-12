# Tirukkuṟaḷ

The graph follows the Tirukkuṟaḷ’s account of virtue through its teachings on restraint, truthful speech and refraining from harm.

## Source and numbering

The reader preserves the Tamil root text attributed to Tiruvaḷḷuvar and provides deterministic ISO 15919 transliteration. The edition follows the Tamil Wikisource transcription of the *Tirukkuṟaḷ, mūlam* scan provided by Tamil Virtual Academy. Wikisource contributors are credited under CC BY-SA 4.0. The underlying scan is available under CC0 1.0. [Wikisource edition, revision 1892628](https://ta.wikisource.org/wiki/திருக்குறள்,_மூலம்?oldid=1892628) · [Tamil Virtual Academy scan](https://commons.wikimedia.org/wiki/File:திருக்குறள்,_மூலம்.pdf)

All 1,330 couplets across 133 chapters in Aṟattuppāl, Poruṭpāl and Kāmattuppāl have a reading. Loci use `tk:book.chapter.couplet` with consecutive chapter numbers across books and couplet numbers 1–10 within each chapter. The traditional global number is `10 × (chapter − 1) + couplet`.

The chapter register records the Wikisource revisions and hashes of the rendered HTML used to extract the couplets. The manifest records the SHA-256 of the normalized TSV. The parser joins the two displayed lines with a space. The love chapter numbers the second couplet 71 a second time. The importer resolves this as 72 using its position between 71 and 73 and its reading's agreement with the second row of the corresponding Project Madurai chapter. [Chapter and variant register](source-witnesses.json)

Project Madurai PM0001 is a comparison witness. The two editions agree at 1,221 couplets after removing spacing and punctuation from the Tamil readings. The register lists the 109 remaining couplets, for which this pack retains the Wikisource reading. The comparison uses Project Madurai’s row order, as its printed numbers have four errors. [Project Madurai Unicode edition](https://projectmadurai.org/pm_etexts/utf8/pmuni0001.html)

## Graph and scope

The gated extraction covers chapters 3, 4, 30 and 33. It cites the ISO transliteration of the Tamil at each locus and keeps Tamil concepts under their own identifiers. The links to Dharma, Satya and Ahiṃsā are editorial comparisons in review. The link to Indra is approved at the couplet that names Intiraṉ. Contextual extraction in the other chapters is pending.

## Verify the import

```powershell
$env:PYTHONUTF8 = "1"
uv run python pipeline/scripts/prepare_tirukkural.py
uv run visvarupa validate packs/tirukkural
uv run visvarupa validate bridges
```

The preparation script reads cached chapter HTML or retrieves the source pages, checks the chapter and couplet inventory, and verifies the normalized TSV against the registered digest. It stops if the fetched reading changes.
