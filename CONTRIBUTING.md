# Contributing to Viśvarūpa

Thank you for helping graph the canon. Every contribution lands as a pull request that the gates can verify. Agents should read **[CLAUDE.md](CLAUDE.md)** first; it is binding for coding agents.

## Ground rules (non-negotiable)

1. **Provenance or it doesn't ship.** Every edge names ≥ 1 verse locus present in the spine. Never invent or approximate a locus.
2. **Authentic Indian sources only.** Sanskrit primary texts; English only from Indian public-domain translators (K. M. Ganguli, M. N. Dutt, Swami Vivekananda, Swami Swarupananda). Where none aligns verse by verse, a labelled *Study rendering · Viśvarūpa* may be written from the committed Sanskrit through the gloss workqueue (`visvarupa gloss …`); it never replaces a translator. No Western translations (gate G10).
3. **Never retype scripture.** Sanskrit, IAST and Devanāgarī come from fetched sources by deterministic transliteration. Quotes are verbatim.
4. **No external LLM APIs in the pipeline.** Extraction runs inside *your* coding agent through the workqueue.
5. **Ambiguity is never silently merged.** Shared names are flagged `ambiguous`; uncertain claims go to `review`.
6. **Licences are data.** Unclear licence → `redistribute: false`. Never commit anything from `data/` or `workqueue/<epic>/`.

## Setup

```bash
uv sync && export PYTHONUTF8=1          # PowerShell: $env:PYTHONUTF8 = "1"
uv run pytest -q                        # no network needed
uv run visvarupa validate packs         # 0 = clean · 2 = review items only · 1 = errors
```

## Path A: continue chapter extraction (the main flywheel)

The website's **Contribute → Deepen a chapter** panel offers Mahābhārata, Rāmāyaṇa and Brahmanda Purana
with progress per book or bhāga, open batches and copyable prompts. These are rewardless community contributions.

You need the staged corpus locally. Run `uv run visvarupa fetch`, then `stage`, `align`, `tag` and `queue build mahabharata ramayana`. These steps are resumable and write only into git-ignored folders.

```bash
uv run visvarupa queue status mahabharata                                     # % done per parvan
uv run visvarupa queue claim mahabharata --n 1 --agent <you> --priority causal
# your agent: read ONLY that batch file, follow workqueue/EXTRACTION_SPEC.md, write out/<batch>.json
uv run visvarupa queue complete mahabharata <batch>                           # the gate: schema, loci, verbatim quotes
uv run visvarupa promote mahabharata
uv run visvarupa expand-itihasa mahabharata
uv run visvarupa build-bridges
uv run visvarupa validate packs bridges && uv run pytest -q
```

**Targeted sprints:** `queue claim … --ids mbh-05-186,mbh-05-187` claims exactly those batches, for example the chapters of one famous episode. With Claude Code, spawn one subagent per batch. With Cursor, Codex or OpenCode, work one batch at a time and keep each batch file in its own context.

**Brahmanda Purana:** the Sanskrit is already committed, so use `uv run visvarupa queue build brahmanda-purana`
without fetching or staging an epic. Choose IDs not listed in its `EXTRACTION_CHECKPOINT.json`, claim them with
`queue claim brahmanda-purana --ids <open-batch-ids> --agent <you>`, then gate each output with
`queue complete brahmanda-purana <id>`. Follow the [pack continuation workflow](packs/brahmanda-purana/README.md#continue-the-extraction)
before promotion: preserve published extraction, speakers, rejected tags, proposals and checkpoint entries.
Do not run the epic-only `expand-itihasa` command for this pack.

## Path B: add a new Sacred Text

```bash
uv run visvarupa new-pack arthashastra --id artha --title "Kauṭilya's Arthaśāstra" --levels adhikarana,adhyaya,sutra
```

Fill in `packs/<slug>/` as follows:

- **Sources** (licence, sha256, `redistribute`) in `manifest.json`.
- **The spine** in `corpus/<corpus>.structure.json`.
- **Entities and edges:** IAST labels, and every edge with a verse locus.
- **A README** stating thesis, scope and known gaps.

Then run `uv run visvarupa validate packs/<slug>`. To prototype extraction for a new corpus first, try **[KumoKG](https://github.com/HimanshuMohanty-Git24/kumokg)**, the companion workbench.

## Path C: review and repair

- Review items: `uv run visvarupa validate packs/<slug> --human` lists edges in `review`. Approve them (`status: approved`) only with a verse that states the claim.
- `TODO_REPAIR.json` in each pack lists claims waiting for a verse locus (lineages, authorship). Find the verse and you can store the claim.
- Ontology gaps go to `proposals.jsonl`, not to ad-hoc predicates.

## Path D: the web explorer

```bash
cd web && pnpm install && pnpm dev     # after `uv run visvarupa compile`
pnpm typecheck && pnpm build
```

Animate only `transform`, `opacity` and `stroke-dashoffset`, and respect reduced motion. Graph layouts come precomputed from `compile`, so never add a force simulation. three.js stays behind a dynamic `import()`.

## Pull request checklist

- [ ] `uv run visvarupa validate packs/<slug>` exits 0 or 2. List the review items in the PR.
- [ ] `uv run visvarupa validate bridges` is clean and `uv run pytest -q` passes.
- [ ] Every new source has a licence, sha256 and `redistribute` flag, and meets the authenticity rule.
- [ ] No hand-typed counts, no compiled artefacts, and nothing from `data/` or `workqueue/<epic>/` is committed.
- [ ] The pack README states its thesis, scope and known gaps.

Claimable work is listed on the **[Bounty Board](docs/BOUNTY_BOARD.md)**.
