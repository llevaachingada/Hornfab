"""Immutable-corpus provenance tests for the literature index.

The contract under test: a ``head`` build answers from the pinned commit and from nowhere else,
``query`` answers from the frozen records stored in the database rather than from live YAML, drift
between the frozen set and the working tree is reported explicitly (added / modified / deleted),
publication is atomic, and ``doctor(strict=True)`` means something.

Each test builds a throwaway git repository in ``tmp_path``, commits state **A**, and then mutates
the worktree to state **B**. Offline, CPU only, no GPU, no network, no solver import.
"""
from __future__ import annotations

import json
import re
import sqlite3
import subprocess
from pathlib import Path

import pytest

from hornlab_search.research import literature as L

SOURCES = """
- id: SRC-A-1010000000001
  type: journal_article
  title: "Committed title A"
  year: 2019
  identity:
    doi: 10.1000/aaa.0001
    landing_url: https://example.org/a1
  access_status: abstract_seen
  rights: unknown
  what_source_actually_establishes: "Defines the alpha metric."
  what_it_does_not_establish: "Nothing about the beta target."
- id: SRC-KEELE-US4308932A
  type: patent
  title: "Bi-Radial Horn"
  year: 1982
  identity:
    patent_publication: US4308932A
  access_status: public_patent_text_and_drawings
  rights: public_document
"""

VOCABULARY = """
schema: hornfab-vocabulary-v1
concepts:
  - id: alpha_knob
    label: Alpha knob
    aliases: ["alpha"]
    provenance: derived
    forbidden_equivalences:
      - "alpha in family one == alpha in family two"
"""

METRICS = """
schema: hornfab-metrics-v1
metrics:
  - symbol: alpha_metric
    label: "Alpha metric"
    role: weighted_objective_term
    objective_versions: [11]
    claims: [KH-100]
    forbidden_equivalences: ["alpha_metric == DI"]
"""

ROUTES = """
schema: hornfab-research-routes-v1
routes:
  - id: route_alpha
    question: "What anchors the alpha knob?"
    triggers:
      terms: ["alpha"]
    required_source_ids: [SRC-A-1010000000001]
    contrary_source_ids: []
    historical_source_ids: []
    forbidden_equivalences: ["negative evidence may be dropped"]
    coverage: covered
    authorization: none
"""

CLAIM = """---
id: KH-100
short_title: Alpha is a blend amplitude
status: supported_with_scope
kind: implementation_behavior
statement: >
  alpha is a blend amplitude and not a coverage target.
scope:
  families: [one]
evidence:
  - relation: supports
    ref: SRC-A-1010000000001
    locator: "section 1"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
---

# KH-100

Body text about alpha.
"""

LEGACY_CLAIM = """---
id: KH-001
short_title: Keele mouth heuristic
status: source_verified
kind: empirical_design_heuristic
statement: >
  Mouth size follows the Keele relationship on the tested Bi-Radial geometry.
scope:
  families: [keele]
evidence:
  - relation: supports
    ref: SRC-KEELE-US4308932A
    locator: "patent text"
---

# KH-001

Body text about the mouth.
"""

DOSSIER = """# Alpha dossier

ALPHA-ONLY-TOKEN marks the committed dossier.
"""

SECOND = """# Second research note

BETA-SECOND-TOKEN lives in the second committed note.
"""


# --------------------------------------------------------------------- helpers

def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)
    assert r.returncode == 0, f"git {' '.join(args)} failed: {r.stderr}"
    return r.stdout


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _commit(root: Path, message: str) -> str:
    _git(root, "add", "-A")
    _git(root, "-c", "user.email=test@example.invalid", "-c", "user.name=Test",
         "commit", "-q", "-m", message)
    return _git(root, "rev-parse", "HEAD").strip()


def _make_repo(root: Path) -> str:
    _git(root, "init", "-q")
    _git(root, "config", "core.autocrlf", "false")
    _write(root, "docs/knowledge/sources.yaml", SOURCES)
    _write(root, "docs/knowledge/vocabulary.yaml", VOCABULARY)
    _write(root, "docs/knowledge/metrics.yaml", METRICS)
    _write(root, "docs/knowledge/research_routes.yaml", ROUTES)
    _write(root, "docs/knowledge/claims/KH-100_alpha.md", CLAIM)
    _write(root, "docs/knowledge/claims/KH-001_keele_mouth.md", LEGACY_CLAIM)
    _write(root, "docs/research/dossier.md", DOSSIER)
    _write(root, "docs/research/second.md", SECOND)
    return _commit(root, "A")


