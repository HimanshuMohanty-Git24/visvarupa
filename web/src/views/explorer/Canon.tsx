// Level 0 – the canon: six illustrated bookplates (copperplate art, gilt rule, ledger from the index), each opening
// its pack. Plates glide in with a stagger; the engraving drifts with the pointer (rAF, transform only) and a gilt
// sheen crosses the plate on hover. Reduced motion: everything is simply shown.
import { useEffect, useRef, type PointerEvent } from "react";
import { Art, PLATE } from "../../components/Asset";
import { loadIndex } from "../../lib/data";
import { fmt, PACK_ORDER } from "../../lib/format";
import { DrawRule, Reveal, reducedMotion } from "../../lib/motion";
import { href } from "../../lib/router";
import type { PackIndexEntry } from "../../lib/types";
import { ExBar, Failure, kb, pkStyle, roman, traditionLabel, useHighlight, useLoad } from "./common";

export default function Canon() {
  const idx = useLoad("index", loadIndex);
  const hl = useHighlight();
  const packs = idx.data
    ? [...idx.data.packs].sort((a, b) => order(a.slug) - order(b.slug))
    : [];
  const br = idx.data?.bridges;
  return (
    <div className="page ex ex-canonpage">
      <ExBar crumbs={[{ label: "Canon" }]} level="Canon" />
      <header className="ex-hero">
        <Reveal className="eyebrow">Explorer · the canon, shelved</Reveal>
        <Reveal delay={1}><h1 className="display-1">Six libraries, one cited graph</h1></Reveal>
        <Reveal delay={2}>
          <p className="lede">
            Each Sacred Text is compiled as its own pack, and every edge cites a verse. Choose a bookplate to descend:
            pack, book, entity, then the verse itself.
          </p>
        </Reveal>
      </header>
      {idx.error ? <Failure what="the site index" error={idx.error} /> : null}
      {idx.loading ? (
        <div className="ex-plates">{Array.from({ length: 6 }, (_, i) => <div key={i} className="skeleton ex-plate-skel" />)}</div>
      ) : null}
      {packs.length ? (
        <div className="ex-plates">
          {packs.map((p, i) => <Bookplate key={p.slug} p={p} n={i + 1} lit={hl.pack(p.id, p.corpora.map((c) => c.id))} />)}
        </div>
      ) : null}
      {br ? (
        <Reveal as="p" className="ex-colophon">
          <span className="num">{fmt(br.hubs)}</span> shared hubs ({fmt(br.hubs_multi_pack)} spanning two or more packs) and{" "}
          <span className="num">{fmt(br.textual_links)}</span> textual links bind the shelves together.{" "}
          <a className="gilt" href={href({ view: "map" })}>See them on the Viśvarūpa map →</a>
        </Reveal>
      ) : null}
    </div>
  );
}

const order = (slug: string) => {
  const i = PACK_ORDER.indexOf(slug);
  return i < 0 ? 99 : i;
};

function Bookplate({ p, n, lit }: { p: PackIndexEntry; n: number; lit: boolean }) {
  const art = useRef<HTMLDivElement>(null);
  const raf = useRef(0);
  useEffect(() => () => cancelAnimationFrame(raf.current), []);
  // hover parallax: the engraving drifts against the pointer (rAF-throttled, transform only, fine pointers only)
  const onMove = (e: PointerEvent<HTMLElement>) => {
    if (e.pointerType !== "mouse" || reducedMotion()) return;
    const r = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    cancelAnimationFrame(raf.current);
    raf.current = requestAnimationFrame(() => {
      if (art.current) art.current.style.transform = `translate3d(${(-x * 16).toFixed(1)}px, ${(-y * 12).toFixed(1)}px, 0) scale(1.075)`;
    });
  };
  const onLeave = () => {
    cancelAnimationFrame(raf.current);
    if (art.current) art.current.style.transform = "";
  };
  const plate = PLATE[p.slug];
  return (
    <Reveal as="a" delay={n} className={`ex-plate plate bookplate sheen${lit ? " hl" : ""}`} href={href({ view: "explore", slug: p.slug })}
      style={pkStyle(p.slug)} aria-label={`Open ${p.title.en ?? p.slug}`} onPointerMove={onMove} onPointerLeave={onLeave}>
      {plate ? (
        <div className="ex-plate-art" aria-hidden>
          <div className="ex-plate-art-in" ref={art}>
            <Art name={plate} sizes="(min-width: 1200px) 34vw, (min-width: 700px) 50vw, 100vw" />
          </div>
        </div>
      ) : null}
      <div className="ex-plate-top">
        <span className="eyebrow">{traditionLabel(p.tradition)}</span>
        <span className="ex-plate-no">No. {roman(n)}</span>
      </div>
      <div className="ex-plate-title">
        {p.title.sa ? <div className="deva ex-plate-deva" lang="sa">{p.title.sa}</div> : null}
        <DrawRule ornament className="ex-plate-rule" />
        <h2 className="display-3 ex-plate-en">{p.title.en ?? p.slug}</h2>
        {p.title.iast ? <div className="iast ex-plate-iast">{p.title.iast}</div> : null}
      </div>
      <p className="ex-plate-thesis">{p.thesis}</p>
      <dl className="ex-plate-ledger">
        <div><dt>Entities</dt><dd className="num">{fmt(p.counts.entities)}</dd></div>
        <div><dt title="Every verse-cited edge record">Cited edges</dt><dd className="num">{fmt(p.counts.edges)}</dd></div>
        {p.counts.cited_verses ? <div><dt>Cited verses</dt><dd className="num">{fmt(p.counts.cited_verses)}</dd></div> : null}
        {p.counts.karma_chains ? <div><dt>Chains</dt><dd className="num">{fmt(p.counts.karma_chains)}</dd></div> : null}
      </dl>
      <div className="ex-plate-foot">
        <span className="mono">{p.corpora.map((c) => c.id).join(" · ")} · {kb(p.first_load_gz)} first load</span>
        <span className="ex-plate-open">Open the pack <span aria-hidden>→</span></span>
      </div>
    </Reveal>
  );
}
