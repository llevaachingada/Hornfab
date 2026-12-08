"""Multi-parent infrastructure for the directional-sculpt lane (WP2 T2/T5/T6). CPU only: no solve, no GPU.

Covers:
  * the throat-bank builder on a v2 bank case as well as v3, and an all-null variant reproducing each parent's saved
    mesh SHA256 (E6_replay, RX10c, RX28_E6);
  * the shared admission being relative to its control (r0 and source cap from the control's case.json), including the
    refusal of a parent whose r0 is not the brief's driver exit radius;
  * the gates' defaults being unchanged (TH byte-identical, E6 reference paths) while --parent-screen/--parent-sweep
    switch the reference;
  * the --baseline path (router + queue): the ONLY allowed way to solve a parent's own baseline.
Archived parents live under runs/ (git-ignored); a missing one skips its reproduction case.
"""
from conftest import measured_on_windows

import inspect
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from tools.analysis import directional_wave_gate as gate
from tools.geometry import directional_sculpt_throat_bank as tb
from tools.geometry import directional_wave_queue as queue
from tools.geometry import solve_directional_bank as router
from tools.geometry import solve_directional_vneck_screen as runner

ROOT = Path(__file__).resolve().parents[1]
V2_BANK = "examples/typologies/directional_sculpt_v2_2026-11-28/bank.yaml"
V3_BANK = "examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml"
PARENTS = ROOT / "runs/directional_parents_2026-11-29"
E6_ARCHIVE = ROOT / "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"
V2_ARCHIVE = ROOT / "runs/directional_sculpt_v2_2026-11-28"
CASES = {"E6_replay": (V3_BANK, E6_ARCHIVE), "RX10c": (V2_BANK, V2_ARCHIVE / "RX10c"),
         "RX28_E6": (V2_BANK, V2_ARCHIVE / "RX28_E6")}


def _sha(path: Path) -> str:
    return tb.preview.digest(path)


def _parent(case: str) -> dict:
    bank, archive = CASES[case]
    return {"bank": bank, "case": case, "reference": archive.relative_to(ROOT).as_posix()}


def _spec(tmp_path: Path, parent: dict, vid: str = "null") -> Path:
    """A one-variant spec whose variant disables EVERY overlay term (= the parent itself)."""
    p = tmp_path / f"spec_{vid}.yaml"
    body = {"id": vid, "note": "all-null", **{k: None for k in tb.KINDS}}
    p.write_text(yaml.safe_dump({"schema": tb.SCHEMA, "parent": parent, "variants": [body]}), encoding="utf-8")
    return p


def _terms(**over):
    return tb.resolve({"variants": [dict(id="x", **over)]})["x"]


# ----------------------------------------------------------------------------- builder (T2)
@measured_on_windows
def test_load_parent_resolves_v2_and_v3_banks():
    v2, cfg2, m2 = tb.load_parent({"parent": _parent("RX10c")})
    v3, cfg3, m3 = tb.load_parent({"parent": _parent("E6_replay")})
    assert m2["id"] == "RX10c" and m2["parent"]["case"] == "RX10c"
    assert m2["route"] == {"mode": "verify", "epw": 6.0, "throat_res_scale": 0.5, "f_max_hz": 8000.0}
    assert m2["rows_sha256"] == tb.preview.digest(V2_ARCHIVE / "RX10c" / "rows.npz")
    assert m3["id"] == "E6_replay" and m3["route"] == tb.MESH
    # the v2 case is resolved (like-inheritance + size_to/waist applied), not the raw YAML block
    spec = v2[6]
    assert spec["laws"]["R"]["superellipse"]["a"] != 186.9 and abs(spec["laws"]["R"]["superellipse"]["a"] - 185.9536) < 1e-3
    assert cfg2.brief["driver"]["exit_radius_mm"] == cfg3.brief["driver"]["exit_radius_mm"] == 18.0


def test_parent_grid_equality_check_rejects_a_foreign_archive():
    wrong = dict(_parent("RX10c"), reference="runs/directional_sculpt_v3_2026-11-28_r2/E6_replay")
    with pytest.raises(ValueError, match="rebuilt station grids disagree"):
        tb.load_parent({"parent": wrong})


