// Maryādā & Dharma-saṅkaṭa — the Rāmāyaṇa / Mahābhārata comparator.
// Editorial banner, two large zoomable persons graphs side by side (shared GraphCanvas, precomputed fullgraph
// positions), paired metric bars with data-derived annotations, ranked brokers/hubs, communities (medians over
// Louvain seeds, with ranges) and a context table of every pack. Every number on this page is read from comparator.json /
// fullgraph.json.
import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { EntityChip, Loading, SectionHead } from "../components/Bits";
import { loadComparator } from "../lib/data";
import { fmt, PACK_ORDER, packColor } from "../lib/format";
import { Reveal } from "../lib/motion";
import { href } from "../lib/router";
import type { Comparator as ComparatorData, Topology } from "../lib/types";
import { EditorialBanner } from "./compare/Banner";
import { PersonsTopology } from "./compare/PersonsTopology";
import "./comparator.css";

/** comparator topologies can be partial (e.g. packs "too small for topology metrics") */
type Topo = Partial<Topology> & { note?: string; method?: { projection?: string; louvain_seeds?: number; betweenness_k?: number } };
const range = (r?: [number, number]) => (r && r[0] !== r[1] ? ` (${r[0]}–${r[1]} across seeds)` : "");
const rangeShort = (r?: [number, number], d = 0) => (r && r[0] !== r[1] ? `${fmt(r[0], d)}–${fmt(r[1], d)}` : null);
const topoOf = (c: ComparatorData, slug: string): Topo => (c.packs[slug]?.topology ?? {}) as Topo;
const shortName = (title: string) => title.trim().split(/\s+/).pop() ?? title;
function splitLabel(s: string | undefined): { name: string; gloss: string } {
  if (!s) return { name: "", gloss: "" };
  const m = s.match(/^(.*?)\s*\((.*)\)\s*$/);
  return m ? { name: m[1], gloss: m[2] } : { name: s, gloss: "" };
}
const kindOfId = (id: string) => id.split(":")[1]?.split("/")[0] ?? "person";
const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);

// ───────────────────────────────────────────────────────────── metrics + data-derived annotations
interface Names { R: string; M: string; rt: Topo; mt: Topo }
interface MetricDef {
  key: "degree_centralization" | "betweenness_centralization" | "density" | "avg_path_length" | "communities_ge5" | "modularity" | "avg_clustering" | "nodes" | "edges";
  name: string;
  def: string;
  d: number;
  expect: "r>m" | "r<m"; // what the thesis predicts (Rāmāyaṇa vs Mahābhārata)
  yes: (r: string, m: string, n: Names) => string;
}
const topHub = (t: Topo) => t.top_hubs?.[0];
const topBroker = (t: Topo) => t.top_brokers?.[0];
const listJoin = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
const ratio = (a: number | null, b: number | null) => (a && b ? (Math.max(a, b) / Math.min(a, b)).toFixed(1) : "–");

