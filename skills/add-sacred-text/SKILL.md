---
name: add-sacred-text
description: Add a new Hindu Sacred Text to Viśvarūpa as a Tradition Pack — ingest its Sanskrit, build the verse spine, tag the figures and ideas it shares with the canon, bridge it in, pass every gate, and check it in the browser. Use when asked to add a text (Yoga Sūtras, Devī Māhātmya, Śiva Purāṇa, Arthaśāstra, Tirukkuṟaḷ, Bhāgavata, Caraka, Nāṭyaśāstra, Harivaṃśa …).
---

# Add a Sacred Text to Viśvarūpa

You are adding one text as `packs/<slug>/`. Read `CLAUDE.md` first: its rules override this file. Work from the
repo root, in every shell: `$env:PYTHONUTF8 = "1"` (PowerShell) or `export PYTHONUTF8=1` (bash).

## 0 · Non-negotiables (the gates enforce them)

- **Authentic Indian sources only.** Sanskrit (or Tamil, Odia …) primary text; English only from Indian
  public-domain translators. Western translations are rejected (gate G10).
- **Never retype scripture.** Text comes from a fetched file; Devanāgarī ↔ IAST by the pipeline's transliteration.
- **Licences are data.** Record the source's licence exactly as its publisher states it. Unclear → no
  `--redistribute` (the text stays in gitignored `data/raw/<slug>/`; packs ship addresses + short quotes).
- **Provenance or it doesn't ship.** Every edge cites a verse of the spine (G5); quotes are verbatim (G6).
- **No external LLM APIs.** You are the extractor. No API clients, keys or batch scripts in `pipeline/`.

## 1 · Find a source (5 min)

Prefer GRETIL, sanskritdocuments.org, Wikisource (sa), DCS, or a public-domain Indian edition. Note: URL,
edition/editor, licence statement, and the verse numbering (`1.1`, `1.1.1` …). Pick the **slug** (`yoga-sutra`),
a short **id** (`yogas`, ≤ 12 chars, unique) and the **levels** (`pada,sutra`; `adhyaya,shloka`; `kanda,sarga,shloka`).

**Fetch politely, pin the revision.** Wikisource: download `…/w/index.php?oldid=<rev>&action=raw` (the raw
wikitext of one revision) into `data/raw/<slug>/`. Check the verse count against the edition before you go on:
a corpus that drops sūtras is not a complete source (the DCS Yogasūtra, CC BY 4.0, lacks several; the complete
Sanskrit Wikisource text was used instead). Look at the *shape* of a raw file, never its text, in the main session.

## 2 · One command: scaffold + ingest + tag

```powershell
uv run visvarupa new-text yoga-sutras --id yoga --corpus ys --title "Patañjali's Yoga Sūtras" --levels pada,sutra `
  --tradition darshana-yoga --from-text <page-1> --from-text <page-2> … `
  --licence "<exact licence statement>" [--redistribute] --source-title "<edition>" --source-url <url> `
  [--gloss <pd-translation> … --gloss-author "Swami Vivekananda" --gloss-licence "Public domain (1896)" …]
```

What it reads, so you rarely need a cleaning script:

- **Several files/pages** (`--from-text` repeated, in order) – one text split over Wikisource pages.
- **Wikisource wikitext** as is: templates, `<ref>` notes, tags and links are stripped by code; headings and
  `iti … nāma … 'dhyāyaḥ` colophons close a chapter (the colophon names it in the spine) and never leak into a verse.
- **Verse markers** `॥ 1.2 ॥`, `|| 1.2 ||`, `।। 1.2 ।।`, `// YS_1.2 //`, `॥१- २॥`. A marker that drops its chapter
  (`॥ १५ ॥` among `॥ १.१४ ॥`) inherits it (reported as `parse.repaired`).
- **Speaker lines** (`janaka uvāca`, `ṛṣiruvāca`, `devā ūcuḥ` …) become speaker turns, not verse text: `segments.jsonl`,
  `passage.speaker`, SPOKE edges when the name is a figure of the canon (the rest are resolved in the queue, §4).
- **Embedded texts** keep their host's chapter numbers; `--renumber-top` numbers them 1…N (Mārkaṇḍeya Purāṇa
  81–93 → Devī Māhātmya 1–13; the source number stays in the chapter name).
- `.tsv` (`1.2<TAB>text`), `.jsonl` (`{"path": "1.2", "text": "…"}`) and DCS `.conllu` (`## chapter:` + `# sent_counter`).
- **`--gloss`**: a public-domain *Indian* translation printed sūtra by sūtra with its Sanskrit (`…॥N॥` then
  `N. English`). Each item is aligned to the verse whose Sanskrit it reprints, not by the translator's numbering
  (the report says how many aligned, merged, or have no English). It ships as `passage.en`.

The command prints counts: verses, units, `hub_nodes`, `mentions`, `speaker_turns`, `parse` (what was stripped or
repaired). `hub_nodes` are figures/ideas the text shares with the canon (Viṣṇu, Dharma, Prāṇa …), tagged from exact
inflected forms; each cites its first verse with a quote cut from the text. **They are word-form matches, not
meanings** – the queue verifies every one (§4). It also writes `packs/<slug>/ingest.json`, so a later
`uv run visvarupa new-text <slug> --refresh` replays the ingest exactly (agent files are kept; the tagging lexicon is
the one of the first ingest – `--retag` widens it, then re-verify).

