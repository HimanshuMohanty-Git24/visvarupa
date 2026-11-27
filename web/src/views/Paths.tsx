// The Sūtra Path finder (/paths?from=<id or name>&to=<id or name>): six degrees of Indian philosophy. Two
// diacritic-insensitive inputs over every entity and cross-text hub, five curated presets, and the shortest
// hub-penalised, verse-cited path between them, computed in the browser by the same engine as the MCP server's
// find_sutra_path, revealed hop by hop. Fly it in the 3D Cosmos, copy its link, save it as a bookplate card.
import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { ShareActions } from "../components/ShareCard";
import { packAccent, type PathCard } from "../lib/bookplateCard";
import { loadCanon, type Canon, type PathResult } from "../lib/canon";
import { fmt } from "../lib/format";
import { PATH_PRESETS } from "../lib/presets";
import { canonicalUrl, href, navigate, type Route } from "../lib/router";
import { cap } from "./paths/bridge";
import { Chain, slugOfNode, textOfNode } from "./paths/Chain";
import { NodeInput, type Chosen } from "./paths/NodeInput";
import "./paths/paths.css";

type Traced = { res: PathResult; err?: undefined } | { res?: undefined; err: { message: string; hints: string[] } } | null;

function labelOf(canon: Canon, q: string): Chosen {
  const g = canon.entIx.get(q);
  if (g !== undefined) return { id: q, label: canon.ents[g][1] };
  const h = canon.hubIx.get(q);
  if (h !== undefined) return { id: q, label: canon.hubs[h].label };
  return { id: q, label: q };
}

export default function Paths({ route }: { route: Extract<Route, { view: "paths" }> }) {
  const [canon, setCanon] = useState<Canon | null>(null);
  const [loadErr, setLoadErr] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    loadCanon().then((c) => live && setCanon(c)).catch((e: unknown) => live && setLoadErr(e instanceof Error ? e.message : String(e)));
    return () => { live = false; };
  }, []);
  const fromQ = route.from, toQ = route.to;
  const [from, setFrom] = useState<Chosen | null>(null);
  const [to, setTo] = useState<Chosen | null>(null);
  useEffect(() => {
    if (!canon) return;
    setFrom(fromQ ? labelOf(canon, fromQ) : null);
    setTo(toQ ? labelOf(canon, toQ) : null);
  }, [canon, fromQ, toQ]);

  const traced = useMemo<Traced>(() => {
    if (!canon || !fromQ || !toQ) return null;
    try {
      return { res: canon.findPath(fromQ, toQ) };
    } catch (e) {
      const err = e as Error & { hints?: string[] };
      return { err: { message: err.message, hints: err.hints ?? [] } };
    }
  }, [canon, fromQ, toQ]);
  // a name resolved to a node: the URL carries ids from now on (stable, shareable)
  useEffect(() => {
    const r = traced?.res;
    if (r && r.hops.length && (r.from.id !== fromQ || r.to.id !== toQ)) {
      navigate({ view: "paths", from: r.from.id, to: r.to.id }, { replace: true });
    }
  }, [traced, fromQ, toQ]);

  const go = (a: string | undefined, b: string | undefined) => navigate({ view: "paths", from: a, to: b }, { replace: true });
  const res = traced?.res && traced.res.hops.length ? traced.res : null;

  return (
    <div className="page sp">
      <header className="sp-hero">
        <span className="eyebrow">Sūtra Path · the thread between any two</span>
        <h1 className="display-1">Six degrees of Indian philosophy</h1>
        <p className="sp-lede">
          Pick any two figures, places or concepts in the nine Sacred Texts. Viśvarūpa draws the shortest thread (sūtra) between them
          through shared hubs, verse parallels, doctrinal resonances and the ties inside each text, and every hop stands on the verse
          it cites.
        </p>
      </header>

      <section className="sp-form plate" aria-label="Choose the two ends">
        <div className="sp-ends">
          <NodeInput canon={canon} value={from} label="From" placeholder="From any figure, concept, or place…"
            onChoose={(c) => { setFrom(c); if (c) go(c.id, to?.id ?? toQ); }} autoFocus={!fromQ} />
          <button type="button" className="btn icon sp-swap" title="Swap the two ends" aria-label="Swap the two ends"
            onClick={() => go(toQ ?? to?.id, fromQ ?? from?.id)} disabled={!fromQ && !toQ}>⇄</button>
          <NodeInput canon={canon} value={to} label="To" placeholder="To any figure, concept, or place…"
            onChoose={(c) => { setTo(c); if (c) go(from?.id ?? fromQ, c.id); }} />
        </div>
        <div className="sp-presets" role="group" aria-label="Curated Sūtra Paths">
          <span className="sp-presets-k">Try</span>
          {PATH_PRESETS.map((p) => {
            const on = p.from === fromQ && p.to === toQ;
            return (
              <a key={p.id} className={`sp-preset${on ? " on" : ""}`} href={href({ view: "paths", from: p.from, to: p.to })}
                title={p.blurb} aria-current={on ? "true" : undefined}>{p.label}</a>
            );
          })}
        </div>
      </section>

      {loadErr ? <div className="empty">Could not load the canon index ({loadErr}).</div> : null}
      {!canon && !loadErr ? (
        <div className="sp-loading" aria-busy="true">
          <div className="skeleton" style={{ height: 22, width: "42%" }} />
          {[0, 1, 2, 3].map((i) => <div key={i} className="skeleton" style={{ height: 64, width: `${88 - i * 9}%` }} />)}
        </div>
      ) : null}

      {canon && !fromQ && !toQ ? (
        <p className="sp-hint muted">Choose two ends above, or start from one of the curated paths.</p>
      ) : null}

      {traced?.err ? (
        <div className="sp-note plate" role="status">
          <p>{traced.err.message}</p>
          {traced.err.hints.length ? <p className="small muted">{traced.err.hints.slice(0, 6).join(" · ")}</p> : null}
        </div>
      ) : null}
      {traced?.res && !traced.res.hops.length ? (
        <div className="sp-note plate" role="status">
          <p>{traced.res.note ?? "No verse-cited path joins these two in the compiled graph."}</p>
        </div>
      ) : null}

      {canon && res ? <Result key={`${res.from.id}|${res.to.id}`} canon={canon} res={res} /> : null}
    </div>
  );
}

