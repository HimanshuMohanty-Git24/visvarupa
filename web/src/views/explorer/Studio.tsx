// Interactive 2D study graph: 100% of a pack's entities on their precomputed layout (ForceAtlas2 at compile time – no
// simulation in the browser), drawn by the shared Canvas2D GraphCanvas, with a floating HUD (kind filters with icons,
// edge layers, colour switch, search, zoom, live count) and the docked Study Inspector (a bottom sheet on phones).
// Selection lives in the URL (?sel=<entity id>, replace) so a selection can be shared and survives tab switches.
import { useEffect, useMemo, useRef, useState } from "react";
import { Icon, iconFor } from "../../components/Asset";
import { EntityChip, Pill } from "../../components/Bits";
import { GraphCanvas, type GEdge, type GNode, type GraphCanvasHandle } from "../../components/GraphCanvas";
import { StudyInspector } from "../../components/StudyInspector";
import { entityTable, loadChains, loadEgo, loadFullGraph, loadSearch, readRoute, type EntityTable } from "../../lib/data";
import { fmt, fold, humanPred, kindGlyph, kindVar, layerLabel, layerVar, MECHANIC_P } from "../../lib/format";
import { href, navigate } from "../../lib/router";
import { useUI, type DrawerState } from "../../lib/store";
import type { FullGraph, PackIndexEntry, SearchIndex } from "../../lib/types";
import { Failure, pairN, useLoad, type ExploreRoute, type FullGraphStats } from "./common";

const EMPTY: ReadonlySet<number> = new Set();
const PALETTE = 12;
/** Community ink: the 12 largest communities get their own colour, the long tail shares a neutral (explorer.css). */
export const communityVar = (c: number) => (c >= 0 && c < PALETTE ? `var(--exc-${c})` : "var(--exc-rest)");
/** Edge ink per layer key; the fullgraph-only co-cited layer gets its own quiet colour. */
export const edgeVar = (key: string) => (key === "co-cited" ? "var(--ex-cocited)" : layerVar(key));
const nodeR = (rank: number) => 2 + rank / 220;

export default function Studio({ pack, route }: { pack: PackIndexEntry; route: ExploreRoute }) {
  const slug = pack.slug;
  const d = useLoad(`studio|${slug}`, () => Promise.all([loadFullGraph(slug), entityTable(slug)]));
  if (d.error) {
    return <div className="studio ex-studio"><div className="studio-canvas ex-studio-msg"><Failure what="the pack graph" error={d.error} /></div></div>;
  }
  if (!d.data) {
    return (
      <div className="studio ex-studio">
        <div className="studio-canvas ex-studio-msg"><span className="eyebrow">Drawing {fmt(pack.counts.entities)} entities…</span></div>
      </div>
    );
  }
  return <StudioBody pack={pack} route={route} fg={d.data[0]} table={d.data[1]} />;
}

/** Edges for the canvas: coloured by layer, review dashed, alpha in three weight tiers (fewer, batched paths).
 *  `ns[i]` = cited edge records behind drawn connection i (fullgraph's optional 6th item; null on older shards). */
function useEdges(fg: FullGraph, layerOff: ReadonlySet<number>): { edges: GEdge[]; ns: number[] | null } {
  const tiers = useMemo(() => {
    const ws = fg.edges.map((e) => e[3]).sort((a, b) => a - b);
    return [ws[Math.floor(ws.length * 0.5)] ?? 0, ws[Math.floor(ws.length * 0.9)] ?? 0] as const;
  }, [fg]);
  return useMemo(() => {
    // dense packs (thousands of connections) draw fainter so the strongest ties still read
    const k = fg.edges.length > 8000 ? 0.55 : fg.edges.length > 3000 ? 0.7 : 1;
    const out: GEdge[] = [];
    const ns: number[] = [];
    let anyN = false;
    for (const e of fg.edges) {
      const [a, b, l, w, rv] = e;
      if (layerOff.has(l)) continue;
      const t = w >= tiers[1] && tiers[1] > tiers[0] ? 0.5 : w > tiers[0] ? 0.3 : 0.17;
      out.push({ a, b, color: edgeVar(fg.layers[l]), alpha: Math.round(t * k * 100) / 100, dashed: rv === 1 });
      const n = pairN(e);
      if (n !== undefined) anyN = true;
      ns.push(n ?? 0);
    }
    return { edges: out, ns: anyN ? ns : null };
  }, [fg, layerOff, tiers]);
}

