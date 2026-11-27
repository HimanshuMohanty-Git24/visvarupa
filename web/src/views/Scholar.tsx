// Scholar – bring-your-own-key GraphRAG. Retrieval runs in this browser over the static shards (search keys → ego
// neighbourhoods → shared hubs → karma chains); only the question and a ≤7k-character subgraph go, with the user's
// key, straight from this browser to Groq or OpenRouter. Nothing is proxied, logged or stored server-side.
import { Fragment, useCallback, useEffect, useRef, useState, useSyncExternalStore, type FormEvent, type ReactNode } from "react";
import { EntityChip, Loading, LocusBadge, Pill } from "../components/Bits";
import { entityTable, loadChains, loadEgo, loadHubs, loadSearch, packs, readRoute, type EntityTable } from "../lib/data";
import { fold, fmt, humanPred, layerOf } from "../lib/format";
import { href, navigate } from "../lib/router";
import { useUI } from "../lib/store";
import type { Hub, PackIndexEntry } from "../lib/types";
import { useIndex } from "../lib/useIndex";
import { sacredTexts } from "./home/words";
import "./scholar.css";

// ── providers & local settings ──────────────────────────────────────────────────────────────────────────────
type Provider = "groq" | "openrouter";
const PROVIDERS: Record<Provider, { label: string; endpoint: string; model: string; keyStore: string; modelStore: string; keysUrl: string }> = {
  groq: {
    // Groq shut down llama-3.3-70b-versatile and llama-3.1-8b-instant on 16 August 2026 (console.groq.com/docs/
    // deprecations) and recommends openai/gpt-oss-120b in their place
    label: "Groq", endpoint: "https://api.groq.com/openai/v1/chat/completions", model: "openai/gpt-oss-120b",
    keyStore: "vr-groq-key", modelStore: "vr-groq-model", keysUrl: "https://console.groq.com/keys",
  },
  openrouter: {
    label: "OpenRouter", endpoint: "https://openrouter.ai/api/v1/chat/completions", model: "meta-llama/llama-3.3-70b-instruct",
    keyStore: "vr-openrouter-key", modelStore: "vr-openrouter-model", keysUrl: "https://openrouter.ai/keys",
  },
};
const PROVIDER_STORE = "vr-scholar-provider";

function lsGet(k: string): string {
  try { return localStorage.getItem(k) ?? ""; } catch { return ""; }
}
function lsSet(k: string, v: string): void {
  try { if (v) localStorage.setItem(k, v); else localStorage.removeItem(k); } catch { /* private mode */ }
}

// ── session conversation (memory only – survives closing the panel, not a reload) ─────────────────────────────
interface Hit { slug: string; pack: string; packTitle: string; id: string; label: string; kind: string; degree: number; score: number }
interface Grounding {
  entities: Hit[];
  lines: string[];
  loci: string[];
  hubs: { id: string; label: string }[];
  chains: { slug: string; id: string; title: string }[];
  chars: number;
}
type Phase = "index" | "retrieve" | "ask" | "done" | "empty" | "error";
interface Turn {
  id: number; q: string; phase: Phase; provider: Provider; model: string; answer?: string; error?: string; grounding?: Grounding; ms?: number;
  /** the configured model was retired and this answer came from another one */
  note?: string;
}

const session = { turns: [] as Turn[], seq: 0, listeners: new Set<() => void>(), inflight: null as AbortController | null };
function setTurns(fn: (t: Turn[]) => Turn[]): void {
  session.turns = fn(session.turns);
  session.listeners.forEach((l) => l());
}
const patchTurn = (id: number, p: Partial<Turn>) => setTurns((ts) => ts.map((t) => (t.id === id ? { ...t, ...p } : t)));
const subscribe = (l: () => void) => { session.listeners.add(l); return () => { session.listeners.delete(l); }; };
const useTurns = () => useSyncExternalStore(subscribe, () => session.turns);
const isBusy = (t: Turn) => t.phase === "index" || t.phase === "retrieve" || t.phase === "ask";

// ── retrieval ───────────────────────────────────────────────────────────────────────────────────────────────
const LOCUS_SRC = String.raw`\b[a-z][a-z-]*:[a-z0-9]+(?:\.[a-z0-9]+)+\b`;
const CAP = 7000;
const TOP_K = 8;
const PER_PACK = 4;

