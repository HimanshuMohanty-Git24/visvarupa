# Workqueues: in-agent extraction (no paid API)

`uv run visvarupa queue build` writes one self-contained batch per adhyāya/sarga into
`workqueue/mahabharata/` and `workqueue/ramayana/`, plus a `state.json` tracker.

**These folders are gitignored**, because batches embed staged source text (including © BORI e-text). Regenerate them locally:

```powershell
uv run visvarupa fetch; uv run visvarupa stage; uv run visvarupa align; uv run visvarupa tag; uv run visvarupa queue build
```

**Process:**
1. Claim batches (pilot batches come first).
2. Run one subagent per batch, following [`EXTRACTION_SPEC.md`](EXTRACTION_SPEC.md).
3. Gate each result with `queue complete`.

Promotion of gated claims into `packs/*/edges/` is Phase 2 (`visvarupa promote`).
