"""Horn Explorer v2 read model: adversarial cases from handoff v4 (Gates A-C), CPU-only, synthetic.

No solver, no GPU, no real run directory is touched: every fixture is built under ``tmp_path``.
The archive fixture mixes ``search/cma.py`` runs, a same-run verify collision, a Bayesian study
package with a read-only registry (measured, predicted-only, refused attempts), a duplicate
physical solve and a V11 ledger overlay.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from hornlab_search.bo.pareto import nondominated
from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q

FREQS = [250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0]
PKG = "ab" * 32                      # study package sha256
STUDY = "s" * 32


def _bbox(w, h, d):
    return [-w / 2000, -h / 2000, 0.0, w / 2000, h / 2000, d / 1000]


def _run(root: Path, rel: str, **rj):
    d = root / rel
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").write_text(json.dumps({"mode": "screen", "cma_seed": 1, "family": "OSSE", **rj}))
    (d / "designs").mkdir(exist_ok=True)
    return d


def _design(root: Path, tier: str, h: str, *, bw_h, bw_v, freqs=FREQS, multilobe=0, j=1.0,
            dims=(400.0, 300.0, 250.0), mesh_hash="m0", solve_hash="s0", fam="OSSE", ok=True,
            metrics=True):
    t = root / tier
    d = t / "designs" / h
    d.mkdir(parents=True)
    if metrics:
        (d / "metrics.json").write_text(json.dumps({
            "freqs_hz": freqs, "bw_h_deg": bw_h, "bw_v_deg": bw_v, "di_db": [6.0] * len(freqs),
            "scalars": {"n_multilobe_h": multilobe, "n_multilobe_v": 0, "f_load_hz": 600.0,
                        "di_slope_db_per_dec": 1.0}}))
    (d / "response.npz").write_bytes(b"not-a-real-npz")
    row = {"design_hash": h, "mesh_hash": mesh_hash, "solve_hash": solve_hash, "ok": ok,
           "objective": j, "family": fam, "quadrants": "1234"}
    if dims:
        row["bbox_m"] = _bbox(*dims)
    with open(t / "search.ndjson", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _ledger_row(run, h, *, j, tier="screen", grade="E2", status="replayed", compat="compatible"):
    r = {"run": run, "design_hash": h, "family": "OSSE", "grade": grade, "row_status": status,
         "compat_status": compat, "physical_id": hashlib.sha256(f"{run}{h}{tier}".encode()).hexdigest(),
         "native": {"brief": "b", "stored_j": j, "objective_version": 11},
         "fidelity": {"tier": tier, "mode": tier, "n_freqs": 6, "f_lo": 250.0, "f_hi": 8000.0}}
    if status == "replayed":
        r["canonical"] = {"status": "exact_complete", "j_acoustic": j, "score_id": "s" + h}
    return r


def _registry(root: Path, attempts: list[dict], policy="turbo"):
    db = root / "runs/night/arm/studies.sqlite3"
    db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.executescript(
        "CREATE TABLE revisions (study_id TEXT, revision INTEGER, spec_json TEXT, spec_hash TEXT);"
        "CREATE TABLE attempts (id TEXT, study_id TEXT, package_id TEXT, solve_id TEXT, kind TEXT,"
        " candidate_json TEXT, reserved INTEGER, status TEXT, result_json TEXT);"
        "CREATE TABLE observations (study_id TEXT, package_id TEXT, observation_seq INTEGER, attempt_id TEXT,"
        " physical_id TEXT, score_id TEXT);")
    con.execute("INSERT INTO revisions VALUES (?,?,?,?)",
                (STUDY, 1, json.dumps({"policy": {"proposal_policy": policy}}), "x"))
    for k, a in enumerate(attempts):
        con.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?)",
                    (a["id"], STUDY, PKG, "f" * 64, a.get("kind", "screen"), json.dumps(a["cand"]), 0,
                     a.get("status", "resolved"), json.dumps(a["res"]) if a.get("res") is not None else None))
        if (a.get("res") or {}).get("physical_measurement"):
            con.execute("INSERT INTO observations VALUES (?,?,?,?,?,?)", (STUDY, PKG, k, a["id"], "p" + a["id"], "x"))
    con.commit()
    con.close()
    return db


GOOD = [75.0] * 6
PRED = {"j_mean": -100.0, "j_lower": -120.0, "j_upper": -80.0, "interval_label": "model credible interval"}


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path
    flat, v50 = GOOD, [50.0] * 6
    _run(root, "runs/r1")
    _design(root, "runs/r1", "aaaaaaaaaaaa", bw_h=flat, bw_v=v50, j=3.0)
    _run(root, "runs/r1/verify", mode="verify")
    _design(root, "runs/r1/verify", "aaaaaaaaaaaa", bw_h=[95.0] * 6, bw_v=v50, j=2.0, solve_hash="s1")
    _run(root, "runs/r2")
    _design(root, "runs/r2", "bbbbbbbbbbbb", bw_h=flat, bw_v=v50, dims=(300.0, 200.0, 150.0), j=5.0)
    _design(root, "runs/r2", "cccccccccccc", bw_h=flat, bw_v=v50, multilobe=3, dims=(700.0, 450.0, 400.0))
    _design(root, "runs/r2", "dddddddddddd", bw_h=flat, bw_v=v50, dims=None)
    _run(root, "runs/r3")
    _design(root, "runs/r3", "eeeeeeeeeeee", bw_h=flat, bw_v=v50, dims=(300.0, 200.0, 150.0))
    _design(root, "runs/r3", "ffffffffffff", bw_h=[75.0] * 3, bw_v=[50.0] * 3, freqs=[250.0, 1000.0, 4000.0])
    # BO study package: measured winner (compact, best corridor fit) and a same-geometry verify
    _run(root, f"runs/study-{PKG[:16]}/screen", study_id=STUDY, package_id=PKG, cma_seed=None)
    _design(root, f"runs/study-{PKG[:16]}/screen", "b0b0b0b0b0b0", bw_h=[70.0] * 6, bw_v=[48.0] * 6,
            dims=(280.0, 180.0, 140.0), mesh_hash="mb", solve_hash="sb")
    _run(root, f"runs/study-{PKG[:16]}/verify", mode="verify", study_id=STUDY, package_id=PKG, cma_seed=None)
    _design(root, f"runs/study-{PKG[:16]}/verify", "b0b0b0b0b0b0", bw_h=[71.0] * 6, bw_v=[49.0] * 6,
            dims=(280.0, 180.0, 140.0), mesh_hash="mb", solve_hash="sbv")
    _registry(root, [
        {"id": "att1", "cand": {"design_hash": "b0b0b0b0b0b0", "predicted": {"j_mean": 0.5},
                                "acquisition": {"value": 99.0}, "selection_reason": "acquisition"},
         "res": {"design_hash": "b0b0b0b0b0b0", "outcome": "success", "physical_measurement": True,
                 "observed_j": 1.2}},
        {"id": "att1v", "kind": "verify", "cand": {"design_hash": "b0b0b0b0b0b0"},
         "res": {"design_hash": "b0b0b0b0b0b0", "outcome": "success", "physical_measurement": True}},
        {"id": "att2", "status": "unknown", "cand": {"design_hash": "b1b1b1b1b1b1", "predicted": PRED,
                                                     "acquisition": {"value": 1e9}}, "res": None},
        {"id": "att3", "cand": {"design_hash": "b2b2b2b2b2b2", "predicted": {"j_mean": 1.0}},
         "res": {"design_hash": "b2b2b2b2b2b2", "outcome": "cheap_refusal", "physical_measurement": False}},
    ])
    led = root / "runs/ledgers/test"
    led.mkdir(parents=True)
    rows = [_ledger_row("runs/r1", "aaaaaaaaaaaa", j=3.0), _ledger_row("runs/r2", "bbbbbbbbbbbb", j=5.0),
            _ledger_row("runs/r2", "cccccccccccc", j=2.0), _ledger_row("runs/r2", "dddddddddddd", j=1.0),
            _ledger_row("runs/r3", "eeeeeeeeeeee", j=5.0), _ledger_row("runs/r3", "ffffffffffff", j=4.0),
            _ledger_row("runs/r3", "999999999999", j=0.5, status="not_replayed", compat="no_stored_response",
                        grade="E4")]
    (led / "ledger.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (led / "meta.json").write_text(json.dumps({"generated": "test", "briefs": {}}))
    return root


def _tree_digest(root: Path) -> dict:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and "explorer" not in p.parts}


def _snap(repo):
    man = B.build(repo, Path("runs/ledgers/test"), Path("runs/explorer"))
    return man, Q.Snapshot(Path(man["path"]))


def _keys(r):
    return [x["key"] for x in r["rows"]]


S_BO = f"runs/study-{PKG[:16]}/screen/designs/b0b0b0b0b0b0"
V_BO = f"runs/study-{PKG[:16]}/verify/designs/b0b0b0b0b0b0"
CORR = {"band_lo": "1000", "band_hi": "8000", "h_lo": "60", "h_hi": "90", "v_lo": "40", "v_hi": "60"}


# ------------------------------------------------------------------ build integrity

def test_build_is_read_only_and_atomic(repo):
    before = _tree_digest(repo)
    man, snap = _snap(repo)
    assert _tree_digest(repo) == before                      # sources (incl. sqlite) byte-identical
    assert (repo / "runs/explorer/CURRENT").read_text().strip() == Path(man["path"]).name
    assert not (repo / "runs/explorer/build.lock").exists()
    assert not list((repo / "runs/explorer").glob(".tmp-*"))
    assert snap.meta["n_observations"] == 9                  # every design dir, every tier
    assert man["ledger_orphans"] == 1                        # ledger row with no artifact is reported


def test_build_lock_refuses_second_writer(repo):
    (repo / "runs/explorer").mkdir(parents=True)
    (repo / "runs/explorer/build.lock").write_text("123")
    with pytest.raises(RuntimeError, match="another Explorer build"):
        B.build(repo, Path("runs/ledgers/test"), Path("runs/explorer"))


def test_incremental_rebuild_reuses_cache_and_sees_changes(repo):
    m1, _ = _snap(repo)
    assert m1["scan_stats"]["parsed"] == 9 and m1["scan_stats"]["cache_hits"] == 0
    m2, _ = _snap(repo)
    assert m2["scan_stats"]["cache_hits"] == 9 and m2["scan_stats"]["parsed"] == 0
    assert m1["generation"].split("-")[1] == m2["generation"].split("-")[1]   # same content identity
    _change_metric_bytes(repo)
    m3, s3 = _snap(repo)
    assert m3["scan_stats"]["parsed"] >= 1 and m3["generation"].split("-")[1] != m1["generation"].split("-")[1]
    assert s3.curve(s3.by_key["runs/r2/designs/bbbbbbbbbbbb"])["bw_h_deg"][0] == 80.0


# ------------------------------------------------------------------ Gate A: tier and identity

def test_screen_verify_collision_kept_separate_with_own_evidence(repo):
    _, snap = _snap(repo)
    i, j = snap.by_key["runs/r1/designs/aaaaaaaaaaaa"], snap.by_key["runs/r1/verify/designs/aaaaaaaaaaaa"]
    scr, ver = snap.obs[i], snap.obs[j]
    assert snap.curve(i)["bw_h_deg"][0] == 75.0 and snap.curve(j)["bw_h_deg"][0] == 95.0
    assert scr["metrics_sha256"] != ver["metrics_sha256"] and scr["physical_id"] != ver["physical_id"]
    # the ledger replayed designs/ first: its score overlays the screen artifact only
    assert scr["ledger"]["canonical"]["j_acoustic"] == 3.0 and ver["ledger"] is None
    assert ver["tier"] == "verify" and ver["exclusion"] is None


def test_explicit_ledger_artifact_wins_over_path_inference(repo):
    led = repo / "runs/ledgers/test/ledger.jsonl"
    rows = [json.loads(line) for line in led.read_text().splitlines() if line]
    v = json.loads(json.dumps(rows[0]))
    v["artifact"] = "runs/r1/verify/designs/aaaaaaaaaaaa"
    v["canonical"] = {"status": "exact_complete", "j_acoustic": 2.0, "score_id": "verify-score"}
    rows.append(v)
    led.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    _, snap = _snap(repo)
    ver = snap.obs[snap.by_key["runs/r1/verify/designs/aaaaaaaaaaaa"]]
    scr = snap.obs[snap.by_key["runs/r1/designs/aaaaaaaaaaaa"]]
    assert ver["ledger"]["canonical"]["j_acoustic"] == 2.0 and scr["ledger"]["canonical"]["j_acoustic"] == 3.0


def test_explicit_ledger_artifact_missing_is_orphaned_not_inferred(repo):
    """H05: an explicit artifact that is absent must never be replaced by a screen guess."""
    led = repo / "runs/ledgers/test/ledger.jsonl"
    rows = [json.loads(line) for line in led.read_text().splitlines() if line]
    v = json.loads(json.dumps(rows[0]))
    v["artifact"] = "runs/r1/verify/designs/does-not-exist"
    v["canonical"] = {"status": "exact_complete", "j_acoustic": 2.0, "score_id": "ghost-score"}
    rows.append(v)
    led.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    man, snap = _snap(repo)
    scr = snap.obs[snap.by_key["runs/r1/designs/aaaaaaaaaaaa"]]
    # the row's numbers are not transplanted onto the screen artifact
    assert scr["ledger"]["canonical"]["j_acoustic"] == 3.0
    orphans = snap.meta["ledger_orphans"]
    assert any(o.get("reason") and "not on disk" in o["reason"] for o in orphans)
    assert any(o.get("artifact_basis") == "explicit" for o in orphans)
    assert snap.meta["sources"]["ledger"]["artifact_basis_counts"].get("explicit") == 1


def test_ledger_rows_without_artifact_are_labelled_legacy_inferred(repo):
    _, snap = _snap(repo)
    scr = snap.obs[snap.by_key["runs/r1/designs/aaaaaaaaaaaa"]]
    assert scr["ledger"]["artifact_basis"] == "legacy_inferred"
    assert scr["ledger"]["explicit_artifact"] is False


def test_overlay_conflict_is_reported_and_not_overwritten(repo):
    """Two ledger rows for one artifact with different scores is a conflict, not a first-wins."""
    led = repo / "runs/ledgers/test/ledger.jsonl"
    rows = [json.loads(line) for line in led.read_text().splitlines() if line]
    v = json.loads(json.dumps(rows[0]))
    v["canonical"] = {"status": "exact_complete", "j_acoustic": 9.9, "score_id": "other-score"}
    v["metric_id"] = "other-metric"
    rows.append(v)
    led.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    man, snap = _snap(repo)
    scr = snap.obs[snap.by_key["runs/r1/designs/aaaaaaaaaaaa"]]
    assert scr["ledger"]["overlay_conflict"] is True
    # determinism: the first row in file order is kept, never the last writer
    assert scr["ledger"]["canonical"]["j_acoustic"] == 3.0
    assert snap.meta["sources"]["ledger"]["overlay_conflicts"] == 1


def test_curves_digest_is_bound_and_tampering_is_refused(repo):
    """H08: the arrays are the ranked data, so the generation must pin and verify their bytes."""
    man, snap = _snap(repo)
    assert snap.meta["curves_sha256"] == hashlib.sha256(Path(man["curves"]).read_bytes()).hexdigest()
    assert snap.curves_verified is True
    arrays = dict(np.load(man["curves"]))
    victim = next(k for k in arrays if k.endswith("__bw_h"))
    arrays[victim] = arrays[victim] + 100.0
    np.savez_compressed(man["curves"], **arrays)
    with pytest.raises(Q.QueryError, match="do not match the manifest"):
        Q.Snapshot(Path(man["path"]))


def test_identical_physical_solve_counted_once_with_links(repo):    # same design/mesh/solve hash and byte-identical metrics in another run: a cache/replay link
    src = repo / "runs/r3/designs/eeeeeeeeeeee"
    _run(repo, "runs/r4")
    shutil.copytree(src, repo / "runs/r4/designs/eeeeeeeeeeee")
    (repo / "runs/r4/search.ndjson").write_text((repo / "runs/r3/search.ndjson").read_text().splitlines()[0] + "\n")
    _, snap = _snap(repo)
    a, b = snap.obs[snap.by_key["runs/r3/designs/eeeeeeeeeeee"]], snap.obs[snap.by_key["runs/r4/designs/eeeeeeeeeeee"]]
    assert a["dup_of"] is None and b["dup_of"] == a["key"] and a["dup_keys"] == [b["key"]]
    r = Q.run_query(snap, {"sort": "width_mm", "page_size": "200"})
    assert b["key"] not in _keys(r) and a["key"] in _keys(r)
    assert r["excluded_reasons"]["duplicate occurrence of an already-counted physical solve"] == 1
    assert b["key"] in _keys(Q.run_query(snap, {"sort": "width_mm", "dedup": "false", "page_size": "200"}))


def test_same_physical_id_with_different_bytes_is_a_conflict_not_a_choice(repo):
    src = repo / "runs/r3/designs/eeeeeeeeeeee"
    _run(repo, "runs/r4")
    shutil.copytree(src, repo / "runs/r4/designs/eeeeeeeeeeee")
    m = json.loads((repo / "runs/r4/designs/eeeeeeeeeeee/metrics.json").read_text())
    m["bw_h_deg"][0] = 10.0
    (repo / "runs/r4/designs/eeeeeeeeeeee/metrics.json").write_text(json.dumps(m))
    (repo / "runs/r4/search.ndjson").write_text((repo / "runs/r3/search.ndjson").read_text().splitlines()[0] + "\n")
    _, snap = _snap(repo)
    a, b = snap.obs[snap.by_key["runs/r3/designs/eeeeeeeeeeee"]], snap.obs[snap.by_key["runs/r4/designs/eeeeeeeeeeee"]]
    assert a["physical_id_conflict"] and b["physical_id_conflict"] and a["dup_of"] is None and b["dup_of"] is None
    assert a["response_variants"] == [b["key"]]


def test_same_response_with_metric_scalar_drift_is_one_solve_flagged(repo):
    src = repo / "runs/r3/designs/eeeeeeeeeeee"
    _run(repo, "runs/r4")
    shutil.copytree(src, repo / "runs/r4/designs/eeeeeeeeeeee")
    m = json.loads((repo / "runs/r4/designs/eeeeeeeeeeee/metrics.json").read_text())
    m["scalars"]["f_load_hz"] = 640.0                     # newer metric code, same stored curves
    (repo / "runs/r4/designs/eeeeeeeeeeee/metrics.json").write_text(json.dumps(m))
    (repo / "runs/r4/search.ndjson").write_text((repo / "runs/r3/search.ndjson").read_text().splitlines()[0] + "\n")
    man, snap = _snap(repo)
    a, b = snap.obs[snap.by_key["runs/r3/designs/eeeeeeeeeeee"]], snap.obs[snap.by_key["runs/r4/designs/eeeeeeeeeeee"]]
    assert b["dup_of"] == a["key"] and a["metric_scalars_vary"] and not a["physical_id_conflict"]
    assert man["dedup"]["scalar_drift_groups"] == 1


# ------------------------------------------------------------------ Gate A: size basis

def test_unknown_dims_are_unknown_not_pass(repo):
    _, snap = _snap(repo)
    r = Q.run_query(snap, {"w_max": "500", "sort": "width_mm", "page_size": "200"})
    assert "runs/r2/designs/dddddddddddd" not in _keys(r)
    assert r["unknown_reasons"]["width unknown"] == 1
    assert "runs/r2/designs/cccccccccccc" not in _keys(r)    # actual width 700 > 500 (not the brief)


def test_size_basis_recorded_scope_is_strict(repo):
    _, snap = _snap(repo)
    o = snap.obs[snap.by_key["runs/r2/designs/bbbbbbbbbbbb"]]
    assert o["dims_source"] == "search_ndjson_bbox" and o["size"]["scope"] == "unknown"
    browse = Q.run_query(snap, {"w_max": "500", "sort": "width_mm"})
    strict = Q.run_query(snap, {"w_max": "500", "sort": "width_mm", "size_basis": "recorded_scope"})
    assert browse["counts"]["ranked"] > 0 and strict["counts"]["ranked"] == 0
    assert strict["unknown_reasons"]["size scope not recorded (solve-domain bbox only)"] == browse["counts"]["eligible"]


def test_mesh_backfill_when_no_recorded_bbox(tmp_path):
    root = tmp_path
    _run(root, "runs/rx")
    h = "123456789abc"
    _design(root, "runs/rx", h, bw_h=[70.0] * 6, bw_v=[50.0] * 6, dims=None)
    nd = json.loads((root / "runs/rx/search.ndjson").read_text())
    nd["quadrants"] = "1"
    (root / "runs/rx/search.ndjson").write_text(json.dumps(nd) + "\n")
    (root / f"runs/rx/designs/{h}/mesh.msh").write_text(
        "$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$Nodes\n4\n1 0 0 -0.003\n2 0.2 0 -0.003\n3 0.2 0.14 0.1\n"
        "4 0 0.14 0.1\n$EndNodes\n$Elements\n2\n1 2 2 1 1 1 2 3\n2 2 2 1 1 1 3 4\n$EndElements\n",
        encoding="utf-8", newline="\n")
    before = _tree_digest(root)
    man = B.build(root, None, Path("runs/explorer"))
    snap = Q.Snapshot(Path(man["path"]))
    o = snap.obs[snap.by_key[f"runs/rx/designs/{h}"]]
    assert o["dims_mm"] == pytest.approx([400.0, 280.0, 103.0]) and o["dims_source"] == "mesh_bbox_backfill"
    assert o["size"]["mesh_backfill"] == "ok" and o["size"]["scope"] == "unknown"
    assert _tree_digest(root) == before


# ------------------------------------------------------------------ ranking exactness

def test_sort_exact_with_stable_ties_and_paging(repo):
    _, snap = _snap(repo)
    full = Q.run_query(snap, {"page_size": "200"})
    vals = [x["sort_value"] for x in full["rows"]]
    assert vals == sorted(vals)
    ties = [x["key"] for x in full["rows"] if x["sort_value"] == 5.0]
    assert ties == sorted(ties) == ["runs/r2/designs/bbbbbbbbbbbb", "runs/r3/designs/eeeeeeeeeeee"]
    assert full["counts"]["unranked_missing_sort_value"] == 3   # verify + 2 BO rows have no ledger J
    paged = []
    for p in range(10):
        r = Q.run_query(snap, {"page": str(p), "page_size": "2"})
        paged += _keys(r)
        if not r["has_more"]:
            break
    assert paged == _keys(full)


def test_pareto_after_filter_keeps_compact_design(repo):
    _, snap = _snap(repo)
    glob_ = Q.run_query(snap, {"px": "width_mm", "py": "canonical_j"})
    filt = Q.run_query(snap, {"w_max": "350", "px": "width_mm", "py": "canonical_j"})
    pts = {p[0]: p[3] for p in filt["scatter"]["points"]}
    assert pts["runs/r2/designs/bbbbbbbbbbbb"] and pts["runs/r3/designs/eeeeeeeeeeee"]   # exact tie kept
    assert glob_["scatter"]["n_plotted"] > filt["scatter"]["n_plotted"]


def test_skyline_matches_bruteforce_oracle():
    rng = np.random.default_rng(7)
    for _ in range(50):
        n = int(rng.integers(1, 80))
        a = rng.integers(0, 8, size=(n, 2)).astype(float)
        assert np.array_equal(Q.skyline_2d(a[:, 0], a[:, 1]), nondominated(a))


# ------------------------------------------------------------------ Gate C: preference ranking

PREF = [{"key": "width_mm", "aspiration": 300.0, "tolerance": 50.0, "weight": 1.0, "direction": 1},
        {"key": "corridor_wfrac", "aspiration": 1.0, "tolerance": 0.1, "weight": 2.0, "direction": -1}]


def test_asf_is_strictly_monotone_under_dominance():
    rng = np.random.default_rng(3)
    for _ in range(400):
        a = rng.uniform(0, 1000, 2) * np.array([1, 0.001])
        better = a.copy()
        k = int(rng.integers(0, 2))
        better[k] += (-1 if PREF[k]["direction"] == 1 else 1) * rng.uniform(1e-6, 5) * (1 if k == 0 else 0.01)
        ra, _ = Q.asf_scores(a[None, :], PREF, 0.01)
        rb, _ = Q.asf_scores(better[None, :], PREF, 0.01)
        assert rb[0] < ra[0]


def test_pref_ranking_matches_exhaustive_oracle_and_explains_terms(repo):
    _, snap = _snap(repo)
    p = dict(CORR, rank="pref", pref=["width_mm:300:50:1", "corridor_wfrac:1:0.1:2"], page_size="200")
    r = Q.run_query(snap, p)
    oracle = []
    for row in Q.run_query(snap, dict(CORR, sort="width_mm", page_size="200"))["rows"]:
        w, c = row["dims_mm"][0], row["corridor"]["wfrac_band"]
        terms = [1.0 * (w - 300) / 50, 2.0 * -(c - 1.0) / 0.1]
        oracle.append((max(terms) + 0.01 * sum(terms), row["key"]))
    assert _keys(r) == [k for _, k in sorted(oracle)]
    top = r["rows"][0]
    assert sum(t["binding"] for t in top["pref_terms"]) == 1
    assert r["ranking"]["schema"] == Q.RANKING_SCHEMA and r["ranking"]["exact"] is True


@pytest.mark.parametrize("params,msg", [
    ({"rank": "pref"}, "needs at least one"), ({"pref": "width_mm:300:50:1"}, "set rank=pref"),
    ({"rank": "pref", "pref": "width_mm:300:0:1"}, "tolerance must be > 0"),
    ({"rank": "pref", "pref": "width_mm:300:50:0"}, "every weight is zero"),
    ({"rank": "pref", "pref": ["width_mm:300:50:1", "width_mm:1:1:1"]}, "given twice"),
    ({"rank": "pref", "pref": "corridor_frac:1:1:1"}, "needs a corridor"),
    ({"rank": "pref", "pref": "nope:1:1:1"}, "unknown criterion"),
    ({"rank": "pref", "pref": "width_mm:300:50"}, "criterion:aspiration"),
])
def test_pref_validation(repo, params, msg):
    _, snap = _snap(repo)
    with pytest.raises(Q.QueryError, match=msg):
        Q.run_query(snap, params)


def test_missing_pref_criterion_is_unranked_not_renormalised(repo):
    _, snap = _snap(repo)
    r = Q.run_query(snap, {"rank": "pref", "pref": ["width_mm:300:50:1", "canonical_j:3:1:1"], "page_size": "200"})
    assert S_BO not in _keys(r)                          # no ledger J -> cannot be scored on it
    assert r["counts"]["unranked_missing_sort_value"] >= 2


# ------------------------------------------------------------------ Gate B: Bayesian coverage

def test_bo_coverage_lineage_and_method_labels(repo):
    _, snap = _snap(repo)
    s = snap.obs[snap.by_key[S_BO]]
    assert s["method"] == "bo_study:turbo" and s["ledger"] is None          # (g) not in ledger, found
    assert [lk["attempt_id"] for lk in s["study_links"]] == ["att1"]
    assert snap.obs[snap.by_key["runs/r2/designs/bbbbbbbbbbbb"]]["method"] == "search_cma"
    states = {p["attempt_id"]: p["state"] for p in snap.proposals}
    assert states == {"att1": "evaluated_linked", "att1v": "evaluated_linked", "att2": "pending",
                      "att3": "refused"}
    assert {p["attempt_id"]: p["observation_key"] for p in snap.proposals}["att1"] == S_BO


def test_measured_bo_winner_outranks_cma_under_same_contract(repo):
    _, snap = _snap(repo)                                                    # (a)
    r = Q.run_query(snap, dict(CORR, rank="pref", pref=["width_mm:250:50:1", "corridor_mean_dev:0:2:1"],
                               tier="screen", page_size="200"))
    assert r["rows"][0]["key"] == S_BO
    assert {m["method"] for m in r["by_method"]} >= {"bo_study:turbo", "search_cma"}


def _model_fields(obj) -> list:
    """Any recorded model-output field or value (prediction/acquisition) inside an observation."""
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("predicted", "acquisition", "j_mean", "y_mean", "y_sd") or v in (99.0, 1e9, -100.0):
                hits.append(k)
            hits += _model_fields(v)
    elif isinstance(obj, list):
        for v in obj:
            hits += _model_fields(v)
    return hits


def test_predicted_only_point_never_ranked_and_acquisition_never_leaks(repo):
    _, snap = _snap(repo)                                                    # (b) + (h)
    for params in ({"sort": "width_mm", "page_size": "200"}, {"sort": "width_mm", "evidence": "all", "page_size": "200"},
                   dict(CORR, sort="corridor_worst_dev", page_size="200")):
        r = Q.run_query(snap, params)
        assert not any("b1b1b1b1b1b1" in k for k in _keys(r))
        for row in r["rows"]:
            assert not _model_fields(row)
    for o in snap.obs:                     # selection_reason "acquisition" is provenance, not a value
        assert not _model_fields(o)
    pending = [p for p in snap.proposals if p["state"] == "pending"][0]
    assert pending["predicted"] == PRED and pending["observation_key"] is None


def test_pending_proposal_becomes_observation_on_refresh_without_rewriting_history(repo):
    _, s1 = _snap(repo)                                                      # (d)
    _design(repo, f"runs/study-{PKG[:16]}/screen", "b1b1b1b1b1b1", bw_h=[72.0] * 6, bw_v=[50.0] * 6,
            dims=(290.0, 190.0, 150.0), mesh_hash="m1", solve_hash="s9")
    con = sqlite3.connect(repo / "runs/night/arm/studies.sqlite3")
    con.execute("UPDATE attempts SET status='resolved', result_json=? WHERE id='att2'",
                (json.dumps({"design_hash": "b1b1b1b1b1b1", "outcome": "success", "physical_measurement": True}),))
    con.execute("INSERT INTO observations VALUES (?,?,?,?,?,?)", (STUDY, PKG, 9, "att2", "patt2", "x"))
    con.commit()
    con.close()
    _, s2 = _snap(repo)
    key = f"runs/study-{PKG[:16]}/screen/designs/b1b1b1b1b1b1"
    p2 = {p["attempt_id"]: p for p in s2.proposals}["att2"]
    assert p2["state"] == "evaluated_linked" and p2["observation_key"] == key
    assert p2["predicted"] == PRED                                           # history kept verbatim
    assert key in _keys(Q.run_query(s2, {"sort": "width_mm", "page_size": "200"}))
    assert {p["attempt_id"]: p for p in s1.proposals}["att2"]["state"] == "pending"


def test_bo_screen_and_verify_are_distinct_observations(repo):
    _, snap = _snap(repo)                                                    # (e)
    s, v = snap.obs[snap.by_key[S_BO]], snap.obs[snap.by_key[V_BO]]
    assert s["tier"] == "screen" and v["tier"] == "verify" and s["physical_id"] != v["physical_id"]
    assert [lk["attempt_id"] for lk in v["study_links"]] == ["att1v"]


def test_corrupt_study_artifact_is_explicitly_incomplete(repo):
    (repo / S_BO / "metrics.json").write_text("{not json")                  # (f)
    _, snap = _snap(repo)
    assert snap.obs[snap.by_key[S_BO]]["exclusion"] == "metrics_unreadable"
    r = Q.run_query(snap, {"sort": "width_mm"})
    assert r["excluded_reasons"]["evidence: metrics_unreadable"] == 1


def test_unreadable_registry_is_typed_not_fatal(repo):
    (repo / "runs/night/arm/studies.sqlite3").write_bytes(b"this is not sqlite")
    _, snap = _snap(repo)
    regs = snap.meta["sources"]["registries"]
    assert regs["runs/night/arm/studies.sqlite3"]["error"]
    assert snap.obs[snap.by_key[S_BO]]["method"] == "study:unknown"          # no invented policy


def test_method_filter_and_counts(repo):
    _, snap = _snap(repo)
    r = Q.run_query(snap, {"method": "bo_study:turbo", "sort": "width_mm"})
    assert set(_keys(r)) == {S_BO, V_BO}
    with pytest.raises(Q.QueryError, match="method: unknown"):
        Q.run_query(snap, {"method": "EGO"})


# ------------------------------------------------------------------ Gate A: corridor evidence

def test_corridor_uses_stored_grid_only(repo):
    _, snap = _snap(repo)
    r = Q.run_query(snap, dict(CORR, sort="corridor_worst_dev", page_size="50"))
    assert r["unknown_reasons"] == {"corridor: insufficient frequency support or invalid curve": 1}
    assert "runs/r3/designs/ffffffffffff" not in _keys(r)
    c = Q.corridor_eval([1000.0, 2000.0, 4000.0], [50.0, 70.0, 100.0], None,
                        {"band_lo": 1000.0, "band_hi": 4000.0, "h_lo": 60.0, "h_hi": 90.0, "v_lo": None,
                         "v_hi": None})
    assert c["status"] == "ok" and c["worst_dev"] == 10.0 and c["frac"] == pytest.approx(1 / 3)
    assert c["mean_dev"] == pytest.approx((0.5 * 10 + 0 + 0.5 * 10) / 2)


def _corr(freqs, bw_h, **extra):
    q = {"band_lo": 1000.0, "band_hi": 8000.0, "h_lo": 60.0, "h_hi": 90.0, "v_lo": None, "v_hi": None}
    q.update(extra)
    return Q.corridor_eval(freqs, bw_h, None, q)


def test_senior_counterexample_sparse_interior_cluster():
    """Handoff v4 Gate A.3: 3 bins over 0.144 oct of a 3-oct band must not read as full compliance."""
    c = _corr([900, 3800, 4000, 4200, 8500], [70] * 5)
    assert c["status"] == "ok" and c["frac"] == 1.0 and c["wfrac_observed"] == 1.0
    assert c["wfrac_band"] == pytest.approx(0.1443899 / 3.0, rel=1e-5)
    assert c["edge_gap_oct"]["lo"] == pytest.approx(np.log2(3800 / 1000))
    assert c["edge_gap_oct"]["hi"] == pytest.approx(np.log2(8000 / 4200))
    capped = _corr([900, 3800, 4000, 4200, 8500], [70] * 5, max_gap_oct=0.2)
    assert capped["status"] == "insufficient_support" and "edges" in capped["reason"]


def test_band_share_gate_is_separate_from_sampled_bin_gate(repo):
    _, snap = _snap(repo)
    base = dict(CORR, sort="corridor_wfrac")
    a = Q.run_query(snap, dict(base, corridor_min_frac="1"))
    b = Q.run_query(snap, dict(base, corridor_min_wfrac="1"))
    assert a["query"]["corridor_min_frac"] == 1.0 and b["query"]["corridor_min_wfrac"] == 1.0
    # grid 250..8000 covers 1-8 kHz with endpoints: both shares are 1 for compliant rows
    assert a["counts"]["ranked"] == b["counts"]["ranked"] > 0
    assert b["corridor_policy"]["schema"] == "corridor-v2"


def test_sampled_fraction_is_not_band_fraction():
    c = _corr([1000.0, 1001.0, 2000.0, 8000.0], [10.0, 70.0, 70.0, 70.0])
    assert c["status"] == "ok" and c["frac"] == pytest.approx(0.75) and c["wfrac_band"] > 0.999


def test_large_internal_gap_needs_declared_ceiling():
    f = [1000.0, 2000.0, 7000.0, 8000.0]
    assert _corr(f, [70.0] * 4)["status"] == "ok"
    capped = _corr(f, [70.0] * 4, max_gap_oct=1.0)
    assert capped["status"] == "insufficient_support" and capped["max_internal_gap_oct"] > 1.0


def test_duplicate_and_nonmonotonic_grids_refused():
    for f in ([1000.0, 2000.0, 2000.0, 8000.0], [1000.0, 3000.0, 2000.0, 8000.0]):
        c = _corr(f, [70.0] * 4)
        assert c["status"] == "invalid" and "nonmonotonic" in c["reason"]


def test_band_endpoints_are_explicit_not_implied():
    f = [900.0, 1001.0, 2000.0, 4000.0, 7999.0, 9000.0]
    plain = _corr(f, [70.0] * 6)
    assert plain["status"] == "ok" and plain["endpoint_missing"] == {"lo": True, "hi": True}
    strict = _corr(f, [70.0] * 6, require_endpoints=True)
    assert strict["status"] == "insufficient_support" and "endpoint" in strict["reason"]


def test_missing_and_invalid_beamwidth_values_refused():
    f = [1000.0, 2000.0, 4000.0, 8000.0]
    assert _corr(f, None)["status"] == "invalid"
    assert _corr(f, [70.0, float("nan"), 70.0, 70.0])["status"] == "invalid"
    assert _corr(f, [70.0] * 3)["status"] == "invalid"


def test_vectorised_corridor_matches_scalar_oracle(repo):
    _, snap = _snap(repo)
    r = Q.run_query(snap, dict(CORR, sort="corridor_mean_dev", page_size="200"))
    q = {**{k: float(v) for k, v in CORR.items()}, "max_gap_oct": None, "require_endpoints": False}
    for row in r["rows"]:
        c = snap.curve(snap.by_key[row["key"]])
        ref = Q.corridor_eval(c["freqs_hz"], c["bw_h_deg"], c["bw_v_deg"], q)
        for k in ("frac", "wfrac_band", "mean_dev", "worst_dev"):
            assert row["corridor"][k] == pytest.approx(ref[k])


def test_detached_lobe_keeps_legacy_width_separate_from_eligibility(repo):
    _, snap = _snap(repo)
    o = snap.obs[snap.by_key["runs/r2/designs/cccccccccccc"]]
    assert o["scalars"]["n_multilobe_h"] == 3
    r = Q.run_query(snap, {"no_multilobe": "1"})
    assert "runs/r2/designs/cccccccccccc" not in _keys(r)
    assert r["excluded_reasons"]["multi-lobe pattern at some stored frequency"] == 1


# ------------------------------------------------------------------ validation and empty results

@pytest.mark.parametrize("params,msg", [
    ({"bogus": "1"}, "unknown query field"), ({"w_max": "nan"}, "finite"), ({"w_max": "-3"}, "outside"),
    ({"h_lo": "90", "h_hi": "60", "band_lo": "1000", "band_hi": "2000"}, "h_lo > h_hi"),
    ({"h_lo": "60", "h_hi": "90"}, "needs band_lo"), ({"sort": "corridor_frac"}, "needs a corridor"),
    ({"px": "width_mm"}, "both or neither"), ({"family": "nope"}, "unknown"),
    ({"page_size": "5000"}, "outside"), ({"band_lo": "8000", "band_hi": "1000"}, "band_lo must be"),
    ({"w_max": ["300", "400"]}, "more than once"), ({"no_multilobe": "maybe"}, "expected true/false"),
    ({"page": "1.5"}, "integer"), ({"dedup": "2"}, "expected true/false"),
    ({"corridor_min_wfrac": "0.5"}, "needs a corridor"), ({"evidence": "replayed"}, "evidence"),
])
def test_validation_rejects(repo, params, msg):
    _, snap = _snap(repo)
    with pytest.raises(Q.QueryError, match=msg):
        Q.run_query(snap, params)


def test_empty_result_has_funnel_and_relaxations_never_applied(repo):
    _, snap = _snap(repo)
    r = Q.run_query(snap, {"w_max": "200", "sort": "width_mm"})
    assert r["counts"]["ranked"] == 0 and r["rows"] == []
    assert r["query"]["w_max"] == 200.0                                      # not silently widened
    rel = {x["constraint"]: x for x in r["relaxations"]}
    assert rel["w_max"]["admitted_if_removed"] >= 8
    assert rel["w_max"]["smallest_value_needed"] == pytest.approx(280.0)     # the BO design


def test_manifest_reproduces_ranking(repo):
    _, snap = _snap(repo)
    params = dict(CORR, rank="pref", pref=["width_mm:300:50:1", "corridor_wfrac:1:0.1:2"])
    m = Q.manifest(snap, params)
    again = Q.run_query(snap, dict(params, page_size="200"))
    assert [x["key"] for x in m["rows"]] == _keys(again)
    assert all(x["metrics_sha256"] for x in m["rows"]) and m["generation"] == snap.generation


def test_detail_carries_curves_proposals_and_same_geometry(repo):
    _, snap = _snap(repo)
    d = Q.observation_detail(snap, S_BO)
    assert d["curves"]["bw_h_deg"][0] == 70.0
    assert [p["attempt_id"] for p in d["proposals"]] == ["att1"]
    assert d["proposals"][0]["predicted"] == {"j_mean": 0.5}                 # labelled model output
    assert [x["key"] for x in d["same_geometry"]] == [V_BO]


# ------------------------------------------------------------------ query path purity / pinning

def test_query_path_imports_no_solver(repo):
    _snap(repo)
    code = ("import sys; from pathlib import Path; from hornlab_search.explorer import query as Q;"
            f"s=Q.load_snapshot(Path({str(repo)!r})); Q.run_query(s, {{'px':'width_mm','py':'canonical_j'}});"
            "Q.run_query(s, {'rank':'pref','pref':'width_mm:300:50:1'});"
            "bad=[m for m in sys.modules if m.startswith(('hornlab_search.solve','hornlab_search.mesh',"
            "'hornlab_search.dataset.store','hornlab_search.objective','hornlab_search.bo.model',"
            "'hornlab_search.studies','torch','botorch','juliacall','bempp','sqlite3'))];"
            "print(bad); sys.exit(1 if bad else 0)")
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=Path(__file__).parents[1])
    assert p.returncode == 0, p.stdout + p.stderr


def _change_metric_bytes(repo):
    p = repo / "runs/r2/designs/bbbbbbbbbbbb/metrics.json"
    m = json.loads(p.read_text())
    m["bw_h_deg"][0] = 80.0
    p.write_text(json.dumps(m))


def test_pinned_generation_survives_refresh_between_pages(repo):
    _, snap1 = _snap(repo)
    first = Q.run_query(snap1, {"page": "0", "page_size": "2"})
    gen = first["generation"]
    _change_metric_bytes(repo)
    man2, _ = _snap(repo)
    assert man2["generation"] != gen
    pinned = Q.load_snapshot(repo, generation=gen)
    page1 = Q.run_query(pinned, {"page": "1", "page_size": "2", "gen": gen})
    assert page1["pinned"] is True and page1["content_identity"] == first["content_identity"]
    fresh = Q.run_query(Q.load_snapshot(repo), {"page": "1", "page_size": "2"})
    assert fresh["generation"] == man2["generation"] and fresh["content_identity"] != page1["content_identity"]


def test_detail_is_pinned_after_refresh(repo):
    man, snap = _snap(repo)
    key = "runs/r2/designs/bbbbbbbbbbbb"
    assert Q.observation_detail(snap, key)["curves"]["bw_h_deg"][0] == 75.0
    _change_metric_bytes(repo)
    _snap(repo)
    pinned = Q.load_snapshot(repo, generation=man["generation"])
    assert Q.observation_detail(pinned, key)["curves"]["bw_h_deg"][0] == 75.0
    assert Q.observation_detail(Q.load_snapshot(repo), key)["curves"]["bw_h_deg"][0] == 80.0


def test_missing_generation_and_wrong_pin_refused(repo):
    _, snap = _snap(repo)
    with pytest.raises(FileNotFoundError, match="generation"):
        Q.load_snapshot(repo, generation="20260101T000000Z-deadbeefef")
    with pytest.raises(Q.QueryError, match="invalid generation token"):
        Q.load_snapshot(repo, generation="../../etc/passwd")
    with pytest.raises(Q.QueryError, match="does not match"):
        Q.run_query(snap, {"gen": "20260101T000000Z-deadbeefef"})


def test_failed_build_keeps_last_good_generation(repo):
    man, _ = _snap(repo)
    (repo / "runs/explorer/build.lock").write_text("other builder")
    _change_metric_bytes(repo)
    with pytest.raises(RuntimeError, match="another Explorer build"):
        B.build(repo, Path("runs/ledgers/test"), Path("runs/explorer"))
    assert (repo / "runs/explorer/CURRENT").read_text().strip() == Path(man["path"]).name
    assert Q.load_snapshot(repo, generation=man["generation"]).generation == man["generation"]


def test_empty_archive_publishes_meaningful_empty_snapshot(tmp_path):
    man = B.build(tmp_path, None, Path("runs/explorer"))
    snap = Q.Snapshot(Path(man["path"]))
    r = Q.run_query(snap, {"sort": "width_mm"})
    assert man["n_observations"] == 0 and r["counts"]["total"] == 0 and r["rows"] == []


def test_minimum_size_filter_and_inverted_range(repo):
    _, snap = _snap(repo)
    r = Q.run_query(snap, {"w_min": "350", "sort": "width_mm", "page_size": "200"})
    assert all(x["dims_mm"][0] >= 350 for x in r["rows"]) and r["excluded_reasons"]["width < 350 mm"] >= 3
    assert r["unknown_reasons"]["width unknown"] == 1
    with pytest.raises(Q.QueryError, match="w_min > w_max"):
        Q.run_query(snap, {"w_min": "500", "w_max": "400"})


# ------------------------------------------------------------------ features-v1 (response.npz)

def _write_response(path: Path, freqs, half_deg, *, side=None, re_z=None, di_half=None, conv="normalized_rho_c",
                    distance=2.0, motion="normal"):
    """Synthetic but format-true response.npz via the solver cache's own writer."""
    from hornlab_search.solve.cache import save_response
    from hornlab_search.types import Response
    ang = np.arange(-90.0, 90.1, 5.0)
    nf = len(freqs)

    def cut(h):
        d = -6.0 * (ang / h) ** 2
        if side is not None:
            sa, sl = side
            d = np.maximum(d, sl - 6.0 * ((np.abs(ang) - sa) / 6.0) ** 2)
        return 90.0 + d
    spl = np.stack([cut(h) for h in (half_deg if isinstance(half_deg, list) else [half_deg] * nf)])
    nT, nP = 13, 8
    th = np.repeat(np.linspace(0, 180, nT), nP)
    ph = np.tile(np.linspace(0, 360, nP, endpoint=False), nT)
    dirs = np.stack([np.sin(np.radians(th)) * np.cos(np.radians(ph)),
                     np.sin(np.radians(th)) * np.sin(np.radians(ph)), np.cos(np.radians(th))], 1)
    bh = di_half or [30.0] * nf
    bal = np.stack([90.0 - 6.0 * (th / h) ** 2 for h in bh])
    z = np.asarray(re_z if re_z is not None else [1.0] * nf, float) + 0.1j
    save_response(path, Response(freqs_hz=np.asarray(freqs, float), h_angles_deg=ang, v_angles_deg=ang,
                                 spl_h_db=spl, spl_v_db=spl, balloon_dirs=dirs, spl_balloon_db=bal, z_throat=z,
                                 backend="test", meta={"balloon_grid": [nT, nP], "z_throat_convention": conv,
                                                       **({"source_motion": motion} if motion else {}),
                                                       "spl_reference": "test", "distance_m": distance,
                                                       "balloon_layout": "theta_major_inclusive"}))