function StudioBody({ pack, route, fg, table }: { pack: PackIndexEntry; route: ExploreRoute; fg: FullGraph; table: EntityTable }) {
  const slug = pack.slug;
  const ref = useRef<GraphCanvasHandle>(null);
  const root = useRef<HTMLDivElement>(null);
  const [colorBy, setColorBy] = useState<"kind" | "community">("kind");
  const [kindOff, setKindOff] = useState<ReadonlySet<number>>(EMPTY);
  const [layerOff, setLayerOff] = useState<ReadonlySet<number>>(EMPTY);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState<SearchIndex | null>(null);
  const [hover, setHover] = useState<number | null>(null);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [away, setAway] = useState(false);

  const nodes = useMemo<GNode[]>(() => fg.nodes.map(([x, y, , k, rank], i) => ({
    x, y, r: nodeR(rank), color: kindVar(fg.kinds[k]), label: fg.labels[i], rank,
  })), [fg]);
  // Re-ink in place: GraphCanvas refits whenever the nodes array changes, and a colour switch must keep the view.
  const paint = useMemo(() => {
    fg.nodes.forEach((n, i) => { nodes[i].color = colorBy === "kind" ? kindVar(fg.kinds[n[3]]) : communityVar(n[2]); });
    return colorBy;
  }, [fg, nodes, colorBy]);
  const { edges, ns } = useEdges(fg, layerOff);
  const hidden = useMemo(() => {
    if (!kindOff.size) return null;
    const h = new Set<number>();
    fg.nodes.forEach((n, i) => { if (kindOff.has(n[3])) h.add(i); });
    return h;
  }, [fg, kindOff]);

  // search: labels (IAST-folded) + the pack's alias index, ranked exact → prefix → rank
  const folded = useMemo(() => fg.labels.map(fold), [fg]);
  const matches = useMemo(() => {
    const q = fold(query.trim());
    if (q.length < 2) return [] as number[];
    const hit = new Set<number>();
    folded.forEach((l, i) => { if (l.includes(q)) hit.add(i); });
    if (search) for (const [k, ids] of search.keys) if (k.includes(q)) for (const i of ids) hit.add(i);
    const score = (i: number) => (folded[i] === q ? 3 : folded[i].startsWith(q) ? 2 : folded[i].includes(q) ? 1 : 0);
    return [...hit].filter((i) => i < fg.nodes.length && !hidden?.has(i))
      .sort((a, b) => score(b) - score(a) || fg.nodes[b][4] - fg.nodes[a][4]);
  }, [query, folded, search, hidden, fg]);
  // a fresh Set after every re-ink makes GraphCanvas redraw without refitting
  const highlight = useMemo(() => {
    void paint;
    return new Set(matches);
  }, [matches, paint]);

  const selId = route.sel ?? null;
  const selIdx = selId !== null ? table.byId.get(selId) ?? null : null;
  const row = selIdx !== null ? table.rows[selIdx] : null;

  const select = (i: number | null, fly = false) => {
    if (i === null) {
      if (route.sel) navigate({ ...route, sel: undefined }, { replace: true });
      return;
    }
    const id = table.rows[i]?.[0];
    if (!id) return;
    navigate({ ...route, sel: id }, { replace: true });
    if (fly) ref.current?.focus(i, 3.5);
  };

  // Esc clears the selection
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if (e.key === "Escape" && route.sel) navigate({ ...route, sel: undefined }, { replace: true });
    };
    window.addEventListener("keydown", on);
    return () => window.removeEventListener("keydown", on);
  }, [route]);

  // a shared link with ?sel= flies to the entity once
  const initialSel = useRef(selIdx);
  useEffect(() => {
    const i = initialSel.current;
    if (i === null) return;
    // wait until GraphCanvas has measured itself (its ResizeObserver sets the canvas' CSS size)
    let t = 0;
    const fly = (n: number) => {
      const cv = root.current?.querySelector("canvas");
      if (cv && parseFloat(cv.style.width) > 0) t = window.setTimeout(() => ref.current?.focus(i, 3), 120);
      else if (n < 50) t = window.setTimeout(() => fly(n + 1), 80);
    };
    fly(0);
    return () => clearTimeout(t);
  }, []);

  // phones: the inspector bottom sheet only peeks while the studio is on screen
  useEffect(() => {
    const el = root.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver(([e]) => setAway(!e.isIntersecting), { threshold: 0.2 });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  const kindCounts = useMemo(() => {
    const c = fg.kinds.map(() => 0);
    for (const n of fg.nodes) c[n[3]]++;
    return c;
  }, [fg]);
  const kindOrder = useMemo(() => fg.kinds.map((_, i) => i).sort((a, b) => kindCounts[b] - kindCounts[a]), [fg, kindCounts]);
  const layerCounts = useMemo(() => {
    const c = fg.layers.map(() => 0);
    for (const e of fg.edges) c[e[2]]++;
    return c;
  }, [fg]);
  const reviewCount = useMemo(() => fg.edges.reduce((s, e) => s + e[4], 0), [fg]);
  const visN = fg.nodes.length - (hidden?.size ?? 0);
  // connections drawn (entity pairs) and the cited edge records they stand on (when the shard carries n)
  const vis = useMemo(() => {
    let e = 0, cited = 0;
    edges.forEach((x, i) => {
      if (hidden && (hidden.has(x.a) || hidden.has(x.b))) return;
      e++;
      cited += ns?.[i] ?? 0;
    });
    return { e, cited: ns ? cited : null };
  }, [edges, ns, hidden]);
  // the selected entity: its drawn connections and the cited edges behind them
  const selPairs = useMemo(() => {
    if (selIdx === null) return null;
    let c = 0, n = 0, anyN = false;
    for (const e of fg.edges) {
      if (e[0] !== selIdx && e[1] !== selIdx) continue;
      c++;
      const k = pairN(e);
      if (k !== undefined) { anyN = true; n += k; }
    }
    return { c, n: anyN ? n : null };
  }, [fg, selIdx]);
  const offCount = kindOff.size + layerOff.size;

  const toggleKind = (k: number, solo: boolean) => setKindOff((prev) => {
    if (solo) {
      const isSolo = prev.size === fg.kinds.length - 1 && !prev.has(k);
      return isSolo ? EMPTY : new Set(fg.kinds.map((_, j) => j).filter((j) => j !== k));
    }
    const n = new Set(prev);
    if (n.has(k)) n.delete(k);
    else n.add(k);
    return n.size >= fg.kinds.length ? prev : n; // never hide everything
  });
  const toggleLayer = (l: number) => setLayerOff((prev) => {
    const n = new Set(prev);
    if (n.has(l)) n.delete(l);
    else n.add(l);
    return n;
  });

  const state = useMemo<DrawerState | null>(
    () => (selId && selIdx !== null ? { type: "node", slug, id: selId } : null), [slug, selId, selIdx]);
  const first = row?.[6] ?? null;
  const header = row ? (
    <div className="ex-insp-actions">
      <a className="btn gilt" href={href({ view: "explore", slug, focus: row[0] })}>Open focus &amp; lineage</a>
      {first ? <a className="btn" href={href(readRoute(slug, first))}>Read first appearance</a> : null}
      <button className="btn" onClick={() => navigate({ ...route, tab: "3d", sel: row[0] }, { replace: true })}>Show in 3D</button>
      {selPairs ? (
        <p className="ex-insp-pairs">
          <b className="num">{fmt(selPairs.c)}</b> {selPairs.c === 1 ? "connection" : "connections"} drawn
          {selPairs.n ? <> · stand on <b className="num">{fmt(selPairs.n)}</b> cited {selPairs.n === 1 ? "edge" : "edges"}</> : null}
        </p>
      ) : null}
    </div>
  ) : null;
  const footer = row && pack.counts.karma_chains > 0 ? <EpicStudy pack={pack} id={row[0]} label={row[1]} table={table} /> : null;
  const stats = fg.stats as FullGraphStats;

  return (
    <div ref={root} className={`studio ex-studio${away ? " is-away" : ""}`}>
      <div className="studio-canvas">
        <GraphCanvas ref={ref} nodes={nodes} edges={edges} selected={selIdx} highlight={highlight} hidden={hidden}
          onSelect={(i) => select(i)} onHover={setHover} fitPadding={0.08}
          ariaLabel={`${pack.title.en} graph: ${fmt(visN)} entities, ${fmt(vis.e)} connections. Drag to pan, scroll or +/- to zoom, 0 to fit, click a node to inspect.`} />

        <div className="hud ex-hud-search">
          <label className="ex-search">
            <span className="ex-search-ico" aria-hidden>⌕</span>
            <input type="search" value={query} placeholder={`Search ${fmt(fg.nodes.length)} entities`} aria-label="Search entities in this pack"
              onFocus={() => { if (!search) loadSearch(slug).then(setSearch).catch(() => {}); }}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && matches.length) {
                  select(matches[0]);
                  ref.current?.focus(matches[0], 4);
                } else if (e.key === "Escape" && query) {
                  setQuery("");
                  e.stopPropagation();
                }
              }} />
            {query.trim().length >= 2 ? <span className="ex-search-n" aria-live="polite">{matches.length ? `${fmt(matches.length)} · ↵` : "none"}</span> : null}
          </label>
          <button className={`btn ex-filters-btn${filtersOpen ? " on" : ""}`} aria-expanded={filtersOpen} aria-controls="ex-hud-filters"
            onClick={() => setFiltersOpen(!filtersOpen)}>
            Filters{offCount ? <span className="ex-filters-n">{offCount}</span> : null}
          </button>
        </div>

        <div id="ex-hud-filters" className={`ex-hud-filters${filtersOpen ? " is-open" : ""}`}>
          <div className="hud ex-hud-kinds" role="group" aria-label="Filter entities by kind">
            <div className="ex-hud-hd">
              <span className="eyebrow">Kinds</span>
              {kindOff.size ? <button className="ex-hud-link" onClick={() => setKindOff(EMPTY)}>Show all</button>
                : <span className="ex-hud-hint">shift-click to solo</span>}
            </div>
            {kindOrder.map((k) => {
              const kind = fg.kinds[k];
              const on = !kindOff.has(k);
              const ic = iconFor(kind);
              return (
                <button key={kind} className={`ex-kpill${on ? " on" : ""}`} aria-pressed={on}
                  title={`${on ? "Hide" : "Show"} ${kind} · shift-click to show only ${kind}`}
                  onClick={(e) => toggleKind(k, e.shiftKey || e.altKey)}>
                  <span className="ex-kpill-ico">{ic ? <Icon name={ic} size={18} /> : <span style={{ color: kindVar(kind) }}>{kindGlyph(kind)}</span>}</span>
                  <span className="ex-kpill-k">{kind}</span>
                  <span className="ex-kpill-dot" style={{ background: kindVar(kind) }} aria-hidden />
                  <span className="ex-kpill-n">{fmt(kindCounts[k])}</span>
                </button>
              );
            })}
          </div>

          <div className="hud ex-hud-layers">
            <div className="ex-hud-row" role="group" aria-label="Edge layers">
              {fg.layers.map((key, l) => {
                const on = !layerOff.has(l);
                return (
                  <button key={key} className={`ex-lpill${on ? " on" : ""}`} aria-pressed={on} onClick={() => toggleLayer(l)}
                    title={`${on ? "Hide" : "Show"} ${layerLabel(key, pack.layers).toLowerCase()} connections`}>
                    <svg width="18" height="6" aria-hidden><line x1="0" y1="3" x2="18" y2="3" style={{ stroke: edgeVar(key) }} /></svg>
                    {layerLabel(key, pack.layers)}
                    <span className="ex-lpill-n">{fmt(layerCounts[l])}</span>
                  </button>
                );
              })}
              {reviewCount ? (
                <span className="ex-lpill note" title="Connections resting on low-confidence or implied edges are drawn dashed">
                  <svg width="18" height="6" aria-hidden><line x1="0" y1="3" x2="18" y2="3" className="dash" /></svg>
                  review <span className="ex-lpill-n">{fmt(reviewCount)}</span>
                </span>
              ) : null}
            </div>
            <div className="ex-hud-row">
              <span className="eyebrow ex-hud-lab">Colour</span>
              <div className="seg ex-hud-seg" role="group" aria-label="Colour nodes by">
                <button className={colorBy === "kind" ? "on" : ""} aria-pressed={colorBy === "kind"} onClick={() => setColorBy("kind")}>Kind</button>
                <button className={colorBy === "community" ? "on" : ""} aria-pressed={colorBy === "community"} onClick={() => setColorBy("community")}>Community</button>
              </div>
            </div>
          </div>
        </div>

        <div className="hud ex-hud-zoom" role="group" aria-label="Zoom">
          <button className="btn icon" onClick={() => ref.current?.zoomBy(1.5)} aria-label="Zoom in" title="Zoom in (+)">+</button>
          <button className="btn icon" onClick={() => ref.current?.zoomBy(1 / 1.5)} aria-label="Zoom out" title="Zoom out (−)">−</button>
          <button className="btn icon" onClick={() => ref.current?.fit()} aria-label="Fit the whole graph" title="Fit (0)">
            <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4" /></svg>
          </button>
        </div>

        <div className="ex-hud-count">
          <span aria-live="polite"><b className="num">{fmt(visN)}</b> entities · <b className="num">{fmt(vis.e)}</b> connections drawn
            {vis.cited ? <span className="ex-hud-cited"> · stand on <b className="num">{fmt(vis.cited)}</b> cited edges</span> : null}</span>
          {hover !== null ? (
            <span className="ex-hud-hover"><span className="dot" style={{ background: kindVar(fg.kinds[fg.nodes[hover][3]]) }} />
              {fg.labels[hover]} <i>{fg.kinds[fg.nodes[hover][3]]}</i></span>
          ) : null}
        </div>
      </div>

      <StudyInspector state={state} onClose={() => select(null)} header={header} footer={footer} label={`${pack.title.en} · study inspector`}
        empty={<StudioLegend pack={pack} fg={fg} stats={stats} kindCounts={kindCounts} layerCounts={layerCounts} reviewCount={reviewCount}
          colorBy={colorBy} onColor={() => setColorBy("community")} onPick={(i) => select(i, true)} />} />
    </div>
  );
}