@measured_on_windows
@pytest.mark.parametrize("case", list(CASES))
def test_all_null_variant_reproduces_the_parent_mesh_sha(case, tmp_path):
    bank, archive = CASES[case]
    if not (archive / "case.json").exists():
        pytest.skip(f"archived parent {archive} absent")
    out = tmp_path / "bank"
    assert tb.main([str(_spec(tmp_path, _parent(case), case)), "--out", str(out)]) == 0
    rec = json.loads((out / case / "case.json").read_text())
    saved = json.loads((archive / "case.json").read_text())
    assert rec["status"] == "meshed" and rec["control"] == case
    assert rec["mesh_sha256"] == _sha(archive / "mesh" / "mesh.msh") == saved.get("mesh_sha256", rec["mesh_sha256"])
    assert rec["throat_res_scale"] == saved["throat_res_scale"]       # RX28_E6 needs 0.75 (0.5 trips the guard)
    with np.load(out / case / "rows.npz") as new, np.load(archive / "rows.npz") as old:
        for k in ("inner", "outer"):
            np.testing.assert_array_equal(new[k], old[k])


def test_parents_bank_is_built_and_lists_the_p_entries():
    doc = yaml.safe_load((ROOT / "examples/typologies/directional_parents_2026-11-29/parents.yaml").read_text())
    assert [p["id"] for p in doc["parents"]] == ["E6_replay", "RX10c", "RX28_E6"]
    assert {p["label"] for p in doc["parents"]} == {"P1", "P5", "P6"}
    if not (PARENTS / "manifest.json").exists():
        pytest.skip("parent baseline bank not built")
    man = json.loads((PARENTS / "manifest.json").read_text())
    assert set(man) == set(CASES)
    for cid, row in man.items():
        assert row["status"] == "meshed" and row["control"] == cid
        assert row["mesh_sha256"] == _sha(CASES[cid][1] / "mesh" / "mesh.msh")


# ----------------------------------------------------------------------------- admission (T5)
@pytest.fixture(scope="module")
def cfg():
    return runner.load_config(runner.CONFIG, brief=runner.BRIEF)


def test_admission_keeps_the_e6_default(cfg):
    mesh, record = runner.admission(runner.CONTROL, cfg)
    assert record["input_mesh_sha256"] == runner.MESH_HASHES[runner.CONTROL]
    assert record["source_tessellation"]["connectivity_matches_E6"] is True


def test_admission_admits_a_v2_parent_baseline(cfg):
    if not (PARENTS / "RX10c" / "case.json").exists() or not (PARENTS / "RX10c" / "mesh" / "mesh.msh").exists():
        pytest.skip("parent baseline bank not built")
    sha = json.loads((PARENTS / "RX10c" / "case.json").read_text())["mesh_sha256"]
    mesh, record = runner.admission("RX10c", cfg, variant_root=PARENTS, mesh_hashes={"RX10c": sha},
                                    control="RX10c", control_dir=PARENTS / "RX10c", control_sha=sha)
    assert record["input_mesh_sha256"] == sha and record["mesh_epw"] == 6.0
    assert record["source_cap"]["auto_angle_deg"] == 2.0


def test_admission_refuses_a_parent_whose_r0_is_not_the_brief_driver(cfg):
    """P6 RX28_E6: r0 12.7 vs the Home-700 brief's 18 mm driver. Clear refusal, no loosened guard."""
    if not (PARENTS / "RX28_E6" / "case.json").exists():
        pytest.skip("parent baseline bank not built")
    sha = json.loads((PARENTS / "RX28_E6" / "case.json").read_text())["mesh_sha256"]
    with pytest.raises(ValueError, match="needs a matching driver brief"):
        runner.admission("RX28_E6", cfg, variant_root=PARENTS, mesh_hashes={"RX28_E6": sha},
                         control="RX28_E6", control_dir=PARENTS / "RX28_E6", control_sha=sha)


def test_admission_requires_the_control_lineage_of_its_own_parent(cfg):
    """A relief case carries E6 lineage; it cannot be admitted as an RX10c variant."""
    relief = runner.RUNS / "directional_sculpt_relief_2026-11-28"
    if not (relief / "V_scoop_1p6" / "case.json").exists() or not (PARENTS / "RX10c" / "case.json").exists():
        pytest.skip("relief bank or parent baseline bank absent")
    sha = json.loads((relief / "V_scoop_1p6" / "case.json").read_text())["mesh_sha256"]
    ctrl = json.loads((PARENTS / "RX10c" / "case.json").read_text())["mesh_sha256"]
    with pytest.raises(ValueError, match="missing matched source geometry"):
        runner.admission("V_scoop_1p6", cfg, variant_root=relief, mesh_hashes={"V_scoop_1p6": sha},
                         control="RX10c", control_dir=PARENTS / "RX10c", control_sha=ctrl)