@pytest.fixture()
def farch(tmp_path):
    """Three real-response observations: detached lobe, censored main lobe, clean narrowing horn."""
    root = tmp_path
    _run(root, "runs/f1")
    # A: legacy width 80 deg looks ideal for H 60-90, but the main lobe is 40 deg plus a -3 dB lobe at 70 deg
    _design(root, "runs/f1", "a00000000000", bw_h=[80.0] * 6, bw_v=[80.0] * 6, dims=(300.0, 200.0, 150.0),
            solve_hash="sa")
    _write_response(root / "runs/f1/designs/a00000000000/response.npz", FREQS, 20.0, side=(70.0, -3.0),
                    re_z=[0.3, 0.5, 0.8, 0.9, 1.0, 1.0])
    # B: main lobe wider than the +-90 deg cut -> censored (lower bound 180)
    _design(root, "runs/f1", "b00000000000", bw_h=[180.0] * 6, bw_v=[180.0] * 6, dims=(300.0, 200.0, 150.0),
            solve_hash="sb")
    _write_response(root / "runs/f1/designs/b00000000000/response.npz", FREQS, 200.0,
                    re_z=[0.2, 0.2, 0.3, 0.8, 0.9, 0.9])
    # C: clean 75-deg main lobe, DI narrowing with frequency
    _design(root, "runs/f1", "c00000000000", bw_h=[75.0] * 6, bw_v=[75.0] * 6, dims=(300.0, 200.0, 150.0),
            solve_hash="sc")
    _write_response(root / "runs/f1/designs/c00000000000/response.npz", FREQS, 37.5,
                    di_half=[60.0, 50.0, 40.0, 30.0, 25.0, 20.0], re_z=[0.9, 1.0, 1.0, 1.0, 1.0, 1.0])
    man = B.build(root, None, Path("runs/explorer"), feature_workers=1)
    return root, Q.Snapshot(Path(man["path"])), man


