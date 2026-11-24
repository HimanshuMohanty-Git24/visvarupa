"""Cross-pack bridge engine: `visvarupa build-bridges` and `visvarupa validate bridges`.

Packs never link to each other pairwise. They meet only at
  * hub nodes (bridges/hubs.json: canon:<kind>/<slug>) – shared concepts, figures, places, texts – via
    INSTANCE_OF (concepts) / SAME_AS (persons, places) membership links, and
  * textual links between verse addresses (Gītā ⊂ Bhīṣmaparvan, Rāmopākhyāna, Upaniṣad ↔ Veda/Gītā parallels,
    Trika commentary on the Gītā).
Every endpoint must resolve to a real node or spine verse in its pack (validated in CI).
"""

from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from .contract import load_pack
from .gates import SpineIndex, merge_ontology
from .ids import IdError, is_entity, is_locus, parse_locus
from .translit import match_key, readable_fold, slugify
from .util import read_json, read_jsonl, repo_root, write_json

HUB_PREDICATES = {"INSTANCE_OF", "SAME_AS", "AUTHOR_OF"}
TEXT_PREDICATES = {"PARALLEL", "QUOTES", "CITES", "CONTAINS_TEXT", "RETELLS", "COMMENTS_ON", "DERIVED_FROM",
                   "RELATED_TO"}
BRIDGE_ONTOLOGY = {
    "contract": "visvarupa.ontology/1", "id": "bridges",
    "predicates": {
        "INSTANCE_OF": {"from": "pack concept", "to": "hub", "notes": "pack concept is an instance of the shared idea"},
        "SAME_AS": {"from": "pack entity", "to": "hub", "notes": "pack person/place is the shared figure/place"},
        "AUTHOR_OF": {"from": "pack person", "to": "hub text", "notes": "the person composed the shared text "
                      "(text hubs have authors, not instances)"},
        "PARALLEL": {"from": "locus", "to": "locus", "notes": "props.kind identical|variant|parallel|echo"},
        "QUOTES": {"from": "locus", "to": "locus"}, "CITES": {"from": "locus", "to": "locus"},
        "CONTAINS_TEXT": {"from": "locus range", "to": "locus range"},
        "RETELLS": {"from": "locus range", "to": "locus range"},
        "COMMENTS_ON": {"from": "hub text", "to": "locus range"},
        "DERIVED_FROM": {"from": "locus", "to": "locus"}, "RELATED_TO": {"from": "any", "to": "any"},
    },
}