/** fold() plus punctuation → spaces and English possessives dropped */
const norm = (s: string) => fold(s.replace(/['’]s\b/gi, "").replace(/[-–—/,.;:!?()[\]"“”‘’]/g, " ")).replace(/\s+/g, " ").trim();
const STOP = new Set([
  "the", "and", "for", "who", "why", "how", "what", "was", "were", "did", "does", "his", "her", "him", "she", "they", "them",
  "with", "from", "that", "this", "which", "when", "where", "into", "about", "after", "before", "there", "their", "then",
  "than", "also", "are", "has", "had", "have", "not", "but", "all", "any", "can", "one", "two", "its", "our", "your", "you",
  "between", "across", "other", "such", "each", "many", "most", "more", "some", "whom", "whose", "tell", "explain",
  "describe", "compare", "text", "texts", "story", "book", "verse", "verses", "graph", "role", "mean", "means", "meaning",
  "does", "doing", "done", "way", "ways", "led", "lead", "leads", "cause", "caused", "causes", "because",
].map((w) => fold(w)));
const PACK_CUES: [string, RegExp][] = [
  ["mbh", /\bmahabharat|\bmbh\b/], ["ram", /\bramayan|\bvalmik/], ["gita", /\bgita\b|\bbhagavad/],
  ["upan", /\bupanisad/], ["veda", /\bveda|\brgved|\batharva|\byajur/], ["trika", /\btrika|\bkasmir|\bsaivism|\bsaiva\b/],
  ["ashta", /\bastavakr/], ["devi", /\bdevi ?mahatm|\bdurga ?saptasat|\bcandi\b|\bsaptasat/], ["yoga", /\byoga ?sutr|\bpatanjal/],
];

interface PackIdx { pack: PackIndexEntry; table: EntityTable; keys: [string, number[]][] }
let indexP: Promise<PackIdx[]> | null = null;
function retrievalIndex(): Promise<PackIdx[]> {
  if (!indexP) {
    indexP = packs().then((ps) => Promise.all(ps.map(async (pack) => {
      const [s, table] = await Promise.all([loadSearch(pack.slug), entityTable(pack.slug)]);
      const keys: [string, number[]][] = [];
      const seen = new Set<string>();
      for (const [k, idxs] of s.keys) {
        const f = norm(k);
        if (f.length < 3 || STOP.has(f) || /^\d/.test(f) || seen.has(f)) continue;
        seen.add(f);
        keys.push([f, idxs]);
      }
      return { pack, table, keys };
    })));
    indexP.catch(() => { indexP = null; });
  }
  return indexP;
}

function matchEntities(q: string, index: PackIdx[]): Hit[] {
  const f = norm(q);
  const toks = f.split(" ").filter(Boolean);
  const hay = ` ${toks.join(" ")} `;
  const hay2 = ` ${toks.map((t) => (t.length > 4 && t.endsWith("s") ? t.slice(0, -1) : t)).join(" ")} `;
  const boost = new Set(PACK_CUES.filter(([, re]) => re.test(f)).map(([id]) => id));
  const best = new Map<string, Hit>();
  for (const P of index) {
    for (const [k, idxs] of P.keys) {
      const kk = ` ${k} `;
      if (!hay.includes(kk) && !hay2.includes(kk)) continue;
      const words = k.split(" ").length;
      for (const i of idxs) {
        const row = P.table.rows[i];
        if (!row || row[2] === "verse") continue;
        const [id, label, kind, , degree] = row;
        const score = k.length * (1 + 0.35 * (words - 1)) + 1.6 * Math.log2(1 + degree)
          + (boost.has(P.pack.id) ? 8 : 0) + (norm(label) === k ? 2 : 0);
        const prev = best.get(id);
        if (!prev || prev.score < score) {
          best.set(id, { slug: P.pack.slug, pack: P.pack.id, packTitle: P.pack.title.en ?? P.pack.slug, id, label, kind, degree, score });
        }
      }
    }
  }
  const sorted = [...best.values()].sort((a, b) => b.score - a.score || a.id.localeCompare(b.id));
  const perPack: Record<string, number> = {};
  const out: Hit[] = [];
  for (const h of sorted) {
    if ((perPack[h.pack] ?? 0) >= PER_PACK) continue;
    perPack[h.pack] = (perPack[h.pack] ?? 0) + 1;
    out.push(h);
    if (out.length >= TOP_K) break;
  }
  return out;
}

async function retrieve(q: string, fallback: Hit[] | undefined, onPhase: (p: Phase) => void): Promise<Grounding> {
  onPhase("index");
  const index = await retrievalIndex();
  onPhase("retrieve");
  const byPack = new Map(index.map((P) => [P.pack.id, P]));
  let hits = matchEntities(q, index);
  if (!hits.length && fallback?.length) hits = fallback; // follow-up questions ("and why?") reuse the previous subgraph
  const qf = ` ${norm(q)} `;
  const labelOf = (id: string) => {
    const P = byPack.get(id.split(":")[0]);
    return P ? P.table.label(id) : id;
  };

  // 1 · ego neighbourhoods (causal / semantic predicates before structural ones)
  const egoBlocks = await Promise.all(hits.map(async (h) => {
    const P = byPack.get(h.pack)!;
    const ego = await loadEgo(h.slug, h.id).catch(() => null);
    const head = `■ ${h.label} (${h.id}) · ${h.packTitle} ${h.kind} · ${fmt(h.degree)} links`;
    if (!ego) return { head, lines: [] as string[] };
    const preds = Object.keys(ego.n).sort((a, b) => (ego.total[b] ?? 0) - (ego.total[a] ?? 0) || a.localeCompare(b));
    const lineOf = (p: string, [t, dir, locus, review]: (typeof ego.n)[string][number]) => {
      const pl = humanPred(p);
      const cite = locus ? ` [${locus}]` : "";
      const rv = review ? " (review)" : "";
      if (typeof t === "string") return dir === ">" ? `${h.label} —${pl}→ [${t}]${rv}` : `[${t}] —${pl}→ ${h.label}${rv}`;
      const other = P.table.rows[t]?.[1] ?? String(t);
      return dir === ">" ? `${h.label} —${pl}→ ${other}${cite}${rv}` : `${other} —${pl}→ ${h.label}${cite}${rv}`;
    };
    // causal / semantic neighbours first, then structural; round-robin across predicates within each layer so one
    // prolific predicate cannot crowd out the rest
    const roundRobin = (ps: string[]) => {
      const queues = ps.map((p) => ego.n[p].map((nb) => lineOf(p, nb)));
      const out: string[] = [];
      for (let i = 0; queues.some((qq) => i < qq.length); i++) for (const qq of queues) if (i < qq.length) out.push(qq[i]);
      return out;
    };
    const lines = [
      ...roundRobin(preds.filter((p) => layerOf(p) !== "structural")),
      ...roundRobin(preds.filter((p) => layerOf(p) === "structural")),
    ];
    return { head, lines };
  }));

  // 2 · shared hubs (links across Sacred Texts) containing a retrieved entity or named in the question
  const hitIds = new Set(hits.map((h) => h.id));
  let hubs: Hub[] = [];
  try {
    hubs = (await loadHubs()).filter((hb) => hb.members.some((m) => hitIds.has(m.id)) || qf.includes(` ${norm(hb.label)} `)).slice(0, 8);
  } catch { /* bridges optional */ }
  const hubLines = hubs.map((hb) => `✺ Shared hub ${hb.label} (${hb.id}): ` + hb.members.map((m) => {
    const P = byPack.get(m.pack);
    return `${P?.pack.title.en ?? m.pack} – ${labelOf(m.id)}${m.locus ? ` [${m.locus}]` : ""}`;
  }).join("; "));

  // 3 · karma chains whose steps (or casts) include a retrieved entity
  const chainBlocks: { slug: string; id: string; title: string; lines: string[] }[] = [];
  const epicHits = hits.filter((h) => (byPack.get(h.pack)?.pack.counts.karma_chains ?? 0) > 0);
  for (const slug of [...new Set(epicHits.map((h) => h.slug))]) {
    const ids = new Set(epicHits.filter((h) => h.slug === slug).map((h) => h.id));
    const data = await loadChains(slug).catch(() => null);
    if (!data) continue;
    const ranked = data.chains
      .map((c) => ({ c, n: c.steps.filter((s) => ids.has(s.id) || s.cast.some((x) => ids.has(x.id))).length }))
      .filter((x) => x.n > 0)
      .sort((a, b) => b.n - a.n || b.c.length - a.c.length || a.c.id.localeCompare(b.c.id))
      .slice(0, 2);
    const packTitle = epicHits.find((h) => h.slug === slug)?.packTitle ?? slug;
    for (const { c } of ranked) {
      const lab = new Map(c.steps.map((s) => [s.id, s.label]));
      chainBlocks.push({
        slug, id: c.id, title: c.title,
        lines: [`⟿ Karma chain ${packTitle} ${c.id} (${c.length} hops, ${Math.round(c.explicit_ratio * 100)}% explicit):`,
          ...c.links.map((l) => `  ${lab.get(l.from) ?? l.from} —${humanPred(l.p)}→ ${lab.get(l.to) ?? l.to} [${l.locus}] (${l.causal ?? "unmarked"}${l.status === "review" ? ", review" : ""})${l.quote && l.quote.length <= 80 ? ` “${l.quote}”` : ""}`)],
      });
    }
  }
  chainBlocks.splice(3);

  // 4 · budget: headers → first five lines each → chains → hubs → the rest, round-robin; ≤ CAP characters
  let used = 0;
  const fits = (s: string) => used + s.length + 1 <= CAP;
  const take = (s: string) => { used += s.length + 1; };
  const sel = egoBlocks.map((b) => ({ ...b, on: false, n: 0 }));
  for (const b of sel) if (fits(b.head)) { take(b.head); b.on = true; }
  for (const b of sel) while (b.on && b.n < Math.min(5, b.lines.length) && fits(b.lines[b.n])) take(b.lines[b.n++]);
  const chainSel = chainBlocks.filter((cb) => { const s = cb.lines.join("\n"); if (!fits(s)) return false; take(s); return true; });
  const hubSel = hubLines.filter((l) => { if (!fits(l)) return false; take(l); return true; });
  for (let progress = true; progress;) {
    progress = false;
    for (const b of sel) if (b.on && b.n < b.lines.length && fits(b.lines[b.n])) { take(b.lines[b.n++]); progress = true; }
  }
  const lines: string[] = [];
  for (const b of sel) if (b.on) lines.push(b.head, ...b.lines.slice(0, b.n));
  for (const cb of chainSel) lines.push(...cb.lines);
  lines.push(...hubSel);
  const text = lines.join("\n");
  return {
    entities: hits, lines, chars: text.length,
    loci: [...new Set(text.match(new RegExp(LOCUS_SRC, "g")) ?? [])],
    hubs: hubs.filter((hb) => hubSel.some((l) => l.includes(`(${hb.id})`))).map((hb) => ({ id: hb.id, label: hb.label })),
    chains: chainSel.map(({ slug, id, title }) => ({ slug, id, title })),
  };
}

// ── the model call ──────────────────────────────────────────────────────────────────────────────────────────
const SYSTEM = [
  "You are Viśvarūpa Scholar, a careful research assistant for a verse-cited knowledge graph of classical Indian texts",
  "(Mahābhārata, Vālmīki Rāmāyaṇa, Bhagavad Gītā, principal Upaniṣads, Vedic Saṃhitās, Kashmir Śaivism).",
  "Answer ONLY from the subgraph supplied in the user message; do not use outside knowledge.",
  "Every factual sentence must cite one or more verse addresses in square brackets exactly as they appear in the subgraph, e.g. [mbh:1.94.88].",
  "Never invent, alter or extrapolate a verse address, name or event.",
  "Edges marked (review) or (implied) are low-confidence: say so when you rely on them.",
  "If the subgraph does not contain the answer, say plainly that the graph does not (yet) answer it, and name what it does contain.",
  "Be concise: at most about 220 words, plain prose or a few short bullet points, no headings.",
].join(" ");

class ScholarError extends Error {}
/** the provider no longer serves this model (retired, renamed, or not on this key's tier) */
class ModelGone extends ScholarError {}

/** current chat models, best first: what the Scholar falls back to when a provider retires the configured one */
const FALLBACK: Record<Provider, string[]> = {
  groq: ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"],
  openrouter: ["meta-llama/llama-3.3-70b-instruct", "openai/gpt-oss-120b"],
};
const MODELS_URL: Record<Provider, string> = {
  groq: "https://api.groq.com/openai/v1/models",
  openrouter: "https://openrouter.ai/api/v1/models",
};
const NOT_CHAT = /whisper|tts|orpheus|guard|safeguard|embed|distil|playai/i;

/** the chat models this key can use right now (OpenAI-compatible GET /models); null when the list is unavailable */
async function listModels(provider: Provider, key: string, signal?: AbortSignal): Promise<string[] | null> {
  try {
    const res = await fetch(MODELS_URL[provider], { headers: { Authorization: `Bearer ${key}` }, signal });
    if (!res.ok) return null;
    const j = (await res.json()) as { data?: { id?: string; active?: boolean }[] };
    return (j.data ?? []).filter((m) => m.id && m.active !== false && !NOT_CHAT.test(m.id)).map((m) => m.id!).sort();
  } catch {
    return null;
  }
}
/** the best current model this key can use, other than the one that failed */
const nextModel = (provider: Provider, failed: string, avail: string[]): string | null =>
  FALLBACK[provider].find((m) => m !== failed && avail.includes(m)) ?? avail.find((m) => m !== failed) ?? null;

async function callModel(provider: Provider, key: string, model: string, question: string, g: Grounding, signal: AbortSignal): Promise<string> {
  const P = PROVIDERS[provider];
  const headers: Record<string, string> = { "Content-Type": "application/json", Authorization: `Bearer ${key}` };
  if (provider === "openrouter") {
    headers["HTTP-Referer"] = location.origin;
    headers["X-Title"] = "Visvarupa"; // header values must be ISO-8859-1: "Viśvarūpa" would make fetch() throw
  }
  const user = `Question: ${question}\n\nSubgraph retrieved from the Viśvarūpa graph (${g.lines.length} lines). ` +
    `"A —predicate→ B [address]" is an edge grounded in that verse; ■ heads an entity's neighbourhood; ` +
    `✺ is a hub joining the same figure or concept across Sacred Texts; ⟿ is a karma chain (cause → effect).\n\n${g.lines.join("\n")}`;
  let res: Response;
  try {
    res = await fetch(P.endpoint, {
      method: "POST", headers, signal,
      body: JSON.stringify({ model, temperature: 0.2, messages: [{ role: "system", content: SYSTEM }, { role: "user", content: user }] }),
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw new ScholarError("Stopped before the answer arrived.");
    throw new ScholarError(`Could not reach ${P.label}. Check your connection, VPN or content blocker, then ask again.`);
  }
  if (!res.ok) {
    let detail = "";
    try {
      const j = (await res.json()) as { error?: { message?: string } | string; message?: string };
      detail = (typeof j.error === "string" ? j.error : j.error?.message) ?? j.message ?? "";
    } catch { /* not JSON */ }
    const tail = detail ? ` (${detail.slice(0, 220)})` : "";
    if (res.status === 401 || res.status === 403) {
      throw new ScholarError(`${P.label} rejected this key (${res.status}). Check it was copied in full, or create a new one.${tail}`);
    }
    if (res.status === 429) {
      const ra = res.headers.get("retry-after");
      throw new ScholarError(`Rate limit reached (429). Free tiers allow only a few requests per minute${ra ? ` – retry in about ${ra}s` : " – wait a moment"} and ask again.${tail}`);
    }
    if (res.status === 402) throw new ScholarError(`${P.label} reports insufficient credit (402). Pick a free model (on OpenRouter, ids ending “:free”).${tail}`);
    if (res.status === 404 || (res.status === 400 && /model/i.test(detail))) {
      throw new ModelGone(`${P.label} does not recognise the model “${model}”. Check the model id in the settings.${tail}`);
    }
    throw new ScholarError(`${P.label} returned an error (${res.status}).${tail}`);
  }
  const j = (await res.json()) as { choices?: { message?: { content?: string } }[] };
  const text = j.choices?.[0]?.message?.content?.replace(/<think>[\s\S]*?<\/think>/g, "").trim();
  if (!text) throw new ScholarError(`${P.label} returned an empty answer. Try again, or another model.`);
  return text;
}

async function ask(question: string, provider: Provider, key: string, model: string,
  onModel?: (provider: Provider, model: string) => void): Promise<void> {
  const id = ++session.seq;
  const fallback = [...session.turns].reverse().find((t) => t.grounding?.entities.length)?.grounding?.entities;
  setTurns((ts) => [...ts, { id, q: question, phase: "index", provider, model }]);
  const ctl = new AbortController();
  session.inflight?.abort();
  session.inflight = ctl;
  const t0 = performance.now();
  try {
    const g = await retrieve(question, fallback, (phase) => patchTurn(id, { phase }));
    if (ctl.signal.aborted) throw new ScholarError("Stopped.");
    if (!g.entities.length) {
      patchTurn(id, { phase: "empty", grounding: g });
      return;
    }
    patchTurn(id, { phase: "ask", grounding: g });
    let answer: string;
    try {
      answer = await callModel(provider, key, model, question, g, ctl.signal);
    } catch (e) {
      if (!(e instanceof ModelGone)) throw e;
      // the provider retired this model: ask once more with the best one this key can use, and keep it
      const avail = await listModels(provider, key, ctl.signal);
      const next = avail ? nextModel(provider, model, avail) : null;
      if (!next) throw e;
      const label = PROVIDERS[provider].label;
      patchTurn(id, { model: next, note: `${label} no longer serves “${model}”, so this answer used “${next}”, now your model.` });
      onModel?.(provider, next);
      answer = await callModel(provider, key, next, question, g, ctl.signal);
    }
    patchTurn(id, { phase: "done", answer, ms: performance.now() - t0 });
  } catch (e) {
    patchTurn(id, { phase: "error", error: e instanceof ScholarError ? e.message : `Retrieval failed: ${String(e)}` });
  } finally {
    if (session.inflight === ctl) session.inflight = null;
  }
}

// ── answer rendering: every verse address becomes a reader link (lib/data readRoute) ─────────────────────────
/** corpus id → pack slug, from the site index (loaded once; a badge renders as plain text until it arrives) */
let corpusSlugs: Map<string, string> | null = null;
const corpusSlugsP = packs().then((ps) => {
  corpusSlugs = new Map(ps.flatMap((p) => p.corpora.map((c) => [c.id, p.slug] as const)));
  return corpusSlugs;
}).catch(() => null);
function useCorpusSlugs(): Map<string, string> | null {
  const [m, setM] = useState(corpusSlugs);
  useEffect(() => {
    if (!m) void corpusSlugsP.then((x) => setM(x));
  }, [m]);
  return m;
}
function VerseLink({ locus, slugs, unverified }: { locus: string; slugs: Map<string, string> | null; unverified?: boolean }) {
  const slug = slugs?.get(locus.split(":")[0]);
  const title = unverified ? "Not among the retrieved verse addresses – verify before citing. Opens the reader." : "Read this verse";
  if (!slug) return <LocusBadge locus={locus} />;
  return <a className={`locus${unverified ? " sc-unverified-l" : ""}`} href={href(readRoute(slug, locus))} title={title}>{locus}</a>;
}
/** "[mbh:1.2.3; mbh:1.2.4]" → " mbh:1.2.3; mbh:1.2.4" – brackets that hold only addresses are dropped */
function unbracket(s: string): string {
  const loc = new RegExp(LOCUS_SRC, "g");
  return s.replace(/\[([^\]\n]{3,300})\]/g, (m, inner: string) =>
    inner.replace(loc, "").replace(/[\s,;&]|\band\b/g, "") === "" ? ` ${inner.trim()}` : m);
}

function Inline({ text, known }: { text: string; known: Set<string> }) {
  const slugs = useCorpusSlugs();
  const re = new RegExp(`(${LOCUS_SRC})|\\*\\*([^*]+)\\*\\*`, "g");
  const out: ReactNode[] = [];
  let last = 0, k = 0;
  for (let m = re.exec(text); m; m = re.exec(text)) {
    if (m.index > last) out.push(text.slice(last, m.index));
    if (m[1]) {
      out.push(known.has(m[1])
        ? <VerseLink key={k++} locus={m[1]} slugs={slugs} />
        : <span key={k++} className="sc-unverified" title="Not among the retrieved verse addresses – verify before citing"><VerseLink locus={m[1]} slugs={slugs} unverified /></span>);
    } else out.push(<strong key={k++}>{m[2]}</strong>);
    last = re.lastIndex;
  }
  out.push(text.slice(last));
  return <>{out}</>;
}

const BULLET = /^\s*(?:[-*•]|\d+[.)])\s+/;
function AnswerText({ text, known }: { text: string; known: Set<string> }) {
  const blocks = unbracket(text.replace(/\r/g, "")).split(/\n{2,}/).map((b) => b.trim()).filter(Boolean);
  return (
    <div className="sc-answer">
      {blocks.map((b, i) => {
        // group consecutive bullet / prose lines inside a block
        const runs: { list: boolean; lines: string[] }[] = [];
        for (const raw of b.split("\n")) {
          const line = raw.replace(/^#{1,4}\s+/, "");
          const list = BULLET.test(line);
          const cur = runs[runs.length - 1];
          if (cur && cur.list === list) cur.lines.push(line);
          else runs.push({ list, lines: [line] });
        }
        return (
          <Fragment key={i}>
            {runs.map((r, j) => r.list ? (
              <ul key={j}>{r.lines.map((l, x) => <li key={x}><Inline text={l.replace(BULLET, "")} known={known} /></li>)}</ul>
            ) : (
              <p key={j}>{r.lines.map((l, x) => <Fragment key={x}>{x ? <br /> : null}<Inline text={l} known={known} /></Fragment>)}</p>
            ))}
          </Fragment>
        );
      })}
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════════════════════════════════
const SUGGESTIONS = [
  "What set Kaikeyī's boons in motion, and what did they cost Daśaratha?",
  "Which curses and vows surround Bhīṣma's birth?",
  "How is ātman described across the Gītā, the Upaniṣads and the Vedas?",
  "Who cursed Rāvaṇa, and why?",
];

export default function Scholar() {
  const { setScholarOpen, setHighlight, drawer, paletteOpen } = useUI();
  const turns = useTurns();
  const nTexts = useIndex()?.packs.length;
  const [provider, setProviderState] = useState<Provider>(() => (lsGet(PROVIDER_STORE) === "openrouter" ? "openrouter" : "groq"));
  const [keys, setKeys] = useState<Record<Provider, string>>(() => ({ groq: lsGet(PROVIDERS.groq.keyStore), openrouter: lsGet(PROVIDERS.openrouter.keyStore) }));
  const [models, setModels] = useState<Record<Provider, string>>(() => ({
    groq: lsGet(PROVIDERS.groq.modelStore) || PROVIDERS.groq.model,
    openrouter: lsGet(PROVIDERS.openrouter.modelStore) || PROVIDERS.openrouter.model,
  }));
  const [draftKey, setDraftKey] = useState("");
  const [showSettings, setShowSettings] = useState(() => !lsGet(PROVIDERS[lsGet(PROVIDER_STORE) === "openrouter" ? "openrouter" : "groq"].keyStore));
  const [q, setQ] = useState("");
  const [flash, setFlash] = useState<string | null>(null);
  const P = PROVIDERS[provider];
  const key = keys[provider];
  const model = models[provider].trim() || P.model;
  const busy = turns.some(isBusy);

  const bodyRef = useRef<HTMLDivElement>(null);
  const askRef = useRef<HTMLTextAreaElement>(null);
  const keyRef = useRef<HTMLInputElement>(null);

  const setProvider = (p: Provider) => { setProviderState(p); lsSet(PROVIDER_STORE, p); setDraftKey(""); if (!keys[p]) setShowSettings(true); };
  const saveKey = (e: FormEvent) => {
    e.preventDefault();
    const k = draftKey.trim();
    if (!k) return;
    lsSet(P.keyStore, k);
    setKeys((ks) => ({ ...ks, [provider]: k }));
    setDraftKey("");
    setShowSettings(false);
    setTimeout(() => askRef.current?.focus(), 0);
  };
  const clearKey = () => {
    lsSet(P.keyStore, "");
    setKeys((ks) => ({ ...ks, [provider]: "" }));
    setShowSettings(true);
    setTimeout(() => keyRef.current?.focus(), 0);
  };
  const setModel = (v: string) => {
    setModels((m) => ({ ...m, [provider]: v }));
    lsSet(P.modelStore, v.trim() && v.trim() !== P.model ? v.trim() : "");
  };
  /** a retired model was replaced while answering: keep the replacement (stored only when it is not the default) */
  const switchModel = useCallback((p: Provider, m: string) => {
    setModels((ms) => ({ ...ms, [p]: m }));
    lsSet(PROVIDERS[p].modelStore, m !== PROVIDERS[p].model ? m : "");
  }, []);
  // the model field suggests the chat models this key can use (fetched when the settings open)
  const [avail, setAvail] = useState<Partial<Record<Provider, string[]>>>({});
  useEffect(() => {
    if (!showSettings || !key || avail[provider]) return;
    let live = true;
    void listModels(provider, key).then((l) => { if (live && l?.length) setAvail((a) => ({ ...a, [provider]: l })); });
    return () => { live = false; };
  }, [showSettings, key, provider, avail]);

  const submit = useCallback((text?: string) => {
    const question = (text ?? q).trim();
    if (!question || !key || busy) return;
    setQ("");
    void ask(question, provider, key, model, switchModel);
  }, [q, key, busy, provider, model, switchModel]);

  // focus on open; Esc closes the panel unless the drawer / palette has it
  useEffect(() => {
    (key ? askRef.current : keyRef.current)?.focus();
  }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !drawer && !paletteOpen) setScholarOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawer, paletteOpen, setScholarOpen]);

  // keep the newest exchange in view
  const lastPhase = turns[turns.length - 1]?.phase;
  useEffect(() => {
    const el = bodyRef.current;
    if (el && turns.length) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [turns.length, lastPhase]);

  useEffect(() => {
    if (!flash) return;
    const t = setTimeout(() => setFlash(null), 2600);
    return () => clearTimeout(t);
  }, [flash]);

  const highlight = (g: Grounding) => {
    setHighlight(g.entities.map((h) => h.id));
    setFlash(`Highlighted ${g.entities.length} entities in the explorer`);
    const top = g.entities[0];
    if (top) navigate({ view: "explore", slug: top.slug });
  };

  return (
    <aside className="sc-panel" aria-label="Scholar – ask the graph">
      <header className="sc-hd">
        <div className="stack" style={{ gap: 4 }}>
          <span className="eyebrow">Scholar · GraphRAG · bring your own key</span>
          <h2 className="display-3">Ask the {sacredTexts(nTexts)}</h2>
        </div>
        <div className="row" style={{ gap: 6 }}>
          {turns.length ? <button className="btn" onClick={() => setTurns(() => [])} disabled={busy} title="Clear this session's conversation">Clear</button> : null}
          <button className="btn icon" onClick={() => setScholarOpen(false)} aria-label="Close Scholar">✕</button>
        </div>
      </header>

      <div className="sc-body" ref={bodyRef}>
        <details className="sc-settings" open={showSettings} onToggle={(e) => setShowSettings(e.currentTarget.open)}>
          <summary>
            <span className="eyebrow">Key &amp; model</span>
            <span className="small muted">{P.label} · {key ? <>key ••••{key.slice(-4)}</> : "no key"} · <span className="mono">{model}</span></span>
          </summary>
          <div className="sc-settings-bd">
            <div className="seg" role="group" aria-label="Provider">
              {(Object.keys(PROVIDERS) as Provider[]).map((p) => (
                <button key={p} className={p === provider ? "on" : ""} aria-pressed={p === provider} onClick={() => setProvider(p)}>
                  {PROVIDERS[p].label}{keys[p] ? " ✓" : ""}
                </button>
              ))}
            </div>
            {key ? (
              <div className="sc-keyrow">
                <span className="small">Key saved in this browser <span className="mono muted">••••{key.slice(-4)}</span></span>
                <button className="btn" onClick={clearKey}>Clear key</button>
              </div>
            ) : (
              <form className="sc-keyrow" onSubmit={saveKey}>
                <label className="sr-only" htmlFor="sc-key">{P.label} API key</label>
                <input id="sc-key" ref={keyRef} className="field" type="password" autoComplete="off" spellCheck={false}
                  placeholder={`${P.label} API key`} value={draftKey} onChange={(e) => setDraftKey(e.target.value)} />
                <button className="btn gilt" type="submit" disabled={!draftKey.trim()}>Save</button>
              </form>
            )}
            <label className="stack" style={{ gap: 6 }}>
              <span className="eyebrow">Model</span>
              <span className="sc-keyrow">
                <input className="field mono" value={models[provider]} spellCheck={false} onChange={(e) => setModel(e.target.value)}
                  list={avail[provider]?.length ? `sc-models-${provider}` : undefined} />
                {avail[provider]?.length ? (
                  <datalist id={`sc-models-${provider}`}>{avail[provider]!.map((m) => <option key={m} value={m} />)}</datalist>
                ) : null}
                {models[provider].trim() !== P.model ? <button className="btn" type="button" onClick={() => setModel(P.model)}>Default</button> : null}
              </span>
            </label>
            <p className="sc-privacy">
              Your key is stored only in this browser’s localStorage and is sent only from this browser to {P.label}.
              Nothing is proxied, logged or stored on a Viśvarūpa server. Retrieval runs locally; only your question and a
              compact, verse-cited subgraph (≤ {fmt(CAP)} characters) leave the page.
            </p>
          </div>
        </details>

        {!key ? (
          <div className="sc-empty plate bookplate">
            <span className="eyebrow">Ask across {nTexts ? `all ${sacredTexts(nTexts)}` : "the Sacred Texts"}</span>
            <p className="serif">Add your free Groq / OpenRouter key to ask cross-corpus questions.</p>
            <p className="small muted">
              Create one at <a href="https://console.groq.com/keys" target="_blank" rel="noopener noreferrer">console.groq.com/keys</a> or{" "}
              <a href="https://openrouter.ai/keys" target="_blank" rel="noopener noreferrer">openrouter.ai/keys</a>, paste it above,
              and every answer will cite the verses it rests on. The rest of the site works without it.
            </p>
          </div>
        ) : null}

        {key && !turns.length ? (
          <div className="sc-intro">
            <p className="serif muted">Questions are answered only from a subgraph retrieved in your browser – figures, their verse-cited
              neighbours, shared hubs across Sacred Texts and karma chains. Try:</p>
            <div className="sc-sugg">
              {SUGGESTIONS.map((s) => <button key={s} className="sc-sugg-btn" onClick={() => submit(s)} disabled={busy}>{s}</button>)}
            </div>
          </div>
        ) : null}

        {turns.map((t) => (
          <TurnView key={t.id} t={t} onHighlight={highlight} />
        ))}
        {flash ? <div className="sc-flash small" role="status">{flash}</div> : null}
      </div>

      <form className="sc-composer" onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <label className="sr-only" htmlFor="sc-q">Question</label>
        <textarea id="sc-q" ref={askRef} className="field" rows={2} value={q} disabled={!key}
          placeholder={key ? `Ask across the ${sacredTexts(nTexts)}…` : "Add a key above to ask"}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); } }} />
        {busy ? (
          <button type="button" className="btn" onClick={() => session.inflight?.abort()}>Stop</button>
        ) : (
          <button type="submit" className="btn solid" disabled={!key || !q.trim()}>Ask</button>
        )}
        <span className="sc-hint small muted">Enter to ask · Shift+Enter new line · Esc closes</span>
      </form>
    </aside>
  );
}

function TurnView({ t, onHighlight }: { t: Turn; onHighlight: (g: Grounding) => void }) {
  const known = new Set(t.grounding?.loci ?? []);
  const g = t.grounding;
  const status = t.phase === "index" ? "Loading search shards for every Sacred Text…"
    : t.phase === "retrieve" ? "Walking the graph: neighbours, shared hubs, karma chains…"
      : t.phase === "ask" ? `Asking ${PROVIDERS[t.provider].label} · ${t.model}…` : null;
  return (
    <article className="sc-turn">
      <div className="sc-q">
        <span className="eyebrow">Question</span>
        <p>{t.q}</p>
      </div>
      {status ? (
        <div className="stack" style={{ gap: 8 }} aria-live="polite">
          <span className="small muted">{status}</span>
          <Loading h={54} />
        </div>
      ) : null}
      {t.answer ? <AnswerText text={t.answer} known={known} /> : null}
      {t.note ? <p className="small muted sc-note" role="status">{t.note}</p> : null}
      {t.phase === "empty" ? (
        <p className="empty">No figure, place or concept in the Sacred Texts matched this question. Name one – Bhīṣma, Kaikeyī,
          dharma, ātman, Indra – or a text such as the Gītā.</p>
      ) : null}
      {t.error ? <p className="sc-error" role="alert">{t.error}</p> : null}
      {g && g.entities.length ? (
        <details className="sc-ground">
          <summary>
            <span className="eyebrow">Grounding</span>
            <span className="small muted">{g.entities.length} entities · {g.lines.length} lines · {fmt(g.chars)} chars
              {g.hubs.length ? ` · ${g.hubs.length} hubs` : ""}{g.chains.length ? ` · ${g.chains.length} chains` : ""}</span>
          </summary>
          <div className="sc-ground-bd">
            <div className="row" style={{ gap: 6 }}>
              {g.entities.map((h) => <EntityChip key={h.id} slug={h.slug} id={h.id} label={h.label} kind={h.kind} pack />)}
            </div>
            {g.hubs.length || g.chains.length ? (
              <div className="row" style={{ gap: 6 }}>
                {g.hubs.map((h) => <button key={h.id} className="btn gilt sc-mini" onClick={() => navigate({ view: "map", hub: h.id })}>✺ {h.label}</button>)}
                {g.chains.map((c) => (
                  <button key={`${c.slug}/${c.id}`} className="btn sc-mini" title={c.title}
                    onClick={() => navigate({ view: "explore", slug: c.slug, tab: "chains", chain: c.id })}>⟿ {c.id}</button>
                ))}
              </div>
            ) : null}
            <ol className="sc-lines">{g.lines.map((l, i) => <li key={i} className={l.startsWith("■") || l.startsWith("⟿") ? "hd" : ""}>{l}</li>)}</ol>
          </div>
        </details>
      ) : null}
      {(t.phase === "done" || t.phase === "error") && g?.entities.length ? (
        <div className="row sc-actions">
          <button className="btn gilt" onClick={() => onHighlight(g)}>Highlight in explorer</button>
          {t.answer ? <Pill>{PROVIDERS[t.provider].label} · {t.model}{t.ms ? ` · ${(t.ms / 1000).toFixed(1)}s` : ""}</Pill> : null}
          {t.answer && [...(t.answer.match(new RegExp(LOCUS_SRC, "g")) ?? [])].some((l) => !known.has(l)) ? (
            <Pill kind="review">address outside grounding</Pill>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}
