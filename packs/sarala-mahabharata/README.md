# Sāraḷā Dāsa’s Odia Mahābhārata

The graph follows Sāraḷā Dāsa’s Odia reworking of the epic through its Gaṇeśa invocation and the Pāṇḍavas’ family stories.

## Edition and source rights

The primary text is the Odia Mahābhārata of Sāraḷā Dāsa in Arttaballabha Mohanty’s edition. The ERC DHARMA repository records the rekeying coordinated by Thomas Malten and digitization and editorial work by Arlo Griffiths, Shila Schoots and Michaël Meyer. The source repository states no redistribution licence for the digital transcription. This pack publishes the index, graph and brief quotations. The full transcription stays local. [Pinned transcription and project notes](https://github.com/erc-dharma/odia-mahabharata/tree/c7aaadedad75ef84e7d19c3e1e50ec579a3303d9) · [Mohanty edition scans](https://archive.org/details/odia-mahabharata)

## Coverage and citations

The index contains 84,810 identifiable numbered couplets on 7,147 printed pages in 21 files. The edition inventory records all 22 source files, their hashes, and the results of parsing each file. The numbering follows the digital witness and is provisional where the printed pages have yet to be checked independently. [Edition inventory](edition-inventory.json)

Loci follow `sm:edition-file-slot.printed-page.printed-couplet`. The file slots remain fixed even when a file is withheld. Thus `sm:1.259.2` identifies slot 1, `MBO-01(1)`, printed page 259, couplet 2. The reader shows the printed couplet numbers present on each page. Those numbers can restart or have gaps.

The parser requires exactly two consecutive verse lines ending in a numeric marker on a page identified by the containing file. It filters prose and editorial annotations and withholds repeated addresses. Slot 19, `MBO-10(4)`, is withheld because all its page tags identify another part. The source authors also document missing pages, transcription errors and especially unreliable input in volume 7. [Repair inventory](TODO_REPAIR.json)

Contextual extraction covers four pages, `sm:1.1`, `sm:1.3`, `sm:1.259` and `sm:22.109`. The graph distinguishes the singular Aśvinī Kumāra in one account from the Aśvins as a pair in another. Shared identities are tied to specific couplets. The devotional concept comparisons remain in review.

## Reproduce the index and check evidence

```powershell
$env:PYTHONUTF8 = "1"
uv run python pipeline/scripts/prepare_sarala_mahabharata.py
uv run python pipeline/scripts/prepare_sarala_mahabharata.py --verify-evidence
uv run visvarupa validate packs/sarala-mahabharata
uv run visvarupa validate bridges
```

The evidence check verifies the local TSV against the manifest digest and checks every published node and relationship quote against that exact witness.