# curated hubs: (kind, slug, label, keys, member kinds)
HUBS: list[tuple] = [
    ("concept", "dharma", "Dharma", ["dharma"], ["concept"]),
    ("concept", "atman", "Ātman", ["ātman", "ātmā", "ātma"], ["concept"]),
    ("concept", "brahman", "Brahman", ["brahman", "brahma"], ["concept"]),
    ("concept", "karman", "Karma", ["karman", "karma"], ["concept"]),
    ("concept", "moksha", "Mokṣa", ["mokṣa", "mukti"], ["concept"]),
    ("concept", "maya", "Māyā", ["māyā"], ["concept"]),
    ("concept", "yoga", "Yoga", ["yoga"], ["concept"]),
    ("concept", "shakti", "Śakti", ["śakti"], ["concept"]),
    ("concept", "spanda", "Spanda", ["spanda"], ["concept"]),
    ("concept", "purusha", "Puruṣa", ["puruṣa"], ["concept", "person"]),
    ("concept", "prakriti", "Prakṛti", ["prakṛti"], ["concept"]),
    ("concept", "yajna", "Yajña", ["yajña"], ["concept"]),
    ("person", "hanuman", "Hanumān", ["hanūmat", "hanumat", "hanumān", "hanūmān"], ["person"]),
    ("person", "parashurama", "Paraśurāma", ["paraśurāma", "jāmadagnya"], ["person"]),
    ("person", "vyasa", "Vyāsa", ["vyāsa", "kṛṣṇa dvaipāyana", "bādarāyaṇa"], ["person"]),
    ("person", "narada", "Nārada", ["nārada"], ["person"]),
    ("person", "jambavan", "Jāmbavān", ["jāmbavat", "jāmbavān"], ["person"]),
    ("person", "krishna", "Kṛṣṇa", ["kṛṣṇa", "śrīkṛṣṇa", "sri krishna", "vāsudeva"], ["person"]),
    ("person", "rama", "Rāma", ["rāma", "dāśarathi"], ["person"]),
    ("person", "shiva", "Śiva", ["śiva", "maheśvara", "mahādeva", "rudra"], ["person", "concept"]),
    ("person", "indra", "Indra", ["indra"], ["person"]),
    ("person", "agni", "Agni", ["agni"], ["person"]),
    ("person", "vasishtha", "Vasiṣṭha", ["vasiṣṭha"], ["person"]),
    ("person", "vishvamitra", "Viśvāmitra", ["viśvāmitra"], ["person"]),
    ("place", "ayodhya", "Ayodhyā", ["ayodhyā"], ["place"]),
    ("place", "mithila", "Mithilā", ["mithilā"], ["place"]),
    ("place", "kurukshetra", "Kurukṣetra", ["kurukṣetra"], ["place"]),
    ("place", "hastinapura", "Hastināpura", ["hastināpura", "hāstinapura"], ["place"]),
    ("place", "lanka", "Laṅkā", ["laṅkā"], ["place"]),
    ("place", "dandakaranya", "Daṇḍakāraṇya", ["daṇḍaka", "daṇḍakāraṇya"], ["place"]),
    ("place", "kashi", "Kāśī", ["kāśī", "vārāṇasī"], ["place"]),
    ("place", "kailasa", "Kailāsa", ["kailāsa"], ["place"]),
]
CROSS_KIND_PACKS = {"canon:person/shiva": {"trika"}, "canon:concept/purusha": {"veda"}}
TEXT_HUBS = [("text", "gitartha-sangraha", "Gītārthasaṅgraha",
              "Abhinavagupta's commentary on the Bhagavad Gītā (Kashmir recension) – the Trika reading of the Gītā")]
TEXT_HUB_AUTHORS = {"canon:text/gitartha-sangraha": ["trika:person/abhinavagupta"]}


AUTO_HUB_KINDS = {"person", "place", "concept"}
AUTO_HUB_MIN_KEY = 4
AUTO_HUB_STOP = {"other", "loka", "deva", "devi", "raja", "rajan", "brahmana", "rishi", "muni", "asura"}
_PAREN_GLOSS = re.compile(r"\s*\([^()]*\)\s*$")
_TATTVA = re.compile(r"\s*(tattva|tattvam)\s*(\(\d+\))?\s*$", re.IGNORECASE)


def hub_key(s: str) -> str:
    return match_key(readable_fold(s))


def _packs() -> dict[str, dict]:
    """pack id → {slug, nodes{id: node}, spine index, corpora, aliases}"""
    out = {}
    for mp in sorted((repo_root() / "packs").glob("*/manifest.json")):
        pk = load_pack(mp.parent, with_passages=False)
        if not pk.manifest:
            continue
        merge_ontology(pk)
        names = defaultdict(set)
        for _, _, n in pk.nodes:
            for x in (n.label, n.en, n.sa):
                if x:
                    names[n.id].add(x)
        if pk.aliases:
            for ae in pk.aliases.entities:
                for a in ae.aliases:
                    if not a.ambiguous:
                        names[ae.id].add(a.a)
        out[pk.manifest.id] = {"slug": pk.manifest.slug, "nodes": {n.id: n for _, _, n in pk.nodes},
                               "spine": SpineIndex(pk), "corpora": {c.id for c in pk.manifest.corpora},
                               "names": names, "edges": [e for _, _, e in pk.edges]}
    return out


def _first_locus(node) -> str | None:
    return next((p.locus for p in node.prov if p.locus), None)


