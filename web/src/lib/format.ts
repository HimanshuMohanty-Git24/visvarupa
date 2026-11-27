// Shared vocabulary: predicate layers, kind glyphs, pack accents, humanised labels.

export const STRUCTURAL = new Set(["CO_OCCURS_WITH", "ADDRESSED_TO", "NARRATED_BY", "SPOKE", "NARRATED", "MENTIONS",
  "MENTIONS_CONCEPT", "MENTIONS_STATE", "MENTIONS_CHARACTER", "MENTIONS_DEVATA", "PART_OF_TEXT", "RELATED_TO"]);
export const MECHANIC_P = new Set(["CURSED_BY", "BOON_GRANTED", "VOW_TAKEN", "DHARMA_CONFLICT", "UTTERED_BY", "CURSE_ON",
  "GRANTED_BY", "GRANTED_TO", "VOW_OF", "FACES", "BETWEEN", "ADJUDICATED_BY", "CONSTRAINS", "TRIGGERED_BY", "EARNED_BY",
  "INVOKED_IN", "FULFILLED_IN", "RELEASED_BY", "KEPT_IN", "BROKEN_IN", "RESOLVED_BY", "CAUSES", "ENABLES", "PREVENTS",
  "MOTIVATES", "PROPHESIED_BY", "PROPHECY_ABOUT"]);
export type Layer = "structural" | "causal";
/** legacy two-way split (epics). Prefer layerKey() with the pack manifest's layers.by_predicate. */
export const layerOf = (p: string): Layer => (STRUCTURAL.has(p) ? "structural" : "causal");

/** Edge-layer key for a predicate: the compiled manifest says (layers.by_predicate); fall back to the epic split. */
export function layerKey(p: string, byPredicate?: Record<string, string>): string {
  return byPredicate?.[p] ?? layerOf(p);
}
const LAYER_DEFAULT: Record<string, string> = { structural: "Structural", causal: "Causal", semantic: "Semantic", "co-cited": "Co-cited", bridge: "Cross-canon bridges" };
/** Human label for a layer key. Pass the pack's labels (PackIndexEntry.layers / manifest.layers.labels):
 *  Vedas → "Anukramaṇī", Gītā/Upaniṣads/Trika → "Doctrinal", epics → "Structural"/"Causal". */
export function layerLabel(key: string, labels?: Record<string, string>): string {
  return labels?.[key] ?? LAYER_DEFAULT[key] ?? key;
}
/** CSS colour for a layer key */
export function layerVar(key: string): string {
  return key === "structural" ? "var(--structural)" : key === "causal" ? "var(--causal)" : key === "semantic" ? "var(--semantic)"
    : key === "bridge" ? "var(--bridge)" : "var(--line-3)";
}

export function humanPred(p: string): string {
  return p.toLowerCase().replace(/_/g, " ");
}

export const KIND_GLYPH: Record<string, string> = {
  person: "●", group: "◍", lineage: "⌘", place: "◆", object: "▲", concept: "◇", event: "■", text: "▤",
  curse: "✕", boon: "✦", vow: "◎", conflict: "⧖", prophecy: "☉", dilemma: "⚖", emotion: "∿", story: "§",
  practice: "✧", meter: "♪", ascription: "∴", theme: "○", verse: "¶", hub: "✺",
};
export const kindGlyph = (k: string) => KIND_GLYPH[k] ?? "·";

/** CSS variable name for a kind's colour (defined in styles.css) */
export const kindVar = (k: string) => `var(--k-${["curse", "boon", "vow", "conflict", "prophecy"].includes(k) ? "mech" : k in KIND_GLYPH ? k : "other"})`;

/** The canon as the shelves show it (fallback when a pack's manifest has no ui.order). */
export const PACK_ORDER = ["vedas", "upanishads", "bhagavad-gita", "mahabharata", "ramayana", "kashmiri-shaivism",
  "ashtavakra-gita", "devi-mahatmya", "yoga-sutras"];
/** The ring (2D atlas clockwise from the top, 3D Cosmos): neighbours are texts that quote, contain or teach one
 *  another. Same list as pipeline/visvarupa/webdata.py UNIVERSE_ORDER. Unlisted packs join at the end. */
export const RING_ORDER = ["vedas", "upanishads", "bhagavad-gita", "mahabharata", "ramayana", "yoga-sutras",
  "devi-mahatmya", "kashmiri-shaivism", "ashtavakra-gita"];

/** shelf rank: manifest ui.order, else PACK_ORDER, else after every known text (alphabetical) */
const shelfRank = (p: { slug: string; order?: number }) => p.order ?? ((PACK_ORDER.indexOf(p.slug) + 1) || 1000);
/** packs in canon order – every view lists Sacred Texts through this, so text #10 needs no code change */
export function orderPacks<T extends { slug: string; order?: number }>(ps: readonly T[]): T[] {
  return [...ps].sort((a, b) => shelfRank(a) - shelfRank(b) || a.slug.localeCompare(b.slug));
}
/** packs in ring order (atlas, cosmos) */
export function ringPacks<T extends { slug: string; order?: number }>(ps: readonly T[]): T[] {
  const r = (p: T) => { const i = RING_ORDER.indexOf(p.slug); return i < 0 ? 1000 + shelfRank(p) : i; };
  return [...ps].sort((a, b) => r(a) - r(b) || a.slug.localeCompare(b.slug));
}

export function packColor(slug: string): string {
  return `var(--pk-${slug})`;
}

export function fmt(n: number | null | undefined, d = 0): string {
  if (n === null || n === undefined) return "–";
  return n.toLocaleString("en-US", { maximumFractionDigits: d, minimumFractionDigits: d });
}

/** IAST-insensitive fold for search (ā→a, ṣ→s, …) */
export function fold(s: string): string {
  return s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/sh/g, "s").replace(/ri/g, "r")
    .replace(/[^a-z0-9 ]/g, "");
}

/** Split a verse into half-lines on its daṇḍas (Devanāgarī । ॥ or IAST | ||), keeping each mark with its line. */
export function halfLines(verse: string, script: "dev" | "iast"): string[] {
  const re = script === "dev" ? /[^।॥]+[।॥]*/g : /[^|]+\|*/g;
  return (verse.match(re) ?? [verse]).map((s) => s.trim()).filter(Boolean);
}
