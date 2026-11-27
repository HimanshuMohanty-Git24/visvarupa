<div align="center">

<img src="web/public/assets/visvarupa-emblem-160.webp" width="88" alt="Viśvarūpa emblem" />

# Viśvarūpa · विश्वरूप

**The cosmic form of Indian knowledge**

An open-source knowledge graph of nine Sacred Texts, open to the next. Every connection cites the Sanskrit verse it comes from.

[![Code licence: MIT](https://img.shields.io/badge/code-MIT-c9a45c?style=flat-square)](LICENSE)
[![Data licence: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-c9a45c?style=flat-square)](DATA_LICENSE.md)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![React 19](https://img.shields.io/badge/react-19-149eca?style=flat-square&logo=react&logoColor=white)](web/package.json)
[![TypeScript](https://img.shields.io/badge/typescript-5-3178c6?style=flat-square&logo=typescript&logoColor=white)](web/tsconfig.json)
[![three.js](https://img.shields.io/badge/three.js-WebGL-000000?style=flat-square&logo=threedotjs&logoColor=white)](web/src/views/observatory)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-2f6b3a?style=flat-square)](CONTRIBUTING.md)

**[Open the live site →](https://visvarupa.vercel.app)**

[Features](#features) · [Quickstart](#quickstart) · [How it works](#how-it-works) · [Contributing](#contributing) · [Architecture docs](docs/ARCHITECTURE.md)

<br />

<img src="docs/assets/readme/hero-dark.webp" width="100%" alt="The Viśvarūpa home page: Bhagavad Gītā 11.13 in Devanāgarī, IAST and Ganguli's English, above live counts of verses, entities and cited connections" />

</div>

<br />

## Overview

Viśvarūpa brings nine Sacred Texts into one federated graph:

- the Vedic Saṃhitās
- the Principal Upaniṣads
- the Bhagavad Gītā
- the Mahābhārata
- the Vālmīki Rāmāyaṇa
- Kashmir Śaivism (Trika)
- the Aṣṭāvakra Gītā
- the Devī Māhātmya
- Patañjali's Yoga Sūtras

You can read any verse and see who speaks it, to whom, and every figure and idea it names. You can also trace a curse, boon or vow across hundreds of chapters, or find the same idea, such as Māyā, Śakti, Prāṇa or Samādhi, across every tradition at once.

What sets it apart is **provenance**. Every edge in the graph names at least one verse address, such as `mbh:5.188.2`. Click it to see the verbatim Sanskrit that supports the claim. Eleven automated gates (G0–G10) reject anything that cannot be traced to its source. That covers invented loci, paraphrased "quotes" and unlicensed text.

| Sacred Texts | Verses indexed | Entities | Cited connections | Cross-text hubs | Verse-to-verse links | Karma chains |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **9** | **138,214** | **5,544** | **171,627** | **361** | **1,150** | **280** |

<sub>Figures are from <code>uv run visvarupa stats packs</code> and the compiled site index, November 2026. The live site computes them from the data on every build.</sub>

## Features

### 3D Cosmos: the whole canon at once

Every Sacred Text appears as a galaxy around a golden core of the ideas, figures and places they share. Gold arcs carry each entity to its hub, and ribbons join texts that retell one another. You can orbit, zoom, fly to a single text, or click any star to study it.

<img src="docs/assets/readme/cosmos-3d.webp" width="100%" alt="The 3D Cosmos: nine coloured galaxies, one per Sacred Text, around a golden core of shared hubs" />

### Study graph: every entity of a text, every edge cited

Each text has an interactive 2D graph of all its entities. The layout is computed once at compile time. Filter by layer (causal, structural, co-cited) or by kind (person, event, vow, curse, boon…). Select a figure to see its connections, its first citation, the causal chains that pass through it, and **Cross-Text Connections**: verified identities in other Sacred Texts.

<img src="docs/assets/readme/studio-graph.webp" width="100%" alt="The Mahābhārata study graph centred on Bhīṣma, with the inspector showing his verified identity in the Bhagavad Gītā and 2,090 cited edges" />

### Verse reader: Sanskrit first, provenance always

You get Devanāgarī and IAST from fetched sources (never retyped), with speaker frames ("who speaks to whom") and every entity and edge each verse carries. The *Across the Canon* panel shows where a verse sits inside other texts and where its parallels appear. For example, Bhagavad Gītā 2.47 is Mahābhārata 6.24.47, and Gītā chapter 2 shares verses with the Kaṭha Upaniṣad.

<img src="docs/assets/readme/verse-reader.webp" width="100%" alt="The verse reader on Bhagavad Gītā 2.47: Devanāgarī, IAST, tagged concepts, and parallels in the Mahābhārata and the Kaṭha Upaniṣad" />

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/assets/readme/karma-chain.webp" alt="Karma Chain tracer: Bhīṣma's rejection of Ambā through to the death of Śikhaṇḍin, six hops, each citing a verse" />
<p><b>Karma Chains</b>: 280 chains of curses, boons, vows and dharma conflicts, traced hop by hop from cause to consequence. Each hop cites a verse and quotes the Sanskrit. Explicit and implied causation are marked apart.</p>
</td>
<td width="50%" valign="top">
<img src="docs/assets/readme/cross-text-hub.webp" alt="The canon map with the Māyā hub selected, linking a verse in each of the eight Sacred Texts that name it" />
<p><b>Cross-text hubs</b>: 361 shared ideas, figures and places, from Ātman and Dharma to Gaṅgā and Kurukṣetra, each linked to the exact verse in each text. Identities across texts stay in review until they are verified.</p>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/assets/readme/comparator.webp" alt="The Comparator: Maryādā (Rāmāyaṇa) and Dharma-saṅkaṭa (Mahābhārata), with network metrics computed from both epics" />
<p><b>The Comparator</b>: the two epics read side by side as networks. <i>Maryādā</i> (the ordered ideal) meets <i>dharma-saṅkaṭa</i> (dharma under strain), with centralisation, density and modularity computed from the graph, not asserted.</p>
</td>
<td width="50%" valign="top">
<img src="docs/assets/readme/open-renaissance.webp" alt="The Open Renaissance page: live coverage of the three layers and the contributor studio" />
<p><b>Open Renaissance</b>: live coverage of the canon's three layers and a contributor studio. Pick a scripture, choose your AI coding tool, and copy a ready-made prompt that adds it to the graph.</p>
</td>
</tr>
</table>

### Built for every screen

The design is responsive from 390 px phones to wide desktops. It has ink (dark) and parchment (light) themes, plus ⌘K search across entities, texts and pages.

<img src="docs/assets/readme/mobile.webp" width="100%" alt="Viśvarūpa on a phone: the home page, the 3D Cosmos and the Karma Chain tracer" />

### Also included

- **Shelf and books**: the full verse structure of each text, with coverage per book. Examples: 18 parvans, 7 kāṇḍas, the Ṛgveda maṇḍalas.
- **Scholar** (optional): a reading companion you run with your own key. Your Groq or OpenRouter key stays in your browser's local storage and is never proxied or stored. The Scholar only reads; it never writes to the graph.
- **Connect your AI (MCP)**: a remote, keyless, read-only MCP server at `https://visvarupa.vercel.app/api/mcp`. Add it to Claude Code with `claude mcp add --transport http visvarupa https://visvarupa.vercel.app/api/mcp` (snippets for Cursor, Claude Desktop, Codex, OpenCode and Windsurf are behind the **MCP** button). Six grounded tools (`search_canon`, `get_verse`, `get_entity_network`, `compare_concept`, `trace_karma_chain`, `find_sutra_path`) return structured JSON, Markdown, exact verse loci and canonical links. [`/llms.txt`](https://visvarupa.vercel.app/llms.txt) summarises the canon for language models.
- **Sūtra Path** (`/paths`): the shortest verse-cited thread between any two figures, places or concepts across all nine texts, hop by hop (shared hub, verse parallel, doctrinal resonance, causal, structural), with five one-click presets, a 3D flight through the Cosmos and a shareable path card.
- **Concept Evolution** (`/concepts/maya`): one concept across every Sacred Text that attests it, in canonical sequence, each column with its anchoring verse, its local ties and the curated doctrinal resonances that join the columns.
- **Doctrinal resonances**: curated verse ↔ verse readings (the Yoga Sūtras' *citta-vṛtti-nirodha* ↔ Gītā 6.20–23, the Devī Māhātmya's *yadā yadā bādhā* ↔ Gītā 4.7–8, …) that join the Aṣṭāvakra Gītā, Devī Māhātmya and Yoga Sūtras to the canon, tagged apart from verbatim parallels; every probe word is checked against the committed Sanskrit.
- **Share cards**: every verse, Karma Chain and entity exports a copperplate bookplate PNG (4:5 story or 1.91:1 landscape), and every deep link unfurls with its own Open Graph card (`/api/og`).
- **Fast by construction**: a static SPA with content-hashed, budget-checked data shards. Layouts are computed at compile time, and the browser never runs a force simulation. three.js loads only when you open the 3D Cosmos.

## Principles

| Principle | What it means in practice |
| --- | --- |
| **Provenance or it doesn't ship** | Every stored edge names ≥ 1 verse in the corpus spine (gate G5). Quotes are verbatim (G6). Loci are never invented or approximated. |
| **Authentic Indian sources** | Sanskrit primary texts. Translations only from Indian public-domain translators: K. M. Ganguli, M. N. Dutt, Swami Vivekananda and Swami Swarupananda. Where none aligns verse by verse, a clearly labelled *Study rendering · Viśvarūpa* (CC BY 4.0, under review) is written from the committed Sanskrit through a gated workqueue; it never replaces a translator. Western translations are rejected by gate G10. |
| **Never retype scripture** | Sanskrit, IAST and Devanāgarī come from fetched sources through deterministic transliteration. |
| **Licences are data** | Every source records `licence`, `sha256` and `redistribute`. Text that may not be redistributed is cited by address and short quotation only. |
| **Deterministic first** | Code produces structure, speakers, mentions, alignments, parallels and hubs, using no language model. A model is used only through gated, resumable workqueues run *inside* a contributor's own coding agent. The pipeline has no API keys. |
| **Ambiguity is never silently merged** | Shared names stay flagged `ambiguous`. Uncertain claims go to `review`, not into the graph as fact. |

## The Sacred Texts

| Sacred Text | Pack | Verses | Entities | Cited edges | Sanskrit source | English |
| --- | :---: | ---: | ---: | ---: | --- | --- |
| Mahābhārata | `mbh` | 73,816 | 1,750 | 68,344 | BORI Critical Edition (local only; packs ship loci and short quotes) | K. M. Ganguli, M. N. Dutt |
| Vālmīki Rāmāyaṇa | `ram` | 42,222 | 464 | 12,083 | IIT Kanpur vulgate (local only); Baroda CE via the Digital Corpus of Sanskrit (CC BY 4.0, shipped) | M. N. Dutt |
| Vedic Saṃhitās | `veda` | 18,366 | 1,833 | 80,923 | Ṛgveda (Aufrecht), Atharvaveda (Śaunaka), Śukla Yajurveda (Mādhyandina), with the Anukramaṇīs; Devanāgarī from Sanskrit Wikisource (CC BY-SA 4.0, shipped for 16,973 verses) | Study renderings for 452 key mantras; an Anukramaṇī line (seer · deity · metre) for the rest |
| Bhagavad Gītā | `gita` | 701 | 157 | 3,907 | The Gita Initiative (Unlicense) | Swami Swarupananda (1909), verse by verse; Ganguli at Mbh 6.23–40 |
| Principal Upaniṣads | `upan` | 1,706 | 163 | 1,379 | upanishads.org.in, Sanskrit Wikisource | Study renderings (all 1,706 verses) |
| Kashmir Śaivism (Trika) | `trika` | 322 | 247 | 765 | Śiva Sūtras, Spanda Kārikās, Pratyabhijñāhṛdayam, Vijñāna Bhairava, Bhairava Stava; Sanskrit Wikisource (CC BY-SA 4.0, shipped for 256 of 322) | Study renderings (all 256 shipped verses) |
| Aṣṭāvakra Gītā | `ashta` | 298 | 220 | 1,538 | Sanskrit Wikisource (CC BY-SA 4.0 transcription, shipped) | Study renderings (all 298 verses) |
| Devī Māhātmya | `devi` | 588 | 408 | 1,892 | Mārkaṇḍeya Purāṇa 81–93, Sanskrit Wikisource (shipped; Purāṇa verse numbering) | Study renderings (all 588 verses) |
| Patañjali's Yoga Sūtras | `yoga` | 195 | 302 | 796 | Sanskrit Wikisource (shipped) | Swami Vivekananda, *Rāja Yoga* (1896); a study rendering for 4.16 |

Each pack's `manifest.json → sources[]` records the full licence, checksum and redistribution flag of every source.

## Quickstart

**Prerequisites:** [uv](https://docs.astral.sh/uv/) (it installs Python 3.12). For the web app you also need Node.js 20+ and [pnpm](https://pnpm.io/). You don't need Docker, a database server or any paid service.

```bash
git clone https://github.com/HimanshuMohanty-Git24/visvarupa.git
cd visvarupa
uv sync                                  # Python 3.12 + dependencies
export PYTHONUTF8=1                      # PowerShell: $env:PYTHONUTF8 = "1"

uv run visvarupa compile                 # packs/ + bridges/ → web/public/data (budget-checked, ≈ 4 min)
cd web && pnpm install && pnpm dev       # → http://localhost:5173
```

Run `pnpm build && pnpm preview` to serve the production build at <http://localhost:4173>.

**Check your setup** (no network needed):

```bash
uv run pytest -q
uv run visvarupa validate packs bridges  # exit 0 = clean · 2 = review items only · 1 = errors
```

> [!NOTE]
> The steps above use only the committed graph. The extraction workqueues also need the source texts locally. `uv run visvarupa fetch` downloads them into the git-ignored `data/raw/`. Then run `stage`, `align`, `tag` and `queue build` to prepare the batches. See [`docs/DATA_ACQUISITION_PLAN.md`](docs/DATA_ACQUISITION_PLAN.md).

## How it works

```mermaid
flowchart LR
    subgraph D["1 · Deterministic (0 LLM tokens)"]
        direction TB
        S["Sanskrit e-texts + public-domain English<br/>(local, git-ignored)"] --> F["fetch · stage<br/>DuckDB + verse spines"]
        F --> T["align · tag · expand<br/>speakers · aliases · mentions"]
        T --> B["build-bridges · find-parallels<br/>cross-text hubs"]
    end
    subgraph A["2 · Deep reading (in your agent)"]
        direction TB
        Q["queue claim<br/>one batch per chapter"] -- "your coding agent<br/>no API keys" --> X["queue complete<br/>schema · loci · verbatim quotes"]
        X --> P["promote<br/>into the pack"]
    end
    subgraph V["3 · Verify and ship"]
        direction TB
        K[("packs/ + bridges/<br/>JSONL in git")] --> G{"validate<br/>gates G0–G10"}
        G --> C["compile<br/>budgeted shards + layouts"]
        C --> W["web/<br/>static SPA"]
    end
    D --> A --> V
```

1. **Deterministic layers (0 LLM tokens).** Code builds the verse spines, speaker frames, alias registry, mentions, cross-edition alignments, verse parallels and cross-text hubs straight from the Sanskrit.
2. **Deep reading (in-agent).** The causal layer of curses, boons, vows and conflicts is extracted one chapter at a time. A contributor's own coding agent does it, working from a local batch file under [`workqueue/EXTRACTION_SPEC.md`](workqueue/EXTRACTION_SPEC.md). `queue complete` then checks every locus and quotation against the source before anything is accepted.
3. **Gates.** `validate` runs eleven gates on every pack: contract, schema, identity, integrity, ontology, provenance, grounding, aliases, logic, budgets and sources. It exits non-zero on any error, and every pull request must pass it.
4. **Compile.** Packs and bridges become small, content-hashed JSON shards and precomputed layouts, within enforced size budgets. The result is a static site that any CDN can host.

<details>
<summary><b>The eleven gates</b></summary>

| Gate | Checks |
| --- | --- |
| G0 Contract | The manifest parses, the contract version is supported, and required files are present |
| G1 Schema | Every node, edge, alias, segment and passage validates, with no unknown keys |
| G2 Identity | Id and locus grammar, uniqueness, and namespaces |
| G3 Integrity | No dangling endpoints, orphans, self-loops or duplicate `(s, p, t)` |
| G4 Ontology | Kinds are known and `(kind(s), p, kind(t))` is allowed |
| G5 Provenance | Every edge cites ≥ 1 locus that exists in the spine |
| G6 Grounding | Quotes match the source: exact, normalised, or fuzzy (fuzzy goes to review); anything else is rejected |
| G7 Aliases | Aliases resolve, and ambiguous aliases are flagged and annotated |
| G8 Logic | Functional and symmetric predicates hold, there are no causal cycles, and implied causation is never `auto` |
| G9 Budgets | Every compiled file is within its size budget |
| G10 Sources | Every source has a licence and checksum, nothing marked `redistribute: false` is committed, and the authenticity rule holds |

</details>

<details>
<summary><b>CLI reference</b></summary>

| Command | Purpose |
| --- | --- |
| `visvarupa validate packs [bridges]` | Run gates G0–G10 (`--human` for a readable report) |
| `visvarupa stats packs` | Counts per pack (the only source for published numbers) |
| `visvarupa compile` | Packs + bridges → `web/public/data/` (budget-enforced) |
| `visvarupa fetch` · `stage` · `align` · `tag` | Fetch sources (sha256-recorded), stage to DuckDB, align editions, tag speakers and mentions |
| `visvarupa queue build\|status\|claim\|complete <epic>` | Resumable extraction workqueues (`claim --priority causal`, `--book N`, `--ids a,b`) |
| `visvarupa promote` · `expand-itihasa` | Publish gated batches into packs; deterministic scale-up (0 LLM tokens) |
| `visvarupa build-bridges` · `find-parallels` | Cross-text hubs and textual bridges; verse ↔ verse parallels from the Sanskrit |
| `visvarupa new-text <slug> --from-text <file\|url>` | Scaffold and ingest a new Sacred Text in one step |
| `visvarupa new-pack <slug>` | Scaffold an empty pack that validates from day one |

Run `uv run visvarupa --help` for the full list.

</details>

### Repository layout

```text
packs/<slug>/         one self-contained Tradition Pack per Sacred Text: manifest, ontology, verse spine,
                      nodes, edges, aliases (JSON/JSONL, reviewable line by line in git)
bridges/              alignment tables, cross-text hubs, textual bridges and verse parallels
pipeline/visvarupa/   contract · ids · translit · gates · compile · adapters · itihāsa pipeline
web/                  the static explorer (Vite + React + TypeScript; three.js loaded lazily)
schemas/              JSON Schemas generated from the contract (never edited by hand)
skills/               agent skills, e.g. add-sacred-text
workqueue/            the extraction spec and claims schema (batches themselves are git-ignored)
docs/                 architecture, data acquisition plan, repo audit, bounty board
```

## Contributing

The graph is designed to grow through pull requests, and every contribution must pass the same gates. Your own AI coding agent does the work: Claude Code, Cursor, Codex or OpenCode all work. There is no API bill, and the source text never leaves your machine.

**Deepen an epic chapter.** Each batch is one Mahābhārata adhyāya or one Rāmāyaṇa sarga:

```bash
uv run visvarupa queue claim mahabharata --n 1 --agent <you> --priority causal   # 1. claim a batch
#    2. your agent extracts it, following CLAUDE.md and workqueue/EXTRACTION_SPEC.md
uv run visvarupa queue complete mahabharata <batch>                               # 3. gate it
```

**Add a new Sacred Text in one prompt.** Open the repo in your coding agent and type:

> Use `skills/add-sacred-text/SKILL.md` to add **[Text Name]** to Viśvarūpa, bridge it into the existing Sacred Texts, validate all gates, and verify it in the browser.

The [skill](skills/add-sacred-text/SKILL.md) runs `visvarupa new-text`. That command builds the verse spine from the source's own numbering, records the licence and checksum, and links the new text into the shared hubs. Your agent then adds the text's own figures and teachings through the same gates.

**Start here:**

- [CONTRIBUTING.md](CONTRIBUTING.md): ground rules, setup, and every contribution path.
- [docs/BOUNTY_BOARD.md](docs/BOUNTY_BOARD.md): claimable chapters, by book.
- [CLAUDE.md](CLAUDE.md) / [AGENTS.md](AGENTS.md): the binding guide for coding agents.
- The site's **Open Renaissance** page: copy-ready prompts for each scripture and each tool.

## Project status

| Layer | Status |
| --- | --- |
| 1 · Canonical verse spine | ✅ Complete for all nine texts |
| 2 · Entities, mentions and cross-text atlas | ✅ Complete: 361 multi-text hubs, 1,150 textual links |
| 3 · Deep causal reading | 🟡 Every book covered (18 of 18 parvans, 7 of 7 kāṇḍas). 99 of 2,691 epic chapters deep-read so far, and the rest are open to contributors. The Aṣṭāvakra Gītā, Devī Māhātmya and Yoga Sūtras are read completely: every verse is cited. |

## Deploy

The site is static, with three small stateless functions beside it. It needs no database, no paid service and no `data/raw/`.

- **Vercel:** [`vercel.json`](vercel.json) is ready to use: build command `bash web/scripts/build.sh`, output directory `web/dist`, cache headers, the SPA rewrite for clean URLs, and the functions in [`api/`](api) (`/api/mcp` MCP server, `/api/og` share cards, `/api/meta` crawler tags). The functions read the compiled shards from the deployment's own CDN and need only the root `npm ci` (resvg + HarfBuzz for the cards).
- **Cloudflare Pages:** use the same build command, with `web/dist` as the output directory. Clean URLs work through Pages' SPA fallback; the `api/` functions are Vercel-only.

The build script compiles the committed packs, installs the web dependencies and builds the app. Old `#/…` links are redirected to their clean paths before the first paint. Locally, `pnpm dev` and `pnpm preview` serve the same `api/` handlers, and `npm test` runs their tests against the compiled data.

## Related projects

Viśvarūpa unifies a series of standalone Sacred Text graphs by the same author:

| Project | What it is |
| --- | --- |
| [VedAnvaya](https://vedanvaya.vercel.app/) | Knowledge graph of the Vedic Saṃhitās |
| [GitaViśva](https://gitaviswa.vercel.app/) | Verse-cited knowledge graph of the Bhagavad Gītā |
| [Upasarathi](https://upasarathi.vercel.app/) | The Principal Upaniṣads and AI alignment: śreyas vs. preyas |
| [Trikakosh](https://trikakosh.pages.dev/) | Kashmir Śaivism: the 36 tattvas, Spanda and the Śiva Sūtras |
| [KumoKG](https://himanshumohanty-git24.github.io/kumokg/) | Companion open-source workbench for extraction and provenance checking. Viśvarūpa's gates descend from its ideas. It has its own licence. |

## Citation

If you use Viśvarūpa in research or teaching, please cite it:

```bibtex
@software{visvarupa_2026,
  author  = {Mohanty, Himanshu and {The Viśvarūpa contributors}},
  title   = {Viśvarūpa: An Open, Verse-Cited Knowledge Graph of Classical Indian Texts},
  year    = {2026},
  version = {0.1.0},
  url     = {https://github.com/HimanshuMohanty-Git24/visvarupa}
}
```

## License

- **Code:** [MIT](LICENSE).
- **Graph data** in `packs/` and `bridges/`: [CC BY 4.0](DATA_LICENSE.md).
- **Source texts** keep their own licences, recorded per source in each pack's `manifest.json`. The BORI Critical Edition e-text (© BORI) is used only locally for extraction and grounding. The repository ships verse addresses and short quotations from it, never the text.

## Acknowledgements

This project stands on the work of the editors, translators and digitisers who made these texts available:

- the **Bhandarkar Oriental Research Institute** (Mahābhārata Critical Edition);
- **Kisari Mohan Ganguli**, **Manmatha Nath Dutt**, **Swami Vivekananda** and **Swami Swarupananda**, whose public-domain English translations are the project's glosses;
- Oliver Hellwig's **Digital Corpus of Sanskrit**;
- **GRETIL**;
- **The Gita Initiative**;
- the Brodbeck–Black CE ↔ Ganguli concordance;
- **IIT Kanpur's** Vālmīki Rāmāyaṇa;
- **Sanskrit Wikisource**;
- **upanishads.org.in**;
- the digitised Ṛgveda Sarvānukramaṇī.

<div align="center">
<br />

Created by **Himanshu Mohanty** · [himabuilds.in](https://himabuilds.in/)

<sub>सर्वं खल्विदं ब्रह्म</sub>

</div>
