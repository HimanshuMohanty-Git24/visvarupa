# AGENTS.md

**All agent instructions live in [`CLAUDE.md`](CLAUDE.md). Read it fully before doing anything.**

This file exists so that Cursor, Codex, OpenCode and other agents that look for `AGENTS.md` find the same workflow.

**Adding a new Sacred Text?** Follow [`skills/add-sacred-text/SKILL.md`](skills/add-sacred-text/SKILL.md). One prompt:

> Use `skills/add-sacred-text/SKILL.md` to add [Text Name] to Viśvarūpa, bridge it into the existing Sacred Texts,
> validate all gates, and verify it in the browser.

Quick start:

```powershell
$env:PYTHONUTF8 = "1"
uv sync
uv run visvarupa validate packs/bhagavad-gita
uv run visvarupa queue status mahabharata     # extraction workqueue (see workqueue/EXTRACTION_SPEC.md)
```
