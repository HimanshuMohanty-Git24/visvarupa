"""`visvarupa` command-line interface. Every command prints compact JSON on stdout (logs → stderr)."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path
from typing import Annotated

import typer

from .util import emit, log, repo_root, write_json

app = typer.Typer(add_completion=False, no_args_is_help=True,
                  help="Viśvarūpa: build, validate and compile Tradition Packs.")
queue_app = typer.Typer(no_args_is_help=True, help="Claude Code / agent extraction workqueues.")
app.add_typer(queue_app, name="queue")

for stream in (sys.stdout, sys.stderr):  # IAST-safe console on Windows (cp1252)
    try:
        stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass


def _pack_dirs(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if (p / "manifest.json").exists():
            out.append(p)
        elif p.is_dir():
            out.extend(sorted(d for d in p.iterdir() if (d / "manifest.json").exists()))
    return out


@app.command()
def validate(
    paths: Annotated[list[Path], typer.Argument(help="Pack dir(s), or packs/ for all")],
    human: Annotated[bool, typer.Option("--human", help="Readable table instead of JSON")] = False,
    no_budgets: Annotated[bool, typer.Option("--no-budgets", help="Skip compile/budget gate G9")] = False,
    staged: Annotated[bool, typer.Option("--staged", help="Ground quotes against data/staged DuckDB")] = False,
    max_issues: int = 40,
) -> None:
    """Run gates G0–G10. Exit 0 clean · 1 errors · 2 passed with review items."""
    from .gates import validate_path

    lookup = None
    if staged:
        from .itihasa.stage import staged_text_lookup
        lookup = staged_text_lookup()
    worst = 0
    for p in [p for p in paths if p.name == "bridges" and (p / "links.json").exists()]:
        from .bridges import validate_bridges

        b_issues, b_stats = validate_bridges(p)
        sev = Counter(i["severity"] for i in b_issues)
        worst = max(worst, 1 if sev["error"] else 0)
        if human:
            log(f"\n== bridges: {'PASS' if not sev['error'] else 'FAIL'} (errors={sev['error']} warn={sev['warn']}) "
                f"hubs={b_stats['hubs']} links={b_stats['links']}")
            for i in b_issues[:15]:
                log(f"   [{i['severity']}] {i['code']}: {i['msg']}")
        emit({"bridges": True, "ok": not sev["error"], "errors": sev["error"], "warnings": sev["warn"],
              "stats": b_stats, "issues": b_issues[:max_issues]})
    paths = [p for p in paths if p.name != "bridges"]
    for d in _pack_dirs(paths):
        _, issues, stats = validate_path(d, d.parent, budgets=not no_budgets, grounding_lookup=lookup)
        sev = Counter(i.severity for i in issues)
        code = 1 if sev["error"] else 2 if sev["review"] else 0
        worst = max(worst, code) if worst != 1 else 1
        order = {"error": 0, "review": 1, "warn": 2, "info": 3}
        top = sorted(issues, key=lambda i: (order[i.severity], i.gate))[:max_issues]
        by_code = Counter(f"{i.gate}:{i.severity}:{i.code}" for i in issues)
        result = {"pack": d.name, "ok": code != 1, "exit": code, "errors": sev["error"], "review": sev["review"],
                  "warnings": sev["warn"], "issue_codes": dict(by_code), "stats": stats,
                  "issues": [i.as_dict() for i in top]}
        if human:
            log(f"\n== {d.name}: {'PASS' if code != 1 else 'FAIL'} (errors={sev['error']} review={sev['review']} "
                f"warn={sev['warn']}) nodes={stats.get('nodes')} edges={stats.get('edges')}")
            for c, n in by_code.most_common():
                log(f"   {n:>6}  {c}")
            for i in top[:15]:
                log(f"   [{i.gate} {i.severity}] {i.code}: {i.msg}" + (f"  ({i.file}:{i.line})" if i.file else ""))
        emit(result)
    raise typer.Exit(worst)


@app.command()
def build(
    paths: Annotated[list[Path], typer.Argument(help="Pack dir(s), or packs/ for all")],
    out: Annotated[Path, typer.Option(help="Output dir for compiled artefacts")] = Path("web/public/packs"),
) -> None:
    """Compile packs into lazily-loaded web artefacts (+ budget report)."""
    from .compile import compile_pack
    from .contract import load_pack
    from .gates import merge_ontology

    bad = False
    for d in _pack_dirs(paths):
        pack = load_pack(d)
        merge_ontology(pack)
        res = compile_pack(pack, out)
        over = res.over_budget(pack.manifest.budgets if pack.manifest else None)
        bad |= bool(over)
        emit({"pack": d.name, "summary": res.summary(), "over_budget": [[f.name, f.gz, f.budget] for f in over]})
    raise typer.Exit(1 if bad else 0)


@app.command()
def stats(paths: Annotated[list[Path], typer.Argument()]) -> None:
    """Counts per pack (use these numbers in docs; never hand-type counts)."""
    from .contract import load_pack

    for d in _pack_dirs(paths):
        p = load_pack(d, with_passages=True)
        emit({"pack": d.name, "nodes": len(p.nodes), "edges": len(p.edges), "passages": len(p.passages),
              "segments": len(p.segments), "kinds": dict(Counter(n.kind for *_, n in p.nodes)),
              "predicates": dict(Counter(e.p for *_, e in p.edges)),
              "spine_verses": sum(len(u.verse_set()) for s in p.spines.values() for u in s.units)})


@app.command("new-pack")
def new_pack_cmd(slug: Annotated[str, typer.Argument(help="folder slug, e.g. arthashastra")],
                 id: Annotated[str, typer.Option("--id", help="short pack id (2–12 chars), e.g. artha")],
                 title: Annotated[str, typer.Option(help="English title, e.g. \"Kauṭilya's Arthaśāstra\"")],
                 corpus: Annotated[str | None, typer.Option(help="corpus id for loci (default: --id)")] = None,
                 tradition: Annotated[str, typer.Option(help="e.g. shastra-polity")] = "",
                 levels: Annotated[str, typer.Option(help="comma-separated spine levels")] = "book,chapter,verse",
                 ) -> None:
    """Scaffold a new Sacred Text pack (packs/<slug>/) that validates from day one."""
    from .newpack import new_pack

    emit(new_pack(slug, id, title, corpus, tradition, [x.strip() for x in levels.split(",") if x.strip()]))


@app.command()
def schemas(out: Path = Path("schemas")) -> None:
    """Regenerate JSON Schemas from the pydantic contract (never hand-edit schemas/)."""
    from .contract import json_schemas

    for name, sch in json_schemas().items():
        write_json(out / f"{name}.schema.json", sch)
    emit({"written": sorted(json_schemas())})


@app.command()
def adapt(
    source: Annotated[str, typer.Argument(help="gitagraph | upasarathi | vedagraph | trikakosh")],
    src: Annotated[Path | None, typer.Option(help="Path to the sibling repo (read-only)")] = None,
    out: Annotated[Path | None, typer.Option(help="Pack output dir")] = None,
) -> None:
    """Wrap an existing graph repo as a Tradition Pack (reads the source strictly read-only)."""
    from .adapters import ADAPTERS

    if source not in ADAPTERS:
        raise typer.BadParameter(f"unknown adapter {source}; choose from {sorted(ADAPTERS)}")
    mod = ADAPTERS[source]()
    root = repo_root()
    result = mod.run(src or Path(mod.DEFAULT_SRC), out or root / "packs" / mod.DEFAULT_SLUG)
    emit(result)


@app.command()
def fetch(
    sources: Annotated[list[str] | None, typer.Argument(help="Source ids (default: all itihasa sources)")] = None,
    workers: int = 3,
) -> None:
    """Fetch Itihāsa sources into data/raw/<source>/ with FETCH.json (sha256, url, date). Resumable."""
    from .itihasa.fetch import run_fetch

    emit(run_fetch(sources or None, workers=workers))


@app.command()
def stage(which: Annotated[list[str] | None, typer.Argument(help="mbh | vr (default both)")] = None) -> None:
    """Parse raw sources into data/staged/itihasa.duckdb and write corpus spines into packs/."""
    from .itihasa.stage import run_stage

    emit(run_stage(which or ["mbh", "vr"]))


@app.command()
def align(which: Annotated[list[str] | None, typer.Argument(help="mbh-kmg | gita-bhishma | vr-ce | mnd")] = None) -> None:
    """Build alignment tables (CE↔Ganguli, Gītā↔Bhīṣma, vulgate↔Baroda CE, Dutt glosses)."""
    from .itihasa.align import run_align

    emit(run_align(which or ["mbh-kmg", "gita-bhishma", "vr-ce", "mnd", "ramopakhyana"]))


@app.command()
def tag(which: Annotated[list[str] | None, typer.Argument(help="mbh | vr")] = None) -> None:
    """Deterministic Layer-1 tagging: speakers/frames, alias mentions, Layer-3 trigger flags."""
    from .itihasa.tag import run_tag

    emit(run_tag(which or ["mbh", "vr"]))


@app.command("seed-topology")
def seed_topology_cmd(epics: Annotated[list[str] | None, typer.Argument(help="mahabharata | ramayana")] = None) -> None:
    """Deterministic structural layer (nodes + ADDRESSED_TO / NARRATED_BY / CO_OCCURS_WITH) – 0 LLM tokens."""
    from .itihasa.topology import seed_topology

    m = {"mahabharata": "mbh", "ramayana": "vr", "mbh": "mbh", "vr": "vr", "ram": "vr"}
    emit({e: seed_topology(m[e]) for e in (epics or ["mahabharata", "ramayana"])})


@app.command("expand-itihasa")
def expand_itihasa_cmd(epics: Annotated[list[str] | None, typer.Argument(help="mahabharata | ramayana")] = None) -> None:
    """Deterministic corpus-wide scale-up (0 LLM tokens): registry mentions → MENTIONS edges, names attested in
    Sanskrit AND the aligned public-domain English → new entities, concept lexicon, co-presence. Run after promote."""
    from .expand_itihasa import expand

    m = {"mahabharata": "mbh", "ramayana": "vr", "mbh": "mbh", "vr": "vr", "ram": "vr"}
    emit(expand([m[e] for e in (epics or ["mahabharata", "ramayana"])]))


@app.command()
def promote(epics: Annotated[list[str] | None, typer.Argument(help="mahabharata | ramayana")] = None) -> None:
    """Promote gated workqueue outputs into packs (dedupe via alias registry) + karma_chains.json."""
    from .itihasa.promote import promote_epic

    emit({e: promote_epic(e) for e in (epics or ["mahabharata", "ramayana"])})


@app.command("export-gloss")
def export_gloss_cmd() -> None:
    """Public-domain Ganguli / Dutt glosses → packs/*/gloss/ (committed; compile never reads data/)."""
    from .itihasa.gloss import export_gloss

    emit(export_gloss())


@app.command("build-bridges")
def build_bridges_cmd() -> None:
    """Hub nodes + verified cross-pack links → bridges/hubs.json, bridges/links.json."""
    from .bridges import build_bridges

    emit(build_bridges())


@app.command()
def compile(
    paths: Annotated[list[Path] | None, typer.Argument(help="Pack dirs (default: packs/)")] = None,
    out: Annotated[Path, typer.Option(help="Output dir")] = Path("web/public/data"),
) -> None:
    """Compile all packs + bridges + topology comparator into lazy, pre-laid-out static JSON (budget-enforced)."""
    from .webdata import compile_all

    res = compile_all(_pack_dirs(paths or [Path("packs")]), out)
    emit(res)
    raise typer.Exit(1 if res.get("over_budget") else 0)


@queue_app.command("build")
def queue_build(which: Annotated[list[str] | None, typer.Argument(help="mahabharata | ramayana")] = None) -> None:
    """Write self-contained chapter batch files + state.json under workqueue/<epic>/."""
    from .itihasa.workqueue import build_queues

    emit(build_queues(which or ["mahabharata", "ramayana"]))


@queue_app.command("status")
def queue_status(epic: str) -> None:
    from .itihasa.workqueue import status

    emit(status(epic))


@queue_app.command("claim")
def queue_claim(epic: str, n: int = 1, agent: str = "agent",
                priority: Annotated[str, typer.Option(help="pilot | causal (pilot → curse/boon/vow → rest)")] = "pilot",
                ids: Annotated[str | None, typer.Option(help="comma-separated batch ids to claim exactly "
                                                              "(targeted sprint); overrides --n/--priority")] = None,
                ) -> None:
    """Atomically claim the next N pending batches – or exactly --ids – and print their file paths."""
    from .itihasa.workqueue import claim

    emit(claim(epic, n, agent, priority, [x.strip() for x in ids.split(",") if x.strip()] if ids else None))


@queue_app.command("complete")
def queue_complete(epic: str, batch: str) -> None:
    """Mark a batch done after its out/<batch>.json passes the claims schema check."""
    from .itihasa.workqueue import complete

    emit(complete(epic, batch))


if __name__ == "__main__":
    app()