def _db_of(repo: Path, manifest: dict) -> Path:
    db = Path(manifest["db"])
    return db if db.is_absolute() else repo / db


def _meta(db: Path) -> dict:
    conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        return {k: v for k, v in conn.execute("select key,value from meta")}
    finally:
        conn.close()


def _directions(result: dict) -> dict[str, str]:
    return {change["path"]: change["direction"] for change in result["stale_paths"]}


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    _make_repo(root)
    return root


# --------------------------------------------------------------------- head vs worktree

def test_head_build_answers_from_the_commit_not_the_dirty_worktree(repo):
    """A head build freezes A. Mutating the worktree to B must never leak B into a query."""
    manifest = L.build_index(repo, source_mode="head")
    assert manifest["source_mode"] == "head"
    assert manifest["source_commit"] and len(manifest["source_commit"]) == 40
    assert manifest["counts"]["sources"] == 2

    # --- mutate the worktree (state B): a document and a registry record
    _write(repo, "docs/research/dossier.md", DOSSIER + "\nWORKTREE-ONLY-TOKEN\n")
    _write(repo, "docs/research/added_in_worktree.md",
           "# Added in the worktree\n\nADDED-ONLY-TOKEN\n")
    (repo / "docs/knowledge/claims/KH-100_alpha.md").unlink()
    _write(repo, "docs/knowledge/sources.yaml",
           SOURCES.replace('title: "Committed title A"', 'title: "WORKTREE title B"'))

    result = L.query("10.1000/aaa.0001", root=repo)
    source = next(h for h in result["required"] if h.get("id") == "SRC-A-1010000000001")
    assert source["title"] == "Committed title A", "query must answer with the committed value"
    assert "WORKTREE title B" not in json.dumps(result)
    assert "WORKTREE-ONLY-TOKEN" not in json.dumps(result)
    assert "ADDED-ONLY-TOKEN" not in json.dumps(result)

    # the drift is explicit, with a direction per path
    assert result["stale"] is True
    assert result["index"]["source_mode"] == "head"
    directions = _directions(result)
    assert directions["docs/knowledge/sources.yaml"] == "modified"
    assert directions["docs/research/dossier.md"] == "modified"
    assert directions["docs/research/added_in_worktree.md"] == "added"
    assert directions["docs/knowledge/claims/KH-100_alpha.md"] == "deleted"
    assert any("STALE" in w for w in result["warnings"])


def test_registry_record_added_only_in_the_worktree_is_not_in_a_head_build(repo):
    manifest = L.build_index(repo, source_mode="head")
    _write(repo, "docs/knowledge/sources.yaml", SOURCES + """
- id: SRC-B-1010000000999
  type: journal_article
  title: "Uncommitted record"
  year: 2024
  identity:
    doi: 10.1000/bbb.0999
  access_status: metadata_only
  rights: unknown
""")

    result = L.query("10.1000/bbb.0999", root=repo)
    assert all(h.get("id") != "SRC-B-1010000000999" for h in result["required"])
    ids = {h.get("id") for h in result["required"] + result["recommended"] +
           result["contrary"] + result["historical"]}
    assert "SRC-B-1010000000999" not in ids
    assert result["stale"] is True
    assert _directions(result)["docs/knowledge/sources.yaml"] == "modified"

    conn = sqlite3.connect(f"file:{_db_of(repo, manifest).as_posix()}?mode=ro", uri=True)
    try:
        frozen = {row[0] for row in
                  conn.execute("select record_id from structured where layer='source'")}
    finally:
        conn.close()
    assert frozen == {"SRC-A-1010000000001", "SRC-KEELE-US4308932A"}


def test_a_deleted_committed_document_is_reported_as_stale_deleted(repo):
    manifest = L.build_index(repo, source_mode="head")
    (repo / "docs/research/dossier.md").unlink()

    result = L.query("ALPHA-ONLY-TOKEN", root=repo)
    assert result["stale"] is True
    assert _directions(result)["docs/research/dossier.md"] == "deleted"
    # the frozen passage is still answerable: deleted is not "absent and fine", and it is not
    # silently dropped either
    paths = {h.get("path") for h in result["recommended"]}
    assert "docs/research/dossier.md" in paths

    report = L.doctor(repo)
    stale = [w for w in report["warnings"] if w["kind"] == "stale_index"]
    assert stale, report["warnings"]
    assert any(c["path"] == "docs/research/dossier.md" and c["direction"] == "deleted"
               for c in stale[0]["changes"])
    # the database itself is intact
    assert _meta(_db_of(repo, manifest))["manifest_sha256"] == manifest["manifest_sha256"]