const METRICS: MetricDef[] = [
  {
    key: "degree_centralization", name: "Degree centralization", d: 3, expect: "r>m",
    def: "How far ties converge on the single best-connected figure (0 = even, 1 = a star).",
    yes: (r, m, n) => `${r} vs ${m}: one sun against many lamps. The ${n.R} turns on ${topHub(n.rt)?.label ?? "its hero"}; the ${n.M} spreads its ties across ${listJoin((n.mt.top_hubs ?? []).slice(0, 3).map((h) => h.label))}.`,
  },
  {
    key: "betweenness_centralization", name: "Betweenness centralization", d: 3, expect: "r>m",
    def: "How far shortest paths are funnelled through one broker.",
    yes: (r, m, n) => {
      const rb = topBroker(n.rt), mb = topBroker(n.mt);
      return `${r} vs ${m}: paths in the ${n.R} run through ${rb?.label ?? "one figure"} (${fmt(rb?.betweenness, 3)}); in the ${n.M} brokerage is shared, its leading go-between ${mb?.label ?? ""} carrying ${fmt(mb?.betweenness, 3)}.`;
    },
  },
  {
    key: "density", name: "Density", d: 3, expect: "r>m",
    def: "Share of all possible person-to-person ties that exist.",
    yes: (r, m, n) => `${r} vs ${m}: ${ratio(num(n.rt.density), num(n.mt.density))}× denser — one court where most figures meet, against a sprawling dynasty whose members rarely share a scene.`,
  },
  {
    key: "avg_path_length", name: "Average path length", d: 2, expect: "r<m",
    def: "Mean number of steps between two persons in the main component.",
    yes: (r, m, n) => `${r} vs ${m} steps: anyone in the ${n.R} is about ${Math.round(num(n.rt.avg_path_length) ?? 0)} handshakes from anyone else; the ${n.M}’s world is wider (sampled diameter ${fmt(n.rt.diameter_sampled)} vs ${fmt(n.mt.diameter_sampled)}).`,
  },
  {
    key: "communities_ge5", name: "Communities (≥ 5 members)", d: 0, expect: "r<m",
    def: "Louvain communities of five or more persons — clusters denser inside than out. Louvain is randomised, so this is the median over several fixed seeds; smaller fragments are left out.",
    yes: (r, m, n) => `${r}${range(n.rt.communities_ge5_range)} vs ${m}${range(n.mt.communities_ge5_range)}: fewer factions gathered around one order; the ${n.M} splinters into more camps, each with its own claim on dharma.`,
  },
  {
    key: "modularity", name: "Modularity", d: 3, expect: "r<m",
    def: "How cleanly the graph separates into those communities.",
    yes: (r, m, n) => `${r} vs ${m}: weaker walls between groups in the ${n.R} — allegiance follows the exemplar rather than the faction.`,
  },
  {
    key: "avg_clustering", name: "Average clustering", d: 3, expect: "r>m",
    def: "How often a figure’s companions are also companions of each other.",
    yes: (r, m, n) => `${r} vs ${m}: a ${n.R} figure’s companions tend to know one another — a closed, ordered circle; ${n.M} ties fan outward.`,
  },
  {
    key: "nodes", name: "Persons", d: 0, expect: "r<m",
    def: "Nodes in the persons-only graph.",
    yes: (r, m, n) => `${r} vs ${m}: a focused cast against a crowd ${ratio(num(n.rt.nodes), num(n.mt.nodes))}× larger.`,
  },
  {
    key: "edges", name: "Ties", d: 0, expect: "r<m",
    def: "Edges in the persons-only graph.",
    yes: (r, m, n) => `${r} vs ${m}: ${fmt(n.rt.avg_degree, 1)} vs ${fmt(n.mt.avg_degree, 1)} ties per figure — more relationships each in the ${n.M}, spread across a wider world.`,
  },
];
function annotate(def: MetricDef, n: Names): { text: string; holds: boolean | null } {
  const r = num(n.rt[def.key]), m = num(n.mt[def.key]);
  if (r === null || m === null) return { text: "Not available for one of the two packs.", holds: null };
  const fr = fmt(r, def.d), fm = fmt(m, def.d);
  if (fr === fm) return { text: `${fr} vs ${fm}: a tie — on this measure the two epics do not separate.`, holds: false };
  const holds = def.expect === "r>m" ? r > m : r < m;
  return holds
    ? { text: def.yes(fr, fm, n), holds }
    : { text: `${fr} vs ${fm}: on this measure the difference runs against the thesis.`, holds };
}