def build_bridges() -> dict:
    packs = _packs()
    hubs: dict[str, dict] = {}
    links: list[dict] = []
    stats: Counter = Counter()

    # ---- hub membership (curated) -------------------------------------------------------------------
    def members_for(keys: set[str], kinds: list[str], hub_kind: str, hid: str) -> list[tuple[str, str]]:
        res = []
        for pid, P in packs.items():
            for nid, n in P["nodes"].items():
                if n.kind not in kinds:
                    continue
                # cross-kind membership only where intended (Trika's Śiva tattva, the Vedic Puruṣa) – never
                # e.g. a Vedic concept merely glossed "śiva" (auspicious)
                if n.kind != hub_kind and pid not in CROSS_KIND_PACKS.get(hid, set()):
                    continue
                names = P["names"].get(nid, ())
                variants = {x for x in names} | {_TATTVA.sub("", x) for x in names}  # "Śakti Tattva (2)" → Śakti
                if any(hub_key(x) in keys for x in variants if x):
                    res.append((pid, nid))
        return res

    for kind, slug, label, keys, mkinds in HUBS:
        hid = f"canon:{kind}/{slug}"
        mem = members_for({hub_key(k) for k in keys}, mkinds, kind, hid)
        hubs[hid] = {"id": hid, "kind": kind, "label": label, "keys": keys, "origin": "curated",
                     "packs": sorted({p for p, _ in mem})}
        for pid, nid in mem:
            n = packs[pid]["nodes"][nid]
            loc = _first_locus(n)
            if not loc:
                continue
            links.append({"s": nid, "p": "INSTANCE_OF" if kind == "concept" else "SAME_AS", "t": hid,
                          "kind": "hub", "basis": "derived", "prov": [{"locus": loc}],
                          "why": f"{n.label} ({pid}) ↔ shared {kind} {label}", "method": "label-key"})
    # ---- automatic cross-text hubs: a concept / figure / place named in ≥ 2 Sacred Texts --------------------
    # Key = kind + spelling-neutral name (parenthetical gloss and "-tattva" stripped: "prāṇa (breath)" = "Prāṇa").
    # Curated hubs win; a name with two candidates inside one text is skipped (never silently merged). Concept
    # hubs are `auto`; person/place hubs across texts are `review` – the same name in two texts is not proof of
    # one figure (Bharata the Kuru ancestor vs Bharata, Rāma's brother). The two epics keep their own origin.
    order = [x for x in ("mbh", "ram", "veda", "gita", "upan", "trika") if x in packs] + \
        sorted(set(packs) - {"mbh", "ram", "veda", "gita", "upan", "trika"})
    by_key: dict[tuple, dict] = defaultdict(lambda: defaultdict(list))
    for pid in order:
        for nid, n in packs[pid]["nodes"].items():
            if n.kind not in AUTO_HUB_KINDS:
                continue
            if n.kind != "concept" and n.basis == "editorial" and pid in ("mbh", "ram"):
                continue  # extractor-coined epic figures need a text basis to found a hub
            base = _PAREN_GLOSS.sub("", _TATTVA.sub("", n.label)).strip()
            k = hub_key(base)
            if len(k) < AUTO_HUB_MIN_KEY or k in AUTO_HUB_STOP:
                continue
            by_key[(n.kind, k)][pid].append((nid, base))
    taken = {lk["s"] for lk in links}
    for (kind, k), per in sorted(by_key.items()):
        if len(per) < 2 or any(len(v) != 1 for v in per.values()):
            continue
        ids = [v[0][0] for v in per.values()]
        if any(i in taken for i in ids):
            continue
        first_pid = next(pid for pid in order if pid in per)
        base = per[first_pid][0][1]
        label = base[:1].upper() + base[1:] if kind == "concept" else base
        hid = f"canon:{kind}/{slugify(label)}"
        if hid in hubs:
            continue
        epics_only = set(per) == {"mbh", "ram"}
        origin = "auto-epics" if epics_only and kind != "concept" else "auto-cross-text"
        status = "auto" if kind == "concept" or epics_only else "review"
        hubs[hid] = {"id": hid, "kind": kind, "label": label, "keys": [label], "origin": origin,
                     "packs": sorted(per)}
        for pid in sorted(per):
            nid = per[pid][0][0]
            loc = _first_locus(packs[pid]["nodes"][nid])
            if not loc:
                continue
            links.append({"s": nid, "p": "INSTANCE_OF" if kind == "concept" else "SAME_AS", "t": hid,
                          "kind": "hub", "basis": "derived", "status": status, "prov": [{"locus": loc}],
                          "why": f"{label}: named in {len(per)} Sacred Texts" + (
                              "" if status == "auto" else " (same name; identity not yet verified)"),
                          "method": "label-key"})
            taken.add(nid)
        stats["auto_hubs"] += 1
        stats[f"auto_hubs:{origin}:{kind}"] += 1

    # ---- 1. Gītā ⊂ Bhīṣmaparvan ---------------------------------------------------------------------
    tsv = repo_root() / "bridges/align/gita~bhishma.tsv"
    gita_pairs = []
    if tsv.exists():
        with open(tsv, encoding="utf-8") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                gita_pairs.append(r)
                links.append({"s": r["bg"], "p": "PARALLEL", "t": r["mbh"], "kind": "textual", "basis": "text",
                              "prov": [{"locus": r["bg"]}, {"locus": r["mbh"]}],
                              "props": {"kind": "identical" if r["method"] == "exact" else "variant",
                                        "score": float(r["score"])}, "method": "gita-bhishma-align"})
    if gita_pairs:
        def sk(x):
            return parse_locus(x).sort_key
        bg_sorted = sorted((r["bg"] for r in gita_pairs), key=sk)
        mb_sorted = sorted((r["mbh"] for r in gita_pairs), key=sk)
        links.append({"s": mb_sorted[0], "s_to": mb_sorted[-1], "p": "CONTAINS_TEXT", "t": bg_sorted[0],
                      "t_to": bg_sorted[-1], "kind": "textual", "basis": "text",
                      "prov": [{"locus": mb_sorted[0]}, {"locus": bg_sorted[0]}],
                      "why": "The Bhagavad Gītā is Bhīṣmaparvan adhyāyas 23–40 of the BORI Critical Edition.",
                      "method": "gita-bhishma-align"})
    # ---- 2. Rāmopākhyāna → Rāmāyaṇa ----------------------------------------------------------------
    ropa = repo_root() / "bridges/textual/ramopakhyana.jsonl"
    if ropa.exists() and "ram" in packs:
        r = next(read_jsonl(ropa))
        vr_units = packs["ram"]["spine"].units.get("vr", {})
        last_unit = max(vr_units, key=lambda u: tuple(int(x) for x in u.split(".")))
        last_v = max(vr_units[last_unit], key=int)
        links.append({"s": r["s"], "s_to": r["s_to"], "p": "RETELLS", "t": "vr:1.1.1",
                      "t_to": f"vr:{last_unit}.{last_v}", "kind": "textual", "basis": "text",
                      "prov": [{"locus": r["s"]}], "why": r["why"], "method": r.get("method"),
                      "status": "auto"})
    # ---- 3. Upaniṣad cross-canon candidates ---------------------------------------------------------
    cand = repo_root() / "packs/upanishads/bridge_candidates.jsonl"
    cstats = Counter()
    if cand.exists():
        for c in read_jsonl(cand):
            s, t = c["s"], c["t_ref"]
            if c.get("inverse"):
                s, t = t, s
            ok, why = _resolves(s, packs), _resolves(t, packs)
            if ok and why:
                links.append({"s": s, "p": c["p"], "t": t, "kind": "textual", "basis": "text",
                              "prov": [{"locus": x} for x in (s, t) if is_locus(x)],
                              "props": {k: c[k] for k in ("kind", "orig") if k in c}, "why": c.get("why"),
                              "method": "upasarathi-candidate"})
                cstats["verified"] += 1
            else:
                cstats["unresolved:" + (t.split(":")[0] if not why else s.split(":")[0])] += 1
    # ---- 4. Kashmir Śaivism ↔ Gītā: Abhinavagupta's Gītārthasaṅgraha -----------------------------------
    for kind, slug, label, desc in TEXT_HUBS:
        hid = f"canon:{kind}/{slug}"
        hubs[hid] = {"id": hid, "kind": kind, "label": label, "keys": [label], "origin": "curated",
                     "desc": desc, "packs": []}
        if "gita" in packs:
            units = packs["gita"]["spine"].units.get("bg", {})
            last = max(units, key=int)
            links.append({"s": hid, "p": "COMMENTS_ON", "t": "bg:1.1", "t_to": f"bg:{last}.{max(units[last], key=int)}",
                          "kind": "textual", "basis": "editorial", "status": "review",
                          "prov": [{"locus": "bg:1.1"}],
                          "cite": "Abhinavagupta, Gītārthasaṅgraha (comments on the Kashmir recension; verse "
                                  "numbering differs slightly from the vulgate)",
                          "why": "Abhinavagupta reads the Gītā through Trika (Pratyabhijñā) doctrine.",
                          "method": "curated"})
            hubs[hid]["packs"].append("gita")
        if "trika" in packs:
            for nid, n in packs["trika"]["nodes"].items():
                if n.kind == "concept" and any(hub_key(x) in {hub_key("pratyabhijñā"), hub_key("pratyabhijna")}
                                               for x in packs["trika"]["names"].get(nid, ())):
                    links.append({"s": hid, "p": "RELATED_TO", "t": nid, "kind": "textual", "basis": "editorial",
                                  "status": "review", "prov": [{"locus": _first_locus(n)}],
                                  "cite": "Abhinavagupta, Gītārthasaṅgraha",
                                  "why": "The commentary interprets the Gītā as Pratyabhijñā (recognition) doctrine.",
                                  "method": "curated"})
                    hubs[hid]["packs"].append("trika")
                    break
        for aid in TEXT_HUB_AUTHORS.get(hid, []):  # the author is the text hub's member in his own pack
            pid = aid.split(":", 1)[0]
            n = packs.get(pid, {}).get("nodes", {}).get(aid)
            if n is None:
                continue
            links.append({"s": aid, "p": "AUTHOR_OF", "t": hid, "kind": "hub", "basis": "editorial",
                          "status": "review", "prov": [{"locus": _first_locus(n)}],
                          "cite": f"{n.label}, {label} (standard attribution; the work names its author)",
                          "why": f"{n.label} composed the {label}; in this pack he is attested by his own "
                                 "signature verse.", "method": "curated"})
            hubs[hid]["packs"].append(pid)

    # ---- write ---------------------------------------------------------------------------------------
    links = _dedupe(links)
    hubs_out = sorted(hubs.values(), key=lambda h: h["id"])
    for h in hubs_out:
        mem = {lk["s"].split(":")[0] for lk in links if lk["t"] == h["id"]} | set(h["packs"])
        h["packs"] = sorted(mem)
    write_json(repo_root() / "bridges/ontology.json", BRIDGE_ONTOLOGY)
    write_json(repo_root() / "bridges/hubs.json", {"contract": "visvarupa.hubs/1", "hubs": hubs_out})
    write_json(repo_root() / "bridges/links.json", {"contract": "visvarupa.links/1", "links": links})
    kinds = Counter((lk["kind"], lk["p"]) for lk in links)
    # count by actual member nodes (as `validate bridges` and the web do); text hubs such as the
    # Gītārthasaṅgraha join packs through textual links instead and are not counted here
    member_packs: dict[str, set] = defaultdict(set)
    for lk in links:
        if lk["kind"] == "hub":
            member_packs[lk["t"]].add(lk["s"].split(":")[0])
    multi = [h for h in hubs_out if len(member_packs[h["id"]]) >= 2]
    return {"hubs": len(hubs_out), "hubs_spanning_2plus_packs": len(multi), "auto_hubs": stats["auto_hubs"],
            "auto_hubs_by": {k.split(":", 1)[1]: v for k, v in sorted(stats.items()) if k.startswith("auto_hubs:")},
            "links": len(links), "by_kind_predicate": {f"{k}:{p}": n for (k, p), n in sorted(kinds.items())},
            "upanishad_candidates": dict(cstats),
            "hub_packs": {h["id"]: h["packs"] for h in hubs_out if h["origin"] == "curated"}}


