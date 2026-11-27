import { lazy, Suspense } from "react";
import { Emblem } from "./components/Asset";
import { Loading } from "./components/Bits";
import { CommandPalette } from "./components/CommandPalette";
import { Drawer } from "./components/Drawer";
import { SiteAnalytics } from "./lib/analytics";
import { href, useRoute, type Route } from "./lib/router";
import { CREATOR } from "./lib/siteMeta";
import { UIProvider, useUI } from "./lib/store";

const CosmicMap = lazy(() => import("./views/CosmicMap"));
const Explorer = lazy(() => import("./views/Explorer"));
const Observatory = lazy(() => import("./views/Observatory")); // three.js loads only from inside this chunk
const Comparator = lazy(() => import("./views/Comparator"));
const Chains = lazy(() => import("./views/Chains"));
const Renaissance = lazy(() => import("./views/Renaissance"));
const Scholar = lazy(() => import("./views/Scholar"));
const AboutPage = lazy(() => import("./pages/AboutPage"));
const Paths = lazy(() => import("./views/Paths")); // the Sūtra Path finder (/paths)
const Concepts = lazy(() => import("./views/Concepts")); // Concept Evolution tapestry (/concepts/<hub>)
const McpModal = lazy(() => import("./components/McpModal")); // "Connect Viśvarūpa to your AI" (remote MCP server)

// Five pillars and the colophon. The Comparator (/compare) and Karma Chains (/chains/…) stay reachable by link; the
// chains themselves live inside the Mahābhārata / Rāmāyaṇa study workspace (tab "Karma Chains"). `pre` is the part
// of a label a phone drops ("3D Cosmos" → "Cosmos") so all six fit a 360 px header.
const NAV: { view: Route["view"]; label: string; pre?: string; route: Route; also?: Route["view"][] }[] = [
  { view: "map", label: "Viśvarūpa", route: { view: "map" }, also: ["concepts"] },
  { view: "observatory", label: "Cosmos", pre: "3D ", route: { view: "observatory" } },
  { view: "explore", label: "Texts", pre: "Sacred ", route: { view: "explore" }, also: ["chains", "compare"] },
  { view: "paths", label: "Sūtra Path", route: { view: "paths" } },
  { view: "renaissance", label: "Renaissance", pre: "Open ", route: { view: "renaissance" } },
  { view: "about", label: "About", route: { view: "about" } },
];

function Shell() {
  const route = useRoute();
  const { setPaletteOpen, scholarOpen, setScholarOpen, mcpOpen, setMcpOpen, theme, toggleTheme } = useUI();
  const fullBleed = route.view === "observatory";
  return (
    <>
      <nav className="topnav">
        <a className="wordmark" href="/"><Emblem size={28} /><b>Viśvarūpa</b><span>The cosmic form of Indian knowledge</span></a>
        <div className="navlinks">
          {NAV.map((n) => (
            <a key={n.view} href={href(n.route)} className={route.view === n.view || n.also?.includes(route.view) ? "on" : ""}>
              {n.pre ? <span className="nav-long">{n.pre}</span> : null}{n.label}
            </a>
          ))}
        </div>
        <div className="navactions">
          <button className="btn nav-search" onClick={() => setPaletteOpen(true)} title="Search (Ctrl/⌘ K)" aria-label="Search">
            <svg className="nav-search-ico" viewBox="0 0 16 16" width="14" height="14" aria-hidden>
              <circle cx="6.8" cy="6.8" r="4.6" fill="none" stroke="currentColor" strokeWidth="1.5" />
              <path d="M10.3 10.3 14 14" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
            </svg>
            <span className="nav-search-t">Search</span> <span className="kbd">⌘K</span>
          </button>
          <button className={`btn ${scholarOpen ? "solid" : "gilt"}`} onClick={() => setScholarOpen(!scholarOpen)}>Scholar</button>
          <button className={`btn mcp-pill ${mcpOpen ? "solid" : "gilt"}`} onClick={() => setMcpOpen(true)}
            title="Connect Viśvarūpa to your AI (remote MCP server)" aria-haspopup="dialog">MCP</button>
          <button className="btn icon" onClick={toggleTheme} title="Toggle ink / parchment">{theme === "dark" ? "☾" : "☼"}</button>
        </div>
      </nav>
      <main>
        <Suspense fallback={<div className="page"><Loading h={360} /></div>}>
          {route.view === "map" && <CosmicMap route={route} />}
          {route.view === "explore" && <Explorer route={route} />}
          {route.view === "observatory" && <Observatory route={route} />}
          {route.view === "compare" && <Comparator />}
          {route.view === "chains" && <Chains route={route} />}
          {route.view === "renaissance" && <Renaissance />}
          {route.view === "about" && <AboutPage />}
          {route.view === "paths" && <Paths route={route} />}
          {route.view === "concepts" && <Concepts route={route} />}
        </Suspense>
      </main>
      {fullBleed ? null : (
        <footer className="footer">
          <Emblem size={18} />
          <span>Every edge cites a verse. BORI Critical Edition (Mahābhārata) · RSVP / IIT Kanpur (Rāmāyaṇa) · Sanskrit Wikisource · public-domain English by K.M. Ganguli, M.N. Dutt & Swami Vivekananda.</span>
          <span className="spacer" />
          <span className="footer-links">
            <a href={href({ view: "about" })}>About</a>
            <a href={CREATOR.website} target="_blank" rel="noopener noreferrer">{CREATOR.websiteLabel} ↗</a>
            <span>Code MIT · Graph data CC BY 4.0</span>
          </span>
        </footer>
      )}
      {scholarOpen ? <Suspense fallback={null}><Scholar /></Suspense> : null}
      <Drawer />
      <CommandPalette />
      {mcpOpen ? <Suspense fallback={null}><McpModal /></Suspense> : null}
      <SiteAnalytics route={route} />
    </>
  );
}

export default function App() {
  return (
    <UIProvider>
      <Shell />
    </UIProvider>
  );
}