# --------------------------------------------------------------------- atomic publication

def test_two_concurrent_builds_both_succeed_with_valid_databases(repo):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(L.build_index, repo) for _ in range(2)]
        manifests = [f.result() for f in futures]

    assert len(manifests) == 2
    assert manifests[0]["manifest_sha256"] == manifests[1]["manifest_sha256"]
    assert manifests[0]["db"] == manifests[1]["db"]

    db = _db_of(repo, manifests[0])
    conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        assert conn.execute("pragma quick_check").fetchone()[0] == "ok"
        meta = {k: v for k, v in conn.execute("select key,value from meta")}
        assert meta["manifest_sha256"] == manifests[0]["manifest_sha256"]
        assert meta["built_utc"]
        assert conn.execute("select count(*) from structured where layer='source'").fetchone()[0] == 2
        assert conn.execute("select count(*) from docs").fetchone()[0] >= 6
    finally:
        conn.close()

    sidecar = db.with_suffix(".manifest.json")
    manifest = json.loads(sidecar.read_text(encoding="utf-8"))
    assert manifest["manifest_sha256"] == manifests[0]["manifest_sha256"]

    out_dir = repo / L.DEFAULT_OUT_DIR
    assert sorted(p.name for p in out_dir.glob("*.sqlite")) == [db.name]
    assert not list(out_dir.glob("*.tmp")), "a published build must leave no temp files behind"

    # and the result is usable, not merely present
    assert L._latest_db(repo)["path"] == db


def test_corrupt_or_incomplete_index_is_never_selected(repo):
    first = L.build_index(repo)
    second = L.build_index(repo, includes=["docs/research/*"])
    assert first["manifest_sha256"] != second["manifest_sha256"]

    out_dir = repo / L.DEFAULT_OUT_DIR
    # 1. the newer index loses its completeness marker
    second_manifest = _db_of(repo, second).with_suffix(".manifest.json")
    second_manifest.unlink()
    latest = L._latest_db(repo)
    assert latest is not None and latest["path"] == _db_of(repo, first)

    # 2. a truncated temp file is never a candidate
    (out_dir / "worktree_deadbeef.sqlite.tmp").write_bytes(b"not a database at all")

    # 3. a truncated database with a copied (self-consistent-looking) manifest is still refused
    fake = out_dir / "worktree_00000000.sqlite"
    fake.write_bytes(_db_of(repo, first).read_bytes()[:2048])
    first_sidecar = _db_of(repo, first).with_suffix(".manifest.json")
    fake.with_suffix(".manifest.json").write_bytes(first_sidecar.read_bytes())
    assert L._latest_db(repo)["path"] == _db_of(repo, first)

    result = L.query("alpha", root=repo)
    assert result["index"]["manifest_sha256"] == first["manifest_sha256"]
    assert result["index"]["db"] == first["db"]


def test_built_utc_is_stored_in_the_database_and_returned_by_query(repo):
    manifest = L.build_index(repo)
    meta = _meta(_db_of(repo, manifest))
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", meta["built_utc"])
    assert meta["built_utc"] == manifest["built_utc"]

    result = L.query("alpha", root=repo)
    assert result["index"]["built_utc"] == manifest["built_utc"]


def test_two_identical_builds_have_the_same_manifest_sha256(repo):
    first = L.build_index(repo)
    second = L.build_index(repo)
    assert first["manifest_sha256"] == second["manifest_sha256"]
    assert first["db"] == second["db"]
    assert first["built_utc"] and second["built_utc"]


# --------------------------------------------------------------------- --include semantics

def test_include_filters_documents_only_and_is_recorded(repo):
    manifest = L.build_index(repo, includes=["docs/research/*"])
    assert manifest["include"] == ["docs/research/*"]
    # the document corpus is filtered ...
    doc_paths = {entry["path"] for entry in manifest["sources"]}
    assert doc_paths == {"docs/research/dossier.md", "docs/research/second.md"}
    assert any(e["reason"] == "include_filter" for e in manifest["excludes"])
    # ... while every structured record is still indexed and still queryable
    assert manifest["counts"]["sources"] == 2
    assert manifest["counts"]["routes"] == 1
    result = L.query("10.1000/aaa.0001", root=repo)
    assert any(h.get("id") == "SRC-A-1010000000001" for h in result["required"])


