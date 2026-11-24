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

## 2 · One command: scaffold + ingest + tag

```powershell
uv run visvarupa new-text yoga-sutra --id yogas --title "Patañjali's Yoga Sūtras" `
  --from-text <file-or-url> --levels pada,sutra --tradition darshana `
  --licence "<exact licence statement>" [--redistribute] --source-title "<edition>" --source-url <url>
```

Input formats: plain text with a verse marker closing each verse (`॥ 1.2 ॥`, `|| 1.2 ||`, `// YS_1.2 //`,
Devanāgarī or ASCII digits), or `.tsv` (`1.2<TAB>text`), or `.jsonl` (`{"path": "1.2", "text": "…"}`).
If the source has headers/commentary, strip them into a clean file **with code** (never by retyping), keep it in
`data/raw/<slug>/`, and pass that. The command prints counts: verses, units, `hub_nodes`, `mentions`.
`hub_nodes` are figures/ideas the text shares with the canon (Viṣṇu, Dharma, Prāṇa …), tagged from exact
inflected forms; each cites its first verse with a quote cut from the text.

## 3 · Bridge and validate

```powershell
uv run visvarupa validate packs/yoga-sutra --human   # exit 0 clean · 2 review items · 1 errors → fix
uv run visvarupa build-bridges                       # the new pack joins the shared hubs
uv run visvarupa validate bridges                    # every endpoint resolves
```

Fix every error. Never weaken a gate, never invent a locus, never "approximate" a quote.

## 4 · Deepen (where the graph gets good)

Edit only `packs/<slug>/`. JSONL: one record per line, sorted keys (use `visvarupa.util.write_jsonl`).

1. **The text's own figures and terms** → `nodes/<kind>.jsonl` (`<id>:<kind>/<slug>`, IAST label, unique),
   with `prov: [{locus, quote}]`, and aliases in `alias_registry.json`. Shared names that could mean two
   things get `"ambiguous": true` (G7). Ontology gaps → `proposals.jsonl`, never a made-up predicate.
2. **Relations and teachings** → `edges/<topic>.jsonl`: `{s, p, t, basis, status, prov[], why}`.
   `basis: text` when the verse states it. Editorial readings need `why`. `conf < 0.75` → `status: review`.
3. **Textual parallels** with other packs: if the canon's corpora are on your machine, run
   `uv run visvarupa find-parallels` (verse ↔ verse matches found in the Sanskrit; loci only, never text).
   Add the new corpus to `pipeline/visvarupa/parallels.py` (`PACK_OF`, `load_corpora`) when its passages ship.
4. **README.md**: thesis (one sentence), scope, known gaps; open items in `TODO_REPAIR.json`.

For long texts, split extraction into chapter batches and give each to a subagent that reads only its chapter.

## 5 · Compile and look at it

```powershell
uv run visvarupa compile          # budget-enforced web data; must report no over_budget
uv run pytest -q
cd web; pnpm install; pnpm build; pnpm preview
```

In the browser: the Shelf lists the text; a chapter opens in the Reader (Sanskrit if redistributable);
an entity's **Cross-text connections** card shows the same figure/idea in the other Sacred Texts; the
3D Cosmos shows a new galaxy. Take a screenshot if your tools allow.

## 6 · Hand-off (the PR)

- `validate packs/<slug>` exits 0 or 2 (list the review items), bridges validate, pytest passes.
- New source has licence, sha256 (recorded by `new-text`) and the right `redistribute` flag.
- Nothing from `data/`, `workqueue/<epic>/` or `web/public/data/` is committed; no hand-typed counts.
- Report: verses, entities, cited edges, hubs joined, parallels found, review items.