FA, FB, FC = (f"runs/f1/designs/{h}" for h in ("a00000000000", "b00000000000", "c00000000000"))
HC = {"band_lo": "1000", "band_hi": "8000", "h_lo": "60", "h_hi": "90"}


def test_features_derived_with_recorded_conventions(farch):
    root, snap, man = farch
    assert man["feature_stats"]["status"] == {"ok": 3}
    for k in (FA, FB, FC):
        f = snap.obs[snap.by_key[k]]["features"]
        assert f["status"] == "ok" and f["schema"] == "explorer-features-v1"
    assert len(snap.meta["conventions"]) == 1
    (conv,) = snap.meta["conventions"].values()
    assert conv["conventions"]["z_throat_convention"] == "normalized_rho_c" and conv["n"] == 3
    gid, pos = snap.row_grid[snap.by_key[FC]]
    g = snap.grids[gid]
    # main_lobe interpolates linearly in dB between the 5-degree samples of this synthetic cut
    assert g["ml_h"][pos][0] == pytest.approx(75.0, abs=0.1) and g["ml_h_cens"][pos].max() == 0.0


def test_fake_response_is_unreadable_not_zero(repo):
    _, snap = _snap(repo)
    f = snap.obs[snap.by_key["runs/r2/designs/bbbbbbbbbbbb"]]["features"]
    assert f["status"] == "unreadable" and f["reasons"]
    r = Q.run_query(snap, dict(CORR, width_basis="main_lobe", sort="corridor_worst_dev"))
    assert r["counts"]["ranked"] == 0
    assert r["unknown_reasons"]["corridor: insufficient frequency support or invalid curve"] >= 5


