// #/about – the maker's colophon: who built Viśvarūpa and why, a note of gratitude, moments along the path (personal
// photographs, optimised by pipeline/scripts/process_assets.py → public/assets/about/), the live Sacred Text graphs
// that led here, and the scholarly colophon. Links live in lib/siteMeta.ts; corpus numbers come from index.json.
import { useCallback, useEffect, useRef, useState } from "react";
import { ASSET_DIMS } from "../lib/assets.gen";
import { loadIndex } from "../lib/data";
import { fmt } from "../lib/format";
import { DrawRule, Reveal } from "../lib/motion";
import { href } from "../lib/router";
import { CREATOR, LINEAGE } from "../lib/siteMeta";
import type { SiteIndex } from "../lib/types";
import "./about.css";

const BASE = `${import.meta.env.BASE_URL}assets/about/`;

interface Photo {
  key: string;
  alt: string;
  /** object-position: keeps faces (and the temple spire behind the portrait) inside every crop */
  pos: string;
  wide?: boolean;
}
const PORTRAIT: Photo = { key: "portrait-main", alt: "Himanshu Mohanty before the temple spires, smiling, in a blue shirt", pos: "55% 0%" };
const GRATITUDE: Photo = { key: "pilgrimage-shivalinga", alt: "Hands folded in prayer before a Śivaliṅga lit with oil lamps", pos: "62% 30%" };
const PATH: Photo[] = [
  { key: "pilgrimage-saffron", alt: "In a saffron shawl, hands folded, inside a temple hall", pos: "50% 12%" },
  { key: "pilgrimage-hanuman", alt: "Standing before a towering statue of Hanumān", pos: "50% 0%" },
  { key: "pilgrimage-ghat", alt: "Hands folded beside a temple tank, a temple spire behind", pos: "60% 18%" },
  { key: "pilgrimage-tilak", alt: "A selfie with a saffron Oṃ tilak on the forehead, a temple in the distance", pos: "42% 35%", wide: true },
  { key: "pilgrimage-nandi", alt: "Thumbs up beside a statue of Nandī", pos: "50% 55%" },
];
/** every photo on the page, in lightbox order */
const ALL: Photo[] = [PORTRAIT, GRATITUDE, ...PATH];

const dims = (key: string) => ASSET_DIMS[`about/${key}`] ?? [1200, 1200];

function Img({ p, sizes, eager = false }: { p: Photo; sizes: string; eager?: boolean }) {
  const [w, h] = dims(p.key);
  return (
    <img src={`${BASE}${p.key}.webp`} srcSet={`${BASE}${p.key}-600.webp 600w, ${BASE}${p.key}.webp ${w}w`} sizes={sizes}
      width={w} height={h} alt={p.alt} style={{ objectPosition: p.pos }} decoding="async"
      loading={eager ? "eager" : "lazy"} {...(eager ? { fetchPriority: "high" as const } : {})} />
  );
}

/** Bookplate frame: antique-gold hairline, corner ticks; optional click-to-enlarge. */
function Frame({ p, className = "", sizes, eager, onOpen }: { p: Photo; className?: string; sizes: string; eager?: boolean; onOpen?: () => void }) {
  const inner = (
    <>
      <span className="ab-tick tl" aria-hidden /><span className="ab-tick tr" aria-hidden />
      <span className="ab-tick bl" aria-hidden /><span className="ab-tick br" aria-hidden />
      <span className="ab-photo"><Img p={p} sizes={sizes} eager={eager} /></span>
    </>
  );
  return onOpen ? (
    <button type="button" className={`ab-frame ab-open ${className}`} onClick={onOpen} aria-label={`Enlarge photograph: ${p.alt}`}>{inner}</button>
  ) : <figure className={`ab-frame ${className}`}>{inner}</figure>;
}

