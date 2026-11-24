// "The Six Sacred Texts": a 3 × 2 gallery of illustrated bookplates (1 column on phones). Each plate: the
// copperplate art, the title in English, Devanāgarī and IAST, the thesis and the live counts – all from
// index.json – and a link into that Sacred Text in the Explorer.
import type { CSSProperties } from "react";
import { Art, PLATE } from "../../components/Asset";
import { fmt, PACK_ORDER, packColor } from "../../lib/format";
import { Reveal } from "../../lib/motion";
import { href } from "../../lib/router";
import type { PackIndexEntry, SiteIndex } from "../../lib/types";
import { spellCap } from "./words";

/** id="sacred-texts" is the hero's "Explore the Six Sacred Texts" scroll target */
export default function Gallery({ idx }: { idx: SiteIndex | null }) {
  const packs = idx
    ? [...PACK_ORDER.map((s) => idx.packs.find((p) => p.slug === s)), ...idx.packs.filter((p) => !PACK_ORDER.includes(p.slug))]
      .filter((p): p is PackIndexEntry => !!p)
    : [];
  return (
    <section className="sg" id="sacred-texts" aria-labelledby="sg-title">
      <header className="hm-head">
        <Reveal className="eyebrow">The library</Reveal>
        <Reveal as="h2" id="sg-title" className="display-2" delay={1}>
          {idx ? `The ${spellCap(idx.packs.length)} Sacred Texts` : "The Sacred Texts"}
        </Reveal>
        <Reveal as="p" className="lede" delay={2}>
          Each Sacred Text is its own self-contained graph, read in its own order and cited verse by verse. Open one to walk
          its books, read its verses and trace who acts, speaks and teaches where.
        </Reveal>
      </header>
      <ul className="sg-grid">
        {packs.length
          ? packs.map((p, i) => <Plate key={p.slug} p={p} i={i} />)
          : Array.from({ length: 6 }, (_, i) => <li key={i} className="sg-card sg-card-sk"><span className="skeleton" /></li>)}
      </ul>
    </section>
  );
}

function Plate({ p, i }: { p: PackIndexEntry; i: number }) {
  const c = p.counts;
  const figs: [number | undefined, string][] = [[c.spine_verses, "verses"], [c.entities, "entities"], [c.edges, "connections"]];
  return (
    <Reveal as="li" className="sg-item" delay={1 + (i % 3)} style={{ "--pk": packColor(p.slug) } as CSSProperties}>
      <a className="sg-card" href={href({ view: "explore", slug: p.slug })} aria-label={`${p.title.en}: open in the Explorer`}>
        <span className="sg-art" aria-hidden>
          {PLATE[p.slug] ? <Art name={PLATE[p.slug]} alt="" sizes="(max-width: 700px) 92vw, (max-width: 1100px) 46vw, 560px" /> : null}
        </span>
        <span className="sg-body">
          <span className="sg-rule" aria-hidden />
          {p.title.sa ? <span className="sg-deva" lang="sa">{p.title.sa}</span> : null}
          <span className="sg-title">{p.title.en}</span>
          {p.title.iast ? <span className="sg-iast" lang="sa-Latn">{p.title.iast}</span> : null}
          <span className="sg-thesis">{p.thesis}</span>
          <span className="sg-counts">
            {figs.filter(([n]) => n !== undefined).map(([n, l]) => (
              <span key={l} className="sg-count"><b className="num">{fmt(n)}</b> {l}</span>
            ))}
          </span>
          <span className="sg-go">Explore <span aria-hidden>→</span></span>
        </span>
      </a>
    </Reveal>
  );
}