def test_detached_lobe_legacy_passes_main_lobe_fails(farch):
    _, snap, _ = farch
    leg = Q.run_query(snap, dict(HC, sort="corridor_worst_dev", corridor_min_frac="1"))
    assert FA in _keys(leg)                                   # legacy outermost width 80 looks ideal
    ml = Q.run_query(snap, dict(HC, width_basis="main_lobe", sort="corridor_worst_dev", corridor_min_frac="1"))
    assert FA not in _keys(ml) and FC in _keys(ml)
    lobe = Q.run_query(snap, dict(HC, max_outside_db="-6", sort="width_mm"))
    assert FA not in _keys(lobe) and FC in _keys(lobe) and FB in _keys(lobe)   # skirt below -6 is not a lobe
    assert lobe["excluded_reasons"]["level outside main lobe > -6 dB"] == 1
    with pytest.raises(Q.QueryError, match="outside"):
        Q.run_query(snap, dict(HC, max_outside_db="-10"))      # below the threshold = sampled skirt


def test_censored_main_lobe_is_lower_bound_never_imputed(farch):
    _, snap, _ = farch
    tight = Q.run_query(snap, dict(HC, width_basis="main_lobe", sort="corridor_worst_dev", page_size="50"))
    b = [x for x in tight["rows"] if x["key"] == FB][0]
    assert b["corridor"]["frac"] == 0.0 and b["corridor"]["worst_dev"] == pytest.approx(90.0)  # 180 > 90
    wide = Q.run_query(snap, {"band_lo": "1000", "band_hi": "8000", "h_lo": "60", "h_hi": "200",
                              "width_basis": "main_lobe", "sort": "corridor_worst_dev"})
    assert FB not in _keys(wide)                              # 180 <= 200: indeterminate everywhere
    assert wide["unknown_reasons"]["corridor: insufficient frequency support or invalid curve"] == 1


