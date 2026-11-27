// Small shared building blocks used by every view.
import type { ReactNode } from "react";
import { kindGlyph, kindVar, packColor } from "../lib/format";
import { navigate } from "../lib/router";
import { useUI } from "../lib/store";
import { Emblem } from "./Asset";

/** Verse address badge (mbh:6.24.47). Opens the provenance drawer on the verse. */
export function LocusBadge({ locus, to, onClick }: { locus: string; to?: string; onClick?: () => void }) {
  const { openDrawer } = useUI();
  return (
    <button className="locus" title="Open verse provenance" onClick={(e) => {
      e.stopPropagation();
      if (onClick) onClick();
      else openDrawer({ type: "locus", locus });
    }}>
      {locus}{to && to !== locus ? <>&thinsp;→&thinsp;{to.split(":")[1]}</> : null}
    </button>
  );
}

/** Entity chip: glyph coloured by kind, optional pack dot. Click → focus view; alt-click → drawer. */
export function EntityChip({ slug, id, label, kind, pack, onClick, title }: {
  slug: string; id: string; label: string; kind: string; pack?: boolean; onClick?: () => void;
  /** tooltip (default: the entity id) */
  title?: string;
}) {
  const { openDrawer } = useUI();
  return (
    <button className="chip" title={title ?? id} onClick={(e) => {
      e.stopPropagation();
      if (onClick) return onClick();
      if (e.altKey) openDrawer({ type: "node", slug, id });
      else navigate({ view: "explore", slug, focus: id });
    }}>
      {pack ? <span className="pk" style={{ background: packColor(slug) }} /> : null}
      <span className="g" style={{ color: kindVar(kind) }}>{kindGlyph(kind)}</span>
      <span>{label}</span>
    </button>
  );
}

export function Pill({ kind, children }: { kind?: string; children: ReactNode }) {
  return <span className={`pill ${kind ?? ""}`}>{children}</span>;
}

export function Loading({ h = 120, label }: { h?: number; label?: string }) {
  return (
    <div style={{ display: "grid", gap: 10 }} aria-busy="true">
      <div className="skeleton" style={{ height: h }} />
      {label ? <div className="empty small">{label}</div> : null}
    </div>
  );
}

export function SectionHead({ eyebrow, title, children }: { eyebrow: string; title: ReactNode; children?: ReactNode }) {
  return (
    <header style={{ display: "flex", alignItems: "flex-end", justifyContent: "space-between", gap: 24, flexWrap: "wrap", marginBottom: 22 }}>
      <div className="stack" style={{ gap: 10 }}>
        <div className="eyebrow">{eyebrow}</div>
        <h2 className="display-2">{title}</h2>
      </div>
      {children}
    </header>
  );
}

/** The Viśvarūpa mark – the copperplate emblem (Phase 4; replaces the old eleven-spoke wheel everywhere). */
export function Mark({ size = 22 }: { size?: number }) {
  return <Emblem size={size} className="mark" />;
}
