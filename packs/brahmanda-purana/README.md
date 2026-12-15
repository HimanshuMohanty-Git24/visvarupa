# Brahmanda Purana

The graph connects the Purāṇa's cosmology, genealogies, ritual teachings and divine narratives through verse-grounded evidence and shared cross-text hubs.

## Scope and addresses

The available pinned Sanskrit Wikisource transcription supplies 13802 source addresses in 156 chapters across three bhāgas. Devanagari and IAST come from fetched Sanskrit through deterministic transliteration. Exhaustive graph extraction is in progress through the local text-v1 workqueue; completion is tracked by `coverage.json` after promotion. No claim of finished graph coverage is made until every available verse is covered.

Loci have four fields: `brahmandap:<bhaga>.<numbering_run>.<adhyaya>.<printed_verse>`. The numbering-run axis is explicitly editorial: it increments when a chapter's printed counter decreases, distinguishing repeated labels in Uttara44 without inventing missing hundreds. Ordinary chapters have run1. Examples: `brahmandap:1.1.5.61` and `brahmandap:3.2.44.11`. The final numeric field is always the attested printed verse label, subject only to the scan-supported corrections recorded in `SOURCE_ADJUSTMENTS.json`.

Adjacent printed185 fragments in Uttara1 are kept together at `brahmandap:3.1.1.185`, with fragment-contained quotation and review required. The electronic duplicates and editorial suffix around Pūrva5.61–62 were resolved by the documented source audits. Source gaps and uncertain readings remain explicit in `TODO_REPAIR.json`.

## Sources and licensing

- [Sanskrit Wikisource](https://sa.wikisource.org/wiki/ब्रह्माण्डपुराणम्), attributed to its contributors: **CC BY-SA4.0**, underlying classical Sanskrit public domain. `SOURCES.json` records every page revision and SHA256. Passages retain that licence independently of the graph's CC BY4.0 licence. Adaptations are limited to documented markup/note removal, transliteration, source-evidenced segmentation and numbering metadata.
- [Khemraj1914 Indian Sanskrit edition, Mumukshu Bhawan Collection](https://archive.org/details/Fwtd_brahmand-maha-puran-sanskrit-printed-khemraj-1914-mumukshu-bhawan-collection): **CC0 1.0 Universal**, as declared by the archive publisher. Its fetched OCR is a reference; targeted scan leaves establish the audited printed markers. No unverified OCR passage wording is substituted for the transcription.
- SANSKNET/GRETIL Sanskrit parts1–3, based on a Venkatesvara Steam Press Indian edition/reprint: the publisher states **“THIS GRETIL TEXT FILE IS FOR REFERENCE PURPOSES ONLY! COPYRIGHT AND TERMS OF USAGE AS FOR SOURCE FILE.”** Accordingly `redistribute:false`; no wording from these reference files is shipped. They share some defects with Wikisource and are not treated as independent corrected editions.

No Western translation, unverified English translation or generated study rendering is included.

## Reproduction

From the repository root:

```sh
uv run python packs/brahmanda-purana/fetch_sources.py
uv run python packs/brahmanda-purana/prepare_sources.py
uv run visvarupa new-text brahmanda-purana --refresh
uv run python packs/brahmanda-purana/update_metadata.py
uv run python packs/brahmanda-purana/repair_speakers.py
uv run python packs/brahmanda-purana/merge_mentions.py
uv run visvarupa build-bridges
uv run visvarupa validate packs
uv run visvarupa validate bridges
uv run visvarupa compile
cd web
pnpm build
pnpm preview
```

Raw sources and queue files stay gitignored. The source inventory and audit metadata are committed; scripture is never retyped. Extraction follows `skills/add-sacred-text/SKILL.md` and `workqueue/EXTRACTION_SPEC.md`, with one subagent per batch, literal quote gates and explicit rejection of false tags. Refresh preserves extraction outputs; widening the frozen hub lexicon requires re-verification. After promotion, run `merge_mentions.py` to merge any exact duplicate deterministic/extracted mention triples while retaining extracted review decisions and both sources of provenance. `collect_proposals.py` preserves accepted ontology proposals separately from graph edges. `audit_extraction.py --require-complete` checks explicit verse coverage and literal quotes, including proposal examples.

Open `/explore/brahmanda-purana`, `/cosmos/brahmanda-purana`, or the Reader at `/explore/brahmanda-purana/read/1.1.1` after compilation.

## Continue the extraction

Use **Contribute → Deepen a chapter → Brahmanda** on the website, alongside Mahābhārata and Rāmāyaṇa. The same coverage data supplies its bhāga progress tables, open-batch count and copyable prompts. This is rewardless community work.

Run `uv run visvarupa queue build brahmanda-purana` to build local batches from the committed Sanskrit. No epic fetch/stage pipeline is needed. Check `EXTRACTION_CHECKPOINT.json`, select batch IDs absent from its completed list, and claim them with `uv run visvarupa queue claim brahmanda-purana --ids <open-batch-ids> --agent <you>`. Local claims are not a shared global lock, so coordinate scopes with other contributors.

Read one assigned batch per extractor context, follow `workqueue/EXTRACTION_SPEC.md`, and gate each output with `uv run visvarupa queue complete brahmanda-purana <id>`. Cover every available verse; copy literal quotes programmatically, verify every automatic hub tag and preserve uncertainties as review. Keep the four-part addresses and source audit policies intact.

**Preserve published work before promotion.** The queue outputs are gitignored. A fresh contributor's queue lacks the earlier accepted outputs, and the current text-pack promoter rebuilds extracted files from local completions. Do not replace the published graph with only your new batches. Promote with the complete workqueue, or merge only your replayed runs into the committed graph while retaining all other provenance, speaker resolutions, rejected tags and proposals. Compare against the published checkpoint to demonstrate that earlier work survives. Never fabricate missing outputs or mark old batches done without gating them.

After safely promoting, run `repair_speakers.py`, `merge_mentions.py`, `build-bridges`, pack/bridge validation, tests, compile and the web build. `expand-itihasa` is for the two epics and must not be run for this pack. Preserve existing proposal history when collecting local proposals. `write_checkpoint.py` updates the completed-run ledger and the existing bounty board from the maintainer's complete queue; its guard refuses a partial checkout that would drop published runs.