function Result({ canon, res }: { canon: Canon; res: PathResult }) {
  const texts = res.texts ?? [];
  const accentOf = (slug: string | null) => (slug ? packAccent(slug) : undefined);
  const spec = (): PathCard => {
    const fs = slugOfNode(canon, res.from);
    return {
      type: "path",
      packTitle: texts.length > 1 ? `${texts.length} Sacred Texts` : texts[0] ?? "Viśvarūpa",
      from: { label: cap(res.from.label), text: textOfNode(canon, res.from), slug: fs ?? undefined, accent: res.from.type === "hub" ? "#e3c584" : accentOf(fs) },
      to: { label: cap(res.to.label), text: textOfNode(canon, res.to) },
      hops: res.hops.map((h, i) => {
        const n = res.nodes[i + 1];
        const sl = slugOfNode(canon, n);
        return {
          label: n.type === "verse" ? n.label : cap(n.label), text: textOfNode(canon, n), slug: sl ?? undefined,
          accent: n.type === "hub" ? "#e3c584" : accentOf(sl), bridge: h.bridge, locus: h.locus, review: h.review,
        };
      }),
      texts,
    };
  };
  const ids = { view: "paths" as const, from: res.from.id, to: res.to.id };
  const cross = res.hops.filter((h) => h.cross_text).length;
  return (
    <section className="sp-result" aria-label="The traced path">
      <header className="sp-res-hd">
        <div className="stack" style={{ gap: 8 }}>
          <span className="eyebrow">The thread</span>
          <h2 className="display-2 sp-res-title">{cap(res.from.label)} <span className="sp-arr">→</span> {cap(res.to.label)}</h2>
          <div className="sp-meta">
            <span><b className="num">{fmt(res.hops.length)}</b> {res.hops.length === 1 ? "hop" : "hops"}</span>
            <span><b className="num">{fmt(cross)}</b> across texts</span>
            <span><b className="num">{res.ms}</b> ms in your browser</span>
          </div>
          {texts.length ? (
            <div className="sp-texts" aria-label="Sacred Texts on the path">
              {texts.map((t) => {
                const p = canon.packs.find((x) => x.title === t);
                return <span key={t} className="sp-text" style={{ "--tc": p ? `var(--pk-${p.slug})` : "var(--gilt)" } as CSSProperties}><i />{t}</span>;
              })}
            </div>
          ) : null}
        </div>
        <div className="sp-actions">
          <a className="btn solid" href={href({ view: "observatory", path: `${res.from.id}|${res.to.id}` })}>Fly This Path in 3D →</a>
          <ShareActions what="path" spec={spec} url={canonicalUrl(ids)} saveLabel="Save Path Card" copyLabel="Copy Path Link" />
        </div>
      </header>
      <Chain canon={canon} res={res} animate />
      <p className="sp-foot small muted">
        Shortest path by a hub-penalised Dijkstra over the compiled, verse-cited graph: specific ties are preferred over passing
        through the most famous names. Dashed hops are a curator&rsquo;s reading (review). Every locus opens its verse in the Reader.
      </p>
    </section>
  );
}
