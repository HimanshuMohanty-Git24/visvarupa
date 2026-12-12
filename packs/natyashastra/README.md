# Nāṭyaśāstra

Follow Bharata’s account of the origin of theatre, the techniques of performance, and how rasa arises on stage.

## Source and licence

The primary witness is the Sanskrit Wikisource transcription of the *Bharatamunipraṇīta Nāṭyaśāstra*. The compiled readings retain the source’s CC BY-SA 4.0 licence and credit its contributors. The source register records the 37 chapter revisions and raw SHA-256 digests. The manifest records the digest of the normalized import. The reader displays Sanskrit in Devanāgarī and IAST. [Pinned chapter index](https://sa.wikisource.org/wiki/नाट्यशास्त्रम्?oldid=41512) · [Licence](https://creativecommons.org/licenses/by-sa/4.0/) · [Source register](source-witnesses.json)

The GRETIL witness is a related transcription adapted from Sanskrit Documents and is useful for checking numbering. It carries its source file’s terms and serves as a local comparison. [GRETIL witness](https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/5_poetry/1_natya/bharnatu.htm)

## Text coverage

The pack contains 4,345 numbered reading groups across 34 populated chapters. Each locus `ns:chapter.number` uses the Wikisource numbering. The parser strips MediaWiki markup and keeps the Sanskrit group preceding its explicit numbered separator, including intervening prose when it occurs in the same group. The group label therefore identifies a source boundary, which can cover more than one line or an unnumbered discussion followed by a verse.

Chapters 31, 32 and 34 have no numbered text in their pinned pages. Chapter 23 is explicitly incomplete. The register also records 44 skipped numbers, eight repeated addresses, and the outlying chapter 8 marker 1655. Repeated and anomalous addresses are withheld pending collation. [Repair inventory](TODO_REPAIR.json)

## Graph and provenance

Contextual extraction covers the first workqueue windows of chapters 1 and 4 and the chapter 6 rasa discussion. It includes the founding of theatre, the playhouse, the attribution of performance traditions, and the relationships among aesthetic states. The bridge generator uses cited identities and keeps Bharata Muni separate from the epic king. It keeps Brahmā distinct from Brahman. Further contextual extraction and the missing readings remain open.

## Reproduce the import

```powershell
$env:PYTHONUTF8 = "1"
uv run python pipeline/scripts/prepare_natyashastra.py
uv run visvarupa validate packs/natyashastra
uv run visvarupa validate bridges
```

The preparation script uses the pinned chapter revisions and checks each source digest before recreating the TSV. After a refresh, run the same script with `--curate-mentions` to reapply the evidence filter to the generated lexical layer.