# ----------------------------------------------------------------------------- gates (T6)
def test_gate_thresholds_and_default_references_are_unchanged():
    assert gate.TH == {"S1_dJ": -0.10, "G1_node_hz": 10000.0, "G2_gain_deg": 2.0, "G3_beam_deg": 3.0, "G4_di_db": 0.5,
                       "G5_axis_db": 1.5, "gain_band_hz": (5300.0, 7500.0), "beam_band_hz": (8000.0, 10000.0),
                       "axis_band_hz": (4000.0, 10000.0)}
    assert inspect.signature(gate.screen).parameters["parent_screen"].default == gate.E6_SCREEN
    assert inspect.signature(gate.sweep).parameters["parent_sweep"].default == gate.E6_SWEEP
    assert gate.E6_SCREEN == ROOT / "runs/directional_sculpt_relief_screen_2026-11-28/E6_replay/result.json"
    assert gate.E6_SWEEP == ROOT / "runs/directional_sculpt_hf_sweep_2026-11-28/E6_replay__epw10_ts0.75"


def test_gate_screen_follows_the_parent_reference(tmp_path):
    cases = tmp_path / "bank_screen"
    for cid, j in (("a", 8.0), ("b", 7.5)):
        (cases / cid).mkdir(parents=True)
        (cases / cid / "result.json").write_text(json.dumps(
            {"status": "ok", "J_v11": j, "input_mesh_sha256": cid, "terms": {t: 1.0 for t in gate.TERMS}}))
    e6 = json.loads(gate.E6_SCREEN.read_text())
    default = gate.screen(cases)
    assert default["control_J"] == e6["J_v11"] and default["cases"]["b"]["dJ"] == pytest.approx(7.5 - e6["J_v11"])
    parent = tmp_path / "parent" / "result.json"
    parent.parent.mkdir()
    parent.write_text(json.dumps({"status": "ok", "J_v11": 7.0,
                                  "input_mesh_sha256": "p", "terms": {t: 1.0 for t in gate.TERMS}}))
    ref = gate.screen(cases, parent)
    assert ref["control_J"] == 7.0 and ref["cases"]["b"]["dJ"] == pytest.approx(0.5)
    assert ref["cases"]["b"]["verdict"] == "hold" and ref["thresholds"] == gate.TH


# ----------------------------------------------------------------------------- --baseline (T5/T6)
def test_router_refuses_the_control_unless_baseline(tmp_path, monkeypatch):
    sha = "0" * 64
    with pytest.raises(SystemExit, match="never re-solve the control"):
        router.main(["screen", "--bank", str(PARENTS), "--case", "E6_replay", "--expect-sha", sha])
    with pytest.raises(SystemExit, match="OWN baseline"):
        router.main(["screen", "--bank", str(PARENTS), "--case", "RX10c", "--expect-sha", sha, "--baseline"])
    with pytest.raises(SystemExit, match="screen-only"):
        router.main(["ladder", "--bank", str(PARENTS), "--case", "RX10c", "--expect-sha", sha, "--baseline"])


def test_router_baseline_writes_to_the_baseline_dir_and_passes_the_control(tmp_path, monkeypatch):
    captured = {}
    monkeypatch.setattr(runner, "main", lambda **kw: captured.update(kw) or 0)
    sha = json.loads((PARENTS / "RX10c" / "case.json").read_text())["mesh_sha256"] if (PARENTS / "RX10c").exists() \
        else "0" * 64
    assert router.main(["screen", "--bank", str(PARENTS), "--case", "RX10c", "--expect-sha", sha,
                        "--control-dir", str(PARENTS / "RX10c"), "--control-sha", sha, "--baseline"]) == 0
    assert captured["output"] == runner.RUNS / f"{PARENTS.name}_baseline"
    assert captured["mesh_hashes"] == {"RX10c": sha} and captured["control"] == "RX10c"
    assert captured["control_dir"] == PARENTS / "RX10c" and captured["control_sha"] == sha


