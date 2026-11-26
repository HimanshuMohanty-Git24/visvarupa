import { existsSync, readFileSync, rmSync } from "node:fs";
import { resolve } from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

// The raw generated artwork (public/images/*.png, ~34 MB) is the *source* for pipeline/scripts/process_assets.py;
// only the optimised WebP in public/assets ships. Vite copies all of public/ into dist/, so drop the originals.
const dropRawImages = (): Plugin => ({
  name: "visvarupa-drop-raw-images",
  apply: "build",
  closeBundle() {
    rmSync(resolve(__dirname, "dist/images"), { recursive: true, force: true });
  },
});

// Absolute site URL for the Open Graph / Twitter tags in index.html (%VITE_SITE_URL%): share cards need absolute image
// URLs. On Vercel this is the project's production domain (a custom domain once one is attached).
process.env.VITE_SITE_URL ??= process.env.VERCEL_PROJECT_PRODUCTION_URL
  ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
  : "https://visvarupa.vercel.app";

// The number of Sacred Texts in the share-card copy (%VITE_SACRED_TEXTS% / %VITE_SACRED_TEXTS_LC%) is read from the
// compiled data, never typed: crawlers do not run the app, so index.html gets it at build time.
const NUM = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve"];
const indexJson = resolve(__dirname, "public/data/index.json");
const nTexts = existsSync(indexJson) ? (JSON.parse(readFileSync(indexJson, "utf-8")).packs?.length ?? 0) : 0;
const textsPhrase = nTexts ? `${NUM[nTexts] ?? String(nTexts)} Sacred Texts` : "The Sacred Texts";
process.env.VITE_SACRED_TEXTS ??= textsPhrase;
process.env.VITE_SACRED_TEXTS_LC ??= nTexts && NUM[nTexts] ? textsPhrase.replace(/^\w/, (c) => c.toLowerCase()) : "the Sacred Texts";

// Static SPA (hash routing) – deployable to Cloudflare Pages / Vercel / GitHub Pages with no server.
// Data lives in public/data (built by `uv run visvarupa compile`) and is fetched lazily, shard by shard.
// three.js is reachable only through dynamic import() from the 3D Observatory, so it lands in its own lazy chunk.
export default defineConfig({
  base: "./",
  plugins: [react(), dropRawImages()],
  build: {
    // hashed JS/CSS → dist/build/ (immutable). dist/assets/ holds the un-hashed copperplate WebP (revalidated).
    assetsDir: "build",
    target: "es2022",
    // the only large chunk is the lazy 3D scene (three.js, ~147 KB gz) – fetched only when the Observatory opens
    chunkSizeWarningLimit: 650,
    sourcemap: false,
    cssCodeSplit: true,
    rollupOptions: {
      output: { manualChunks: { react: ["react", "react-dom"] } },
    },
  },
  server: { port: 5173 },
});