export default function AboutPage() {
  const [open, setOpen] = useState<number | null>(null);
  const [idx, setIdx] = useState<SiteIndex | null>(null);
  useEffect(() => { loadIndex().then(setIdx).catch(() => {}); }, []);
  const texts = idx?.packs.length;
  const verses = idx?.packs.reduce((s, p) => s + (p.counts.spine_verses ?? 0), 0);
  const show = (key: string) => setOpen(ALL.findIndex((x) => x.key === key));

  return (
    <div className="page about">
      {/* 1 · the maker */}
      <section className="ab-hero">
        <div className="ab-hero-txt">
          <div className="eyebrow">About · the maker</div>
          <h1 className="ab-name">{CREATOR.name}</h1>
          <p className="ab-role">{CREATOR.role} · Builder</p>
          <p className="ab-bio">
            I’m a software engineer working with a Data &amp; AI team, and above everything else, I simply love to build.
            Spirituality has always been a quiet, steady compass in my life—and Viśvarūpa is where those two worlds meet:
            using modern engineering and agentic systems to make India’s classical sacred texts navigable, interconnected,
            and grounded in their original verses.
          </p>
          <div className="ab-cta">
            <a className="btn gilt ab-primary" href={CREATOR.website} target="_blank" rel="noopener noreferrer">
              Visit {CREATOR.websiteLabel} <span aria-hidden>↗</span>
            </a>
            <a className="ab-pill" href={href({ view: "observatory" })}>Explore the 3D Cosmos <span aria-hidden>→</span></a>
            <a className="ab-pill" href={href({ view: "renaissance" })}>Contribute a scripture <span aria-hidden>→</span></a>
          </div>
        </div>
        <Frame p={PORTRAIT} className="ab-portrait" sizes="(max-width: 900px) 92vw, 520px" eager onOpen={() => show(PORTRAIT.key)} />
      </section>

      <DrawRule ornament className="ab-rule" />

      {/* 2 · a note of gratitude */}
      <Reveal as="section" className="ab-grat">
        <div className="ab-grat-txt">
          <div className="eyebrow">A note of gratitude · <span className="deva" lang="sa">समर्पण</span></div>
          <blockquote className="ab-quote">
            <p>
              I don’t claim to be the greatest of sādhaks—far from it. I simply try to remain open and build whatever
              Bhairav Baba chooses to channel through me. Every project, every line of code, and every verse connected here
              exists out of deep gratitude to that Brahman, that Ek Oṅkār—that singular oneness from which all creativity
              flows. All I hope to do is make the best and most honest use of what is given.
            </p>
          </blockquote>
          <p className="ab-sign">{CREATOR.name}</p>
        </div>
        <Frame p={GRATITUDE} className="ab-grat-img" sizes="(max-width: 900px) 92vw, 440px" onOpen={() => show(GRATITUDE.key)} />
      </Reveal>

      {/* 3 · moments along the path */}
      <Reveal as="section" className="ab-path" aria-labelledby="ab-path-h">
        <header className="ab-sec-hd">
          <div className="eyebrow">Pilgrimage</div>
          <h2 className="display-2" id="ab-path-h">Moments along the path</h2>
        </header>
        <div className="ab-gallery">
          {PATH.map((p) => (
            <Frame key={p.key} p={p} className={`ab-cell${p.wide ? " wide" : ""}`}
              sizes={p.wide ? "(max-width: 700px) 92vw, 820px" : "(max-width: 700px) 46vw, 420px"} onOpen={() => show(p.key)} />
          ))}
        </div>
      </Reveal>

      {/* 4 · the journey to Viśvarūpa */}
      <Reveal as="section" className="ab-lineage" aria-labelledby="ab-lineage-h">
        <header className="ab-sec-hd">
          <div className="eyebrow">Lineage · one graph at a time</div>
          <h2 className="display-2" id="ab-lineage-h">The journey to Viśvarūpa</h2>
          <p className="ab-sec-sub">Each Sacred Text began as its own live graph. Viśvarūpa joins them into one canon.</p>
        </header>
        <ol className="ab-cards">
          {LINEAGE.map((pj, i) => (
            <li key={pj.name} className={`ab-card${pj.current ? " current" : ""}`}>
              <span className="ab-card-n" aria-hidden>{String(i + 1).padStart(2, "0")}</span>
              <h3 className="ab-card-name">{pj.name}</h3>
              <p className="ab-card-blurb">
                {pj.current && texts && verses ? `${countWord(texts)} Sacred Texts · ${fmt(verses)} verses. ` : null}
                {pj.blurb}
              </p>
              {pj.url ? (
                <a className="ab-card-link" href={pj.url} target="_blank" rel="noopener noreferrer">{pj.host} <span aria-hidden>↗</span></a>
              ) : pj.current ? (
                <a className="ab-card-link" href={href({ view: "map" })}>You are here <span aria-hidden>→</span></a>
              ) : <span className="ab-card-link muted">Open-source workbench</span>}
            </li>
          ))}
        </ol>
      </Reveal>

      {/* 5 · colophon */}
      <Reveal as="section" className="ab-colophon" aria-labelledby="ab-colophon-h">
        <header className="ab-sec-hd">
          <div className="eyebrow">Colophon</div>
          <h2 className="display-3" id="ab-colophon-h">Editions, translations &amp; licences</h2>
        </header>
        <dl className="ab-ledger">
          <div><dt>Mahābhārata</dt><dd>BORI Critical Edition as the verse spine, cited by address · Brodbeck &amp; Black concordance
            (MIT) · K. M. Ganguli’s and M. N. Dutt’s English (public domain)</dd></div>
          <div><dt>Rāmāyaṇa</dt><dd>RSVP southern vulgate via IIT Kanpur, cited by address · Baroda Critical Edition via the Digital
            Corpus of Sanskrit (CC BY 4.0, shown in full) · M. N. Dutt’s English (public domain)</dd></div>
          <div><dt>Bhagavad Gītā</dt><dd>Sanskrit from the gita/gita corpus (Unlicense)</dd></div>
          <div><dt>Upaniṣads</dt><dd>upanishads.org.in and Sanskrit Wikisource (CC BY-SA 4.0)</dd></div>
          <div><dt>Vedas</dt><dd>GRETIL saṃhitā e-texts and Sanskrit Wikisource, cited by address · the Anukramaṇī indexes of ṛṣi,
            devatā and chandas</dd></div>
          <div><dt>Kashmir Śaivism</dt><dd>GRETIL and raw Sanskrit e-texts of the Trika works, cited by address</dd></div>
          <div className="ab-lic"><dt>Licences</dt><dd>Code MIT · Graph data CC BY 4.0 · every source keeps its own licence, recorded
            in its pack's manifest</dd></div>
        </dl>
      </Reveal>

      {open !== null ? <Lightbox photos={ALL} at={open} setAt={setOpen} /> : null}
    </div>
  );
}

const WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve"];
const countWord = (n: number) => WORDS[n] ?? fmt(n);

/** Full-screen viewer: ← → to move, Esc or a click on the backdrop to close; focus returns to where it was. */
function Lightbox({ photos, at, setAt }: { photos: Photo[]; at: number; setAt: (i: number | null) => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  const n = photos.length;
  const p = photos[at];
  const [w, h] = dims(p.key);
  const go = useCallback((d: number) => setAt((at + d + n) % n), [at, n, setAt]);
  useEffect(() => {
    const back = document.activeElement as HTMLElement | null;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeRef.current?.focus();
    return () => { document.body.style.overflow = overflow; back?.focus?.(); };
  }, []);
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if (e.key === "Escape") setAt(null);
      else if (e.key === "ArrowRight") go(1);
      else if (e.key === "ArrowLeft") go(-1);
    };
    window.addEventListener("keydown", on);
    return () => window.removeEventListener("keydown", on);
  }, [go, setAt]);
  return (
    <div className="ab-lb" role="dialog" aria-modal="true" aria-label="Photograph viewer" onClick={() => setAt(null)}>
      <figure className="ab-lb-fig" onClick={(e) => e.stopPropagation()}>
        <img src={`${BASE}${p.key}.webp`} width={w} height={h} alt={p.alt} />
        <figcaption><span>{p.alt}</span><span className="mono">{at + 1} / {n}</span></figcaption>
      </figure>
      <button type="button" className="ab-lb-btn prev" onClick={(e) => { e.stopPropagation(); go(-1); }} aria-label="Previous photograph">←</button>
      <button type="button" className="ab-lb-btn next" onClick={(e) => { e.stopPropagation(); go(1); }} aria-label="Next photograph">→</button>
      <button type="button" ref={closeRef} className="ab-lb-btn close" onClick={(e) => { e.stopPropagation(); setAt(null); }} aria-label="Close viewer">✕</button>
    </div>
  );
}