# --------------------------------------------------------------------- doctor(strict=True)

def test_strict_doctor_rejects_bogus_labels_but_keeps_named_legacy_ones(repo):
    L.build_index(repo)
    clean = L.doctor(repo, strict=True)
    assert clean["errors"] == [], clean["errors"]
    assert clean["warnings"] == [], clean["warnings"]
    assert clean["ok"] is True
    # the two narrow legacy exemptions are recorded, not turned into failures
    assert {(e["id"], e["field"], e["value"]) for e in clean["legacy"]} == {
        ("SRC-KEELE-US4308932A", "access_status", "public_patent_text_and_drawings"),
        ("KH-001", "status", "source_verified"),
        ("KH-001", "kind", "empirical_design_heuristic"),
    }

    # a bogus label on any other record is an error in BOTH modes
    _write(repo, "docs/knowledge/sources.yaml",
           SOURCES.replace("access_status: abstract_seen", "access_status: certified_read"))
    loose = L.doctor(repo)
    assert any(e["kind"] == "unknown_access_label" for e in loose["errors"])
    assert loose["ok"] is False
    strict = L.doctor(repo, strict=True)
    assert strict["ok"] is False
    assert any(e["kind"] == "unknown_access_label" for e in strict["errors"])

    # the exemption is exact: the legacy value on a DIFFERENT record is still an error
    _write(repo, "docs/knowledge/sources.yaml",
           SOURCES.replace("access_status: abstract_seen",
                           "access_status: public_patent_text_and_drawings"))
    report = L.doctor(repo)
    assert any(e["kind"] == "unknown_access_label" and e["id"] == "SRC-A-1010000000001"
               for e in report["errors"])

    # restoring the clean tree and rebuilding keeps strict ok until a warning exists
    _write(repo, "docs/knowledge/sources.yaml", SOURCES)
    L.build_index(repo)
    assert L.doctor(repo, strict=True)["ok"] is True


def test_query_batch_matches_unbatched_and_scans_once(repo, monkeypatch):
    L.build_index(repo, source_mode="head")
    def without_time(packet):
        return {k:v for k,v in packet.items() if k != "elapsed_ms"}
    texts = ["alpha", "US4308932A"]
    expected = [without_time(L.query(t, root=repo)) for t in texts]
    counts = {"batch_selection": 0, "candidates": 0, "stale": 0}
    for name, key in (("_batch_latest_db", "batch_selection"),
                      ("_index_candidates", "candidates"), ("_stale_detail", "stale")):
        original = getattr(L, name)
        def wrap(*a, original=original, key=key, **kw):
            counts[key] += 1
            return original(*a, **kw)
        monkeypatch.setattr(L, name, wrap)
    with L.query_batch(repo):
        actual = [without_time(L.query(t, root=repo)) for t in texts]
    assert actual == expected
    assert counts == {"batch_selection": 1, "candidates": 0, "stale": 1}
    assert L._QUERY_BATCH.get() is None
    L.query("alpha", root=repo)
    assert counts == {"batch_selection": 1, "candidates": 1, "stale": 2}


def test_batch_index_selection_validates_newest_and_detects_replacement(repo):
    older = L.build_index(repo)
    newer = L.build_index(repo, includes=["docs/research/*"])
    new_db = _db_of(repo, newer)
    with sqlite3.connect(new_db) as conn:
        conn.execute("update meta set value='2099-01-01T00:00:00Z' where key='built_utc'")
        original = conn.execute("select body from structured order by row_id limit 1").fetchone()[0]
        conn.execute("update structured set body='{' where row_id=(select min(row_id) from structured)")
    with L.query_batch(repo):
        packet = L.query("alpha", root=repo)
        assert packet["index"]["manifest_sha256"] == older["manifest_sha256"]
    with sqlite3.connect(new_db) as conn:
        conn.execute("update structured set body=? where row_id=(select min(row_id) from structured)",
                     (original,))
    with L.query_batch(repo):
        packet = L.query("alpha", root=repo)
        assert packet["index"]["manifest_sha256"] == newer["manifest_sha256"]
    new_db.with_suffix(".manifest.json").unlink()
    with L.query_batch(repo):
        assert L.query("alpha", root=repo)["index"]["manifest_sha256"] == older["manifest_sha256"]


