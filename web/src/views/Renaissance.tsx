// Open Renaissance – live extraction coverage of the two epics (parvan by parvan, kāṇḍa by kāṇḍa) paired with a
// compact contribute panel: one tab per coding agent (Claude Code / Cursor / Codex), each a three-line command list
// with copy buttons; the by-hand queue commands and the one-time setup fold away underneath. Below: the Sacred Text
// packs (layer bars labelled from the index – Structural/Causal, Anukramaṇī, Doctrinal) and the texts still
// ungraphed. Every number is read from coverage.json / index.json.
import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type ReactNode, type RefObject } from "react";
import { Icon } from "../components/Asset";
import { Loading, Pill, SectionHead } from "../components/Bits";
import { loadCoverage, loadIndex } from "../lib/data";
import { fmt, layerLabel, layerVar, PACK_ORDER, packColor } from "../lib/format";
import { Reveal } from "../lib/motion";
import { href } from "../lib/router";
import type { EpicCoverage, EpicCoverageBook, GlobalCoverage, SiteIndex } from "../lib/types";
import { EditorialBanner } from "./compare/Banner";
import "./renaissance.css";

const EPICS = [
  { slug: "mahabharata", label: "Mahābhārata", short: "Mahābhārata", unit: "Parvan", sa: "महाभारतम्" },
  { slug: "ramayana", label: "Vālmīki Rāmāyaṇa", short: "Rāmāyaṇa", unit: "Kāṇḍa", sa: "रामायणम्" },
] as const;
type EpicSlug = (typeof EPICS)[number]["slug"];
const MECH = ["curse", "boon", "vow", "conflict", "prophecy"] as const;
const LAYER_ORDER = ["structural", "causal", "semantic", "co-cited", "bridge"];
const layerRank = (k: string) => { const i = LAYER_ORDER.indexOf(k); return i < 0 ? 99 : i; };
const pctOf = (a: number, b: number) => (b > 0 ? (100 * a) / b : 0);
const pctLabel = (a: number, b: number) => {
  const p = pctOf(a, b);
  return `${p === 0 ? "0" : p < 10 ? p.toFixed(1) : fmt(p)}%`;
};
const pad2 = (n: number) => String(n).padStart(2, "0");
const WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve"];
const countWord = (n: number) => WORDS[n] ?? fmt(n);
function fmtDate(d: string | null | undefined): string {
  if (!d) return "–";
  const t = new Date(`${d}T00:00:00`);
  return Number.isNaN(t.getTime()) ? d : t.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
}