// ---------------------------------------------------------------- empty inspector: legend, communities, how-to
function StudioLegend({ pack, fg, stats, kindCounts, layerCounts, reviewCount, colorBy, onColor, onPick }: {
  pack: PackIndexEntry; fg: FullGraph; stats: FullGraphStats; kindCounts: number[]; layerCounts: number[]; reviewCount: number;
  colorBy: "kind" | "community"; onColor: () => void; onPick: (i: number) => void;
}) {
  const coreIdx = (c: number, name: string) => {
    for (let i = 0; i < fg.nodes.length; i++) if (fg.nodes[i][2] === c && fg.labels[i] === name) return i;
    return fg.labels.indexOf(name);
  };
  const kinds = fg.kinds.map((k, i) => [k, kindCounts[i]] as const).sort((a, b) => b[1] - a[1]);
  // communities keep their index (= ink); tiny ones (< 5 members) are left to the canvas
  const ranked = fg.communities.map((c, ci) => ({ ...c, ci }));
  const big = ranked.filter((c) => c.size >= 5);
  const comms = (big.length >= 3 ? big : ranked).slice(0, 7);
  return (
    <div className="ex-legend">
      <div className="stack" style={{ gap: 8 }}>
        <div className="eyebrow">The whole Sacred Text, at once</div>
        <p className="ex-legend-lede">
          All {fmt(fg.nodes.length)} entities of {/^the /i.test(pack.title.en ?? "") ? pack.title.en!.replace(/^The /, "the ") : `the ${pack.title.en}`},
          placed once at compile time. Connections are drawn by
          layer; the strongest are inked darker. Select any node to read its provenance here.
        </p>
      </div>

      <section>
        <div className="eyebrow ex-legend-hd">Connections by layer</div>
        <ul className="ex-legend-list">
          {fg.layers.map((key, l) => (
            <li key={key}>
              <svg width="26" height="8" aria-hidden><line x1="0" y1="4" x2="26" y2="4" style={{ stroke: edgeVar(key) }} /></svg>
              <span>{layerLabel(key, pack.layers)}</span><span className="mono muted">{fmt(layerCounts[l])}</span>
            </li>
          ))}
          {reviewCount ? (
            <li><svg width="26" height="8" aria-hidden><line x1="0" y1="4" x2="26" y2="4" className="dash" /></svg>
              <span>Review-flagged (dashed)</span><span className="mono muted">{fmt(reviewCount)}</span></li>
          ) : null}
        </ul>
        <ConnectionsNote pack={pack} fg={fg} stats={stats} />
      </section>

      <section>
        <div className="eyebrow ex-legend-hd">Kinds</div>
        <ul className="ex-legend-kinds">
          {kinds.map(([k, n]) => (
            <li key={k}><span className="dot" style={{ background: kindVar(k) }} />{k}<span className="mono muted">{fmt(n)}</span></li>
          ))}
        </ul>
      </section>

      <section>
        <div className="ex-legend-hd row" style={{ justifyContent: "space-between" }}>
          <span className="eyebrow">Largest communities</span>
          {colorBy !== "community" ? <button className="ex-linkbtn" onClick={onColor}>Colour by community</button> : null}
        </div>
        <ol className="ex-legend-comms">
          {comms.map(({ ci, ...c }) => (
            <li key={ci}>
              <span className="ex-legend-sw" style={{ background: communityVar(ci) }} aria-hidden />
              <span className="ex-legend-size num">{fmt(c.size)}</span>
              <span className="ex-legend-core">
                {c.core.slice(0, 3).map((name, k) => {
                  const i = coreIdx(ci, name);
                  return (
                    <span key={name}>
                      {k ? <span className="muted"> · </span> : null}
                      {i >= 0 ? <button className="ex-legend-pick" onClick={() => onPick(i)} title={`Select ${name}`}>{name}</button> : name}
                    </span>
                  );
                })}
              </span>
            </li>
          ))}
        </ol>
      </section>

      <section>
        <div className="eyebrow ex-legend-hd">How to study</div>
        <ul className="ex-legend-how">
          <li><b>Click</b> a node to open its provenance; <span className="kbd">Esc</span> clears.</li>
          <li><b>Drag</b> to pan, <b>scroll</b> or <span className="kbd">+</span> <span className="kbd">−</span> to zoom, <span className="kbd">0</span> to fit.</li>
          <li><b>Search</b> rings every match in gold; <span className="kbd">↵</span> flies to the first.</li>
          <li><b>Kinds</b> toggle on click; shift-click shows one kind alone.</li>
          <li><b>Connections</b> are the entity pairs drawn here. <b>Cited edges</b> are the verse-cited records the
            header counts: one connection can stand on several of them, and a co-cited connection stands on the verses
            its two entities share.</li>
        </ul>
      </section>
    </div>
  );
}