def test_loading_onset_matches_acoustic_v2_oracle(farch):
    from hornlab_search.metrics.acoustic_v2 import _sustained_onset
    rng = np.random.default_rng(5)
    f = np.asarray(FREQS)
    for _ in range(300):
        ok = rng.random((1, 6)) < 0.6
        dwell = int(rng.integers(1, 4))
        on, st = Q._sustained_onset_rows(f, ok, dwell)
        ref = _sustained_onset(f, ok[0], dwell)
        assert st[0] == ref["status"]
        assert (ref["onset_hz"] is None and np.isnan(on[0])) or on[0] == ref["onset_hz"]
    _, snap, _ = farch
    r = Q.run_query(snap, {"sort": "loading_onset_hz", "page_size": "10"})
    vals = {x["key"]: x["sort_value"] for x in r["rows"]}
    assert vals[FA] == 1000.0 and vals[FB] == 2000.0 and vals[FC] == 250.0
    cut = Q.run_query(snap, {"sort": "loading_onset_hz", "load_onset_max": "1500"})
    assert set(_keys(cut)) == {FA, FC}
    hi = Q.run_query(snap, {"sort": "loading_onset_hz", "load_threshold": "0.95"})
    assert FB not in _keys(hi) and hi["counts"]["unranked_missing_sort_value"] == 1   # never reaches 0.95


def test_target_mode_is_two_sided_and_required_for_di(farch):
    _, snap, _ = farch
    with pytest.raises(Q.QueryError, match="no inherent better direction"):
        Q.run_query(snap, dict(HC, rank="pref", pref="di_band_slope_db_per_dec:3:1:1"))
    with pytest.raises(Q.QueryError, match="Pareto dominance is undefined"):
        Q.run_query(snap, dict(HC, px="width_mm", py="di_band_mean_db"))
    with pytest.raises(Q.QueryError, match="needs band_lo"):
        Q.run_query(snap, {"sort": "di_band_mean_db"})
    r = Q.run_query(snap, dict(HC, rank="pref", pref="di_band_slope_db_per_dec:0:1:1:target", page_size="10"))
    slope = {x["key"]: x["pref_terms"][0]["value"] for x in r["rows"]}
    assert slope[FC] > 2.0                                    # narrowing horn: DI rises with frequency
    v, _ = Q.asf_scores(np.array([[2.0], [-2.0]]), [{"direction": 0, "aspiration": 0.0, "tolerance": 1.0,
                                                     "weight": 1.0}], 0.01)
    assert v[0] == v[1]                                       # +2 and -2 off target are equally far