// ───────────────────────────────────────────────────────────── page
export default function Comparator() {
  const [c, setC] = useState<ComparatorData | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    loadComparator().then((x) => live && setC(x)).catch((e) => live && setError(String(e)));
    return () => { live = false; };
  }, []);

  if (error) return <div className="page cp"><Crumbs /><div className="empty">Could not load the comparator: {error}</div></div>;
  if (!c) {
    return (
      <div className="page cp">
        <Crumbs />
        <div className="skeleton cp-banner-skel" aria-busy="true" />
        <div className="cp-split"><Loading h={680} /><Loading h={680} /></div>
        <Loading h={560} />
      </div>
    );
  }

  const [L, R] = c.pair;
  const lt = topoOf(c, L), rt = topoOf(c, R);
  const lTitle = c.packs[L]?.title ?? L, rTitle = c.packs[R]?.title ?? R;
  const n: Names = { R: shortName(lTitle), M: shortName(rTitle), rt: lt, mt: rt };
  const ll = splitLabel(c.labels[L]), rl = splitLabel(c.labels[R]);
  const more = (a: number | null | undefined, b: number | null | undefined, hi: string, lo: string) => ((a ?? 0) >= (b ?? 0) ? hi : lo);
  const seeds = lt.method?.louvain_seeds ?? rt.method?.louvain_seeds;
  const sides = [
    { slug: L, t: lt, title: lTitle, lab: ll, name: n.R, plate: "II" },
    { slug: R, t: rt, title: rTitle, lab: rl, name: n.M, plate: "III" },
  ];

  return (
    <div className="page cp">
      <Crumbs />
      {/* ── banner ───────────────────────────────────────────── */}
      <EditorialBanner
        art="banner-comparator" className="cp-banner" align="center"
        alt="Copperplate diptych: on the left an armillary sphere ordered around one sun, on the right a web of many radiant clusters."
        eyebrow={<>The Comparator · {n.R} ⇄ {n.M}</>}
        title={<>
          <span className="cp-bt-l" style={{ "--pk": packColor(L) } as CSSProperties}>{ll.name}</span>
          <span className="cp-amp">&amp;</span>
          <span className="cp-bt-r" style={{ "--pk": packColor(R) } as CSSProperties}>{rl.name}</span>
        </>}
      >
        <div className="cp-glosses">
          <span style={{ "--pk": packColor(L) } as CSSProperties}><i>{ll.gloss}</i><b>{lTitle}</b></span>
          <span style={{ "--pk": packColor(R) } as CSSProperties}><i>{rl.gloss}</i><b>{rTitle}</b></span>
        </div>
      </EditorialBanner>

      {/* ── thesis ───────────────────────────────────────────── */}
      <section className="cp-intro">
        <p className="lede cp-lede">
          Two epics, two answers to the same question — how should one act? The {n.R} is <i>{ll.name.toLowerCase()}</i>: rule-based
          alignment around one exemplar. Its persons-graph is {more(lt.degree_centralization, rt.degree_centralization, "more", "less")} centralised
          (degree centralization <b className="num">{fmt(lt.degree_centralization, 3)}</b> against <b className="num">{fmt(rt.degree_centralization, 3)}</b>),
          {" "}{ratio(num(lt.density), num(rt.density))}× {more(lt.density, rt.density, "denser", "sparser")}, and every figure sits on average{" "}
          <b className="num">{fmt(lt.avg_path_length, 2)}</b> steps from any other. The {n.M} is <i>{rl.name.toLowerCase()}</i>: many agents, each with
          a claim on dharma — a {more(rt.density, lt.density, "denser", "sparser")} web (density <b className="num">{fmt(rt.density, 3)}</b>),
          {" "}{more(rt.avg_path_length, lt.avg_path_length, "longer", "shorter")} paths (<b className="num">{fmt(rt.avg_path_length, 2)}</b>)
          {(rt.communities_ge5 ?? 0) > (lt.communities_ge5 ?? 0) ? (
            <> and <b className="num">{fmt(rt.communities_ge5)}</b> sizeable communities (five or more persons, median across seeds) to the {n.R}’s <b className="num">{fmt(lt.communities_ge5)}</b>.</>
          ) : (rt.communities_ge5 ?? 0) === (lt.communities_ge5 ?? 0) ? (
            <>, though in this build its persons form as many sizeable communities as the {n.R}’s (<b className="num">{fmt(rt.communities_ge5)}</b>) — with
              {" "}{more(rt.modularity, lt.modularity, "firmer", "softer")} walls between them (modularity <b className="num">{fmt(rt.modularity, 3)}</b> against <b className="num">{fmt(lt.modularity, 3)}</b>).</>
          ) : (
            <>, though in fewer sizeable communities (<b className="num">{fmt(rt.communities_ge5)}</b> against <b className="num">{fmt(lt.communities_ge5)}</b>).</>
          )}
        </p>
        <aside className="cp-howto">
          <div className="eyebrow">Reading the plates</div>
          <p>
            Each plate draws every person in the pack’s graph at the position fixed when the site was compiled, with the
            ties between persons. Colour marks the community a person falls in; size follows rank. The ten leading brokers
            and hubs of each epic are ringed in gold and always named.
          </p>
          <p className="muted">Scroll or pinch to zoom, drag to pan, click a figure to open its study. Click a community in the key to isolate it.</p>
        </aside>
      </section>

      {/* ── the two worlds, side by side ─────────────────────── */}
      <section className="cp-split cp-worlds" aria-label="Two persons graphs side by side">
        {sides.map(({ slug, t, title, lab, plate }) => (
          <PersonsTopology key={slug} slug={slug} topo={t} name={shortName(title)} plate={plate}
            scope={c.packs[slug]?.scope} gloss={lab.gloss ? `${lab.name} · ${lab.gloss}` : lab.name} />
        ))}
      </section>
      <p className="cp-caption">
        The measures below are computed on the comparator’s persons projection ({lt.method?.projection ?? "entity edges + shared-verse pairs"}),
        so their tie counts can differ slightly from the ties drawn above.
      </p>

      {/* ── metrics ──────────────────────────────────────────── */}
      <Reveal as="section" className="cp-section">
        <SectionHead eyebrow="Nine measures, one thesis" title="One sun, many lamps" />
        <div className="cp-metrics" role="table" aria-label={`Topology measures, ${n.R} against ${n.M}`}>
          <div className="cp-mrow cp-mhead" role="row">
            <span role="columnheader" className="eyebrow">Measure</span>
            <span role="columnheader" className="cp-fly cp-fly-hd">
              <span className="cp-fly-l"><span className="dot" style={{ background: packColor(L) }} />{n.R}</span>
              <span className="cp-axis" aria-hidden />
              <span className="cp-fly-r">{n.M}<span className="dot" style={{ background: packColor(R) }} /></span>
            </span>
            <span role="columnheader" className="eyebrow">Reading</span>
          </div>
          {METRICS.map((m) => {
            const a = num(lt[m.key]), b = num(rt[m.key]);
            const max = Math.max(a ?? 0, b ?? 0) || 1;
            const ann = annotate(m, n);
            return (
              <div key={m.key} className="cp-mrow" role="row">
                <div role="rowheader" className="cp-mname">
                  <span className="cp-mtitle">{m.name}</span>
                  <span className="cp-mdef">{m.def}</span>
                </div>
                <div role="cell" className="cp-fly" aria-label={`${n.R} ${fmt(a, m.d)}, ${n.M} ${fmt(b, m.d)}`}>
                  <span className="cp-fly-l">
                    <span className="num">{fmt(a, m.d)}</span>
                    <span className="cp-track"><span className="cp-bar" style={{ width: `${((a ?? 0) / max) * 100}%`, background: packColor(L) }} /></span>
                  </span>
                  <span className="cp-axis" aria-hidden />
                  <span className="cp-fly-r">
                    <span className="cp-track"><span className="cp-bar" style={{ width: `${((b ?? 0) / max) * 100}%`, background: packColor(R) }} /></span>
                    <span className="num">{fmt(b, m.d)}</span>
                  </span>
                </div>
                <p role="cell" className={`cp-ann${ann.holds === false ? " against" : ""}`}>
                  {ann.holds !== null ? <span className={`cp-verdict${ann.holds ? " holds" : ""}`}>{ann.holds ? "as predicted" : "against"}</span> : null}
                  {ann.text}
                </p>
              </div>
            );
          })}
        </div>
      </Reveal>

      {/* ── brokers & hubs ───────────────────────────────────── */}
      <Reveal as="section" className="cp-section">
        <SectionHead eyebrow="Who holds each world together" title="Brokers and hubs">
          <span className="small muted">Ringed in gold on the plates above</span>
        </SectionHead>
        <div className="cp-split">
          {sides.map(({ slug, t, name }) => (
            <article key={slug} className="plate cp-ranks" style={{ "--pk": packColor(slug) } as CSSProperties}>
              <div className="plate-hd"><span className="display-3"><span className="dot" style={{ background: packColor(slug), marginRight: 10 }} />{name}</span><span className="eyebrow">top ten each</span></div>
              <div className="plate-bd cp-ranks-bd">
                <RankList slug={slug} title="Brokers · betweenness" d={3}
                  items={(t.top_brokers ?? []).map((b) => ({ id: b.id, label: b.label, v: b.betweenness }))} />
                <RankList slug={slug} title="Hubs · degree" d={0}
                  items={(t.top_hubs ?? []).map((h) => ({ id: h.id, label: h.label, v: h.degree }))} />
              </div>
            </article>
          ))}
        </div>
      </Reveal>

      {/* ── communities ──────────────────────────────────────── */}
      <Reveal as="section" className="cp-section">
        <SectionHead eyebrow="Factions" title="Largest communities">
          <span className="small muted" style={{ maxWidth: 520 }}>
            Louvain is randomised: counts are medians over {seeds ?? "several"} fixed seeds, with the range across seeds.
          </span>
        </SectionHead>
        <div className="cp-split">
          {sides.map(({ slug, t, name }) => (
            <article key={slug} className="plate cp-comms" style={{ "--pk": packColor(slug) } as CSSProperties}>
              <div className="plate-hd">
                <span className="display-3"><span className="dot" style={{ background: packColor(slug), marginRight: 10 }} />{name}</span>
                <span className="eyebrow">{fmt(t.nodes)} persons</span>
              </div>
              <dl className="cp-cstats">
                <div>
                  <dt>communities ≥ 5</dt>
                  <dd><span className="num">{fmt(t.communities_ge5)}</span>{rangeShort(t.communities_ge5_range) ? <span className="cp-range">{rangeShort(t.communities_ge5_range)}</span> : null}</dd>
                </div>
                <div>
                  <dt>all communities</dt>
                  <dd><span className="num">{fmt(t.communities)}</span>{rangeShort(t.communities_range) ? <span className="cp-range">{rangeShort(t.communities_range)}</span> : null}</dd>
                </div>
                <div>
                  <dt>modularity</dt>
                  <dd><span className="num">{fmt(t.modularity, 3)}</span>{rangeShort(t.modularity_range, 3) ? <span className="cp-range">{rangeShort(t.modularity_range, 3)}</span> : null}</dd>
                </div>
              </dl>
              <ol className="plate-bd cp-comm-list">
                {(t.largest_communities ?? []).map((cm, i) => {
                  const share = t.nodes ? cm.size / t.nodes : 0;
                  return (
                    <li key={i} className="cp-comm">
                      <span className="num cp-comm-n">{fmt(cm.size)}</span>
                      <span className="cp-comm-body">
                        <span className="cp-comm-bar"><span style={{ width: `${share * 100}%` }} /></span>
                        <span className="cp-comm-core">{cm.core.join(" · ")}</span>
                      </span>
                      <span className="cp-comm-pct">{fmt(share * 100, 0)}%</span>
                    </li>
                  );
                })}
              </ol>
              <p className="cp-comm-note small muted">Shown: the partition of a median run (its count of communities ≥ 5 equals the median; highest modularity among such runs).</p>
            </article>
          ))}
        </div>
      </Reveal>

      {/* ── context ──────────────────────────────────────────── */}
      <Reveal as="section" className="cp-section">
        <SectionHead eyebrow="Every Sacred Text" title="In context" />
        <ContextTable c={c} />
      </Reveal>
    </div>
  );
}