// ---------------------------------------------------------------- mini graph (book view: where a book's cast sits)
export function MiniGraph({ slug, focus, height = 300, caption }: {
  slug: string; focus: [number, number][]; height?: number; caption?: string;
}) {
  const d = useLoad(`studio|${slug}`, () => Promise.all([loadFullGraph(slug), entityTable(slug)]));
  const fg = d.data?.[0];
  const table = d.data?.[1];
  const ref = useRef<GraphCanvasHandle>(null);
  const stage = useRef<HTMLDivElement>(null);
  const nodes = useMemo<GNode[]>(() => {
    if (!fg) return [];
    const rankOf = new Map<number, number>(focus.map(([i], k) => [i, 1000 - k]));
    return fg.nodes.map(([x, y, , kind, rank], i) => {
      const on = rankOf.has(i);
      // the rest of the pack is context only: grey, small, unlabelled
      return {
        x, y, label: on ? fg.labels[i] : "", rank: on ? rankOf.get(i)! : 0,
        r: on ? 2.6 + rank / 300 : 1.1, color: on ? kindVar(fg.kinds[kind]) : "var(--ex-ghost)",
      };
    });
  }, [fg, focus]);
  const edges = useMemo<GEdge[]>(() => {
    if (!fg) return [];
    const on = new Set(focus.map(([i]) => i));
    return fg.edges.filter((e) => on.has(e[0]) && on.has(e[1])).map(([a, b, l]) => ({ a, b, color: edgeVar(fg.layers[l]), alpha: 0.35 }));
  }, [fg, focus]);
  // once sized, zoom onto the cast: centre on the member nearest its centroid, scaled to its spread
  useEffect(() => {
    if (!fg || !focus.length) return;
    const pts = focus.map(([i]) => fg.nodes[i]).filter(Boolean);
    if (!pts.length) return;
    const cx = pts.reduce((s, n) => s + n[0], 0) / pts.length, cy = pts.reduce((s, n) => s + n[1], 0) / pts.length;
    let best = focus[0][0], bd = Infinity;
    for (const [i] of focus) {
      const n = fg.nodes[i];
      if (!n) continue;
      const dd = Math.hypot(n[0] - cx, n[1] - cy);
      if (dd < bd) { bd = dd; best = i; }
    }
    const xs = fg.nodes.map((n) => n[0]), ys = fg.nodes.map((n) => n[1]);
    const spread = (a: number[]) => Math.max(1, Math.max(...a) - Math.min(...a));
    const zoom = Math.max(1, Math.min(3.5, 0.75 * Math.min(spread(xs) / spread(pts.map((n) => n[0])), spread(ys) / spread(pts.map((n) => n[1])))));
    let t = 0;
    const go = (n: number) => {
      const cv = stage.current?.querySelector("canvas");
      if (cv && parseFloat(cv.style.width) > 0) t = window.setTimeout(() => ref.current?.focus(best, zoom), 150);
      else if (n < 50) t = window.setTimeout(() => go(n + 1), 80);
    };
    go(0);
    return () => clearTimeout(t);
  }, [fg, focus]);
  return (
    <figure className="ex-mini">
      <div className="ex-mini-stage obsidian" style={{ height }} ref={stage}>
        {fg && table ? (
          <GraphCanvas ref={ref} nodes={nodes} edges={edges} labelDensity={0.75} edgeAlpha={0.3} fitPadding={0.08}
            onSelect={(i) => { if (i !== null && table.rows[i]) navigate({ view: "explore", slug, sel: table.rows[i][0] }); }}
            ariaLabel="Where this book's most present entities sit in the whole pack graph. Click one to open it in the study graph." />
        ) : <div className="skeleton" style={{ position: "absolute", inset: 0 }} />}
      </div>
      {caption ? <figcaption>{caption}</figcaption> : null}
    </figure>
  );
}

