"""Agent B (DI session 2): lineage edges and ``di-history-v1`` on a synthetic archive.

Every fixture is a small ``tmp_path`` run tree read by the real Explorer snapshot builder, so
the dedup/conflict/study fields are the ones the archive actually produces. No solver, GPU,
real run directory or network is touched.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from hornlab_search.design_intelligence import lineage as LG
from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q

FREQS = [250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0]
PKG = "ab" * 32
STUDY = "s" * 32
S1 = "runs/s1/designs/aaaaaaaaaaaa"
V1 = "runs/s1/verify/designs/aaaaaaaaaaaa"
S2 = "runs/s2/designs/aaaaaaaaaaaa"


def _brief(name: str) -> dict:
    return {"name": name, "target": {"band_lo_hz": 700.0, "band_hi_hz": 8000.0}}


def _run(root: Path, rel: str, *, family="OSSE", **rj) -> Path:
    d = root / rel
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").write_text(json.dumps({"mode": "screen", "cma_seed": 1,
                                            "family": family, **rj}))
    (d / "config.yaml").write_text(json.dumps({"family": family}))
    (d / "designs").mkdir(exist_ok=True)
    return d


def _design(root: Path, tier: str, h: str, *, bw_h, bw_v=None, mesh_hash="m0", solve_hash="s0",
            objective=1.0, ok=True, error=None) -> None:
    t = root / tier
    d = t / "designs" / h
    d.mkdir(parents=True)
    bw_v = bw_v or [50.0] * len(FREQS)
    (d / "metrics.json").write_text(json.dumps({
        "freqs_hz": FREQS, "bw_h_deg": bw_h, "bw_v_deg": bw_v, "di_db": [6.0] * len(bw_h),
        "scalars": {"n_multilobe_h": 0, "n_multilobe_v": 0}}))
    (d / "response.npz").write_bytes(b"not-a-real-npz")
    row = {"design_hash": h, "mesh_hash": mesh_hash, "solve_hash": solve_hash, "ok": ok,
           "objective": objective, "family": "OSSE", "quadrants": "1234"}
    if error:
        row["error"] = error
    with open(t / "search.ndjson", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _config(root: Path, rel: str, brief_name: str, *, objective=11, family="OSSE") -> None:
    (root / rel / "config.yaml").write_text(json.dumps({
        "name": "test", "family": family, "brief": _brief(brief_name),
        "objective": {"version": objective}}))


def _sidecar(root: Path, name: str, *, parent_key: str, changed: bool = False) -> None:
    out = root / "examples/explorer"
    out.mkdir(parents=True, exist_ok=True)
    cfg = out / f"{name}.yaml"
    cfg.write_text(f"name: {name}\nfamily: OSSE\n")
    digest = hashlib.sha256(cfg.read_bytes()).hexdigest()
    if changed:
        cfg.write_text(cfg.read_text() + "# edited after the sidecar was written\n")
    (out / f"{name}.explorer.json").write_text(json.dumps({
        "schema": "horn_explorer_launchpad_v1", "config": cfg.relative_to(root).as_posix(),
        "parent_key": parent_key, "design_hash": "aaaaaaaaaaaa", "generation": "test",
        "yaml_sha256": digest}))


def _registry(root: Path) -> None:
    db = root / "runs/night/arm/studies.sqlite3"
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    con.executescript(
        "CREATE TABLE revisions (study_id TEXT, revision INTEGER, spec_json TEXT, spec_hash TEXT);"
        "CREATE TABLE attempts (id TEXT, study_id TEXT, package_id TEXT, solve_id TEXT, kind TEXT,"
        " candidate_json TEXT, reserved INTEGER, status TEXT, result_json TEXT);"
        "CREATE TABLE observations (study_id TEXT, package_id TEXT, observation_seq INTEGER,"
        " attempt_id TEXT, physical_id TEXT, score_id TEXT);")
    con.execute("INSERT INTO revisions VALUES (?,?,?,?)",
                (STUDY, 1, json.dumps({"policy": {"proposal_policy": "turbo"}}), "x"))
    con.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?)",
                ("att1", STUDY, PKG, "f" * 64, "screen",
                 json.dumps({"design_hash": "b0b0b0b0b0b0"}), 0, "resolved",
                 json.dumps({"design_hash": "b0b0b0b0b0b0", "outcome": "success",
                             "physical_measurement": True, "observed_j": 1.2})))
    con.execute("INSERT INTO observations VALUES (?,?,?,?,?,?)",
                (STUDY, PKG, 0, "att1", "p" * 64, "x"))
    con.commit()
    con.close()


@pytest.fixture(scope="module")
def repo(tmp_path_factory):
    root = tmp_path_factory.mktemp("di_lineage")
    # screen + verify of the same design hash (different solve bytes)
    _run(root, "runs/s1")
    _config(root, "runs/s1", "b_src")
    _design(root, "runs/s1", "aaaaaaaaaaaa", bw_h=[75.0] * 6, objective=3.0)
    _run(root, "runs/s1/verify", mode="verify")
    _design(root, "runs/s1/verify", "aaaaaaaaaaaa", bw_h=[95.0] * 6, solve_hash="s1v",
            objective=2.0)
    # identical physical response in another run -> folded mirror
    _run(root, "runs/s2")
    _design(root, "runs/s2", "aaaaaaaaaaaa", bw_h=[75.0] * 6, objective=3.0)
    # same physical id, different stored curves -> response variant
    _run(root, "runs/s3")
    _design(root, "runs/s3", "cccccccccccc", bw_h=[60.0] * 6, mesh_hash="m3", solve_hash="s3")
    _run(root, "runs/s4")
    _design(root, "runs/s4", "cccccccccccc", bw_h=[65.0] * 6, mesh_hash="m3", solve_hash="s3")
    # warm starts: one from another brief, one from the same brief
    _run(root, "runs/w_child")
    _config(root, "runs/w_child", "b_child")
    _design(root, "runs/w_child", "eeeeeeeeeeee", bw_h=[70.0] * 6)
    (root / "runs/w_child/run.json").write_text(json.dumps({
        "mode": "screen", "cma_seed": 1, "family": "OSSE",
        "warm_start": {"from_runs": ["runs/s1"], "top_k": 5,
                       "sources": [{"path": "runs/s1", "objective_version": 11, "rows": 1,
                                    "valid": 1}],
                       "mean_design_hash": "aaaaaaaaaaaa", "mean_objective": 3.0}}))
    _run(root, "runs/w_child2")
    _config(root, "runs/w_child2", "b_src")
    _design(root, "runs/w_child2", "777777777777", bw_h=[71.0] * 6)
    (root / "runs/w_child2/run.json").write_text(json.dumps({
        "mode": "screen", "cma_seed": 1, "family": "OSSE",
        "warm_start": {"from_runs": ["runs/s1"], "top_k": 5,
                       "sources": [{"path": "runs/s1", "objective_version": 11}],
                       "mean_design_hash": "aaaaaaaaaaaa", "mean_objective": 3.0}}))
    # launchpad descendants: unchanged, edited-after-sidecar, orphan parent
    _sidecar(root, "from_horn", parent_key=S1)
    _sidecar(root, "from_horn_edited", parent_key=S1, changed=True)
    _sidecar(root, "from_orphan", parent_key="runs/nope/designs/000000000000")
    for name in ("desc", "desc_edited", "desc_orphan"):
        _run(root, f"runs/{name}")
        _design(root, f"runs/{name}", "dddddddddddd", bw_h=[80.0] * 6, solve_hash="sd")
    for name, cfg_name in (("desc", "from_horn"), ("desc_edited", "from_horn_edited"),
                           ("desc_orphan", "from_orphan")):
        rj = json.loads((root / f"runs/{name}/run.json").read_text())
        rj["config_path"] = f"examples/explorer/{cfg_name}.yaml"
        (root / f"runs/{name}/run.json").write_text(json.dumps(rj))
    # failed / refused arms keep their category
    _run(root, "runs/fail")
    _design(root, "runs/fail", "111111111111", bw_h=[75.0] * 6, ok=False,
            error="invalid_geometry: design refused")
    _design(root, "runs/fail", "222222222222", bw_h=[75.0] * 6, ok=False,
            error="solve_failed: worker died")
    # a Bayesian study member
    _run(root, f"runs/study-{PKG[:16]}/screen", package_id=PKG, study_id=STUDY)
    _design(root, f"runs/study-{PKG[:16]}/screen", "b0b0b0b0b0b0", bw_h=[70.0] * 6,
            solve_hash="sb")
    _registry(root)
    led = root / "runs/ledgers/test"
    led.mkdir(parents=True)
    (led / "ledger.jsonl").write_text("")
    (led / "meta.json").write_text(json.dumps({"generated": "test"}))
    man = B.build(root, Path("runs/ledgers/test"), Path("runs/explorer"))
    snap = Q.Snapshot(Path(man["path"]))
    return {"root": root, "snap": snap, "manifest": man}


def _edges(repo):
    return LG.edges(repo["snap"], repo["root"])


def _find(edge_list, relationship, src=None, dst=None):
    return [e for e in edge_list if e["relationship"] == relationship
            and (src is None or e["src"] == src) and (dst is None or e["dst"] == dst)]


# ------------------------------------------------------------------ relationship typing

def test_screen_and_verify_same_hash_are_a_fidelity_pair(repo):
    edges = _edges(repo)
    assert _find(edges, "fidelity_pair", src=S1, dst=V1)
    assert not LG.is_precedent_relationship("fidelity_pair")
    assert LG.is_precedent_relationship("controlled_arm")
    assert LG.is_precedent_relationship("quasi_controlled_pair")


def test_mirror_is_one_response_never_counted_twice(repo):
    edges = _edges(repo)
    mirrors = _find(edges, "same_physical_response", src=S2, dst=S1)
    assert len(mirrors) == 1
    reps = LG.representative_keys(repo["snap"])
    assert S1 in reps and S2 not in reps
    row = repo["snap"].obs[repo["snap"].by_key[S2]]
    assert row["dup_of"] == S1
    assert not LG.is_precedent_relationship("same_physical_response")


def test_same_physical_id_different_curves_is_a_response_variant(repo):
    edges = _edges(repo)
    variants = _find(edges, "response_variant")
    assert len(variants) == 1
    e = variants[0]
    assert {e["src"], e["dst"]} == {"runs/s3/designs/cccccccccccc",
                                    "runs/s4/designs/cccccccccccc"}
    row = repo["snap"].obs[repo["snap"].by_key["runs/s3/designs/cccccccccccc"]]
    assert row["physical_id_conflict"] is True
    assert not LG.is_precedent_relationship("response_variant")


def test_edited_setup_file_sets_setup_changed_and_orphan_parent_is_kept(repo):
    edges = _edges(repo)
    unchanged = _find(edges, "search_descendant", src="runs/desc", dst=S1)
    edited = _find(edges, "search_descendant", src="runs/desc_edited", dst=S1)
    orphan = _find(edges, "search_descendant", src="runs/desc_orphan",
                   dst="runs/nope/designs/000000000000")
    assert len(unchanged) == 1 and unchanged[0]["setup_changed"] is False
    assert len(edited) == 1 and edited[0]["setup_changed"] is True
    assert len(orphan) == 1 and orphan[0]["parent_in_snapshot"] is False
    assert not LG.is_precedent_relationship("search_descendant")


def test_warm_start_from_another_brief_is_flagged(repo):
    edges = _edges(repo)
    other = _find(edges, "warm_start_descendant", src="runs/w_child", dst="runs/s1")
    same = _find(edges, "warm_start_descendant", src="runs/w_child2", dst="runs/s1")
    assert len(other) == 1 and other[0]["compat"]["brief"] is False
    assert len(same) == 1 and same[0]["compat"]["brief"] is True
    assert other[0]["compat"]["objective_version"] is True
    assert other[0]["source_design_hashes"] == ["aaaaaaaaaaaa"]
    assert not LG.is_precedent_relationship("warm_start_descendant")


def test_failed_arms_keep_their_outcome_category_and_are_kept(repo):
    snap = repo["snap"]
    geom = snap.obs[snap.by_key["runs/fail/designs/111111111111"]]
    trans = snap.obs[snap.by_key["runs/fail/designs/222222222222"]]
    assert LG.outcome_category(geom) == "geometry_refusal"
    assert LG.outcome_category(trans) == "transient"
    ok = snap.obs[snap.by_key[S1]]
    assert LG.outcome_category(ok) == "complete_score"
    assert geom["error"].startswith("invalid_geometry")


def test_study_member_edge_uses_the_study_id_only(repo):
    edges = _edges(repo)
    members = _find(edges, "study_member", dst=STUDY)
    assert len(members) == 1
    assert members[0]["src"] == f"runs/study-{PKG[:16]}/screen/designs/b0b0b0b0b0b0"
    assert members[0]["dst_kind"] == "study"
    assert members[0]["experiment_id"] == "att1"
    assert not LG.is_precedent_relationship("study_member")


def test_edges_are_deterministic(repo):
    first = _edges(repo)
    second = _edges(repo)
    assert first == second
    summary = LG.summarize(first)
    assert summary["n_edges"] == len(first)
    assert summary["by_relationship"]["fidelity_pair"] >= 1
    assert summary["by_relationship"]["study_member"] == 1


# ------------------------------------------------------------------ history DTO

def test_history_without_index_is_missing_and_launchpad_only(repo):
    out = LG.history(repo["snap"], repo["root"], {"key": "runs/desc/designs/dddddddddddd"}, None)
    assert out["schema"] == "di-history-v1"
    assert out["index"]["status"] == "missing"
    assert out["index"]["build_command"].startswith(
        "python -m hornlab_search.design_intelligence build-index --gen ")
    assert out["came_from"]["launchpad"]["parent_key"] == S1
    assert out["descendants"] == [] and out["same_geometry"] == []
    # the run's own recorded warm start is still reported (no runs/ scan)
    warm = LG.history(repo["snap"], repo["root"], {"key": "runs/w_child/designs/eeeeeeeeeeee"}, None)
    assert warm["came_from"]["warm_start_sources"] == [
        {"run": "runs/s1", "source_design_hashes": ["aaaaaaaaaaaa"], "mean_objective": 3.0}]


def test_history_with_index_adds_descendants_same_geometry_and_experiments(repo):
    edges = _edges(repo)
    index = SimpleNamespace(edges=edges, generation=repo["snap"].generation, manifest={})
    out = LG.history(repo["snap"], repo["root"], {"key": S1}, index)
    assert out["index"]["status"] == "ok"
    rels = {d["relationship"] for d in out["descendants"]}
    assert {"search_descendant", "warm_start_descendant"} <= rels
    descendant_runs = {d["run"] for d in out["descendants"]}
    assert {"runs/desc", "runs/desc_edited", "runs/w_child", "runs/w_child2"} <= descendant_runs
    same = {g["key"] for g in out["same_geometry"]}
    assert S2 in same and V1 in same
    assert {g["relationship"] for g in out["same_geometry"]} <= set(LG.SAME_GEOMETRY_RELATIONSHIPS)
    # a mirror resolves to the representative: history of the mirror still names the rep
    mirror = LG.history(repo["snap"], repo["root"], {"key": S2}, index)
    assert S1 in {g["key"] for g in mirror["same_geometry"]}


def test_history_contract_is_serialisable_and_typed(repo):
    from hornlab_search.design_intelligence import contracts as C
    out = LG.history(repo["snap"], repo["root"], {"key": S1}, None)
    assert C.canon(out) == C.canon(out)
    assert "healthy" not in json.dumps(out)


def test_history_refuses_unknown_key(repo):
    from hornlab_search.design_intelligence.contracts import DIError
    with pytest.raises(DIError) as err:
        LG.history(repo["snap"], repo["root"], {"key": "runs/nope/designs/ffffffffffff"}, None)
    assert err.value.code == "unknown_key"
