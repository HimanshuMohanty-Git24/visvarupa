// Tiny hash router (static hosting friendly – no server rewrites needed).
import { useEffect, useState } from "react";

/** Pack workspace tabs: the 2D studio graph (default), the Sacred Text inside the 3D Cosmos, books & shelf, and
 *  (Mahābhārata / Rāmāyaṇa only) the Karma Chains lens – curses, boons, vows, dharma conflicts traced verse by verse. */
export type PackTab = "graph" | "3d" | "shelf" | "chains";

export type Route =
  | { view: "map"; hub?: string }
  | { view: "explore"; slug?: string; book?: string; focus?: string; read?: string; locus?: string; tab?: PackTab; sel?: string; chain?: string }
  /** the 3D Cosmos (#/cosmos; the old #/observatory links still parse to it) */
  | { view: "observatory"; slug?: string; focus?: string }
  | { view: "compare" }
  | { view: "chains"; slug?: string; chain?: string }
  | { view: "renaissance" }
  /** the maker's colophon (#/about) */
  | { view: "about" };

export function parse(hash: string): Route {
  const [path, query = ""] = hash.replace(/^#/, "").split("?");
  const seg = path.split("/").filter(Boolean).map(decodeURIComponent);
  const q = new URLSearchParams(query);
  switch (seg[0]) {
    case "explore": {
      const r: Route = { view: "explore", slug: seg[1] };
      for (let i = 2; i + 1 < seg.length; i += 2) {
        const k = seg[i], v = seg[i + 1];
        if (k === "book") r.book = v;
        else if (k === "focus") r.focus = v;
        else if (k === "read") r.read = v;
      }
      if (q.get("v")) r.locus = q.get("v")!;
      const tab = q.get("tab");
      if (tab === "graph" || tab === "3d" || tab === "shelf" || tab === "chains") r.tab = tab;
      if (q.get("sel")) r.sel = q.get("sel")!;
      if (q.get("chain")) r.chain = q.get("chain")!;
      return r;
    }
    case "cosmos":
    case "observatory":
      return { view: "observatory", slug: seg[1], focus: q.get("focus") ?? undefined };
    case "compare":
      return { view: "compare" };
    case "chains":
      return { view: "chains", slug: seg[1], chain: seg[2] };
    case "renaissance":
      return { view: "renaissance" };
    case "about":
      return { view: "about" };
    default:
      return q.get("hub") ? { view: "map", hub: q.get("hub")! } : { view: "map" };
  }
}

export function href(r: Route): string {
  const e = encodeURIComponent;
  switch (r.view) {
    case "explore": {
      let h = "#/explore";
      if (r.slug) h += `/${e(r.slug)}`;
      if (r.book) h += `/book/${e(r.book)}`;
      if (r.focus) h += `/focus/${e(r.focus)}`;
      if (r.read) h += `/read/${e(r.read)}`;
      const q = new URLSearchParams();
      if (r.locus) q.set("v", r.locus);
      if (r.tab && r.tab !== "graph") q.set("tab", r.tab);
      if (r.sel) q.set("sel", r.sel);
      if (r.chain) q.set("chain", r.chain);
      const qs = q.toString();
      return qs ? `${h}?${qs}` : h;
    }
    case "observatory":
      return `#/cosmos${r.slug ? `/${e(r.slug)}` : ""}${r.focus ? `?focus=${e(r.focus)}` : ""}`;
    case "compare":
      return "#/compare";
    case "chains":
      return `#/chains${r.slug ? `/${e(r.slug)}` : ""}${r.chain ? `/${e(r.chain)}` : ""}`;
    case "renaissance":
      return "#/renaissance";
    case "about":
      return "#/about";
    default:
      return r.view === "map" && r.hub ? `#/?hub=${e(r.hub)}` : "#/";
  }
}

/** Navigate; `replace` swaps the history entry (selection / tab state that should not pile up in Back). */
export function navigate(r: Route, opts: { replace?: boolean } = {}): void {
  const h = href(r);
  if (location.hash === h) return;
  if (opts.replace) {
    history.replaceState(null, "", h);
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  } else location.hash = h;
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parse(location.hash));
  useEffect(() => {
    let lastPath = location.hash.split("?")[0];
    const on = () => {
      setRoute(parse(location.hash));
      const path = location.hash.split("?")[0];
      if (path !== lastPath) window.scrollTo({ top: 0 }); // query-only changes (?v=verse, ?hub=, ?tab=) keep scroll
      lastPath = path;
    };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}