/** back to the Sacred Texts pillar (the Comparator is no longer in the top nav) */
function Crumbs() {
  return (
    <nav className="cp-crumbs small" aria-label="Breadcrumb">
      <a href={href({ view: "explore" })}>Sacred Texts</a>
      <span aria-hidden>/</span>
      <span aria-current="page">The Comparator</span>
    </nav>
  );
}

function RankList({ slug, title, items, d }: { slug: string; title: string; items: { id: string; label: string; v: number }[]; d: number }) {
  const max = Math.max(...items.map((x) => x.v), 0) || 1;
  return (
    <div className="cp-rank">
      <div className="eyebrow">{title}</div>
      <ol className="cp-rank-list">
        {items.map((x, i) => (
          <li key={x.id} className="cp-rank-row">
            <span className="cp-rank-i">{i + 1}</span>
            <span className="cp-rank-chip"><EntityChip slug={slug} id={x.id} label={x.label} kind={kindOfId(x.id)} /></span>
            <span className="cp-rank-track"><span style={{ width: `${(x.v / max) * 100}%` }} /></span>
            <span className="num cp-rank-v">{fmt(x.v, d)}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

function ContextTable({ c }: { c: ComparatorData }) {
  const slugs = [...PACK_ORDER.filter((s) => c.packs[s]), ...Object.keys(c.packs).filter((s) => !PACK_ORDER.includes(s))];
  const notes: { mark: string; title: string; note: string }[] = [];
  const cols: { k: keyof Topology; label: string; d: number }[] = [
    { k: "nodes", label: "Nodes", d: 0 },
    { k: "edges", label: "Edges", d: 0 },
    { k: "density", label: "Density", d: 3 },
    { k: "degree_centralization", label: "Degree centr.", d: 3 },
    { k: "modularity", label: "Modularity", d: 3 },
    { k: "communities_ge5", label: "Communities ≥ 5", d: 0 },
    { k: "avg_path_length", label: "Avg path", d: 2 },
  ];
  const method = topoOf(c, c.pair[0]).method;
  const rows: ReactNode[] = slugs.map((s) => {
    const p = c.packs[s];
    const t = topoOf(c, s);
    let mark = "";
    if (t.note) {
      mark = "†".repeat(notes.length + 1);
      notes.push({ mark, title: p.title, note: t.note });
    }
    return (
      <tr key={s} className={c.pair.includes(s) ? "pair" : ""}>
        <th scope="row"><a className="cp-pack" href={href({ view: "explore", slug: s })}><span className="dot" style={{ background: packColor(s) }} /> {p.title}</a>{mark ? <sup className="cp-mark">{mark}</sup> : null}</th>
        <td className="cp-scope">{p.scope}</td>
        {cols.map((col) => <td key={col.k} className="num">{fmt(num(t[col.k]), col.d)}</td>)}
      </tr>
    );
  });
  return (
    <div className="stack" style={{ gap: 14 }}>
      <div className="cp-table-wrap">
        <table className="cp-table">
          <thead>
            <tr>
              <th scope="col">Sacred Text</th>
              <th scope="col">Scope</th>
              {cols.map((col) => <th key={col.k} scope="col" className="r">{col.label}</th>)}
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div className="cp-notes">
        {notes.map((x) => <p key={x.mark}><sup className="cp-mark">{x.mark}</sup> {x.title}: {x.note}.</p>)}
        <p>{c.note}</p>
        {method?.projection ? (
          <p className="muted">Method: {method.projection}{method.louvain_seeds !== undefined ? ` · Louvain: median of ${method.louvain_seeds} fixed seeds` : ""}.</p>
        ) : null}
      </div>
    </div>
  );
}