def _resolves(ref: str, packs: dict) -> bool:
    if is_locus(ref):
        try:
            c = parse_locus(ref).corpus
        except IdError:
            return False
        return any(c in P["corpora"] and P["spine"].has(str(parse_locus(ref).without_pada())) for P in packs.values())
    if is_entity(ref):
        pid = ref.split(":", 1)[0]
        return pid in packs and ref in packs[pid]["nodes"]
    return False


def _dedupe(links: list[dict]) -> list[dict]:
    seen, out = set(), []
    for lk in links:
        k = (lk["s"], lk["p"], lk["t"], lk.get("s_to"), lk.get("t_to"))
        if k in seen:
            continue
        seen.add(k)
        out.append(lk)
    return sorted(out, key=lambda lk: (lk["kind"], lk["p"], lk["s"], lk["t"]))


# ------------------------------------------------------------------------------------------------ validate
def validate_bridges(root: Path | None = None) -> tuple[list[dict], dict]:
    root = root or repo_root() / "bridges"
    packs = _packs()
    issues: list[dict] = []

    def err(code: str, msg: str, sev: str = "error") -> None:
        issues.append({"gate": "B", "severity": sev, "code": code, "msg": msg})

    hubs_doc = read_json(root / "hubs.json")
    links = read_json(root / "links.json")["links"]
    hub_ids = Counter(h["id"] for h in hubs_doc["hubs"])
    for h, c in hub_ids.items():
        if c > 1:
            err("dup-hub", f"{h} defined {c}×")
        if not re.match(r"^canon:[a-z_]+/[a-z0-9-]+$", h):
            err("hub-id", f"bad hub id {h}")
    seen = Counter()
    members = defaultdict(set)
    for i, lk in enumerate(links):
        p = lk.get("p")
        if p not in HUB_PREDICATES | TEXT_PREDICATES:
            err("predicate", f"link {i}: unknown predicate {p}")
        for end in ("s", "s_to", "t", "t_to"):
            ref = lk.get(end)
            if ref is None:
                continue
            if ref.startswith("canon:"):
                if ref not in hub_ids:
                    err("hub-missing", f"link {i}: {ref} not in hubs.json")
            elif not _resolves(ref, packs):
                err("unresolved", f"link {i}: {end}={ref} does not resolve to a node/verse in its pack")
        for a, b in (("s", "s_to"), ("t", "t_to")):
            if lk.get(b) and lk.get(a) and is_locus(lk[a]) and is_locus(lk[b]):
                if parse_locus(lk[a]).corpus != parse_locus(lk[b]).corpus or \
                        parse_locus(lk[b]).sort_key < parse_locus(lk[a]).sort_key:
                    err("range", f"link {i}: bad range {lk[a]}→{lk[b]}")
        for pr in lk.get("prov", []):
            if pr.get("locus") and not _resolves(pr["locus"], packs):
                err("prov", f"link {i}: prov locus {pr['locus']} not in any spine")
        if not lk.get("prov") and not lk.get("cite"):
            err("no-prov", f"link {i}: needs prov or cite")
        if p in HUB_PREDICATES:
            if not lk["t"].startswith("canon:"):
                err("pairwise", f"link {i}: {p} must target a hub (no pack↔pack identity links)")
            else:
                members[lk["t"]].add(lk["s"].split(":")[0])
        if lk.get("kind") == "textual" and is_locus(lk.get("s", "")) and is_locus(lk.get("t", "")):
            sp = next((pid for pid, P in packs.items() if parse_locus(lk["s"]).corpus in P["corpora"]), None)
            tp = next((pid for pid, P in packs.items() if parse_locus(lk["t"]).corpus in P["corpora"]), None)
            if sp == tp:
                err("same-pack", f"link {i}: textual bridge inside one pack ({sp})", "warn")
        seen[(lk["s"], p, lk["t"], lk.get("s_to"), lk.get("t_to"))] += 1
    for k, c in seen.items():
        if c > 1:
            err("dup-link", f"{k} appears {c}×")
    for h in hub_ids:
        n = len(members.get(h, set()) | {lk["s"].split(":")[0] for lk in links
                                          if lk["s"] == h for _ in [0]})
        if n == 0:
            err("hub-unused", f"{h} has no members", "warn")
    stats = {"hubs": len(hub_ids), "links": len(links),
             "hubs_2plus_packs": sum(1 for h in hub_ids if len(members.get(h, set())) >= 2),
             "by_predicate": dict(Counter(lk["p"] for lk in links)),
             "packs_connected": sorted({x for m in members.values() for x in m})}
    return issues, stats
