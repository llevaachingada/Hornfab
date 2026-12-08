"""Agent B (DI session 2): P1 adapters, P2 mining, outcome floors, companion-index build.

CPU-only; every fixture is a ``tmp_path`` run tree or an in-memory snapshot. No solver, GPU,
real run directory, network or job is touched.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from hornlab_search.design_intelligence import contracts as C
from hornlab_search.design_intelligence import index_build as I
from hornlab_search.design_intelligence import lineage as LG
from hornlab_search.design_intelligence import precedents as P
from hornlab_search.explorer import build as B
from hornlab_search.explorer import query as Q

DATA = Path(__file__).parent / "data" / "di" / "lineage"
REPO = Path(__file__).resolve().parents[1]
EXAMPLES = REPO / "examples"
FREQS = [1000.0, 2000.0, 4000.0, 8000.0]


# --------------------------------------------------------------------------- fake snapshot

class FakeSnap:
    def __init__(self, rows, curves, generation="20260101T000000Z-deadbeef00"):
        self.obs = rows
        self.by_key = {r["key"]: i for i, r in enumerate(rows)}
        self.generation = generation
        self._curves = curves

    def curve(self, i):
        return self._curves.get(int(i))


def _row(key, *, run="runs/r1", tier="screen", family="OSSE", grid="g1", conv="c1",
         dup_of=None, exclusion=None, design_hash=None, native_j=1.0, conflict=False):
    return {"key": key, "run": run, "tier": tier, "family": family, "grid": grid,
            "design_hash": design_hash or key.rsplit("/", 1)[-1].ljust(12, "0")[:12],
            "features": {"status": "ok" if exclusion is None else "missing",
                         "conv_key": conv if exclusion is None else None,
                         "distance_m": 10.0, "source_motion": "normal"},
            "dup_of": dup_of, "exclusion": exclusion, "physical_id_conflict": conflict,
            "native_j": native_j, "solver_sha": "test", "study_links": []}


def _curve(widths, *, di=None, freqs=FREQS, ml=None, cens=None, re_z=None):
    return {"grid": "g1", "freqs_hz": list(freqs),
            "bw_h_deg": list(widths), "bw_v_deg": [50.0] * len(widths),
            "di_db": list(di or [6.0] * len(widths)),
            "main_lobe_h_deg": list(ml) if ml is not None else None,
            "main_lobe_h_censored": list(cens) if cens is not None else None,
            "re_z_throat": list(re_z) if re_z is not None else None}


def _finding(code="COV_H_NARROW", plane="h", basis="legacy", bins=None):
    bins = bins or [{"f_hz": f, "lo": 60.0, "hi": 90.0, "censored": False} for f in FREQS]
    return {"id": "F-test", "code": code, "plane": plane, "band_hz": [FREQS[0], FREQS[-1]],
            "method": {"width_basis": basis, "metric_method": "acoustic_v2.0", "drop_db": 6.0},
            "bins": bins}


def _base_snap():
    rows = [
        _row("runs/r1/designs/aaaaaaaaaaaa"),
        _row("runs/r2/designs/bbbbbbbbbbbb", run="runs/r2"),
        _row("runs/r3/designs/cccccccccccc", run="runs/r3"),
        _row("runs/r4/designs/dddddddddddd", run="runs/r4"),
        _row("runs/r5/designs/eeeeeeeeeeee", run="runs/r5", dup_of="runs/r1/designs/aaaaaaaaaaaa",
             design_hash="aaaaaaaaaaaa"),
        _row("runs/r6/designs/ffffffffffff", run="runs/r6"),
    ]
    curves = {
        0: _curve([50.0] * 4),
        1: _curve([52.0] * 4),
        2: _curve([48.0] * 4),
        3: _curve([50.5] * 4),
        4: _curve([50.0] * 4),
        5: _curve([51.5] * 4),
    }
    return FakeSnap(rows, curves)


# --------------------------------------------------------------------------- P1 adapters

def test_hf16k_adapter_and_loader_read_the_trimmed_real_shape():
    path = DATA / "p1_hf16k_wp3_trimmed.json"
    man = P.load_hf16k_wp3(path)
    assert man["kind"] == "hf16k_wp3"
    assert man["control"]["run"].endswith("screen-5edd2c")
    assert {a["experiment_id"] for a in man["arms"]} == {"wp3_v4"}
    assert man["grid"]
    assert man["arms"][0]["role"] == "treatment"


def test_directional_ledger_without_control_is_refused():
    with pytest.raises(P.ManifestRefused) as err:
        P.load_directional_ledger(DATA / "p1_directional_ledger_trimmed.jsonl")
    assert err.value.reason == "no_explicit_control"
    assert "parent_id" in str(err.value)
    man = P.load_directional_ledger(DATA / "p1_directional_ledger_trimmed.jsonl",
                                    control={"run": "runs/20261130T011645Z-screen-b5869a"})
    assert man["control"]["run"].endswith("b5869a")
    assert len(man["arms"]) == 2


@pytest.mark.parametrize("name,kind", [
    ("p1_termination_control.json", "termination_overlay"),
    ("p1_cd_backbone_trimmed.json", "cd_backbone"),
    ("p1_ath_transfer_negative.json", "ath_native_transfer"),
])
def test_other_p1_manifests_require_an_explicit_control(name, kind):
    data = json.loads((DATA / name).read_text(encoding="utf-8"))
    man = P.ADAPTERS[kind](data, path=name)
    assert man["control"]
    assert man["kind"] == kind
    no_control = {k: v for k, v in data.items() if k != "control"}
    with pytest.raises(P.ManifestRefused):
        P.ADAPTERS[kind](no_control, path=name)


def test_manifest_without_control_is_refused_through_the_builder():
    data = json.loads((DATA / "p1_no_control.json").read_text(encoding="utf-8"))
    with pytest.raises(P.ManifestRefused):
        P.adapt_directional_ledger(data)


def test_p1_resolution_follows_folded_mirrors_and_skips_same_design_arms():
    snap = _base_snap()
    # control r1; arm r5 is a folded mirror of r1 -> resolves to the representative -> skip
    man = P.adapt_hf16k_wp3({"runs": {"ctl": {"run": "runs/r1"},
                                      "arm": {"run": "runs/r5"}}})
    entries, excluded = P._p1_entries(snap, man)
    assert entries == []
    assert any("resolves to the control" in e["reason"] for e in excluded)
    # A distinct arm is identified but cannot be promoted without a reviewed matched control.
    man2 = P.adapt_hf16k_wp3({"runs": {"ctl": {"run": "runs/r1"},
                                       "arm": {"run": "runs/r2"}}})
    entries2, excluded2 = P._p1_entries(snap, man2)
    assert entries2 == []
    assert excluded2 == [{"reason": "P1 reviewed matched-control evidence unavailable",
                          "reference": "runs/r1/designs/aaaaaaaaaaaa",
                          "changed": "runs/r2/designs/bbbbbbbbbbbb", "n": 1}]


# --------------------------------------------------------------------------- P2 mining

def _p2row(key, x, *, run="runs/r1", grid="g1", conv="c1", brief="b", outcome="complete_score",
           tier="screen", family="OSSE"):
    return {"key": key, "run": run, "tier": tier, "family": family, "grid": grid,
            "conv_key": conv, "brief_sha": brief, "x": list(x), "keys": ["k1", "k2"],
            "outcome": outcome}


def test_two_knob_pair_fails_dominance():
    rows = [_p2row("a", [0.10, 0.20]), _p2row("b", [0.20, 0.25])]
    kept, excluded = I.mine_p2(rows)
    assert kept == []
    assert excluded["second knob above 0.1 x dominant"] == 1


def test_single_knob_pair_is_kept_and_oriented():
    rows = [_p2row("a", [0.10, 0.20]), _p2row("b", [0.20, 0.201])]
    kept, _ = I.mine_p2(rows)
    assert len(kept) == 1
    p = kept[0]
    assert p["reference"] == "a" and p["changed"] == "b"       # lower unit value is reference
    assert p["operator"] == "knob:k1"
    assert p["delta"] == {"k1": pytest.approx(0.1)}
    assert p["dominance"]["max_other_unit_step"] == pytest.approx(0.001)
    # reversed coordinates still orient reference < changed
    kept2, _ = I.mine_p2([_p2row("a", [0.20, 0.201]), _p2row("b", [0.10, 0.20])])
    assert kept2[0]["reference"] == "b" and kept2[0]["delta"] == {"k1": pytest.approx(0.1)}


@pytest.mark.parametrize("change,reason", [
    ({"conv": "c2"}, "conv_key missing/mismatch"),
    ({"grid": "g2"}, "grid mismatch"),
    ({"brief": "other"}, "brief sha missing/mismatch"),
    ({"outcome": "transient"}, "one outcome not complete"),
    ({"tier": "verify"}, "tier mismatch"),
    ({"family": "FREEFORM"}, "family mismatch"),
])
def test_p2_compatibility_and_completeness_rules(change, reason):
    rows = [_p2row("a", [0.10, 0.20]), _p2row("b", [0.20, 0.201], **change)]
    kept, excluded = I.mine_p2(rows)
    assert kept == []
    assert excluded[reason] == 1


def test_p2_below_dominant_floor_and_cap():
    kept, excluded = I.mine_p2([_p2row("a", [0.10, 0.20]), _p2row("b", [0.11, 0.2001])])
    assert kept == [] and excluded["no dominant step >= 0.02"] == 1
    rows = [_p2row("a", [0.10, 0.0]), _p2row("b", [0.20, 0.0]),
            _p2row("c", [0.30, 0.0]), _p2row("d", [0.40, 0.0])]
    kept, excluded = I.mine_p2(rows, max_per_run_knob=2)
    assert len(kept) == 2
    assert excluded["over the 50-pair cap"] == 4


# --------------------------------------------------------------------------- outcome floors

def _outcome(widths, *, ref_widths=(50.0, 50.0, 50.0, 50.0), basis="legacy", code="COV_H_NARROW"):
    snap = FakeSnap([_row("a"), _row("b")], {0: _curve(list(ref_widths)),
                                             1: _curve(list(widths))})
    return P.pair_outcome(snap, "a", "b", _finding(code=code, basis=basis))


def test_outcome_direction_uses_the_width_floor_exactly():
    assert _outcome([52.0] * 4)["direction"] == "toward_target"
    assert _outcome([48.0] * 4)["direction"] == "away_from_target"
    assert _outcome([51.0] * 4)["direction"] == "inconclusive"     # exactly 1.0 deg
    assert _outcome([49.0] * 4)["direction"] == "inconclusive"
    assert _outcome([50.5] * 4)["direction"] == "inconclusive"
    assert _outcome([52.0, 52.0, 48.0, 48.0])["direction"] == "mixed"
    out = _outcome([52.0] * 4)
    assert out["floor"] == 1.0 and out["delta_mean"] == pytest.approx(2.0)
    assert out["delta_by_bin"] == [2.0, 2.0, 2.0, 2.0]


def test_outcome_di_floor_and_loading_floor():
    snap = FakeSnap([_row("a"), _row("b")],
                    {0: _curve([50.0] * 4, di=[8.5] * 4),
                     1: _curve([50.0] * 4, di=[9.0] * 4)})
    bins = [{"f_hz": f, "lo": 9.0, "hi": 11.0} for f in FREQS]
    di = P.pair_outcome(snap, "a", "b", _finding(code="DI_SLOPE_OFF_TARGET", bins=bins))
    assert di["direction"] == "toward_target"                    # 0.5 dB > 0.25
    assert di["floor"] == 0.25
    snap2 = FakeSnap([_row("a"), _row("b")],
                     {0: _curve([50.0] * 4, re_z=[0.60] * 4),
                      1: _curve([50.0] * 4, re_z=[0.63] * 4)})
    lbins = [{"f_hz": f, "lo": 0.7} for f in FREQS]
    load = P.pair_outcome(snap2, "a", "b", _finding(code="LOAD_DEFICIT", bins=lbins))
    assert load["direction"] == "toward_target"                  # 0.03 > 0.02
    assert load["floor"] == 0.02


def test_outcome_censored_or_missing_grid_is_inconclusive_not_a_violation():
    snap = FakeSnap([_row("a"), _row("b")],
                    {0: _curve([50.0] * 4, ml=[50.0] * 4, cens=[0, 1, 0, 0]),
                     1: _curve([52.0] * 4, ml=[52.0] * 4, cens=[0, 1, 0, 0])})
    out = P.pair_outcome(snap, "a", "b", _finding(basis="main_lobe"))
    assert out["direction"] == "inconclusive" and "censored" in out["reason"]
    snap2 = FakeSnap([_row("a"), _row("b")],
                     {0: _curve([50.0] * 4), 1: _curve([52.0] * 3, freqs=FREQS[:3])})
    out2 = P.pair_outcome(snap2, "a", "b", _finding())
    assert out2["direction"] == "not_measured" and "frequency grid" in out2["reason"]


# --------------------------------------------------------------------------- retrieval

def _index(snap, **kw):
    base = {"edges": [], "p1": [], "p2": [], "p3": {}, "descriptors": {}, "cohorts": {},
            "manifest": {"manifest_digest": "d" * 64}, "generation": snap.generation}
    base.update(kw)
    return SimpleNamespace(**base)


def test_precedents_without_index_is_typed_missing():
    snap = _base_snap()
    out = P.precedents_for(snap, Path("."), {"key": "runs/r1/designs/aaaaaaaaaaaa"},
                           finding=_finding(), operator_id="knob:k1", index=None)
    assert out["index"]["status"] == "missing"
    assert "build-index" in out["index"]["build_command"]
    assert out["items"] == [] and out["counts"]["positive"] == 0


def test_precedent_compatibility_reports_mismatches_and_unknowns():
    snap = _base_snap()
    reference = "runs/r1/designs/aaaaaaaaaaaa"
    changed = "runs/r2/designs/bbbbbbbbbbbb"
    a, b = (snap.obs[snap.by_key[k]] for k in (reference, changed))
    a.update(family="OSSE", tier="verify", grid="grid-a", brief_sha=None,
             features={"conv_key": "same"})
    b.update(family="OSSE", tier="screen", grid="grid-b", brief_sha=None,
             features={"conv_key": "same"})
    item = P._precedent_item(relationship="observational_neighbor", grade="P3",
                             reference=reference, changed=changed, snap=snap, finding=_finding())
    assert item["compatibility"] == {"family": True, "conv_key": True, "grid": False,
                                     "tier": False, "brief_sha": "unknown",
                                     "mesh_policy": "unknown", "solver_sha": "unknown"}


def test_p1_p2_p3_are_returned_and_never_include_mirrors_or_fidelity():
    snap = _base_snap()
    p1 = {"relationship": "controlled_arm", "grade": "P1",
          "reference": "runs/r1/designs/aaaaaaaaaaaa",
          "changed": "runs/r2/designs/bbbbbbbbbbbb", "operator": "knob:k1",
          "setup": {"manifest": "m.json", "kind": "hf16k_wp3"}, "compatibility":
          {"family": True, "conv_key": True, "grid": True, "tier": True, "brief_sha": True},
          "negative": False}
    p2 = []
    for ref, chg, direction in (("runs/r1/designs/aaaaaaaaaaaa", "runs/r2/designs/bbbbbbbbbbbb", "toward"),
                                ("runs/r1/designs/aaaaaaaaaaaa", "runs/r3/designs/cccccccccccc", "away"),
                                ("runs/r1/designs/aaaaaaaaaaaa", "runs/r4/designs/dddddddddddd", "inconclusive")):
        p2.append({"relationship": "quasi_controlled_pair", "grade": "P2", "reference": ref,
                   "changed": chg, "operator": "knob:k1", "family": "OSSE",
                   "delta": {"k1": 0.05}, "dominance": {"dominant_knob": "k1"},
                   "compatibility": {"family": True, "conv_key": True, "grid": True,
                                     "tier": True, "brief_sha": True}})
    idx = _index(snap, p1=[p1], p2=p2,
                 p3={"runs/r1/designs/aaaaaaaaaaaa": {"runs/r6/designs/ffffffffffff": 0.4}},
                 edges=[{"src": "runs/r1/designs/aaaaaaaaaaaa",
                         "dst": "runs/r1/verify/designs/aaaaaaaaaaaa",
                         "relationship": "fidelity_pair", "src_kind": "key", "dst_kind": "key",
                         "evidence": {}, "compat": {}}])
    out = P.precedents_for(snap, Path("."), {"key": "runs/r1/designs/aaaaaaaaaaaa"},
                           finding=_finding(), operator_id="knob:k1", index=idx)
    rels = {i["relationship"] for i in out["items"]}
    assert rels == {"quasi_controlled_pair", "observational_neighbor"}
    assert any("P1 reviewed matched-control evidence unavailable" in e["reason"]
               for e in out["excluded"])
    keys = {i["child"]["key"] for i in out["items"]} | {i["parent"]["key"] for i in out["items"]}
    assert "runs/r5/designs/eeeeeeeeeeee" not in keys            # a folded mirror is not a sample
    assert "runs/r1/verify/designs/aaaaaaaaaaaa" not in keys     # fidelity is never a precedent
    assert out["counts"]["positive"] >= 2 and out["counts"]["negative"] >= 1
    assert all(i["grade"] in ("P1", "P2", "P3", "P4") for i in out["items"])
    summary = P.summary_for(snap, Path("."), {"key": "runs/r1/designs/aaaaaaaaaaaa"},
                           finding=_finding(), operator_id="knob:k1", index=idx)
    assert summary["by_grade"]["P1"] == 0 and summary["by_grade"]["P2"] == 3


def test_conv_key_mismatch_pair_is_excluded_with_a_reason():
    snap = _base_snap()
    p2 = [{"relationship": "quasi_controlled_pair", "grade": "P2",
           "reference": "runs/r2/designs/bbbbbbbbbbbb",
           "changed": "runs/r3/designs/cccccccccccc", "operator": "knob:k1", "family": "OSSE",
           "compatibility": {"family": True, "conv_key": False, "grid": True, "tier": True,
                             "brief_sha": True}}]
    out = P.precedents_for(snap, Path("."), {"key": "runs/r1/designs/aaaaaaaaaaaa"},
                           finding=_finding(), operator_id="knob:k1", index=_index(snap, p2=p2))
    assert out["items"] == []
    assert any("conv_key mismatch" in e["reason"] for e in out["excluded"])


def test_negative_and_inconclusive_pairs_are_kept_and_counted():
    snap = _base_snap()
    p2 = [
        {"relationship": "quasi_controlled_pair", "grade": "P2",
         "reference": "runs/r1/designs/aaaaaaaaaaaa", "changed": "runs/r3/designs/cccccccccccc",
         "operator": "knob:k1", "family": "OSSE", "compatibility":
         {"family": True, "conv_key": True, "grid": True, "tier": True, "brief_sha": True}},
        {"relationship": "quasi_controlled_pair", "grade": "P2",
         "reference": "runs/r1/designs/aaaaaaaaaaaa", "changed": "runs/r4/designs/dddddddddddd",
         "operator": "knob:k1", "family": "OSSE", "compatibility":
         {"family": True, "conv_key": True, "grid": True, "tier": True, "brief_sha": True}},
    ]
    out = P.precedents_for(snap, Path("."), {"key": "runs/r1/designs/aaaaaaaaaaaa"},
                           finding=_finding(), operator_id="knob:k1", index=_index(snap, p2=p2))
    dirs = [i["outcome"]["direction"] for i in out["items"]]
    assert "away_from_target" in dirs and "inconclusive" in dirs
    assert out["counts"]["negative"] == 1 and out["counts"]["inconclusive"] == 1


# --------------------------------------------------------------------------- index build

def _write_grid_repo(root: Path, *, extra_design: bool = False, extra_run: bool = False):
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace

    base_cfg = yaml.safe_load((EXAMPLES / "typologies" / "grid_ellipse.yaml")
                              .read_text(encoding="utf-8-sig"))
    specs = []
    for name, seed_l in (("r_grid", None), ("r_other", 190.0)):
        if name == "r_other" and not extra_run:
            continue
        run_dir = root / "runs" / name
        (run_dir / "briefs").mkdir(parents=True)
        shutil.copyfile(EXAMPLES / "briefs" / "axi_90x90_1in.yaml", run_dir / "briefs" / "b.yaml")
        cfg = yaml.safe_load(yaml.safe_dump(base_cfg))
        cfg["brief_file"] = "briefs/b.yaml"
        cfg["name"] = f"grid_ellipse_under_test_{name}"
        if seed_l is not None:
            cfg["seed_params"]["L_mm"] = seed_l
            cfg["seed_params"]["wall_thickness_mm"] = 3.0
        (run_dir / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False),
                                             encoding="utf-8")
        (run_dir / "run.json").write_text(json.dumps({"mode": "screen", "cma_seed": 1,
                                                      "family": "FREEFORM"}))
        specs.append((run_dir, extra_design and name == "r_grid"))
    for run_dir, with_extra in specs:
        conf = load_config(run_dir / "config.yaml")
        space = DesignSpace.from_config(conf)
        designs = [(space.seed, space.seed_knobs if hasattr(space, "seed_knobs") else None)]
        if with_extra:
            x = space.normalize(space.seed)
            x[0] = min(1.0, x[0] + 0.2)
            designs.append((space.denormalize(x), None))
        for design, knobs in designs:
            h = design.hash()
            d = run_dir / "designs" / h
            d.mkdir(parents=True)
            payload = {"family": design.family, "params": design.params}
            if knobs:
                payload["generator"] = {"knobs": knobs}
            (d / "design.json").write_text(json.dumps(payload), encoding="utf-8")
            (d / "metrics.json").write_text(json.dumps({
                "freqs_hz": [500.0, 1000.0, 2000.0, 4000.0, 8000.0],
                "bw_h_deg": [80.0] * 5, "bw_v_deg": [50.0] * 5, "di_db": [6.0] * 5}))
            (d / "response.npz").write_bytes(b"not-a-real-npz")
            with open(run_dir / "search.ndjson", "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"design_hash": h, "mesh_hash": "m", "solve_hash": "s",
                                     "ok": True, "objective": 1.0, "family": "FREEFORM"}) + "\n")
    led = root / "runs/ledgers/test"
    led.mkdir(parents=True)
    (led / "ledger.jsonl").write_text("")
    (led / "meta.json").write_text("{}")
    man = B.build(root, Path("runs/ledgers/test"), Path("runs/explorer"))
    return man["generation"]


def _keys_by_run(root: Path, gen: str) -> dict[str, list[str]]:
    snap = Q.load_snapshot(root, generation=gen)
    out: dict[str, list[str]] = {}
    for o in snap.obs:
        out.setdefault(str(o.get("run")), []).append(o["key"])
    return {k: sorted(v) for k, v in out.items()}


def test_index_build_is_atomic_locked_and_incremental(tmp_path):
    gen = _write_grid_repo(tmp_path)
    out = I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[])
    target = tmp_path / "runs/explorer/di" / gen
    assert target.is_dir()
    for name in ("MANIFEST.json", "lineage.json.gz", "pairs.json.gz", "descriptors.json.gz",
                 "census.json"):
        assert (target / name).is_file(), name
    assert not (tmp_path / "runs/explorer/di/.build.lock").exists()
    manifest = json.loads((target / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["generation"] == gen and manifest["schema"] == "di-index-manifest-v1"
    assert manifest["counts"]["scope_families"] == ["FREEFORM"]
    assert manifest["inputs"]["scope"]["mode"] == "families_pilots"
    assert manifest["counts"]["descriptors"].get("ok", 0) >= 1
    assert manifest["manifest_digest"]
    cache = tmp_path / "runs/explorer/di/descriptor_cache.json.gz"
    assert cache.is_file()
    index = I.load(tmp_path, gen)
    assert index is not None and index.generation == gen
    assert index.descriptors and all("status" in v for v in index.descriptors.values())
    # second build refuses without replace
    with pytest.raises(FileExistsError):
        I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[])
    # replace rebuild: identical manifest digest, cache hits, old generation kept
    before = json.loads((target / "MANIFEST.json").read_text(encoding="utf-8"))
    I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[], replace=True)
    after = json.loads((target / "MANIFEST.json").read_text(encoding="utf-8"))
    assert after["manifest_digest"] == before["manifest_digest"]
    assert after["counts"]["descriptor_cache"]["hits"] >= 1
    assert list((tmp_path / "runs/explorer/di").glob(f"{gen}.old-*"))


def test_bounded_run_and_key_scope(tmp_path):
    gen = _write_grid_repo(tmp_path, extra_run=True)
    keys = _keys_by_run(tmp_path, gen)
    other = keys["runs/r_other"][0]
    out = I.build(tmp_path, gen, runs=["runs/r_grid"], keys=[other], workers=1, manifests=[])
    scope = out["scope"]
    assert scope["mode"] == "bounded"
    assert scope["runs"] == ["runs/r_grid"] and scope["keys"] == [other]
    assert scope["n_rows"] == len(keys["runs/r_grid"]) + 1
    assert scope["n_designs"] == scope["n_rows"]
    assert scope["n_raw_occurrences"] == scope["n_rows"]
    manifest = json.loads((tmp_path / "runs/explorer/di" / gen / "MANIFEST.json")
                          .read_text(encoding="utf-8"))
    assert manifest["inputs"]["scope"] == scope
    index = I.load(tmp_path, gen)
    assert set(index.descriptors) == set(keys["runs/r_grid"]) | {other}
    # the run-only scope excludes the other run's design
    out2 = I.build(tmp_path, gen, runs=["runs/r_grid"], workers=1, manifests=[], replace=True)
    assert out2["scope"]["n_rows"] == len(keys["runs/r_grid"])
    index2 = I.load(tmp_path, gen)
    assert set(index2.descriptors) == set(keys["runs/r_grid"])


def test_bounded_scope_refuses_unknown_key_and_empty_scope(tmp_path):
    gen = _write_grid_repo(tmp_path)
    with pytest.raises(C.DIError) as err:
        I.build(tmp_path, gen, keys=["runs/nope/designs/ffffffffffff"], workers=1, manifests=[])
    assert err.value.code == "unknown_key"
    with pytest.raises(C.DIError) as err2:
        I.build(tmp_path, gen, runs=["runs/does_not_exist"], workers=1, manifests=[])
    assert err2.value.code == "bad_value"
    assert not (tmp_path / "runs/explorer/di/.build.lock").exists()


def test_index_build_lock_refuses_a_second_writer(tmp_path):
    gen = _write_grid_repo(tmp_path)
    lock = tmp_path / "runs/explorer/di/.build.lock"
    lock.parent.mkdir(parents=True)
    lock.write_text("424242", encoding="utf-8")
    with pytest.raises(RuntimeError) as err:
        I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[])
    assert "424242" in str(err.value)
    lock.unlink()


def test_failed_build_leaves_the_previous_generation_untouched(tmp_path, monkeypatch):
    gen = _write_grid_repo(tmp_path)
    I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[])
    target = tmp_path / "runs/explorer/di" / gen
    before = {p.name: p.read_bytes() for p in sorted(target.iterdir()) if p.is_file()}

    def boom(*_a, **_k):
        raise RuntimeError("injected failure after the descriptors pass")

    monkeypatch.setattr(I, "_p3_neighbours", boom)
    with pytest.raises(RuntimeError):
        I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[], replace=True)
    after = {p.name: p.read_bytes() for p in sorted(target.iterdir()) if p.is_file()}
    assert after == before
    assert not list((tmp_path / "runs/explorer/di").glob(".tmp-*"))


def test_load_refuses_a_generation_mismatch_and_absent_is_none(tmp_path):
    assert I.load(tmp_path, "20260101T000000Z-deadbeef00") is None
    gen = _write_grid_repo(tmp_path)
    I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[])
    mpath = tmp_path / "runs/explorer/di" / gen / "MANIFEST.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    manifest["generation"] = "20200101T000000Z-0000000000"
    mpath.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(C.DIError) as err:
        I.load(tmp_path, gen)
    assert err.value.code == "bad_value"


def test_bounded_authority_persists_and_stale_inputs_abstain(tmp_path, monkeypatch):
    from hornlab_search.design_intelligence import operators as O
    gen = _write_grid_repo(tmp_path, extra_design=True)
    keys = _keys_by_run(tmp_path, gen)["runs/r_grid"]
    snap = Q.load_snapshot(tmp_path, generation=gen)
    hosts = {k: O._host_uncached(snap, tmp_path, {"key": k}) for k in keys}
    seed = next(k for k, h in hosts.items() if h.get("seed_gate"))
    other = next(k for k, h in hosts.items() if not h.get("seed_gate"))
    def fake_compute(space, cfg):
        return {"schema": O.AUTHORITY_SCHEMA, "design_hash": space.seed.hash(),
                "knobs": {"L_mm": {"status": "active", "rms_mm_per_unit": 2.0,
                                     "feasible_unit": {"plus": 0.1, "minus": 0.1}}}}
    monkeypatch.setattr(O, "compute_authority", fake_compute)
    I.build(tmp_path, gen, runs=["runs/r_grid"], authority_keys=[seed, other],
            workers=1, manifests=[])
    O.clear_authority_cache()
    host = O._host_uncached(snap, tmp_path, {"key": seed})
    assert O.indexed_authority(snap, tmp_path, host)["knobs"]["L_mm"]["status"] == "active"
    assert O.indexed_authority(snap, tmp_path, hosts[other]) is None
    cat = O.catalog_for(snap, tmp_path, {"key": seed}, [])
    assert cat["host"]["authority"] == "cached"
    cfg = Path(host["cfg_file"])
    cfg.write_text(cfg.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
    assert O.indexed_authority(snap, tmp_path, host) is None
    O.clear_host_cache()
    assert O.catalog_for(snap, tmp_path, {"key": seed}, [])["host"]["authority"] == "not_computed"


def test_authority_scope_rejects_outside_index(tmp_path):
    gen = _write_grid_repo(tmp_path, extra_run=True)
    other = _keys_by_run(tmp_path, gen)["runs/r_other"][0]
    with pytest.raises(C.DIError):
        I.build(tmp_path, gen, runs=["runs/r_grid"], authority_keys=[other],
                workers=1, manifests=[])


def test_authority_artifact_tampering_abstains(tmp_path, monkeypatch):
    from hornlab_search.design_intelligence import operators as O
    import gzip
    gen = _write_grid_repo(tmp_path)
    key = _keys_by_run(tmp_path, gen)["runs/r_grid"][0]
    snap = Q.load_snapshot(tmp_path, generation=gen)
    monkeypatch.setattr(O, "compute_authority", lambda space, cfg: {
        "schema": O.AUTHORITY_SCHEMA, "design_hash": space.seed.hash(), "knobs": {}})
    I.build(tmp_path, gen, keys=[key], authority_keys=[key], workers=1, manifests=[])
    host = O._host_uncached(snap, tmp_path, {"key": key})
    assert O.indexed_authority(snap, tmp_path, host) is not None
    path = tmp_path / "runs/explorer/di" / gen / "authority.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    data["entries"][key]["table"]["knobs"]["forged"] = {"status": "active"}
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    assert O.indexed_authority(snap, tmp_path, host) is None


def test_authority_build_refuses_inputs_changed_during_computation(tmp_path, monkeypatch):
    import gzip
    from hornlab_search.design_intelligence import operators as O

    gen = _write_grid_repo(tmp_path)
    key = _keys_by_run(tmp_path, gen)["runs/r_grid"][0]
    fingerprints = iter(({"runtime": "before"}, {"runtime": "after"}))
    monkeypatch.setattr(O, "authority_identity", lambda _host: next(fingerprints))
    monkeypatch.setattr(O, "compute_authority", lambda space, cfg: {
        "schema": O.AUTHORITY_SCHEMA, "design_hash": space.seed.hash(), "knobs": {}})
    I.build(tmp_path, gen, keys=[key], authority_keys=[key], workers=1, manifests=[])
    path = tmp_path / "runs/explorer/di" / gen / "authority.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        entry = json.load(stream)["entries"][key]
    assert entry == {"status": "refused", "reason": "ValueError: authority inputs changed during computation"}


def test_failed_publish_restores_previous_index(tmp_path, monkeypatch):
    gen = _write_grid_repo(tmp_path)
    I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[])
    target = tmp_path / "runs/explorer/di" / gen
    before = (target / "MANIFEST.json").read_bytes()
    real_replace = I.os.replace
    def fail_staged(src, dst):
        if Path(src).name.startswith(".tmp-") and Path(dst) == target:
            raise OSError("injected Windows publication failure")
        return real_replace(src, dst)
    monkeypatch.setattr(I.os, "replace", fail_staged)
    with pytest.raises(OSError, match="injected Windows"):
        I.build(tmp_path, gen, families=["FREEFORM"], workers=1, manifests=[], replace=True)
    assert (target / "MANIFEST.json").read_bytes() == before


def test_authority_rejects_manifest_or_snapshot_drift(tmp_path, monkeypatch):
    from hornlab_search.design_intelligence import operators as O
    gen = _write_grid_repo(tmp_path)
    key = _keys_by_run(tmp_path, gen)["runs/r_grid"][0]
    snap = Q.load_snapshot(tmp_path, generation=gen)
    monkeypatch.setattr(O, "compute_authority", lambda space, cfg: {
        "schema": O.AUTHORITY_SCHEMA, "design_hash": space.seed.hash(), "knobs": {}})
    I.build(tmp_path, gen, keys=[key], authority_keys=[key], workers=1, manifests=[])
    host = O._host_uncached(snap, tmp_path, {"key": key})
    assert O.indexed_authority(snap, tmp_path, host) is not None
    manifest = tmp_path / "runs/explorer/di" / gen / "MANIFEST.json"
    original = manifest.read_text(encoding="utf-8")
    data = json.loads(original)
    data["snapshot_content_identity"] = "forged"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    assert O.indexed_authority(snap, tmp_path, host) is None
    manifest.write_text(original, encoding="utf-8")
    snapshot_path = Path(snap.path)
    original_snapshot = snapshot_path.read_bytes()
    snapshot_path.write_bytes(original_snapshot + b" ")
    assert O.indexed_authority(snap, tmp_path, host) is None


def test_p3_requires_known_matching_observation_cohort():
    def entry(family="FREEFORM", obs_family="FREEFORM", conv="c1", grid="g1", value=1.0):
        return {"status": "ok", "family": family, "observation_family": obs_family,
                "conv_key": conv, "grid": grid, "shared": {"x": value}}
    entries = {"a": entry(), "b": entry(value=2),
               "other_grid": entry(grid="g2"), "other_conv": entry(conv="c2"),
               "unknown_grid": entry(grid=None), "unknown_conv": entry(conv=None),
               "mismatched_family": entry(obs_family="OSSE"),
               "unknown_family": entry(obs_family=None)}
    cohorts = I._cohort_stats(entries)
    neighbors = I._p3_neighbours(entries, cohorts)
    assert set(neighbors) == {"a", "b"}
    assert neighbors["a"] == {"b": neighbors["a"]["b"]}
    assert set(neighbors["b"]) == {"a"}


def test_descriptor_cache_does_not_share_observation_metadata(tmp_path):
    gen = _write_grid_repo(tmp_path, extra_run=True)
    I.build(tmp_path, gen, runs=["runs/r_grid", "runs/r_other"], workers=1, manifests=[])
    snap = Q.load_snapshot(tmp_path, generation=gen)
    index = I.load(tmp_path, gen)
    for key, entry in index.descriptors.items():
        row = snap.obs[snap.by_key[key]]
        assert entry["observation_family"] == row.get("family")
        assert entry["grid"] == row.get("grid")
        assert entry["conv_key"] == (row.get("features") or {}).get("conv_key")


def test_p4_precomputed_rank_preserves_order_and_finding_specific_output(monkeypatch):
    keys = ["runs/a/designs/aaaaaaaaaaaa", "runs/b/designs/bbbbbbbbbbbb",
            "runs/c/designs/cccccccccccc"]
    snap = FakeSnap([_row(keys[0]), _row(keys[1], family="FREEFORM"),
                     _row(keys[2], family="ICW")], {})
    index = SimpleNamespace(descriptors={k: {"status": "ok", "shared": {"x": i},
                                            "family": snap.obs[i]["family"]}
                                         for i, k in enumerate(keys)})
    calls = []
    def distance(a, b, index):
        calls.append(b["shared"]["x"])
        return b["shared"]["x"] + 0.25
    monkeypatch.setattr(P, "_descriptor_distance", distance)
    monkeypatch.setattr(P, "_precedent_item", lambda **kw: {
        "child": kw["changed"], "distance": kw["similarity"]["descriptor_distance"],
        "finding": kw["finding"]["id"], "grade": kw["grade"]})
    ranked = P._rank_p4_candidates(snap, index, keys[0])
    assert calls == [1, 2]
    first = P._p4_items(snap, index, keys[0], {"id":"first"}, candidates=ranked)
    second = P._p4_items(snap, index, keys[0], {"id":"second"}, candidates=ranked)
    assert calls == [1, 2]
    assert first["items"] == [
        {"child": keys[1], "distance": 1.25, "finding": "first", "grade": "P4"},
        {"child": keys[2], "distance": 2.25, "finding": "first", "grade": "P4"}]
    assert second == P._p4_items(snap, index, keys[0], {"id":"second"})
