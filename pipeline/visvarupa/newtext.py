"""`visvarupa new-text <slug>`: add a Sacred Text in one command, already wired into the canon (0 LLM tokens).

1. Scaffold a contract-valid pack (as `new-pack`: manifest, ontology, spine, alias registry, TODO, README).
2. With `--from-text FILE|URL`, ingest the text:
   * plain text with verse markers at line end: `॥ 1.2 ॥`, `|| 1.2 ||` or `// 1.2 //` (GRETIL style; Devanāgarī
     or ASCII digits, an optional siglum such as `// YS_1.2 //`). Lines since the previous marker form the verse.
   * `.tsv` (`1.2<TAB>verse text`) or `.jsonl` (`{"path": "1.2", "text": "…"}`; `sa`/`dev` work in place of text).
   Devanāgarī → IAST by deterministic transliteration (never retyped). The spine comes from the verse addresses.
   The source goes into `manifest.sources[]` with its sha256. Passages are committed only with `--redistribute`
   (licences are data: an unclear licence stays local in data/raw/<slug>/, which is gitignored).
3. Deterministic tagging against the shared hubs (curated + bridges/hubs.json): every exact inflected form of a hub
   name in a verse → a pack node for that figure / place / idea (first mention cited, quote cut from the verse)
   and a verse → node MENTIONS edge. A surface form claimed by two hubs is skipped (ambiguity is never merged).
4. `visvarupa build-bridges` then joins those nodes to the hubs: the new text is linked into the canon.

The contributor's agent adds the rest (relations, the pack's own figures) through the usual gates.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import shutil
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from .newpack import ID_RE, SLUG_RE, new_pack
from .translit import dev_to_iast, iast_to_dev, iso_to_iast, slugify
from .util import read_json, repo_root, write_json, write_jsonl

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_MARK = re.compile(r"(?:\|\||//|॥)\s*(?:[A-Za-z][A-Za-z_\-]*[ _]?)?([0-9०-९]+(?:[.,:][0-9०-९]+)*)\s*(?:\|\||//|॥)\s*$")
_DEVA = re.compile(r"[ऀ-ॿ]")
_TOKEN = re.compile(r"[a-zāīūṛṝḷḹṃṁḥṅñṭḍṇśṣ'’]+")
DEFAULT_LEVELS = {1: ["verse"], 2: ["chapter", "verse"], 3: ["book", "chapter", "verse"],
                  4: ["book", "part", "chapter", "verse"]}
HUB_KINDS = {"concept", "person", "place"}
MIN_FORM = 4  # letters; shorter inflected forms are too often ordinary words


# ------------------------------------------------------------------------------------------------ parsing
def _to_iast(s: str) -> str:
    s = s.strip()
    if _DEVA.search(s):
        s = s.replace("॥", "||").replace("।", "|")
        return dev_to_iast(s)
    return iso_to_iast(s)


def parse_text(raw: str, kind: str) -> list[tuple[tuple[int, ...], str]]:
    """→ [(numeric path, IAST verse text)] in document order. Paths are as the source numbers them."""
    out: list[tuple[tuple[int, ...], str]] = []

    def path_of(p: str) -> tuple[int, ...]:
        return tuple(int(x) for x in re.split(r"[.,:]", p.translate(_DEV_DIGITS)) if x)

    if kind == "jsonl":
        for line in raw.splitlines():
            if line.strip():
                r = json.loads(line)
                p = r.get("path") or str(r.get("locus", "")).split(":")[-1]
                t = r.get("text") or r.get("sa") or r.get("dev") or ""
                out.append((path_of(p), _to_iast(t)))
    elif kind == "tsv":
        for line in raw.splitlines():
            if "\t" in line:
                p, t = line.split("\t", 1)
                if re.fullmatch(r"[0-9०-९]+(?:[.,:][0-9०-९]+)*", p.strip()):
                    out.append((path_of(p.strip()), _to_iast(t)))
    else:
        buf: list[str] = []
        for line in raw.splitlines():
            m = _MARK.search(line)
            if m:
                buf.append(line[:m.start()])
                text = " ".join(x.strip() for x in buf if x.strip())
                if text:
                    out.append((path_of(m.group(1)), _to_iast(text).rstrip(" |/")))
                buf = []
            elif line.strip():
                buf.append(line)
    seen: set[tuple[int, ...]] = set()
    uniq = []
    for p, t in out:  # a repeated address keeps its first verse (reported by the caller via counts)
        if p and p not in seen:
            seen.add(p)
            uniq.append((p, t))
    return uniq


def build_spine(corpus: str, levels: list[str], verses: list[tuple[tuple[int, ...], str]]) -> tuple[dict, list]:
    """Spine units from verse paths. A one-level source (sūtras numbered 1…N) becomes unit "1"."""
    depth = len(levels)
    rows = []
    for p, t in verses:
        if len(p) == 1 and depth == 2:
            p = (1, *p)
        if len(p) != depth:
            raise ValueError(f"verse address {'.'.join(map(str, p))} has {len(p)} parts; levels {levels} expect "
                             f"{depth} (pass --levels)")
        rows.append((p, t))
    by_unit: dict[tuple[int, ...], list[int]] = defaultdict(list)
    for p, _ in rows:
        by_unit[p[:-1]].append(p[-1])
    units = []
    for u in sorted(by_unit):
        vs = sorted(set(by_unit[u]))
        unit = {"path": ".".join(map(str, u))}
        unit.update({"n": len(vs)} if vs == list(range(1, len(vs) + 1)) else {"verses": [str(v) for v in vs]})
        units.append(unit)
    books = {} if depth < 3 else {str(b): f"{levels[0].capitalize()} {b}" for b in sorted({u[0] for u in by_unit})}
    spine = {"corpus": corpus, "levels": levels, "units": units, "sections": [], "books": books}
    return spine, [(f"{corpus}:{'.'.join(map(str, p))}", t) for p, t in rows]


# ------------------------------------------------------------------------------------------------ hub lexicon
def hub_lexicon(root: Path) -> dict[str, tuple[str, str, str]]:
    """surface form → (hub id, kind, label) from the curated hubs and bridges/hubs.json; forms claimed by two hubs
    are dropped."""
    from .bridges import HUBS
    from .itihasa.tag import STOPWORDS, inflect, tok_norm

    entries: list[tuple[str, str, str, list[str]]] = [(f"canon:{k}/{s}", k, lab, keys) for k, s, lab, keys, _ in HUBS]
    hp = root / "bridges/hubs.json"
    if hp.exists():
        for h in read_json(hp)["hubs"]:
            if h["kind"] in HUB_KINDS:
                entries.append((h["id"], h["kind"], h["label"], h.get("keys") or [h["label"]]))
    owners: dict[str, set[str]] = defaultdict(set)
    meta: dict[str, tuple[str, str, str]] = {}
    for hid, kind, label, keys in entries:
        if kind not in HUB_KINDS:
            continue
        meta[hid] = (hid, kind, label)
        for k in keys:
            k = re.sub(r"\s*\([^()]*\)\s*$", "", k).strip()
            if " " in k or "," in k or not k:
                continue
            for f in inflect(k.lower()):
                if len(f) >= MIN_FORM and f not in STOPWORDS:
                    owners[tok_norm(f)].add(hid)
    return {f: meta[next(iter(h))] for f, h in owners.items() if len(h) == 1}


def tag_hubs(pid: str, loci: list[tuple[str, str]], lex: dict) -> tuple[list[dict], list[dict], list[dict]]:
    from .itihasa.tag import tok_norm

    first: dict[str, tuple[str, str]] = {}
    count: Counter = Counter()
    edges: dict[tuple[str, str], str] = {}
    hub_of: dict[str, tuple[str, str, str]] = {}
    forms: dict[str, set[str]] = defaultdict(set)
    for loc, text in loci:
        for m in _TOKEN.finditer((text or "").lower()):
            hit = lex.get(tok_norm(m.group()))
            if not hit:
                continue
            hid, kind, _ = hit
            nid = f"{pid}:{kind}/{hid.split('/', 1)[1]}"
            q = m.group().strip("'’")
            hub_of[nid] = hit
            forms[nid].add(q)
            if (loc, nid) not in edges:
                edges[(loc, nid)] = q
                count[nid] += 1
            first.setdefault(nid, (loc, q))
    nodes = [{"id": nid, "kind": hub_of[nid][1], "label": hub_of[nid][2], "basis": "text",
              "prov": [{"locus": first[nid][0], "quote": first[nid][1], "by": "new-text"}],
              "props": {"layer": "structural", "discovered": "new-text:hub-lexicon", "hub": hub_of[nid][0],
                        "mentions": count[nid]}} for nid in sorted(first)]
    m_edges = [{"s": loc, "p": "MENTIONS", "t": nid, "basis": "derived", "status": "auto",
                "prov": [{"locus": loc, "quote": q, "by": "new-text"}],
                "props": {"layer": "structural", "method": "hub-lexicon"}} for (loc, nid), q in edges.items()]
    reg = [{"id": n["id"], "label": n["label"], "kind": n["kind"], "aliases": [
        {"a": f, "t": "inflected", "lang": "sa"} for f in sorted(forms[n["id"]]) if f != n["label"].lower()]}
           for n in nodes]
    return nodes, m_edges, reg


# ------------------------------------------------------------------------------------------------ command
def _read_source(src: str, slug: str, root: Path) -> tuple[str, str, str]:
    """→ (text, sha256, retrieved-from). URLs are downloaded into data/raw/<slug>/ (gitignored)."""
    raw_dir = root / "data/raw" / slug
    if re.match(r"^https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": "visvarupa-new-text"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        raw_dir.mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^A-Za-z0-9._-]", "_", src.rsplit("/", 1)[-1]) or "source.txt"
        (raw_dir / name).write_bytes(data)
        where = src
    else:
        p = Path(src)
        data = p.read_bytes()
        raw_dir.mkdir(parents=True, exist_ok=True)
        if p.resolve() != (raw_dir / p.name).resolve():
            shutil.copyfile(p, raw_dir / p.name)
        where = p.name
    return data.decode("utf-8-sig"), hashlib.sha256(data).hexdigest(), where


def new_text(slug: str, title: str, pack_id: str | None = None, corpus: str | None = None,
             levels: list[str] | None = None, tradition: str = "", from_text: str | None = None,
             licence: str = "", redistribute: bool = False, author: str | None = None,
             source_title: str | None = None, source_url: str | None = None) -> dict:
    if not SLUG_RE.match(slug):
        raise ValueError(f"slug must match {SLUG_RE.pattern}: {slug!r}")
    pid = pack_id or re.sub(r"[^a-z0-9]", "", slug)[:10]
    if not ID_RE.match(pid):
        raise ValueError(f"pack id {pid!r} must match {ID_RE.pattern} (pass --id)")
    root = repo_root()
    verses: list[tuple[tuple[int, ...], str]] = []
    text = sha = where = None
    if from_text:
        text, sha, where = _read_source(from_text, slug, root)
        kind = "jsonl" if from_text.endswith(".jsonl") else "tsv" if from_text.endswith(".tsv") else "text"
        verses = parse_text(text, kind)
        if not verses:
            raise ValueError("no verses found: mark each verse with a trailing ‘॥ 1.1 ॥’ / ‘// 1.1 //’, or use .tsv/.jsonl")
        depth = max(len(p) for p, _ in verses)
        levels = levels or DEFAULT_LEVELS.get(depth if depth > 1 else 2, DEFAULT_LEVELS[3])
    res = new_pack(slug, pid, title, corpus, tradition, levels)
    pack = root / "packs" / slug
    corpus = res["corpus"]
    out = {**res, "verses": 0, "units": 0, "hub_nodes": 0, "mentions": 0, "passages": 0}
    if not from_text:
        return out
    spine, loci = build_spine(corpus, levels, verses)
    write_json(pack / "corpus" / f"{corpus}.structure.json", spine)
    man = read_json(pack / "manifest.json")
    sid = f"src:{slugify(slug)}-text"
    man["sources"] = [{k: v for k, v in {
        "id": sid, "role": "primary-text", "lang": "sa", "title": source_title or f"{title} (Sanskrit)",
        "url": source_url or (where if where and where.startswith("http") else None),
        "licence": licence or "unknown – confirm before redistributing (kept local until then)",
        "redistribute": bool(redistribute and licence), "sha256": sha, "author": author,
        "retrieved": dt.date.today().isoformat(),
        "notes": f"ingested by visvarupa new-text from {where}; Devanāgarī/IAST by deterministic transliteration",
    }.items() if v is not None}]
    man["corpora"][0]["sources"] = [sid]
    man["corpora"][0]["edition"] = source_title or man["corpora"][0]["edition"]
    if redistribute and licence:
        man["corpora"][0]["passages"] = f"corpus/{corpus}"
        by_book: dict[str, list] = defaultdict(list)
        for loc, t in loci:
            by_book[loc.split(":")[1].split(".")[0]].append({"locus": loc, "sa": t, "dev": iast_to_dev(t)})
        for b, recs in by_book.items():
            write_jsonl(pack / "corpus" / corpus / f"{b}.jsonl", recs)
        out["passages"] = len(loci)
    nodes, m_edges, reg = tag_hubs(pid, loci, hub_lexicon(root))
    if nodes:
        write_jsonl(pack / "nodes" / "hub-linked.jsonl", nodes, sort_key="id")
        write_jsonl(pack / "edges" / "mentions.jsonl", m_edges)
        write_json(pack / "alias_registry.json", {"contract": "visvarupa.aliases/1", "entities": reg})
    man["coverage"] = {"layers": ["L1 spine", "L2 hub-linked figures and ideas (new-text lexicon)"],
                       "pending": "the text's own figures, relations and teachings (see README checklist)"}
    write_json(pack / "manifest.json", man)
    out.update({"verses": len(loci), "units": len(spine["units"]), "hub_nodes": len(nodes), "mentions": len(m_edges),
                "levels": levels, "sha256": sha, "redistribute": man["sources"][0]["redistribute"],
                "next": [f"uv run visvarupa validate packs/{slug}", "uv run visvarupa build-bridges",
                         "uv run visvarupa validate bridges", "uv run visvarupa compile"]})
    return out