// ---------------------------------------------------------------- connections vs. cited edges (data-driven)
function ConnectionsNote({ pack, fg, stats }: { pack: PackIndexEntry; fg: FullGraph; stats: FullGraphStats }) {
  const drawn = fg.edges.length;
  const pairs = stats.pairs ?? drawn;
  const withN = fg.edges.some((e) => pairN(e) !== undefined);
  const represented = stats.edges_represented ?? (withN ? fg.edges.reduce((s, e) => s + (pairN(e) ?? 0), 0) : null);
  return (
    <p className="ex-legend-note">
      <b className="num">{fmt(drawn)}</b> {pairs > drawn ? <>strongest of <b className="num">{fmt(pairs)}</b> </> : null}connections drawn
      {represented ? <> · they stand on <b className="num">{fmt(represented)}</b> cited edges between two entities</> : null}
      {stats.mention_edges ? <>{represented ? "; " : " · "}<b className="num">{fmt(stats.mention_edges)}</b> more cited edges tie a
        verse to a single entity{represented ? "" : " (co-cited connections join the entities those verses share)"}</> : null}.
      {" "}The header&rsquo;s <i>cited edges</i> (<span className="num">{fmt(pack.counts.edges)}</span>) counts every record.
    </p>
  );
}

// ---------------------------------------------------------------- epic inspector: karma chains & mechanics through an entity
/** entity kinds of the mechanics; their links (and the mechanic predicates) are listed with verse badges */
const MECH_KINDS = new Set(["curse", "boon", "vow", "conflict", "prophecy", "dilemma"]);
const GENERIC_CAUSAL = new Set(["CAUSES", "ENABLES", "PREVENTS", "MOTIVATES"]);
interface MechItem { t: number | string; dir: ">" | "<"; locus: string | null; rv: boolean }