**Plate and colours** (optional): drop `web/public/images/plate-<name>.png` and run
`uv run python pipeline/scripts/process_assets.py` (every `plate-*` is picked up; portrait art is cut to 4:3;
budget < 120 KB). In `manifest.json → ui` set `plate`, `accent` (obsidian theme), `accent_light` (parchment),
`short` (plates and the camera bar) and `order` (shelf position). Without a plate the app draws an engraved yantra
plate in the accent; without an accent it still works. Nothing in `web/` needs editing for a new text.

## 3 · Bridge and validate

```powershell
uv run visvarupa validate packs/yoga-sutra --human   # exit 0 clean · 2 review items · 1 errors → fix
uv run visvarupa build-bridges                       # the new pack joins the shared hubs
uv run visvarupa validate bridges                    # every endpoint resolves
```

Fix every error. Never weaken a gate, never invent a locus, never "approximate" a quote.

## 4 · Deepen (where the graph gets good): the extraction queue

You are the extractor (no API). The same resumable protocol as the epics, for any pack:

```powershell
uv run visvarupa queue build <slug>                              # one batch per chapter → workqueue/<slug>/ (gitignored)
uv run visvarupa queue claim <slug> --ids <slug-batch>,… --agent <name>
#   one subagent per batch (or a few short consecutive chapters): it reads ONLY its batch file, follows
#   workqueue/EXTRACTION_SPEC.md (§ text-v1), writes workqueue/<slug>/out/<batch>.json
uv run visvarupa queue complete <slug> <batch>                   # gate: loci, verbatim quotes, speakers, rejects
uv run visvarupa promote <slug>                                  # → nodes/edges extracted-*, speakers, rejected tags
```

Each batch hands its agent the pack's figures and ideas as @handles, the hub tags to **verify** (a wrong one goes in
`rejects[]` with what the word means there – `bhīma` "terrible", `sāgara` as a simile), the speaker turns to
**resolve** (`speakers[]`), the **canon's own labels** for the ideas this chapter names (use them exactly: a shared
label is what makes the bridge), the Sanskrit with loci, and the PD English as orientation. Give the subagents
shared slugs (`new:person/medhas`, `new:concept/samadhi`) so batches merge. `complete` refuses unverbatim quotes,
loci outside the batch, unknown speaker lines and a claim that reuses an @handle the same batch rejects. Doctrine
predicates in core: MEANS_TO, LEADS_TO, OBSTACLE_TO, REMOVES, ASPECT_OF, IDENTIFIED_WITH, PRAISES, EMERGES_FROM,
SHAKTI_OF (plus TEACHES, DEFINES_CONCEPT, CONTRASTS_WITH). Ontology gaps → the agents' `proposals[]`; collect them in
`packs/<slug>/proposals.jsonl`, never a made-up predicate.

`promote` dedupes new entities by **exact IAST label** in a text pack (vowel length is identity: Bhīmā the Devī's
form ≠ Bhīma; Śivā ≠ Śiva) and writes the agents' speaker resolutions into the passages, `segments.jsonl` and the
alias registry (scoped to the batch's verses, so a later refresh resolves them again).

Then, by hand where it helps (edit only `packs/<slug>/`; JSONL sorted, `visvarupa.util.write_jsonl`):

1. **Textual parallels**: `uv run visvarupa find-parallels` (needs the canon's local corpora) now reads every pack
   corpus with committed passages – nothing to register. Few or none is normal for a text that does not reuse
   epic or Vedic verses; its bridges are the shared hubs.
2. **Curate the bridges** in `pipeline/visvarupa/bridges.py` with a reason each: `HUB_SPLIT` (a different figure of
   the same name), `HUB_HOMONYMS` (same name, identity unclear → review), `HUB_VERIFIED` + `HUB_VERIFIED_PACKS`
   (same figure; a verification covers only the packs it names – a later text joins as review), and
   `HUB_EXTRA_MEMBERS` (a node whose label carries an epithet, "Janaka of Videha").
3. **README.md**: thesis (one sentence), scope, sources, known gaps; open items in `TODO_REPAIR.json`.

## 5 · Compile and look at it

```powershell
uv run visvarupa compile          # budget-enforced web data; must report no over_budget
uv run pytest -q
cd web; pnpm install; pnpm build; pnpm preview
```

In the browser: the Canon shelf, the home gallery and the atlas gain a plate; the hero and every heading count
one more Sacred Text; a chapter opens in the Reader (Sanskrit if redistributable, English if `--gloss`); an entity's
**Cross-text connections** card shows the same figure/idea in the other Sacred Texts; the 3D Cosmos shows a new
galaxy and a new camera-bar button (`#/cosmos/<slug>?focus=<entity id>` opens its Study Inspector directly).
Take a screenshot at desktop and phone width if your tools allow.

## 6 · Hand-off (the PR)

- `validate packs/<slug>` exits 0 or 2 (list the review items), bridges validate, pytest passes.
- New source has licence, sha256 (recorded by `new-text`) and the right `redistribute` flag.
- Nothing from `data/`, `workqueue/<epic>/` or `web/public/data/` is committed; no hand-typed counts.
- Report: verses, entities, cited edges, hubs joined, parallels found, review items.
