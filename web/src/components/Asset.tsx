// Copperplate artwork (optimised WebP from pipeline/scripts/process_assets.py → public/assets/).
// Width/height always set (zero layout shift); lazy + async below the fold, fetchpriority=high for the hero.
//   <Art name="plate-mahabharata" alt="…" />          plates (900 w), banners/hero/arch (1600 w + 800 w srcset)
//   <Icon name="curse" size={18} />                   12 mechanics/kind icons (transparent gold, 256²)
//   <Medallion name="krishna" size={112} />           8 circular figure portraits (320²)
// Light theme: black-ground engravings are re-inked as sepia-on-parchment by CSS (.art.engraving), icons are
// darkened to bronze (.ico) – see styles.css "artwork".
import type { CSSProperties } from "react";
import { ASSET_DIMS } from "../lib/assets.gen";

const BASE = `${import.meta.env.BASE_URL}assets/`;

export const ICONS = ["curse", "boon", "vow", "conflict", "prophecy", "person", "place", "object", "concept", "text", "bridge", "event"] as const;
export type IconName = (typeof ICONS)[number];

/** entity kind / mechanic / layer → icon */
export function iconFor(kind: string): IconName | null {
  const k = kind.toLowerCase();
  if ((ICONS as readonly string[]).includes(k)) return k as IconName;
  if (k === "group" || k === "lineage" || k === "seer") return "person";
  if (k === "concept" || k === "practice" || k === "emotion" || k === "dilemma" || k === "tattva" || k === "deity") return "concept";
  if (k === "story" || k === "ritual") return "event";
  if (k === "meter" || k === "ascription" || k === "hymn") return "text";
  if (k === "hub") return "bridge";
  return null;
}

export const FIGURES = [
  { name: "vyasa", label: "Vyāsa", slug: "mahabharata", id: "mbh:person/vyasa" },
  { name: "valmiki", label: "Vālmīki", slug: "ramayana", id: "ram:person/valmiki" },
  { name: "krishna", label: "Kṛṣṇa", slug: "mahabharata", id: "mbh:person/krishna" },
  { name: "rama", label: "Rāma", slug: "ramayana", id: "ram:person/rama" },
  { name: "bhishma", label: "Bhīṣma", slug: "mahabharata", id: "mbh:person/bhishma" },
  { name: "draupadi", label: "Draupadī", slug: "mahabharata", id: "mbh:person/draupadi" },
  { name: "hanuman", label: "Hanumān", slug: "ramayana", id: "ram:person/hanumat" },
  { name: "abhinavagupta", label: "Abhinavagupta", slug: "kashmiri-shaivism", id: "trika:person/abhinavagupta" },
] as const;
export type FigureName = (typeof FIGURES)[number]["name"];
const FIGURE_BY_ID = new Map<string, FigureName>(FIGURES.map((f) => [f.id, f.name]));
/** medallion for an entity id, if we have one (e.g. chain casts, hub members) */
export const figureFor = (id: string): FigureName | null => FIGURE_BY_ID.get(id) ?? null;

export const PLATE: Record<string, string> = {
  mahabharata: "plate-mahabharata", ramayana: "plate-ramayana", vedas: "plate-vedas",
  "bhagavad-gita": "plate-gita", upanishads: "plate-upanishads", "kashmiri-shaivism": "plate-trika",
};

const dims = (name: string): [number, number] => ASSET_DIMS[name] ?? [1, 1];

export function assetUrl(name: string): string {
  return `${BASE}${name}.webp`;
}

export function Art({ name, alt = "", priority = false, className = "", sizes, style, engraving = true }: {
  name: string; alt?: string; priority?: boolean; className?: string; sizes?: string; style?: CSSProperties;
  /** black-ground engraving → sepia re-ink on parchment (default true) */
  engraving?: boolean;
}) {
  const [w, h] = dims(name);
  // responsive cuts written by process_assets.py: plates have -480, wide art has -800
  const cuts = [480, 800].filter((v) => ASSET_DIMS[`${name}-${v}`]);
  const srcSet = cuts.length ? [...cuts.map((v) => `${assetUrl(`${name}-${v}`)} ${v}w`), `${assetUrl(name)} ${w}w`].join(", ") : undefined;
  return (
    <img
      src={assetUrl(name)}
      srcSet={srcSet}
      sizes={srcSet ? sizes ?? "100vw" : undefined}
      width={w}
      height={h}
      alt={alt}
      loading={priority ? "eager" : "lazy"}
      decoding={priority ? "sync" : "async"}
      // React 19 knows fetchPriority
      fetchPriority={priority ? "high" : "auto"}
      className={`art${engraving ? " engraving" : ""}${className ? ` ${className}` : ""}`}
      style={style}
      draggable={false}
    />
  );
}

export function Icon({ name, size = 18, title, className = "" }: { name: IconName; size?: number; title?: string; className?: string }) {
  return (
    <img
      src={assetUrl(`icons/${name}`)} width={size} height={size} alt={title ?? ""} title={title}
      loading="lazy" decoding="async" className={`ico${className ? ` ${className}` : ""}`} draggable={false}
      aria-hidden={title ? undefined : true}
    />
  );
}

export function Medallion({ name, size = 96, alt, className = "" }: { name: FigureName; size?: number; alt?: string; className?: string }) {
  return (
    <img
      src={assetUrl(`figures/${name}`)} width={size} height={size} alt={alt ?? ""} loading="lazy" decoding="async"
      className={`medallion${className ? ` ${className}` : ""}`} draggable={false}
    />
  );
}

/** the brand mark (replaces the old wheel everywhere) */
export function Emblem({ size = 28, className = "", spin = false }: { size?: number; className?: string; spin?: boolean }) {
  // ≤ 64 px: the bold "mark" cut (hairlines dilated – the engraving vanishes when tiny); then 160 / 512 px
  const name = size <= 64 ? "visvarupa-mark" : size > 160 ? "visvarupa-emblem" : "visvarupa-emblem-160";
  return (
    <img
      src={assetUrl(name)} width={size} height={size} alt="" aria-hidden decoding="async"
      loading="eager" className={`emblem${spin ? " emblem-spin" : ""}${className ? ` ${className}` : ""}`}
      draggable={false}
    />
  );
}
