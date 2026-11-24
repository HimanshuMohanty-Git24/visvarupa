<div align="center">

<img src="web/public/assets/visvarupa-emblem-160.webp" width="96" alt="" />

# Viśvarūpa · विश्वरूप

**The cosmic form of Indian knowledge: an open, verse-cited knowledge graph of six Sacred Texts.**

`6 Sacred Texts` · `137,133 verses` · `4,296+ entities` · `164,778+ cited connections` · `234 cross-text hubs` · `117 Mahābhārata karma chains`

**Authentic Indian sources only · zero hallucinations · strict verse provenance**

<!-- screenshot: web/public/assets/hero-visvarupa.webp, or replace with a capture of the live site -->
<img src="web/public/assets/hero-visvarupa-800.webp" width="760" alt="Viśvarūpa: six Sacred Texts as constellations around their shared ideas" />

</div>

---

Viśvarūpa turns the **Mahābhārata, Vālmīki Rāmāyaṇa, Vedic Saṃhitās, Principal Upaniṣads, Bhagavad Gītā and Kashmir Śaivism** into one federated graph. In it, **every edge cites the verse it stands on**: Bhīṣma's vow, Kindama's curse on Pāṇḍu, Gāndhārī's curse on Kṛṣṇa, the Rāmopākhyāna retelling the Rāmāyaṇa inside the Mahābhārata, and the 234 ideas, figures and places the texts share.

- **Read**: a verse reader with speaker frames ("who speaks to whom"), public-domain English (K. M. Ganguli, M. N. Dutt), and every entity and edge each verse carries.
- **Explore**: a full 2D study graph per Sacred Text (every entity, layouts computed at compile time), a WebGL **3D Cosmos** of all six galaxies, and **Karma Chains** that trace curses, boons and vows from cause to consequence, hop by hop, verse by verse.
- **Verify**: click any badge such as `mbh:6.33.13` and see the verbatim Sanskrit quote, the speaker frame and the source behind the claim.

## Principles

| | |
|---|---|
| **Provenance or it doesn't ship** | Every stored edge names ≥ 1 verse of the corpus spine (gate G5). Quotes are verbatim (G6). Loci are never invented or approximated. |
| **Authentic Indian sources** | Sanskrit primary texts; English only from Indian public-domain translators (Ganguli, Dutt). Western translations are rejected by gate G10. |
| **Licences are data** | Each source carries `licence`, `sha256` and `redistribute`. The BORI Critical Edition (© BORI) is used locally for extraction and grounding; the repo ships only addresses and short quotes. |
| **Deterministic first** | Structure, speakers, mentions, alignments and 0-LLM-token expansion are code. Language models are used only through gated, resumable workqueues, run *inside* contributors' coding agents. No API keys anywhere in the pipeline. |
| **Ambiguity is never silently merged** | Shared names stay flagged; cross-text identities stay in review until verified. |

## 5-minute quickstart

```bash
git clone https://github.com/HimanshuMohanty-Git24/visvarupa.git && cd visvarupa
uv sync                                   # Python 3.12 + deps (https://docs.astral.sh/uv/)
export PYTHONUTF8=1                       # PowerShell: $env:PYTHONUTF8 = "1"
uv run visvarupa compile                  # committed packs/ + bridges/ → web/public/data (≈ 4 min, budget-checked)
cd web && pnpm install && pnpm dev        # http://localhost:5173
```

`pnpm build && pnpm preview` serves the production build at http://localhost:4173. The site is a static SPA (Vite + React + TypeScript). The browser never runs a force simulation, and three.js loads only when you open the 3D Cosmos.

## Contribute with Claude Code · Cursor · Codex · OpenCode

The graph grows batch by batch. A batch is one Mahābhārata adhyāya or one Rāmāyaṇa sarga, and your own coding agent is the extractor. **There is no API bill, and your agent never sends the source text anywhere.** Each batch takes three steps:

