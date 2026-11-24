// Karma Chain Tracer page (#/chains/<slug>[/<chain>]) – the editorial banner + hero over the same lens the
// Mahābhārata / Rāmāyaṇa study workspace embeds as its "Karma Chains" tab (views/chains/ChainsLens.tsx).
// Not in the top nav any more; reachable by link (pack ledgers, ⌘K, Scholar, Open Renaissance).
import { useMemo } from "react";
import { fmt, packColor } from "../lib/format";
import { href, navigate, type Route } from "../lib/router";
import { ChainsTracer } from "./chains/ChainsLens";
import { EPICS, epicOf, pct, statsOf, useChainData } from "./chains/model";
import { EditorialBanner } from "./compare/Banner";
import "./chains.css";

export default function Chains({ route }: { route: Route }) {
  const r: Extract<Route, { view: "chains" }> = route.view === "chains" ? route : { view: "chains" };
  const slug = epicOf(r.slug ?? "") ? (r.slug as string) : "mahabharata";
  const epic = epicOf(slug)!;
  const { chains } = useChainData(slug);
  const stats = useMemo(() => (chains ? statsOf(chains) : null), [chains]);

  return (
    <div className="page kc">
      <nav className="kc-crumbs small" aria-label="Breadcrumb">
        <a href={href({ view: "explore" })}>Sacred Texts</a>
        <span aria-hidden>/</span>
        <a href={href({ view: "explore", slug })}>{epic.label}</a>
        <span aria-hidden>/</span>
        <span aria-current="page">Karma Chains</span>
      </nav>
      <EditorialBanner
        art="banner-karma-chains" className="kc-banner"
        alt="Copperplate engraving: a dharma wheel releasing golden threads that knot and branch across a starry field."
        eyebrow={<>Karma Chain Tracer · {epic.label}</>}
        title={<>Every boon is a debt<br />that comes <i>due</i></>}
      />
      <header className="kc-hero">
        <div className="stack" style={{ gap: 16 }}>
          <p className="lede kc-lede">
            Follow a curse, a boon or a vow from the deed that earned it to the field where it is paid. Each hop is a
            graph edge with its verse address and a verbatim Sanskrit quote; dashed hops are implied causation, still in review.
            Step through a chain and its thread ignites, hop by hop, up to the verse you are reading.
          </p>
          <a className="kc-ws-link small" href={href({ view: "explore", slug, tab: "chains", chain: r.chain })}>
            Study these chains beside the {epic.label} graph, in its Sacred Text workspace <span aria-hidden>→</span>
          </a>
        </div>
        <div className="kc-hero-side">
          <div className="seg" role="group" aria-label="Sacred Text">
            {EPICS.map((e) => (
              <button key={e.slug} className={e.slug === slug ? "on" : ""} aria-pressed={e.slug === slug}
                onClick={() => navigate({ view: "chains", slug: e.slug })}>
                <span className="dot" style={{ background: packColor(e.slug), marginRight: 7 }} />{e.label}
              </button>
            ))}
          </div>
          {stats ? (
            <dl className="kc-stats">
              <div><dt>chains</dt><dd className="num">{fmt(stats.chains)}</dd></div>
              <div><dt>mechanics</dt><dd className="num">{fmt(stats.mech)}</dd></div>
              <div><dt>explicit hops</dt><dd className="num">{pct(stats.ratio)}</dd></div>
            </dl>
          ) : null}
        </div>
      </header>

      <ChainsTracer variant="page" slug={slug} chain={r.chain}
        onChain={(id) => navigate({ view: "chains", slug, chain: id })} />
    </div>
  );
}