def test_mixed_observation_distance_is_reported_and_filterable(tmp_path):
    root = tmp_path
    _run(root, "runs/f2")
    for h, dist, motion in (("d00000000000", 2.0, None), ("e00000000000", 10.0, "normal")):
        _design(root, "runs/f2", h, bw_h=[75.0] * 6, bw_v=[75.0] * 6, dims=(300.0, 200.0, 150.0), solve_hash=h[:2])
        _write_response(root / f"runs/f2/designs/{h}/response.npz", FREQS, 37.5, distance=dist, motion=motion)
    snap = Q.Snapshot(Path(B.build(root, None, Path("runs/explorer"), feature_workers=1)["path"]))
    d = snap.obs[snap.by_key["runs/f2/designs/d00000000000"]]["features"]
    assert d["source_motion"] == "normal" and d["source_motion_recorded"] is None
    assert d["source_motion_basis"] == "inferred_pre_wp5_default"
    mixed = Q.run_query(snap, dict(HC, sort="corridor_worst_dev"))
    assert mixed["comparability"]["distance_m"] == {"2.0": 1, "10.0": 1}
    assert any("mixes observation distances" in w for w in mixed["comparability"]["warnings"])
    one = Q.run_query(snap, dict(HC, sort="corridor_worst_dev", distance="10"))
    assert _keys(one) == ["runs/f2/designs/e00000000000"] and one["comparability"]["warnings"] == []
    assert Q.run_query(snap, {"sort": "width_mm"})["comparability"]["warnings"] == []   # size only: no warning
    with pytest.raises(Q.QueryError, match="no observations at 5 m"):
        Q.run_query(snap, {"distance": "5"})


def test_mesh_preview_locator_resolves_only_published_keys_with_a_mesh(repo):
    _, snap = _snap(repo)
    key = "runs/r2/designs/bbbbbbbbbbbb"
    with pytest.raises(FileNotFoundError, match="no stored mesh"):
        Q.mesh_locator(snap, repo, key)
    (repo / key / "mesh.msh").write_text("$MeshFormat" + chr(10) + "2.2 0 8" + chr(10) + "$EndMeshFormat" + chr(10), encoding="utf-8")
    d, tier, h = Q.mesh_locator(snap, repo, key)
    assert d == (repo / key).resolve() and tier == (repo / "runs/r2").resolve() and h == "bbbbbbbbbbbb"
    with pytest.raises(FileNotFoundError, match="no observation"):
        Q.mesh_locator(snap, repo, "runs/../../etc/designs/x")


# ------------------------------------------------------------------ P0: links to the analysis pages

def test_run_links_use_tilde_ids_parent_for_verify_and_mirror_for_study(repo):
    _, snap = _snap(repo)
    addressable = {"r1", "r2", "r3"}
    res = lambda rid: rid in addressable  # noqa: E731
    v = Q.run_links(snap, snap.obs[snap.by_key["runs/r1/verify/designs/aaaaaaaaaaaa"]], res)
    assert v["run_id"] == "r1" and v["tier"] == "verify" and v["design_api"].endswith("?tier=verify")
    assert v["balloon"] is None and v["via"] is None
    s = Q.run_links(snap, snap.obs[snap.by_key[S_BO]], res)          # study package folder: hidden
    assert s["run_id"] is None and "cannot address" in s["note"]
    assert s["studies"] == [{"study_id": STUDY, "href": f"#/bayes/study/{STUDY}/horns"}]
    assert Q._run_id_for("runs/night/arm/run") == ("night~arm~run", "screen")


def test_run_links_fall_back_to_identical_mirror(repo):
    _run(repo, "runs/mirror")
    shutil.copytree(repo / S_BO, repo / "runs/mirror/designs/b0b0b0b0b0b0")
    line = [x for x in (repo / f"runs/study-{PKG[:16]}/screen/search.ndjson").read_text().splitlines() if x][0]
    (repo / "runs/mirror/search.ndjson").write_text(line + "\n")
    _, snap = _snap(repo)
    res = lambda rid: rid == "mirror"  # noqa: E731
    o = snap.obs[snap.by_key[S_BO]]
    links = Q.run_links(snap, o, res)
    assert links["run_id"] == "mirror" and links["via"] == "runs/mirror/designs/b0b0b0b0b0b0"
    assert "identical stored response" in links["note"]
    d = Q.observation_detail(snap, S_BO, resolve=res)
    assert d["links"]["run"] == "#/run/mirror"


# ------------------------------------------------------------------ P2: launchpad (draft / save; never solve)

@pytest.fixture()
def lp(tmp_path):
    """A run built from the TRACKED examples/osse_baseline.yaml with one perturbed, searched horn."""
    import yaml
    from hornlab_search.config import load_config
    from hornlab_search.types import Design
    repo_root = Path(__file__).parents[1]
    cfg = load_config(repo_root / "examples/osse_baseline.yaml")
    raw = json.loads(json.dumps(cfg.raw, default=str))
    searched = [k for k, b in raw["bounds"].items() if b.get("search", True) is not False and b["hi"] > b["lo"]]
    params = dict(cfg.seed_params)
    k0 = searched[0]
    b0 = raw["bounds"][k0]
    params[k0] = b0["lo"] + 0.3 * (b0["hi"] - b0["lo"])          # a horn that is NOT the config's seed
    h = Design(str(cfg.family), params).hash()[:12]
    root = tmp_path
    _run(root, "runs/rl")
    (root / "runs/rl/config.yaml").write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    _design(root, "runs/rl", h, bw_h=[75.0] * 6, bw_v=[50.0] * 6, dims=(300.0, 200.0, 150.0))
    (root / f"runs/rl/designs/{h}/design.json").write_text(json.dumps({"family": cfg.family, "params": params}))
    snap = Q.Snapshot(Path(B.build(root, None, Path("runs/explorer"), features=False)["path"]))
    return root, snap, f"runs/rl/designs/{h}", h, k0, raw


def test_draft_starts_exactly_at_this_horn_and_writes_nothing(lp):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    before = _tree_digest(root)
    d = LP.build_draft(root, snap, key, range_frac=0.15, budget=80, sigma0=0.1)
    assert d["ok"], d["checks"]
    assert {c["id"]: c["ok"] for c in d["checks"]}["seed_is_this_horn"] is True
    row = next(r for r in d["params"] if r["key"] == k0)
    span = raw["bounds"][k0]["hi"] - raw["bounds"][k0]["lo"]
    assert row["lo"] == pytest.approx(max(raw["bounds"][k0]["lo"], row["seed"] - 0.15 * span))
    assert row["lo"] <= row["seed"] <= row["hi"]
    assert d["search"]["algorithm"] == "cma" and d["search"]["budget"] == 80 and d["search"]["sigma0"] == 0.1
    assert _tree_digest(root) == before                      # only runs/explorer/drafts was touched
    assert not (root / "examples").exists()


def test_save_writes_config_and_lineage_once(lp):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    s = LP.save_draft(root, snap, key)
    cfg_path = root / s["saved"]
    assert cfg_path.is_file() and s["saved"].startswith("examples/explorer/")
    side = json.loads((root / s["lineage"]).read_text())
    assert side["parent_key"] == key and side["design_hash"] == h and side["generation"] == snap.generation
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    assert DesignSpace.from_config(load_config(cfg_path)).seed.hash()[:12] == h
    with pytest.raises(LP.LaunchpadError, match="never overwritten"):
        LP.save_draft(root, snap, key)


def test_draft_refuses_bad_ranges_and_unknown_knobs(lp):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    seed = next(r for r in LP.build_draft(root, snap, key)["params"] if r["key"] == k0)["seed"]
    with pytest.raises(LP.LaunchpadError, match="must stay inside"):
        LP.build_draft(root, snap, key, bounds={k0: {"lo": seed + 1.0, "hi": seed + 2.0}})
    with pytest.raises(LP.LaunchpadError, match="below upper"):
        LP.build_draft(root, snap, key, bounds={k0: {"lo": seed, "hi": seed}})
    with pytest.raises(LP.LaunchpadError, match="unknown knob"):
        LP.build_draft(root, snap, key, bounds={"not_a_knob": {"lo": 0, "hi": 1}})
    with pytest.raises(LP.LaunchpadError, match="budget"):
        LP.build_draft(root, snap, key, budget=1)
    frozen = LP.build_draft(root, snap, key, bounds={k0: {"search": False}})
    row = next(r for r in frozen["params"] if r["key"] == k0)
    assert row["search"] is False and row["lo"] == row["hi"] == pytest.approx(seed)
    assert {c["id"]: c["ok"] for c in frozen["checks"]}["seed_is_this_horn"] is True


def test_draft_refuses_horn_without_parameters(lp):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    (root / key / "design.json").unlink()
    with pytest.raises(LP.LaunchpadError, match="design.json"):
        LP.build_draft(root, snap, key)


# ------------------------------------------------------------------ P3: explore / Bayesian hand-offs

def test_explore_goal_is_cma_me_from_this_horn(lp):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    d = LP.build_draft(root, snap, key, goal="explore")
    assert d["ok"], d["checks"]
    assert d["search"]["algorithm"] == "cma_me" and d["search"]["qd"] == LP.QD_DEFAULT
    assert {c["id"]: c["ok"] for c in d["checks"]}["seed_is_this_horn"] is True
    assert d["name"].endswith("__explore")


def test_bayes_goal_needs_enough_task_data_and_an_allowed_policy(lp, monkeypatch):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    with pytest.raises(LP.LaunchpadError, match="not allowed for new searches"):
        LP.build_draft(root, snap, key, goal="bayes", policy="pareto")
    monkeypatch.setattr("hornlab_search.studies.production.objective_admission", lambda cfg, task: None)
    d = LP.build_draft(root, snap, key, goal="bayes")         # the fixture has no dataset
    chk = {c["id"]: c for c in d["checks"]}
    assert chk["bayes_data"]["ok"] is False and "at least 100" in chk["bayes_data"]["message"]
    assert d["ok"] is False
    with pytest.raises(LP.LaunchpadError, match="not saved"):
        LP.save_draft(root, snap, key, goal="bayes")


def test_study_spec_refuses_setup_without_brief(lp, monkeypatch):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    monkeypatch.setattr(LP, "bayes_eligibility", lambda *_a: {"ok": True, "note": "fixture"})
    s = LP.save_draft(root, snap, key, goal="bayes")
    assert s["brief_saved"] is None
    with pytest.raises(LP.LaunchpadError, match="no saved brief"):
        LP.study_spec(root, s["saved"])


