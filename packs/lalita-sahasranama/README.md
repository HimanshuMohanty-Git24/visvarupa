# Lalita Sahasranama

The graph traces the hymn's praise of the one goddess through her epithets and the ideas she embodies, linking Shakta worship to the shared Sanskrit canon.

## Scope and provenance

`lalitasaha` contains the explicitly numbered hymn of Sanskrit Wikisource revision 32228. Loci `lalitasaha:1.<verse>` preserve its verse numbers; chapter `1` is a synthetic wrapper, not a Brahmanda Purana chapter number. Passages are deterministically transliterated from fetched Devanagari. Extraction uses the local workqueue with verbatim quote checks and semantic rejection of misleading automatic tags.

The source leaves its concluding half-verse unnumbered. It is withheld, so this is a **numbered-hymn pack, not complete coverage of all thousand names**. Prefatory rites, meditation verses, introductory dialogue and phalashruti are outside scope. See `TODO_REPAIR.json`.

## Sources and rights

- [Sanskrit Wikisource revision 32228](https://sa.wikisource.org/w/index.php?oldid=32228), Sanskrit Wikisource contributors. Underlying classical Sanskrit: public domain; transcription: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Passages retain this licence separately from the graph's CC BY 4.0. Adaptations: marginal variant removal and deterministic transliteration. Original and prepared checksums are recorded in the manifest and preparation script.
- [R. Ananthakrishna Sastry, Lalita Sahasranama with Bhaskararaya's Commentary, second edition, Madras, 1925](https://archive.org/details/pli.kerala.rare.25882), Kerala State Library scan. Indian historical reference, fetched locally with checksum recorded. Classical Sanskrit and Bhaskararaya's commentary are public domain; archive metadata supplies no explicit licence for the scan or English, so `redistribute: false`. No passages from it are shipped. OCR lacks usable Sanskrit and verified English alignment.

No Western translation, unverified English overlay or study rendering is included.

## Reproduce

From the repository root:

```sh
mkdir -p data/raw/lalita-sahasranama
curl -fL 'https://sa.wikisource.org/w/index.php?oldid=32228&action=raw' -o data/raw/lalita-sahasranama/wikisource-32228.wiki
uv run python packs/lalita-sahasranama/prepare_source.py
uv run visvarupa new-text lalita-sahasranama --refresh
uv run visvarupa build-bridges
uv run visvarupa validate packs
uv run visvarupa validate bridges
uv run visvarupa compile
```

The preparation script checks the pinned original hash and numbering continuity, removes notes without rewriting scripture, and writes the local ingest source. Refresh preserves extracted records and rejected tags. Rebuilding extraction follows the skill's queue protocol. Raw sources, workqueue files and compiled site data remain gitignored.

The web app discovers the manifest and draws an engraved plate in the pack's accent. Open `/explore/lalita-sahasranama` or `/cosmos/lalita-sahasranama` after compilation.
