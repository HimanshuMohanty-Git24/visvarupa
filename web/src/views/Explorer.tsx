// Explorer – semantic zoom over the canon: canon → pack → book → focus → reader.
// Each level is a deterministic, editorial layout (no force simulation); data is fetched lazily per level.
// The pack level opens a full-bleed study workspace (2D graph of every entity · 3D universe · books & shelf).
import type { Route } from "../lib/router";
import "./explorer.css";
import BookView from "./explorer/Book";
import Canon from "./explorer/Canon";
import Focus from "./explorer/Focus";
import PackView from "./explorer/Pack";
import Reader from "./explorer/Reader";

export default function Explorer({ route }: { route: Route }) {
  if (route.view !== "explore") return null;
  const { slug, book, focus, read, locus } = route;
  if (!slug) return <Canon />;
  // keyed by corpus too: rv:1.1.3 → av:1.1.2 share the unit path "1.1" but are different pages
  if (read) return <Reader key={`${slug}|${locus?.split(":")[0] ?? ""}|${read}`} slug={slug} unit={read} locus={locus} />;
  if (focus) return <Focus key={`${slug}|${focus}`} slug={slug} id={focus} />;
  if (book) return <BookView key={`${slug}|${book}`} slug={slug} book={book} />;
  return <PackView key={slug} route={route} />;
}