function EpicStudy({ pack, id, label, table }: { pack: PackIndexEntry; id: string; label: string; table: EntityTable }) {
  const slug = pack.slug;
  const { openDrawer } = useUI();
  const d = useLoad(`epic-study|${slug}|${id}`, () =>
    Promise.all([loadChains(slug).catch(() => null), loadEgo(slug, id).catch(() => null)]));
  const through = useMemo(() => {
    const cs = d.data?.[0]?.chains ?? [];
    return cs.map((c) => ({
      c,
      w: 3 * c.steps.filter((s) => s.id === id).length + c.steps.filter((s) => s.cast.some((x) => x.id === id)).length
        + c.links.filter((l) => l.from === id || l.to === id).length,
    })).filter((x) => x.w > 0).sort((a, b) => b.w - a.w || b.c.length - a.c.length || a.c.id.localeCompare(b.c.id));
  }, [d.data, id]);
  const mech = useMemo(() => {
    const ego = d.data?.[1];
    const out: { p: string; items: MechItem[]; total: number }[] = [];
    if (!ego) return out;
    for (const [p, items] of Object.entries(ego.n)) {
      const keepP = MECHANIC_P.has(p) && !GENERIC_CAUSAL.has(p);
      const kept: MechItem[] = items.filter(([t]) => keepP || (typeof t === "number" && MECH_KINDS.has(table.rows[t]?.[2] ?? "")))
        .map(([t, dir, locus, rv]) => ({ t, dir, locus, rv: rv === 1 }));
      if (kept.length) out.push({ p, items: kept, total: keepP ? ego.total[p] ?? kept.length : kept.length });
    }
    return out.sort((a, b) => b.items.length - a.items.length || a.p.localeCompare(b.p));
  }, [d.data, table]);

  if (d.loading) return <div className="skeleton" style={{ height: 90 }} />;
  const SHOW = 6;
  return (
    <div className="ex-insp-epic">
      <section className="ex-insp-sec">
        <div className="ex-insp-sec-hd">
          <span className="eyebrow">Causal chains through {label}</span>
          {through.length ? <span className="mono muted">{fmt(through.length)}</span> : null}
        </div>
        {through.length ? (
          <ol className="ex-insp-chains">
            {through.slice(0, SHOW).map(({ c }) => (
              <li key={c.id}>
                <a href={href({ view: "explore", slug, tab: "chains", chain: c.id })} title={`Open ${c.id} in the Karma Chains tab`}>
                  <span className="ex-insp-chain-t">{c.title}</span>
                  <span className="ex-insp-chain-m mono">{c.id} · {fmt(c.links.length)} {c.links.length === 1 ? "link" : "links"} · {Math.round(c.explicit_ratio * 100)}% explicit</span>
                </a>
              </li>
            ))}
          </ol>
        ) : <p className="ex-insp-none">No karma chain passes through {label} yet.</p>}
        {through.length > SHOW ? (
          <a className="ex-linkbtn" href={href({ view: "explore", slug, tab: "chains", sel: id })}>All {fmt(through.length)} chains through {label} →</a>
        ) : null}
      </section>

      {mech.length ? (
        <section className="ex-insp-sec">
          <div className="ex-insp-sec-hd"><span className="eyebrow">Curses · boons · vows · conflicts</span></div>
          <ul className="ex-insp-mech">
            {mech.flatMap(({ p, items, total }) => [
              ...items.map((x, k) => {
                const r = typeof x.t === "number" ? table.rows[x.t] : null;
                const tid = r?.[0] ?? String(x.t);
                const ic = r && MECH_KINDS.has(r[2]) ? iconFor(r[2]) : null;
                return (
                  <li key={`${p}|${k}`} className={`ex-mech${x.rv ? " review" : ""}`}>
                    <button className="ex-mech-p" title="Open the edge provenance" onClick={() => openDrawer({
                      type: "edge", slug, s: x.dir === ">" ? id : tid, p, t: x.dir === ">" ? tid : id,
                    })}>{x.dir === ">" ? `${humanPred(p)} →` : `← ${humanPred(p)}`}</button>
                    <span className="ex-mech-t">
                      {ic ? <Icon name={ic} size={16} /> : null}
                      {r ? <EntityChip slug={slug} id={r[0]} label={r[1]} kind={r[2]} /> : <span className="mono">{tid}</span>}
                    </span>
                    {x.locus ? <a className="locus" href={href(readRoute(slug, x.locus))} title="Read this verse">{x.locus}</a> : null}
                    {x.rv ? <Pill kind="review">review</Pill> : null}
                  </li>
                );
              }),
              ...(total > items.length ? [<li key={`${p}|more`} className="ex-mech-more small muted">{humanPred(p)}: {items.length} of {fmt(total)} shown · open the focus page for all</li>] : []),
            ])}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