def test_router_screen_default_keeps_the_old_call_shape(tmp_path, monkeypatch):
    captured = {}
    monkeypatch.setattr(runner, "main", lambda **kw: captured.update(kw) or 0)
    bank = ROOT / "runs/directional_sculpt_throat_bank_2026-11-29_wave1"
    if not (bank / "H_only_r10p5" / "case.json").exists():
        pytest.skip("wave-1 bank absent")
    sha = json.loads((bank / "H_only_r10p5" / "case.json").read_text())["mesh_sha256"]
    assert router.main(["screen", "--bank", str(bank), "--case", "H_only_r10p5", "--expect-sha", sha]) == 0
    assert captured["output"] == runner.RUNS / f"{bank.name}_screen"
    assert "control" not in captured                      # E6 default: no extra kwargs (old call shape)
    assert captured["mesh_hashes"] == {runner.CONTROL: runner.MESH_HASHES[runner.CONTROL], "H_only_r10p5": sha}


def _fake_bank(root: Path, case: str, control: str, sha: str) -> Path:
    bank = root / "runs" / "parents_bank"
    (bank / case).mkdir(parents=True)
    row = {"id": case, "status": "meshed", "mesh_sha256": sha, "control": control, "terms": {}}
    (bank / case / "case.json").write_text(json.dumps(row))
    (bank / "manifest.json").write_text(json.dumps({case: row}))
    return bank


def test_queue_baseline_night_pins_each_case_as_its_own_control(tmp_path, monkeypatch):
    monkeypatch.setattr(queue, "ROOT", tmp_path)
    sha = "a" * 64
    bank = _fake_bank(tmp_path, "RX10c", "RX10c", sha)
    assert queue.main(["screen", "--bank", str(bank), "--night", "n", "--baseline"]) == 0
    doc = yaml.safe_load((tmp_path / "runs/nights/n.yaml").read_text())
    argv = doc["jobs"][0]["argv"]
    assert argv[argv.index("--baseline") + 1:] == ["--control-dir", "runs/parents_bank/RX10c", "--control-sha", sha]
    assert "runs/parents_bank_baseline" in " ".join(argv)      # output root


def test_queue_refuses_a_baseline_night_for_a_non_baseline_case(tmp_path, monkeypatch):
    monkeypatch.setattr(queue, "ROOT", tmp_path)
    bank = _fake_bank(tmp_path, "w1_variant", "RX10c", "b" * 64)
    assert queue.main(["screen", "--bank", str(bank), "--night", "n", "--baseline"]) == 1
    assert not (tmp_path / "runs/nights/n.yaml").exists()


# ----------------------------------------------------------------------------- next wave (T5 follow-on)
def test_wave_next_groups_by_parent_and_steps_the_selected_one(tmp_path):
    from tools.geometry import directional_wave_next as wn
    bank = tmp_path / "bank"
    terms = tb.null_terms()
    man = {}
    for cid, control, ref in (("a_e6", "E6_replay", "runs/x/E6_replay"), ("b_rx", "RX10c", "runs/x/RX10c")):
        man[cid] = {"status": "meshed", "terms": terms, "control": control,
                    "parent": {"bank": V2_BANK, "case": control, "reference": ref}}
        (bank / cid).mkdir(parents=True)
    (bank / "manifest.json").write_text(json.dumps(man))
    (tmp_path / "bank_screen").mkdir()
    (tmp_path / "bank_screen" / "gate.json").write_text(json.dumps({"cases": {"a_e6": {"dJ": -0.5},
                                                                             "b_rx": {"dJ": -0.9}}}))
    ranked = wn.rank([bank])
    assert {wn.parent_of(r[3]) for r in ranked} == {"E6_replay", "RX10c"}     # grouped per parent, one ranking
    out = tmp_path / "wave2.yaml"
    assert wn.main(["--bank", str(bank), "--wave", "2", "--out", str(out), "--parent", "RX10c"]) == 0
    spec = yaml.safe_load(out.read_text())
    assert spec["parent"]["case"] == "RX10c" and spec["variants"]
    assert all("incumbent b_rx" in v["note"] for v in spec["variants"])
    with pytest.raises(SystemExit, match="has no ranked variant"):
        wn.main(["--bank", str(bank), "--wave", "3", "--out", str(tmp_path / "w3.yaml"), "--parent", "RX28_E6"])