def test_study_spec_names_saved_config_and_brief_and_detects_edits(lp, monkeypatch):
    import yaml
    from hornlab_search.config import load_brief
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    brief = {k: v for k, v in load_brief(Path(__file__).parents[1] / "examples/briefs/osse_75x45.yaml").items() if k != "path"}
    cfg = yaml.safe_load((root / "runs/rl/config.yaml").read_text())
    cfg["brief"] = brief
    (root / "runs/rl/config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    snap = Q.Snapshot(Path(B.build(root, None, Path("runs/explorer"), features=False)["path"]))
    monkeypatch.setattr(LP, "bayes_eligibility", lambda *_a: {"ok": True, "note": "fixture"})
    d = LP.build_draft(root, snap, key, goal="bayes")
    assert {c["id"]: c["ok"] for c in d["checks"]}.get("brief_file") is True, d["checks"]
    s = LP.save_draft(root, snap, key, goal="bayes", policy="turbo")
    spec = LP.study_spec(root, s["saved"], policy="turbo")
    assert spec["protocol"] == "bo-study-v1.1" and spec["policy"] == {"proposal_policy": "turbo"}
    assert spec["task"] == {"name": Path(s["saved"]).stem, "config": s["saved"], "brief": s["brief_saved"]}
    assert load_brief(root / s["brief_saved"])["target"] == brief["target"]
    assert spec["explorer_lineage"]["design_hash"] == h
    with pytest.raises(LP.LaunchpadError, match="saved by the Explorer"):
        LP.study_spec(root, "examples/osse_baseline.yaml")
    p = root / s["saved"]
    p.write_bytes(p.read_bytes() + b"# edited" + bytes([10]))
    with pytest.raises(LP.LaunchpadError, match="changed after it was checked"):
        LP.study_spec(root, s["saved"])


def test_bayes_setup_keeps_the_task_so_its_solves_can_train_it(lp_with_brief, monkeypatch):
    """Renaming or narrowing the task would orphan every solve of it (found 2026-12-08)."""
    import yaml
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw, brief = lp_with_brief
    monkeypatch.setattr(LP, "bayes_eligibility", lambda *_a: {"ok": True, "note": "fixture"})
    s = LP.save_draft(root, snap, key, goal="bayes")
    saved = yaml.safe_load((root / s["saved"]).read_text(encoding="utf-8"))
    assert s["saved"].endswith(f"__from_{h}__bayes.yaml") and saved["name"] == raw.get("name", "rl")
    assert saved["bounds"] == raw["bounds"] and saved["brief"] == brief
    with pytest.raises(LP.LaunchpadError, match="new task"):
        LP.build_draft(root, snap, key, goal="bayes", brief_override=_constant_profile())
    with pytest.raises(LP.LaunchpadError, match="original knob ranges"):
        LP.build_draft(root, snap, key, goal="bayes", bounds={k0: {"search": False}})
    refine = LP.save_draft(root, snap, key)
    with pytest.raises(LP.LaunchpadError, match="saved for a search"):
        LP.study_spec(root, refine["saved"])
    with pytest.raises(LP.LaunchpadError, match="no training data"):
        (root / "dataset").mkdir()
        LP.study_data(root, s["saved"])


def test_study_inputs_resolve_relative_to_the_checkout(tmp_path):
    from hornlab_search.studies import builders as SB
    got = SB._resolve_input(tmp_path, "examples/osse_baseline.yaml", None, "task config")
    assert got == (SB.REPO_ROOT / "examples/osse_baseline.yaml").resolve()
    with pytest.raises(Exception, match="outside the allowed"):
        SB._resolve_input(tmp_path, "../../secrets.yaml", None, "task config")


def test_generator_horn_starts_from_recorded_knobs_not_generated_geometry(tmp_path):
    """Generator configs search knobs; design.json params hold generated geometry (sweep finding)."""
    import yaml
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace
    from hornlab_search.explorer import launchpad as LP
    repo_root = Path(__file__).parents[1]
    src = repo_root / "examples/studies/u3_biradial_es_style_v7/vt_v1.yaml"   # tracked; 2 searched knobs
    cfg = load_config(src)
    raw = json.loads(json.dumps(cfg.raw, default=str))
    knobs = dict(cfg.seed_params)
    k0 = next(k for k, b in raw["bounds"].items() if b.get("search", True) is not False and b["hi"] > b["lo"])
    knobs[k0] = raw["bounds"][k0]["lo"] + 0.4 * (raw["bounds"][k0]["hi"] - raw["bounds"][k0]["lo"])
    probe = dict(raw, seed_params=knobs)
    pp = tmp_path / "probe.yaml"
    pp.write_text(yaml.safe_dump(probe, sort_keys=False), encoding="utf-8")
    seed = DesignSpace.from_config(load_config(pp)).seed
    h = seed.hash()[:12]
    root = tmp_path / "repo"
    _run(root, "runs/rg")
    (root / "runs/rg/config.yaml").write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    _design(root, "runs/rg", h, bw_h=[75.0] * 6, bw_v=[50.0] * 6, dims=(300.0, 200.0, 150.0))
    (root / f"runs/rg/designs/{h}/design.json").write_text(json.dumps(
        {"family": seed.family, "params": json.loads(json.dumps(seed.params, default=str)),
         "generator": {"knobs": knobs}}))
    snap = Q.Snapshot(Path(B.build(root, None, Path("runs/explorer"), features=False)["path"]))
    d = LP.build_draft(root, snap, f"runs/rg/designs/{h}")
    assert {c["id"]: c["ok"] for c in d["checks"]}["seed_is_this_horn"] is True, d["checks"]
    assert any("generator knobs" in n for n in d["notes"])


def test_failed_checks_carry_plain_language_reasons(lp):
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    freeze = {k: {"search": False} for k, b in raw["bounds"].items()
              if b.get("search", True) is not False and b["hi"] > b["lo"]}
    d = LP.build_draft(root, snap, key, bounds=freeze)
    c = {x["id"]: x for x in d["checks"]}["searched_knobs"]
    assert c["ok"] is False and c["plain"].startswith("Nothing would vary")
    assert all(x["plain"] is None for x in d["checks"] if x["ok"])


def test_lineage_links_a_child_run_back_to_its_parent_horn(lp):
    import types
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    s = LP.save_draft(root, snap, key)
    child = root / "runs" / "child-cma"
    (child / "designs" / "abc").mkdir(parents=True)
    (child / "run.json").write_text(json.dumps({"config_path": s["saved"]}))
    fake = types.SimpleNamespace(obs=[{"key": "runs/child-cma/designs/abc", "run": "runs/child-cma"}],
                                 by_key={"runs/child-cma/designs/abc": 0, key: 1})
    lin = LP.lineage(root, fake, "runs/child-cma/designs/abc")
    assert lin["parent_key"] == key and lin["design_hash"] == h and lin["setup"] == s["saved"]
    assert lin["parent_in_snapshot"] and not lin["setup_changed"]
    cfg = root / s["saved"]
    cfg.write_bytes(cfg.read_bytes() + b"\n# edited\n")
    assert LP.lineage(root, fake, "runs/child-cma/designs/abc")["setup_changed"] is True
    (child / "run.json").write_text(json.dumps({"config_path": "examples/other.yaml"}))
    assert LP.lineage(root, fake, "runs/child-cma/designs/abc") is None
    assert LP.lineage(root, snap, key) is None             # the parent itself has no Explorer lineage


# ------------------------------------------------------------------ P4: brief_override (C1)

@pytest.fixture()
def lp_with_brief(tmp_path):
    """Like 'lp' but the run config carries an embedded brief (required for brief_override)."""
    import yaml
    from hornlab_search.config import load_brief, load_config
    from hornlab_search.types import Design
    repo_root = Path(__file__).parents[1]
    cfg = load_config(repo_root / "examples/osse_baseline.yaml")
    raw = json.loads(json.dumps(cfg.raw, default=str))
    searched = [k for k, b in raw["bounds"].items()
                if b.get("search", True) is not False and b["hi"] > b["lo"]]
    params = dict(cfg.seed_params)
    k0 = searched[0]
    b0 = raw["bounds"][k0]
    params[k0] = b0["lo"] + 0.3 * (b0["hi"] - b0["lo"])
    h = Design(str(cfg.family), params).hash()[:12]
    brief = {k: v for k, v in load_brief(repo_root / "examples/briefs/osse_75x45.yaml").items()
             if k != "path"}
    raw["brief"] = brief
    root = tmp_path
    _run(root, "runs/rl")
    (root / "runs/rl/config.yaml").write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    _design(root, "runs/rl", h, bw_h=[75.0] * 6, bw_v=[50.0] * 6, dims=(300.0, 200.0, 150.0))
    (root / f"runs/rl/designs/{h}/design.json").write_text(
        json.dumps({"family": cfg.family, "params": params}))
    snap = Q.Snapshot(Path(B.build(root, None, Path("runs/explorer"), features=False)["path"]))
    return root, snap, f"runs/rl/designs/{h}", h, k0, raw, brief


def _constant_profile():
    """A constant-directivity target profile (80x50) suitable for patching the osse_75x45 brief."""
    from hornlab_search.explorer import target_profile as TP
    return TP.constant_profile(plateaus_deg={"h": 80.0, "v": 50.0}, band_hz=(700.0, 5500.0))


def test_brief_override_diff_included_in_draft_and_save(lp_with_brief):
    """The diff is returned from build_draft, the patched brief is written at save time."""
    from hornlab_search.explorer import launchpad as LP
    import yaml
    root, snap, key, h, k0, raw, brief = lp_with_brief
    profile = _constant_profile()
    d = LP.build_draft(root, snap, key, brief_override=profile)
    assert d["ok"], d["checks"]
    assert d["brief_override_error"] is None
    assert isinstance(d["brief_override_diff"], dict)
    # Coverage profile changed; score-identity keys untouched
    diff = d["brief_override_diff"]
    assert "coverage_profile" in diff["changed_target"]
    # The patched brief is embedded: load the yaml and check the coverage_profile is present
    embedded = yaml.safe_load(d["yaml"]).get("brief") or {}
    assert "coverage_profile" in (embedded.get("target") or {})
    # Save it
    s = LP.save_draft(root, snap, key, brief_override=profile)
    assert s["saved"].startswith("examples/explorer/")
    # What was saved matches what was shown (yaml_sha256 invariant)
    cfg_path = root / s["saved"]
    import hashlib
    assert hashlib.sha256(cfg_path.read_bytes()).hexdigest() == s["yaml_sha256"]
    # The saved file, loaded the way a search loads it, scores the NEW target, not the old one
    from hornlab_search.config import load_config
    saved = load_config(cfg_path)
    assert saved.target_raw["coverage_h_deg"] == 80.0 and saved.target_raw["coverage_v_deg"] == 50.0
    assert saved.raw["target"] == saved.raw["brief"]["target"]
    assert saved.raw["target"]["coverage_profile"] and saved.raw["weights"] == raw["weights"]
    assert {"target.coverage_profile", "target.f0_hz"} <= {c["field"] for c in diff["changes"]}
    assert all(c["old"] != c["new"] for c in diff["changes"])
    # The source run's own config is untouched
    assert yaml.safe_load((root / "runs/rl/config.yaml").read_text(encoding="utf-8"))["brief"] == brief
    # The diff is preserved in the saved response
    assert s["brief_override_diff"] == d["brief_override_diff"]


def test_brief_override_unsupported_mapping_reported_not_silently_dropped(lp_with_brief):
    """An unsupported mapping (main_lobe width_basis) produces a visible error, not a silent drop."""
    from hornlab_search.explorer import launchpad as LP, target_profile as TP
    root, snap, key, h, k0, raw, brief = lp_with_brief
    profile = _constant_profile()
    profile["width_basis"] = "main_lobe"      # not expressible in the brief contract
    d = LP.build_draft(root, snap, key, brief_override=profile)
    assert d["ok"] is False
    assert d["brief_override_error"] is not None
    assert d["brief_override_error"]["kind"] in ("unsupported_mapping", "profile_error")
    assert "main_lobe" in d["brief_override_error"]["reason"]
    # Checks carry the visible reason
    bo_check = next((c for c in d["checks"] if c["id"] == "brief_override"), None)
    assert bo_check is not None and bo_check["ok"] is False
    assert "main_lobe" in bo_check["message"]
    # The brief in the draft yaml is UNCHANGED (not silently patched)
    import yaml
    embedded = yaml.safe_load(d["yaml"]).get("brief") or {}
    assert "coverage_profile" not in (embedded.get("target") or {}), (
        "unsupported mapping must leave the embedded brief unchanged")


def test_draft_without_brief_override_is_unchanged(lp):
    """With no brief_override, brief_override_diff and brief_override_error are both None."""
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw = lp
    d = LP.build_draft(root, snap, key)
    assert d["brief_override_diff"] is None
    assert d["brief_override_error"] is None
    assert d["ok"], d["checks"]
    assert all(c["id"] != "brief_override" for c in d["checks"])


def test_save_mismatch_refused_with_typed_error(lp_with_brief):
    """If the draft content changes between build and save, draft_sha256 catches the mismatch."""
    from hornlab_search.explorer import launchpad as LP
    root, snap, key, h, k0, raw, brief = lp_with_brief
    profile = _constant_profile()
    d = LP.build_draft(root, snap, key, brief_override=profile)
    assert d["ok"]
    good_sha = d["yaml_sha256"]
    # Save with correct sha256 succeeds
    LP.save_draft(root, snap, key, brief_override=profile, draft_sha256=good_sha)
    # A second save (would overwrite) fails with LaunchpadError, not mismatch
    with pytest.raises(LP.LaunchpadError, match="never overwritten"):
        LP.save_draft(root, snap, key, brief_override=profile, draft_sha256=good_sha)
    # Save with wrong sha256 is refused with a typed mismatch error BEFORE the overwrite check
    with pytest.raises(LP.LaunchpadMismatchError, match="changed since it was shown"):
        LP.save_draft(root, snap, key, brief_override=profile, draft_sha256="a" * 64)


# Atlas: independent oracle over the existing public ranking, including all pages
# on a tiny fixture. Production implementation does not paginate to rank.
def test_observed_atlas_exact_rank_and_counts(repo):
    from hornlab_search.design_intelligence.atlas import atlas
    _,snap=_snap(repo)
    p={"gen":snap.generation,"sort":"canonical_j","page_size":"1"}
    before={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in repo.rglob("*") if x.is_file()}
    a=atlas(snap,p)
    q=Q.run_query(snap,{**p,"page_size":"200"})
    cells={}
    missing=outside=unmeasured=0
    for row in q["rows"]:
        if row["exclusion"] is not None:
            unmeasured+=1;continue
        d=row["dims_mm"]
        if not d or not all(v is not None and v>0 for v in d[:2]):
            missing+=1;continue
        key=(int(d[0]//50),int(d[1]//50))
        if max(key)>=24:
            outside+=1;continue
        cells.setdefault(key,[]).append(row)
    assert a["counts"]["ranked"]==q["counts"]["ranked"]
    assert a["counts"]["missing_dimensions"]==missing
    assert a["counts"]["outside_display"]==outside
    assert a["counts"]["unmeasured_excluded"]==unmeasured
    assert a["counts"]["occupied_cells"]==len(cells)
    assert a["counts"]["unobserved_cells"]+len(cells)==576
    for c in a["cells"]:
        rows=cells[(c["x"],c["y"])]
        assert c["count"]==len(rows)
        assert c["leader"]["key"]==rows[0]["key"]
        assert c["leader"]["rank"]==rows[0]["rank"]
        assert sum(c["methods"].values())==len(rows)
    # Page and page-size do not affect the atlas.
    assert atlas(snap,{**p,"page":"8","page_size":"4"})==a
    after={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in repo.rglob("*") if x.is_file()}
    assert before==after


def test_observed_atlas_axes_filters_and_stale_refusal(repo):
    from hornlab_search.design_intelligence.atlas import atlas
    from hornlab_search.design_intelligence import contracts as C
    _,snap=_snap(repo)
    p={"gen":snap.generation,"sort":"width_mm","w_max":"500"}
    a=atlas(snap,{**p,"atlas_x":"depth_mm","atlas_y":"height_mm","atlas_step":"25"})
    assert a["axes"]["x"]=="depth_mm"
    assert a["counts"]["ranked"]==Q.run_query(snap,p)["counts"]["ranked"]
    assert all(c["leader"]["dims_mm"][0]<=500 for c in a["cells"])
    for bad in ({"gen":"stale"},{"atlas_x":"height_mm"},{"atlas_step":"nan"},
                {"atlas_step":"12"},{"show":"excluded"},{"atlas_x":"not_real"}):
        with pytest.raises(C.DIError):
            atlas(snap,{**p,**bad})
    with pytest.raises(ValueError):
        atlas(snap,{**p,"invented_query_field":"x"})


def test_atlas_dispatch_and_missing_census(repo):
    from hornlab_search.design_intelligence import http
    _,snap=_snap(repo)
    p={"gen":[snap.generation],"sort":["width_mm"]}
    d=http.get(repo,snap,["atlas"],p)
    assert d["schema"]=="di-observed-atlas-v1"
    m=http.get(repo,snap,["model-readiness"],{"gen":[snap.generation]})
    assert m["status"]=="unavailable" and m["model_enabled"] is False

def test_atlas_members_exact_query_and_pagination(repo):
    from hornlab_search.design_intelligence.atlas import atlas
    from hornlab_search.design_intelligence import contracts as C
    _,snap=_snap(repo)
    p={"gen":snap.generation,"sort":"width_mm"}
    a=atlas(snap,p)
    c=max(a["cells"],key=lambda c:c["count"])
    request={**p,"atlas_id":a["atlas_id"],"cell":f'{c["x"]},{c["y"]}'}
    m=atlas(snap,request,members=True)
    assert m["count"]==c["count"] and m["rows"][0]==c["leader"]
    assert [r["rank"] for r in m["rows"]]==sorted(r["rank"] for r in m["rows"])
    for change in ({"atlas_step":"100"},{"w_max":"450"},{"atlas_id":"0"*64},{"cell":"24,0"},{"member_page":"-1"}):
        with pytest.raises(C.DIError):
            atlas(snap,{**request,**change},members=True)
    p2=atlas(snap,{**p,"page":"3","page_size":"2"})
    assert p2["atlas_id"]==a["atlas_id"]


def test_beamwidth_atlas_censored_and_cohort_support(farch):
    from hornlab_search.design_intelligence.atlas import atlas
    from hornlab_search.design_intelligence import contracts as C
    root,snap,_=farch
    # Explicitly register known convention values in this isolated snapshot fixture.
    for v in snap.meta["conventions"].values():
        v["conventions"]["source_motion"]="normal"
        v["conventions"]["distance_m"]=10.0
    p={"gen":snap.generation,"sort":"width_mm","atlas_mode":"beamwidth","band_lo":"1000","band_hi":"8000"}
    # Fixture grid has one octave gaps. The conservative 0.5-octave policy refuses it.
    a=atlas(snap,p)
    assert a["status"]=="choose_cohort" and a["cells"]==[] and not a["cohorts"]
    # Isolate the censoring test using a dense, supported frequency grid in memory.
    gid,_=snap.row_grid[snap.by_key[FA]]
    g=snap.grids[gid]
    f=np.geomspace(1000,4000,len(g["freqs"]))
    p["band_hi"]="4000"
    g["freqs"]=f
    for plane in ("h","v"):
        g["ml_"+plane]=np.full((len(g["rows"]),len(f)),75.0)
        g["ml_"+plane+"_cens"]=np.zeros((len(g["rows"]),len(f)))
        _,pos=snap.row_grid[snap.by_key[FB]]
        g["ml_"+plane+"_cens"][pos,:]=1.
    a=atlas(snap,p)
    assert a["status"]=="choose_cohort" and len(a["cohorts"])==1
    assert a["cohorts"][0]["count"]==2
    b=atlas(snap,{**p,"atlas_cohort":a["cohorts"][0]["id"]})
    assert b["counts"]["plotted"]==2 and b["counts"]["missing_dimensions"]==1
    assert b["axes"]["unit"]=="deg" and len(b["cells"])==1
    c=b["cells"][0]
    m=atlas(snap,{**p,"atlas_cohort":b["cohort"],"atlas_id":b["atlas_id"],"cell":f'{c["x"]},{c["y"]}'},members=True)
    assert {r["key"] for r in m["rows"]}=={FA,FC}
    assert all(r["atlas_values"]==pytest.approx([75,75]) for r in m["rows"])
    with pytest.raises(C.DIError):
        atlas(snap,{**p,"atlas_cohort":"0"*64})

def test_recipe_gallery_real_ranking_and_member_oracle(repo):
    from hornlab_search.design_intelligence import http
    from hornlab_search.design_intelligence import neighborhoods as N
    _,snap=_snap(repo)
    # Add identical stored recipe records for repeated design hashes in this
    # isolated archive only. No change to the real snapshot or its rank engine.
    for o in snap.obs:
        p=repo/o["key"]/"design.json"
        if p.parent.is_dir():
            p.write_text(json.dumps({"family":o["family"],"design_hash":o["design_hash"],
                                     "params":{"test":1}}),encoding="utf-8")
    before={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in repo.rglob("*") if x.is_file()}
    p={"gen":snap.generation,"sort":"width_mm","dedup":"false"}
    raw=Q.run_query(snap,{**p,"page_size":"200"})
    a=http.get(repo,snap,["neighborhoods"],p)
    observed=[]
    for card in a["rows"]:
        m=http.get(repo,snap,["neighborhood-members"],{**p,"group":card["group_id"],
                   "grouping_hash":a["grouping_hash"]})
        assert m["rows"][0]==card["representative"]
        observed.extend(m["rows"])
    assert len(observed)==a["counts"]["ranked"]==raw["counts"]["ranked"]
    assert a["counts"]["multi_recipe_cards"]>0
    assert [(r["key"],r["rank"],r["sort_value"]) for r in sorted(observed,key=lambda x:x["rank"])]==[
        (r["key"],r["rank"],r["sort_value"]) for r in raw["rows"]]
    assert http.get(repo,snap,["neighborhoods"],{**p,"page":"8","page_size":"2"})==a
    assert before=={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in repo.rglob("*") if x.is_file()}
