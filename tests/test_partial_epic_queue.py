"""A fresh contributor checkout must not reclaim or erase published extraction."""

import json

import duckdb
import pytest
from visvarupa.itihasa.promote import promote_into
from visvarupa.itihasa.stage import _schema
from visvarupa.itihasa.workqueue import EPIC, _build, claim, published_batches
from visvarupa.util import read_json, read_jsonl, write_json, write_jsonl


def _repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text("[project]\nname='test'\n", encoding="utf-8")
    root = tmp_path / "packs/mahabharata"
    root.mkdir(parents=True)
    write_json(root / "alias_registry.json", {"entities": []})
    write_json(root / "corpus/mbh.structure.json", {"levels": ["parvan", "adhyaya", "shloka"],
                                                "units": [], "books": {"1": "Test"}})
    return root


def _edge(predicate, run, locus):
    return {"s": "mbh:person/a", "p": predicate, "t": "mbh:person/b", "basis": "text",
            "conf": 0.9, "status": "auto", "props": {"layer": "causal"},
            "prov": [{"locus": locus, "quote": "fixture words", "run": run}], "why": "Test relationship."}


def test_fresh_queue_skips_published_batches(tmp_path, monkeypatch):
    root = _repo(tmp_path, monkeypatch)
    write_jsonl(root / "edges/extracted-01.jsonl", [_edge("FATHER_OF", "mbh-01-001", "mbh:1.1.1")])
    con = duckdb.connect(":memory:")
    _schema(con)
    con.execute("CREATE TABLE mentions(corpus VARCHAR, book INTEGER, chapter INTEGER, verse INTEGER, "
                "locus VARCHAR, surface VARCHAR, entity_ids VARCHAR, status VARCHAR, weights VARCHAR)")
    con.execute("CREATE TABLE segments(corpus VARCHAR, from_locus VARCHAR, to_locus VARCHAR, "
                "speaker_id VARCHAR, speaker_raw VARCHAR, addressee_id VARCHAR)")
    con.execute("CREATE TABLE triggers(corpus VARCHAR, book INTEGER, chapter INTEGER, mechanic VARCHAR, hits INTEGER)")
    con.execute("INSERT INTO books VALUES ('mbh',1,'Test',2,2)")
    for chapter in (1, 2):
        con.execute("INSERT INTO chapters VALUES ('mbh',1,?,1,NULL)", [chapter])
        con.execute("INSERT INTO verses(corpus,book,chapter,verse,locus,iast) VALUES ('mbh',1,?,1,?,?)",
                    [chapter, f"mbh:1.{chapter}.1", "fixture words"])
    _build(con, "mahabharata", EPIC["mahabharata"])
    con.close()
    assert published_batches(root) == {"mbh-01-001"}
    state = read_json(tmp_path / "workqueue/mahabharata/state.json")
    assert state["batches"]["mbh-01-001"]["status"] == "done"
    result = claim("mahabharata", n=2, agent="test", priority="causal", book=1)
    assert [r["batch"] for r in result["claimed"]] == ["mbh-01-002"]


def test_partial_promotion_preserves_published_and_replaces_local_run(tmp_path, monkeypatch):
    root = _repo(tmp_path, monkeypatch)
    old = _edge("FATHER_OF", "mbh-01-001", "mbh:1.1.1")
    write_jsonl(root / "edges/extracted-01.jsonl", [old])
    write_jsonl(root / "nodes/extracted-person.jsonl", [
        {"id": f"mbh:person/{slug}", "kind": "person", "label": label, "basis": "text",
         "prov": old["prov"], "props": {"layer": "extracted"}}
        for slug, label in (("a", "Alice"), ("b", "Bob"))])
    qd = tmp_path / "workqueue/mahabharata"
    output = qd / "out/mbh-01-002.json"
    state = {"corpus": "mbh", "batches": {
        f"mbh-01-00{i}": {"status": "done", "priority": "normal", "book": 1,
                          "from": f"mbh:1.{i}.1", "out": f"workqueue/mahabharata/out/mbh-01-00{i}.json"}
        for i in (1, 2)}}
    write_json(qd / "state.json", state)
    data = {"extractor": "test", "prompt_version": "itihasa-v1", "new_entities": [], "claims": [
        {"s": "@1", "p": "SPOUSE_OF", "t": "@2", "locus": "mbh:1.2.1", "quote": "fixture words",
         "conf": 0.9, "why": "Test relationship."}]}
    write_json(output, data)
    write_json(output.with_suffix(".handles.json"), {"@1": "mbh:person/a", "@2": "mbh:person/b"})
    result = promote_into("mahabharata", root, "mbh", "mbh", qd)
    assert result["retained_edges"] == 1 and result["edges"] == 2
    edges = list(read_jsonl(root / "edges/extracted-01.jsonl"))
    assert old in edges
    snapshot = (root / "edges/extracted-01.jsonl").read_bytes()
    promote_into("mahabharata", root, "mbh", "mbh", qd)
    assert snapshot == (root / "edges/extracted-01.jsonl").read_bytes()
    data["claims"] = []
    write_json(output, data)
    promote_into("mahabharata", root, "mbh", "mbh", qd)
    assert list(read_jsonl(root / "edges/extracted-01.jsonl")) == [old]
    assert read_json(root / "coverage.json")["totals"]["done"] == 2
    snapshot = (root / "edges/extracted-01.jsonl").read_bytes()
    output.write_text("{invalid", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        promote_into("mahabharata", root, "mbh", "mbh", qd)
    assert snapshot == (root / "edges/extracted-01.jsonl").read_bytes()