/** in-page jump without touching location.hash (the router owns it) */
function scrollToId(id: string): void {
  const el = document.getElementById(id);
  if (!el) return;
  el.scrollIntoView({ block: "start", behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  el.querySelector<HTMLElement>("[role='tab'][aria-selected='true'], button, a, [tabindex]")?.focus({ preventScroll: true });
}

export default function Renaissance() {
  const [cov, setCov] = useState<GlobalCoverage | null>(null);
  const [idx, setIdx] = useState<SiteIndex | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [epic, setEpic] = useState<EpicSlug>("mahabharata");
  useEffect(() => {
    let live = true;
    loadCoverage().then((c) => live && setCov(c)).catch((e: unknown) => live && setErr(String(e)));
    loadIndex().then((i) => live && setIdx(i)).catch(() => {});
    return () => { live = false; };
  }, []);

  const totals = useMemo(() => {
    if (!cov) return null;
    const es = Object.values(cov.epics);
    return {
      done: es.reduce((s, e) => s + e.totals.done, 0),
      batches: es.reduce((s, e) => s + e.totals.batches, 0),
      causal: es.reduce((s, e) => s + e.totals.causal_edges, 0),
      review: es.reduce((s, e) => s + e.totals.review_edges, 0),
      imported: cov.packs.filter((p) => p.status !== "extracting").length,
      packs: cov.packs.length,
    };
  }, [cov]);

  const claimFor = (e: EpicSlug) => {
    setEpic(e);
    scrollToId("rn-claim");
  };

  return (
    <div className="page rn">
      <EditorialBanner
        art="banner-renaissance" className="rn-banner"
        alt="Copperplate engraving: bound palm-leaf manuscripts and a stylus, their lines unwinding into a luminous constellation graph."
        eyebrow="Live coverage · contribute"
        title={<>Open <i>Renaissance</i></>}
      >
        <p className="rn-banner-sub">The canon, graphed in the open: every edge a pull request, every hop a verse.</p>
        <div className="row rn-banner-cta">
          <button className="btn gilt" onClick={() => scrollToId("rn-claim")}>Claim a batch</button>
          <button className="btn" onClick={() => scrollToId("rn-oneprompt")}>Add a Sacred Text in one prompt</button>
        </div>
      </EditorialBanner>

      <ThreeLayers idx={idx} cov={cov} onClaim={() => scrollToId("rn-claim")} onAdd={() => scrollToId("rn-oneprompt")} />

      <header className="rn-hero">
        <p className="lede rn-lede">
          Viśvarūpa is open source and PR-first. Every edge on this site is compiled from files in the repository and
          cites a verse; new ones arrive as pull requests. The two epics are being read adhyāya by adhyāya, sarga by
          sarga, by contributors running their own coding agents. Any Claude Code, Cursor or Codex session can claim a
          batch, extract verse-cited claims under the shared spec, gate them, and open a PR.
        </p>
        <aside className="rn-ledger plate bookplate" aria-label="Ledger">
          <div className="eyebrow">Ledger · updated {fmtDate(cov?.updated ?? cov?.epics.mahabharata?.updated)}</div>
          {totals ? (
            <dl>
              <div><dt>batches read</dt><dd><span className="num">{fmt(totals.done)}</span><span className="muted"> / {fmt(totals.batches)}</span></dd></div>
              <div><dt>causal edges</dt><dd className="num" style={{ color: "var(--causal)" }}>{fmt(totals.causal)}</dd></div>
              <div><dt>in review</dt><dd className="num" style={{ color: "var(--review)" }}>{fmt(totals.review)}</dd></div>
              <div><dt>Sacred Texts imported</dt><dd><span className="num">{totals.imported}</span><span className="muted"> / {totals.packs}</span></dd></div>
            </dl>
          ) : <Loading h={150} />}
        </aside>
      </header>

      {err ? <div className="empty">Could not load coverage.json ({err}).</div> : null}

      <section className="rn-section" aria-labelledby="rn-track-h">
        <SectionHead eyebrow="Extraction ledger · claim the next batch" title={<span id="rn-track-h">Two epics, batch by batch</span>}>
          <span className="rn-legend small muted">
            <span className="rn-lg done" /> batches done <span className="rn-lg causal" /> causal-priority batches done
            <span className="rn-lg track" /> bar length ∝ batches
          </span>
        </SectionHead>
        <div className="rn-track">
          <div className="rn-epics">
            {cov ? EPICS.map((e) => {
              const ec = cov.epics[e.slug];
              return ec ? <EpicPlate key={e.slug} epic={e} ec={ec} on={epic === e.slug} onClaim={() => claimFor(e.slug)} /> : null;
            }) : !err ? <><Loading h={620} /><Loading h={320} /></> : null}
          </div>
          <div className="rn-claim-col" id="rn-claim">
            <ClaimCard epic={epic} setEpic={setEpic} cov={cov} />
          </div>
        </div>
      </section>

      <Reveal as="section" className="rn-section">
        <SectionHead eyebrow="Sacred Text packs" title={cov ? `${countWord(cov.packs.length)} Sacred Texts, one graph` : "Sacred Texts, one graph"}>
          {idx ? (
            <span className="small muted">
              Bridge layer · {fmt(idx.bridges.hubs)} shared hubs · {fmt(idx.bridges.hub_links)} hub links · {fmt(idx.bridges.textual_links)} textual links
            </span>
          ) : null}
        </SectionHead>
        {cov ? <PacksTable cov={cov} idx={idx} /> : !err ? <Loading h={280} /> : null}
      </Reveal>

      <Reveal as="section" className="rn-section" id="rn-ungraphed">
        <SectionHead eyebrow="Not yet graphed" title="Propose a Sacred Text">
          <span className="small muted" style={{ maxWidth: 440 }}>
            Each Sacred Text is a self-contained pack: sources with licences, an ontology, a verse spine and edges that each
            cite an address.
          </span>
        </SectionHead>
        <OnePrompt />
        {cov ? (
          <div className="rn-ungraphed">
            {cov.ungraphed.map((u) => <UngraphedCard key={u.name} u={u} />)}
          </div>
        ) : !err ? <Loading h={180} /> : null}
      </Reveal>
    </div>
  );
}

// ── the three layers: what is complete, and where the open frontier is ─────────────────────────────────────────
function ThreeLayers({ idx, cov, onClaim, onAdd }: { idx: SiteIndex | null; cov: GlobalCoverage | null; onClaim: () => void; onAdd: () => void }) {
  if (!idx) return <section className="rn-layers" aria-busy="true"><Loading h={260} /></section>;
  const sum = (k: "spine_verses" | "entities" | "edges" | "karma_chains") => idx.packs.reduce((s, p) => s + (p.counts[k] ?? 0), 0);
  const texts = idx.packs.length;
  const arcs = EPICS.map((e) => {
    const books = cov?.epics[e.slug]?.books ?? [];
    return { e, books, lit: books.filter((b) => b.done > 0).length };
  });
  const done = cov ? Object.values(cov.epics).reduce((s, x) => s + x.totals.done, 0) : 0;
  const batches = cov ? Object.values(cov.epics).reduce((s, x) => s + x.totals.batches, 0) : 0;
  return (
    <section className="rn-layers" aria-labelledby="rn-layers-h">
      <div className="eyebrow" id="rn-layers-h">The three layers of Viśvarūpa</div>
      <div className="rn-layer-grid">
        <article className="rn-layer done">
          <header><span className="rn-layer-n">1</span><span className="rn-layer-t">Canonical verse spine</span></header>
          <div className="rn-layer-state"><span className="rn-ok" aria-hidden>✓</span> Complete</div>
          <p className="rn-layer-big"><span className="num">{fmt(sum("spine_verses"))}</span> verses indexed</p>
          <p className="rn-layer-sub">Every verse of {countWord(texts).toLowerCase()} Sacred Texts has a citable address, from the Ṛgveda to the
            Uttarakāṇḍa. Every edge on this site stands on one of them.</p>
        </article>
        <article className="rn-layer done">
          <header><span className="rn-layer-n">2</span><span className="rn-layer-t">Entities, mentions &amp; cross-text atlas</span></header>
          <div className="rn-layer-state"><span className="rn-ok" aria-hidden>✓</span> Complete</div>
          <p className="rn-layer-big"><span className="num">{fmt(sum("entities"))}</span> entities · <span className="num">{fmt(sum("edges"))}</span> cited connections</p>
          <p className="rn-layer-sub">
            {fmt(idx.bridges.hubs_multi_pack)} hubs shared across texts and {fmt(idx.bridges.textual_links)} verse-to-verse links,
            built deterministically from the Sanskrit (0 LLM tokens) over every verse of every text.
          </p>
        </article>
        <article className="rn-layer frontier">
          <header><span className="rn-layer-n">3</span><span className="rn-layer-t">Deep causal reading &amp; new texts</span></header>
          <div className="rn-layer-state frontier">Open community frontier</div>
          <p className="rn-layer-big"><span className="num">{fmt(sum("karma_chains"))}</span> karma chains · <span className="num">{fmt(done)}</span> of {fmt(batches)} chapters read</p>
          <div className="rn-arcs">
            {arcs.map(({ e, books, lit }) => (
              <div key={e.slug} className="rn-arc">
                <span className="rn-arc-hd">{e.short} <span className="muted">· {lit} of {books.length} {e.unit.toLowerCase()}s</span></span>
                <span className="rn-arc-row" role="img" aria-label={`${e.short}: curated causal arcs in ${lit} of ${books.length} ${e.unit.toLowerCase()}s`}>
                  {books.map((b) => (
                    <span key={b.n} className={`rn-arc-dot${b.done ? " on" : ""}`} title={`${b.name}: ${b.done} of ${b.batches} chapters read`} />
                  ))}
                </span>
              </div>
            ))}
          </div>
          <div className="row rn-layer-cta">
            <button className="btn gilt" onClick={onClaim}>Deepen a chapter</button>
            <button className="btn" onClick={onAdd}>Add a new text in one prompt</button>
          </div>
        </article>
      </div>
    </section>
  );
}

const ONE_PROMPT = "Use skills/add-sacred-text/SKILL.md to add [Text Name] to Viśvarūpa, bridge it into the existing "
  + "Sacred Texts, validate all gates, and verify it in the browser.";

/** The one-prompt contributor engine: the skill drives `visvarupa new-text` (scaffold + ingest + hub tagging). */
function OnePrompt() {
  const ref = useRef<HTMLParagraphElement>(null);
  return (
    <article className="rn-oneprompt plate" id="rn-oneprompt" aria-labelledby="rn-oneprompt-h">
      <div className="rn-oneprompt-txt">
        <div className="eyebrow">Add a new Sacred Text · one prompt</div>
        <h3 className="display-3" id="rn-oneprompt-h">Yoga Sūtras, Devī Māhātmya, Bhāgavata, Tirukkuṟaḷ…</h3>
        <p className="small muted">
          Clone the repository, open it in Claude Code, Cursor, Codex or OpenCode, and paste this prompt. The skill runs
          <span className="mono"> visvarupa new-text</span>. It builds the verse spine from the source's own numbering, records the
          licence and sha256, and tags the figures and ideas the text shares with the canon. Then
          <span className="mono"> build-bridges</span> links it into the hubs, and every gate must pass.
        </p>
      </div>
      <div className="rn-oneprompt-box">
        <p className="rn-oneprompt-q mono" ref={ref}>{ONE_PROMPT}</p>
        <div className="row">
          <CopyButton text={ONE_PROMPT} label="Copy prompt" done="Copied" fallbackRef={ref} />
          <a className="btn" href="https://github.com/HimanshuMohanty-Git24/visvarupa/blob/main/skills/add-sacred-text/SKILL.md"
            target="_blank" rel="noopener noreferrer">Read the skill ↗</a>
        </div>
      </div>
    </article>
  );
}

// ── epics ───────────────────────────────────────────────────────────────────────────────────────────────────
function EpicPlate({ epic, ec, on, onClaim }: { epic: (typeof EPICS)[number]; ec: EpicCoverage; on: boolean; onClaim: () => void }) {
  const t = ec.totals;
  const max = Math.max(1, ...ec.books.map((b) => b.batches));
  const causalB = ec.books.reduce((s, b) => s + b.causal_batches, 0);
  const causalD = ec.books.reduce((s, b) => s + b.causal_done, 0);
  return (
    <article className={`rn-epic plate${on ? " on" : ""}`}>
      <header className="rn-epic-hd">
        <div className="stack" style={{ gap: 6 }}>
          <span className="eyebrow">{epic.unit}s · prompt {ec.prompt_version} · updated {fmtDate(ec.updated)}</span>
          <h3 className="display-3 row" style={{ gap: 10 }}>
            <span className="dot" style={{ background: packColor(epic.slug) }} />{epic.label}
            <span className="deva rn-sa" lang="sa">{epic.sa}</span>
          </h3>
        </div>
        <div className="row" style={{ gap: 8 }}>
          <a className="btn" href={href({ view: "explore", slug: epic.slug, tab: "chains" })}>Karma chains →</a>
          <button className={`btn gilt${on ? " on" : ""}`} onClick={onClaim} aria-controls="rn-claim">Claim {epic.unit.toLowerCase()} batches</button>
        </div>
      </header>
      <div className="rn-totals">
        <div>
          <span className="eyebrow">batches</span>
          <span><span className="num rn-big">{fmt(t.done)}</span><span className="muted"> / {fmt(t.batches)}</span></span>
          <span className="small muted">{pctLabel(t.done, t.batches)} read</span>
        </div>
        <div>
          <span className="eyebrow">causal edges</span>
          <span className="num rn-big" style={{ color: "var(--causal)" }}>{fmt(t.causal_edges)}</span>
          <span className="small muted">causal-priority {fmt(causalD)} / {fmt(causalB)}</span>
        </div>
        <div>
          <span className="eyebrow">review</span>
          <span className="num rn-big" style={{ color: "var(--review)" }}>{fmt(t.review_edges)}</span>
          <span className="small muted">dashed in the graph</span>
        </div>
        <div className="rn-mechs">
          <span className="eyebrow">mechanics</span>
          <span className="rn-mech-row">
            {MECH.map((m) => (
              <span key={m} className={`rn-mech${(t.mechanics[m] ?? 0) === 0 ? " zero" : ""}`} title={m}>
                <Icon name={m} size={18} /> {m} <b className="mono">{t.mechanics[m] ?? 0}</b>
              </span>
            ))}
          </span>
        </div>
      </div>
      <div className="rn-overall" aria-hidden>
        <span style={{ transform: `scaleX(${pctOf(t.done, t.batches) / 100})` }} />
      </div>
      <div className="rn-table-wrap">
        <table className="rn-table">
          <thead>
            <tr>
              <th scope="col" className="rn-n">#</th>
              <th scope="col">{epic.unit}</th>
              <th scope="col" className="rn-barcol">Progress</th>
              <th scope="col" className="rn-r">Causal edges</th>
              <th scope="col" className="rn-r rn-hide-sm">Review</th>
            </tr>
          </thead>
          <tbody>
            {ec.books.map((b) => <BookRow key={b.n} b={b} max={max} />)}
          </tbody>
        </table>
      </div>
    </article>
  );
}

function BookRow({ b, max }: { b: EpicCoverageBook; max: number }) {
  const w = (100 * b.batches) / max;
  const cw = (100 * b.causal_batches) / max;
  const title = `${b.name}: ${b.done} of ${b.batches} batches done (${pctLabel(b.done, b.batches)}); causal-priority ${b.causal_done} of ${b.causal_batches}`;
  return (
    <tr className={b.done ? "live" : ""}>
      <td className="rn-n mono">{pad2(b.n)}</td>
      <td className="rn-name">
        <span className="serif">{b.name}</span>
        {b.claimed ? <Pill kind="bridge">{b.claimed} claimed</Pill> : null}
        {b.needs_fix ? <Pill kind="review">{b.needs_fix} needs fix</Pill> : null}
      </td>
      <td className="rn-barcol">
        <div className="rn-bar" title={title} role="img" aria-label={title}>
          <div className="rn-trk" style={{ width: `${w}%` }}>
            <span className="rn-fill" style={{ width: `${pctOf(b.done, b.batches)}%`, minWidth: b.done ? 2 : 0 }} />
          </div>
          <div className="rn-ctrack" style={{ width: `${cw}%` }}>
            <span style={{ width: `${pctOf(b.causal_done, b.causal_batches)}%`, minWidth: b.causal_done ? 2 : 0 }} />
          </div>
        </div>
        <span className="rn-frac mono">{b.done}/{b.batches}</span>
      </td>
      <td className="rn-r num rn-ce">{b.causal_edges ? fmt(b.causal_edges) : <span className="muted">–</span>}</td>
      <td className="rn-r rn-hide-sm">{b.review_edges ? <Pill kind="review">{fmt(b.review_edges)}</Pill> : <span className="muted">–</span>}</td>
    </tr>
  );
}

// ── packs ───────────────────────────────────────────────────────────────────────────────────────────────────
function PacksTable({ cov, idx }: { cov: GlobalCoverage; idx: SiteIndex | null }) {
  const rows = [...cov.packs].sort((a, b) => {
    const ia = PACK_ORDER.indexOf(a.slug), ib = PACK_ORDER.indexOf(b.slug);
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib) || a.slug.localeCompare(b.slug);
  });
  return (
    <div className="rn-table-wrap plate">
      <table className="rn-table rn-packs">
        <thead>
          <tr>
            <th scope="col">Sacred Text</th>
            <th scope="col">Status</th>
            <th scope="col" className="rn-r">Entities</th>
            <th scope="col" className="rn-r">Edges</th>
            <th scope="col" className="rn-layercol">Edges by layer</th>
            <th scope="col" className="rn-r rn-hide-sm">Chains</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((p) => {
            const entry = idx?.packs.find((x) => x.slug === p.slug);
            const total = Object.values(p.by_layer).reduce((s, v) => s + v, 0) || 1;
            // the index says what each layer is called in this pack (Vedas: Anukramaṇī; Gītā/Upaniṣads/Trika: Doctrinal)
            const keys = Object.keys(p.by_layer).filter((k) => p.by_layer[k] > 0)
              .sort((a, b) => layerRank(a) - layerRank(b) || a.localeCompare(b));
            const layers = keys.map((k) => ({ key: k, label: layerLabel(k, entry?.layers), color: layerVar(k) }));
            const extracting = p.status === "extracting";
            return (
              <tr key={p.slug}>
                <td>
                  <a className="rn-pack" href={href({ view: "explore", slug: p.slug })}>
                    <span className="dot" style={{ background: packColor(p.slug) }} />
                    <span className="stack" style={{ gap: 2 }}>
                      <span className="serif">{p.title}</span>
                      {entry ? <span className="small muted rn-thesis">{entry.tradition.replace(/-/g, " ")}</span> : null}
                    </span>
                  </a>
                </td>
                <td><Pill kind={extracting ? "causal" : "structural"}>{extracting ? "extracting" : p.status}</Pill></td>
                <td className="rn-r num">{fmt(p.entities)}</td>
                <td className="rn-r num">{fmt(p.edges)}</td>
                <td className="rn-layercol">
                  <div className="rn-stack" role="img" aria-label={layers.map((l) => `${l.label} ${fmt(p.by_layer[l.key])}`).join(", ")}>
                    {layers.map((l) => <span key={l.key} style={{ width: `${(100 * p.by_layer[l.key]) / total}%`, background: l.color }} />)}
                  </div>
                  <div className="rn-stack-lg small muted">
                    {layers.map((l) => (
                      <span key={l.key}><i style={{ background: l.color }} />{l.label} <span className="mono">{fmt(p.by_layer[l.key])}</span></span>
                    ))}
                  </div>
                </td>
                <td className="rn-r rn-hide-sm">
                  {entry?.counts.karma_chains
                    ? <a className="rn-link" href={href({ view: "explore", slug: p.slug, tab: "chains" })}>{fmt(entry.counts.karma_chains)}</a>
                    : <span className="muted">–</span>}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

// ── ungraphed Sacred Texts ──────────────────────────────────────────────────────────────────────────────────
function UngraphedCard({ u }: { u: GlobalCoverage["ungraphed"][number] }) {
  const stub = [
    `Sacred Text pack proposal: ${u.name}`,
    `Domain: ${u.domain}`,
    `Corpus: ${u.corpus}`,
    "Edition & licence (redistribute?): ",
    "Thesis (one sentence): ",
    "Verse address grammar (corpus:seg.seg…): ",
    "First bridges to existing packs (shared hubs): ",
  ].join("\n");
  return (
    <article className="rn-ug plate bookplate">
      <span className="eyebrow">{u.domain}</span>
      <h3 className="display-3">{u.name}</h3>
      <p className="serif rn-ug-corpus">{u.corpus}</p>
      <div className="rn-ug-ft">
        <span className="small muted">Ungraphed</span>
        <CopyButton text={stub} label="Copy proposal stub" done="Stub copied" />
      </div>
    </article>
  );
}

// ── contribute: one tab per coding agent, three commands each ────────────────────────────────────────────────
type AgentKey = "claude" | "cursor" | "codex";
const AGENTS: { key: AgentKey; label: string; launch: string; where: ReactNode; subagents: boolean }[] = [
  { key: "claude", label: "Claude Code", launch: "claude", where: <>at the repository root (it reads <span className="mono">CLAUDE.md</span>)</>, subagents: true },
  { key: "cursor", label: "Cursor", launch: "cursor .", where: <>opens the repository; start a chat in Agent mode</>, subagents: false },
  { key: "codex", label: "Codex", launch: "codex", where: <>at the repository root (it reads <span className="mono">AGENTS.md</span>)</>, subagents: false },
];

function ClaimCard({ epic, setEpic, cov }: { epic: EpicSlug; setEpic: (e: EpicSlug) => void; cov: GlobalCoverage | null }) {
  const [agent, setAgent] = useState<AgentKey>("claude");
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  const meta = EPICS.find((e) => e.slug === epic)!;
  const ec = cov?.epics[epic];
  const next = ec?.books.find((b) => b.causal_done < b.causal_batches) ?? ec?.books.find((b) => b.done < b.batches);
  const open = ec ? ec.totals.batches - ec.totals.done : null;
  const a = AGENTS.find((x) => x.key === agent)!;

  const brief = [
    `Read CLAUDE.md (AGENTS.md points to it) and workqueue/EXTRACTION_SPEC.md.`,
    `Claim 4 causal-priority ${meta.label} batches: uv run visvarupa queue claim ${epic} --n 4 --agent <your-name> --priority causal`,
    a.subagents
      ? `For each claimed batch, spawn one subagent that reads only that batch file and writes workqueue/${epic}/out/<id>.json under the spec;`
      : `Take the claimed batches one at a time: read only that batch file and write workqueue/${epic}/out/<id>.json under the spec;`,
    `then gate it with: uv run visvarupa queue complete ${epic} <id>. Fix any batch marked needs-fix.`,
    `No external LLM APIs; never retype scripture – quotes must be verbatim.`,
  ].join("\n");
  const land = `uv run visvarupa promote ${epic}; uv run visvarupa build-bridges; uv run visvarupa validate packs bridges`;
  const byHand = [
    { k: "status", note: `per-${meta.unit.toLowerCase()} progress`, cmd: `uv run visvarupa queue status ${epic}` },
    { k: "claim", note: "pilot, then curse/boon/vow cues", cmd: `uv run visvarupa queue claim ${epic} --n 4 --agent <your-name> --priority causal` },
    { k: "gate", note: "schema, loci, verbatim quotes", cmd: `uv run visvarupa queue complete ${epic} <batch-id>` },
  ];

  // roving focus for the tablist (← → Home End), as the ARIA tabs pattern expects
  const onTabKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const i = AGENTS.findIndex((x) => x.key === agent);
    const j = e.key === "ArrowRight" ? (i + 1) % AGENTS.length : e.key === "ArrowLeft" ? (i + AGENTS.length - 1) % AGENTS.length
      : e.key === "Home" ? 0 : e.key === "End" ? AGENTS.length - 1 : -1;
    if (j < 0) return;
    e.preventDefault();
    setAgent(AGENTS[j].key);
    tabs.current[j]?.focus();
  };

  return (
    <article className="rn-claim plate bookplate">
      <header className="rn-claim-hd">
        <div className="stack" style={{ gap: 6, minWidth: 0 }}>
          <span className="eyebrow">Contribute · no API keys, no paid batch jobs</span>
          <h2 className="rn-claim-title">Claim a batch</h2>
        </div>
        <div className="seg" role="group" aria-label="Epic">
          {EPICS.map((e) => (
            <button key={e.slug} className={epic === e.slug ? "on" : ""} aria-pressed={epic === e.slug} onClick={() => setEpic(e.slug)}>
              <span className="dot" style={{ background: packColor(e.slug), marginRight: 7 }} />{e.short}
            </button>
          ))}
        </div>
      </header>
      <p className="rn-claim-next small">
        {ec ? (
          <>
            <b className="num">{fmt(open)}</b> {meta.short} batches open
            {next ? <> · next causal-priority work in <b>{next.name}</b></> : null}
          </>
        ) : <span className="muted">Reading the queue…</span>}
      </p>

      <div className="rn-atabs" role="tablist" aria-label="Coding agent" onKeyDown={onTabKey}>
        {AGENTS.map((x, i) => (
          <button key={x.key} ref={(el) => { tabs.current[i] = el; }} role="tab" id={`rn-tab-${x.key}`} aria-controls="rn-apanel"
            aria-selected={agent === x.key} tabIndex={agent === x.key ? 0 : -1}
            className={`rn-atab${agent === x.key ? " on" : ""}`} onClick={() => setAgent(x.key)}>
            {x.label}
          </button>
        ))}
      </div>
      <div className="rn-apanel" role="tabpanel" id="rn-apanel" aria-labelledby={`rn-tab-${agent}`}>
        <ol className="rn-cmds">
          <li>
            <span className="rn-cmd-n num" aria-hidden>1</span>
            <div className="rn-cmd-b">
              <span className="rn-cmd-k">Open <span className="muted">· {a.where}</span></span>
              <CodeLine cmd={a.launch} />
            </div>
          </li>
          <li>
            <span className="rn-cmd-n num" aria-hidden>2</span>
            <div className="rn-cmd-b">
              <span className="rn-cmd-k">Paste the brief <span className="muted">· claims 4 batches, extracts, gates each</span></span>
              <CodeLine cmd={brief} prompt={false} clamp label="Copy brief" />
            </div>
          </li>
          <li>
            <span className="rn-cmd-n num" aria-hidden>3</span>
            <div className="rn-cmd-b">
              <span className="rn-cmd-k">Land it <span className="muted">· then open a PR; list any review items</span></span>
              <CodeLine cmd={land} />
            </div>
          </li>
        </ol>
      </div>

      <details className="rn-more">
        <summary><span>Run the queue by hand</span><span className="muted small">status · claim · gate</span></summary>
        <ul className="rn-cmds rn-cmds-plain">
          {byHand.map((c) => (
            <li key={c.k}>
              <div className="rn-cmd-b">
                <span className="rn-cmd-k">{c.k} <span className="muted">· {c.note}</span></span>
                <CodeLine cmd={c.cmd} />
              </div>
            </li>
          ))}
        </ul>
      </details>
      <details className="rn-more">
        <summary><span>First time on this machine?</span><span className="muted small">set up the workqueue once</span></summary>
        <div className="rn-cmd-b rn-setup">
          <span className="rn-cmd-k muted">
            Batches embed staged source text, so the workqueue is gitignored and rebuilt locally
            (see <span className="mono">workqueue/README.md</span>).
          </span>
          <CodeLine cmd="uv sync; uv run visvarupa fetch; uv run visvarupa stage; uv run visvarupa align; uv run visvarupa tag; uv run visvarupa queue build" />
        </div>
      </details>
    </article>
  );
}

function CodeLine({ cmd, prompt = true, clamp = false, label = "Copy" }: { cmd: string; prompt?: boolean; clamp?: boolean; label?: string }) {
  const ref = useRef<HTMLElement>(null);
  const [open, setOpen] = useState(false);
  return (
    <div className={`rn-code${prompt ? "" : " block"}${clamp && !open ? " clamped" : ""}`}>
      <code ref={ref}>{prompt ? <span className="rn-prompt" aria-hidden>$ </span> : null}{cmd}</code>
      <div className="rn-code-act">
        <CopyButton text={cmd} label={label} done="Copied" fallbackRef={ref} />
        {clamp ? (
          <button className="btn rn-expand" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Less" : "Show all"}</button>
        ) : null}
      </div>
    </div>
  );
}

/** copy via the async Clipboard API; fall back to a hidden textarea + execCommand (works without permission inside a
 *  click); as a last resort select the text so Ctrl+C works */
function copyText(text: string): Promise<boolean> {
  const legacy = () => {
    try {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.cssText = "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;";
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand("copy");
      ta.remove();
      return ok;
    } catch {
      return false;
    }
  };
  if (navigator.clipboard?.writeText && window.isSecureContext) {
    return navigator.clipboard.writeText(text).then(() => true, () => legacy());
  }
  return Promise.resolve(legacy());
}

function CopyButton({ text, label, done, fallbackRef }: { text: string; label: string; done: string; fallbackRef?: RefObject<HTMLElement | null> }) {
  const [state, setState] = useState<"idle" | "ok" | "manual">("idle");
  useEffect(() => {
    if (state === "idle") return;
    const t = setTimeout(() => setState("idle"), 2200);
    return () => clearTimeout(t);
  }, [state]);
  const copy = async () => {
    if (await copyText(text)) return setState("ok");
    const el = fallbackRef?.current;
    if (el) {
      const range = document.createRange();
      range.selectNodeContents(el);
      const sel = window.getSelection();
      sel?.removeAllRanges();
      sel?.addRange(range);
    }
    setState("manual");
  };
  return (
    <button className={`btn rn-copy${state === "ok" ? " ok" : ""}`} onClick={copy} aria-live="polite">
      {state === "ok" ? `✓ ${done}` : state === "manual" ? (fallbackRef ? "Press Ctrl+C" : "Clipboard blocked") : label}
    </button>
  );
}