```bash
uv run visvarupa queue claim mahabharata --n 1 --agent <you> --priority causal   # 1. claim a batch
#    2. let your agent extract it, following CLAUDE.md / AGENTS.md and workqueue/EXTRACTION_SPEC.md
uv run visvarupa queue complete mahabharata <batch>                               # 3. gate it (loci + verbatim quotes)
```

Then publish and open a PR:

```bash
uv run visvarupa promote mahabharata && uv run visvarupa expand-itihasa mahabharata
uv run visvarupa build-bridges && uv run visvarupa validate packs bridges && uv run pytest -q
```

### Add any Hindu text in one prompt

Open the repo in Claude Code, Cursor, Codex or OpenCode and type:

> Use `skills/add-sacred-text/SKILL.md` to add **[Text Name]** to Viśvarūpa, bridge it into the existing Sacred Texts, validate all gates, and verify it in the browser.

The [skill](skills/add-sacred-text/SKILL.md) drives one command that does the deterministic part (0 LLM tokens):

```bash
uv run visvarupa new-text yoga-sutra --id yogas --title "Patañjali's Yoga Sūtras" \
  --from-text yogasutra.txt --levels pada,sutra --licence "<as the source states it>"
```

It scaffolds `packs/yoga-sutra/`, builds the verse spine from the source's own numbering (`॥ 1.2 ॥`, `// 1.2 //`, `.tsv`, `.jsonl`), records the source and its sha256, commits the Sanskrit only if `--redistribute` and the licence allow it, and tags every figure and idea the text shares with the canon. `build-bridges` then links the new text into the shared hubs (Viṣṇu, Dharma, Prāṇa, Gaṅgā …). Your agent then adds the text's own figures and teachings through the same gates. See **[CONTRIBUTING.md](CONTRIBUTING.md)** and the claimable **[Open Renaissance Bounty Board](docs/BOUNTY_BOARD.md)**.

> The workqueues need the source texts locally. `uv run visvarupa fetch` downloads them into the git-ignored `data/raw/`, and `stage` / `align` / `tag` / `queue build` prepare the batches. See [`docs/DATA_ACQUISITION_PLAN.md`](docs/DATA_ACQUISITION_PLAN.md).

### Companion: KumoKG

**[KumoKG](https://github.com/HimanshuMohanty-Git24/kumokg)** (`KG_Skill`) is the companion workbench for verified, quote-grounded knowledge graphs. It provides multimodal extraction, human-in-the-loop review and cited GraphRAG, packaged as an agent skill. Viśvarūpa's gates (provenance, quote grounding, ambiguity) descend from it, so contributors can use it to prototype extraction for a new Sacred Text before turning it into a pack. KumoKG has its own licence.

## How it fits together

```
packs/<slug>/        one self-contained Tradition Pack per Sacred Text: spine, nodes, edges, aliases (JSON/JSONL, reviewable in git)
bridges/             cross-text hubs + textual bridges (Gītā ⊂ Bhīṣmaparvan, Rāmopākhyāna → Rāmāyaṇa, Upaniṣad parallels)
pipeline/visvarupa/  contract · gates G0–G10 · adapters · itihāsa (fetch, stage, align, tag, workqueue, promote, expand) · compile
web/                 the static explorer (Viśvarūpa · 3D Cosmos · Sacred Texts · Open Renaissance)
```

Design and decisions are in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md); the agent and contributor guide is [`CLAUDE.md`](CLAUDE.md) (and [`AGENTS.md`](AGENTS.md)).

## Deploy

The build is static and needs no server and no `data/raw`:

- **Cloudflare Pages:** build command `bash web/scripts/build.sh`, output directory `web/dist`.
- **Vercel:** `vercel.json` is already configured.

The build script compiles the committed packs, installs the web dependencies and builds. Routing uses the URL hash, so no rewrites are needed.

## Licence

Code: **MIT** ([LICENSE](LICENSE)). Graph data: **CC BY 4.0** ([DATA_LICENSE.md](DATA_LICENSE.md)). Source texts keep their own licences, recorded per source in each pack's `manifest.json`.