def test_batch_freshness_detects_same_size_same_mtime_and_add_delete(repo):
    import os
    L.build_index(repo, source_mode="head")
    path = repo / "docs/research/dossier.md"
    before = path.read_bytes()
    stat = path.stat()
    with L.query_batch(repo):
        packet = L.query("alpha", root=repo)
        assert not packet["stale"]
    # Same size and mtime: content hashing must still catch edits on a new request.
    path.write_bytes(before.replace(b"ALPHA", b"OMEGA", 1))
    assert len(path.read_bytes()) == len(before) and path.read_bytes() != before
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    (repo / "docs/research/second.md").unlink()
    (repo / "docs/research/new.md").write_text("new material", encoding="utf-8")
    with L.query_batch(repo):
        result = L.query("alpha", root=repo)
        assert result["stale"]
        directions = _directions(result)
        assert directions["docs/research/dossier.md"] == "modified"
        assert directions["docs/research/second.md"] == "deleted"
        assert directions["docs/research/new.md"] == "added"
        assert result["index"]["manifest_sha256"] == packet["index"]["manifest_sha256"]
    assert L._QUERY_BATCH.get() is None


def test_query_batch_missing_corrupt_and_nested_root_isolation(repo, tmp_path):
    manifest = L.build_index(repo)
    db = _db_of(repo, manifest)
    other = tmp_path / "other"
    other.mkdir()
    with L.query_batch(repo):
        a = L.query("alpha", root=repo)
        with L.query_batch(other):
            b = L.query("alpha", root=other)
            assert b["index"] is None
        assert L.query("alpha", root=repo)["index"]["manifest_sha256"] == a["index"]["manifest_sha256"]
    db.with_suffix(".manifest.json").unlink()
    with L.query_batch(repo):
        c = L.query("alpha", root=repo)
        assert c["index"] is None and any("no usable" in w for w in c["warnings"])
    assert L._QUERY_BATCH.get() is None


def test_worktree_expansion_paths_reused_only_within_pinned_request(repo, monkeypatch):
    manifest = L.build_index(repo)
    db = _db_of(repo, manifest)
    enumerate_paths = L._corpus_paths
    listings = []

    def trace(root):
        paths = enumerate_paths(root)
        listings.append(set(paths))
        return paths

    monkeypatch.setattr(L, "_corpus_paths", trace)
    with L.query_batch(repo):
        L.query("alpha", root=repo)
        L.query("US4308932A", root=repo)
        assert len(listings) == 1
        L.query("alpha", root=repo, db=db)
        assert len(listings) == 2
        L.query("alpha", root=repo)
        assert len(listings) == 2

    _write(repo, "docs/research/new.md", "new material")
    (repo / "docs/research/second.md").unlink()
    with L.query_batch(repo):
        L.query("alpha", root=repo)
    assert len(listings) == 3
    assert "docs/research/new.md" in listings[-1] - listings[0]
    assert "docs/research/second.md" in listings[0] - listings[-1]


def test_bridge_reuses_only_exact_yaml_content_without_sharing_mutation(tmp_path, monkeypatch):
    import os

    import yaml

    parse = yaml.safe_load
    parsed = []

    def trace(text):
        parsed.append(text)
        return parse(text)

    monkeypatch.setattr(yaml, "safe_load", trace)
    bridge = tmp_path / L.BRIDGE_REL
    _write(tmp_path, L.BRIDGE_REL, "edges: []\nvariant: alpha\n")
    before = bridge.stat()
    first = L._bridge_load(tmp_path)
    first["data"]["variant"] = "caller mutation"
    assert L._bridge_load(tmp_path)["data"]["variant"] == "alpha"
    assert len(parsed) == 1

    _write(tmp_path, L.BRIDGE_REL, "edges: []\nvariant: bravo\n")
    os.utime(bridge, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert bridge.stat().st_size == before.st_size
    assert bridge.stat().st_mtime_ns == before.st_mtime_ns
    assert L._bridge_load(tmp_path)["data"]["variant"] == "bravo"
    assert len(parsed) == 2

    _write(tmp_path, L.BRIDGE_REL, "edges: [\n")
    assert L._bridge_load(tmp_path)["errors"][0]["kind"] == "bridge_unparseable"
    bridge.unlink()
    assert not L._bridge_load(tmp_path)["present"]
