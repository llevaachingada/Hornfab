"""Tests for the search_preflight job-kind / identity-A-B classification (close-out 2026-12-10).

Everything here is offline and CPU only: no mesh, no solve, no GPU. The generated-config pair
reuses two committed real FREEFORM generator configs (a v2p and a crowe_x); the native fixtures
are tiny synthetic OSSE configs written under ``tmp_path`` so no repo run directory is needed.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from string import Template

import pytest

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "search_preflight.py"

#: A real committed v2p (``sculpted_rosse_dir_v2p``) and a real committed crowe_x
#: (``osse_rollback``): two different FREEFORM generators, both with free dimensions.
V2P_CMA = (REPO / "examples" / "typologies" / "directivity_rosse_v2_2026-11-30" / "fav010_mrn_p"
           / "fav010_v2p_cma_s99.yaml")
CROWE_X_CMA = (REPO / "examples" / "typologies" / "home_landscape_2026-11-15"
               / "hl__crowe_x_osse_cd_v7.yaml")


def _load_tool():
    spec = importlib.util.spec_from_file_location("search_preflight_ab_tool", TOOL)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


preflight = _load_tool()


# ------------------------------------------------------------------ synthetic native fixtures

# A plain OSSE config: the three shape keys are searched (or pinned) and the budget is one
# evaluation for a single design. Braces are literal YAML flow mappings (string.Template).
_TEMPLATE = Template("""\
name: $name
family: OSSE
seed_params:
  r0_mm: 17.78
  a_deg: 30.0
  a0_deg: 15.5
  L_mm: 260.0
  n: 4.0
  s: 0.7
  q: 0.995
  k: 1.0
  exponent: 4.0
  aspect_ratio: 1.25
bounds:
  r0_mm: {lo: 17.78, hi: 17.78, search: false}
  a_deg: {lo: $a_lo, hi: $a_hi, search: $a_search}
  L_mm: {lo: $l_lo, hi: $l_hi, search: $l_search}
  n: {lo: $n_lo, hi: $n_hi, search: $n_search}
target: {coverage_h_deg: 75.0, coverage_v_deg: 45.0, band_lo_hz: 700.0, band_hi_hz: 5500.0, di_target_db: null, di_slope_target: 0.0}
weights: {cov: 1.0, rip: 1.0, di: 0.3, dislope: 0.5, flat: 0.5, load: 0.0}
mesh: {epw: 6.0, quadrants: '1', dof_cap_screen: 5000, dof_cap_verify: 7000, dof_cap_final: 8900, dof_per_triangle: 0.51}
solve: {backend: beat_cpu, distance_m: 2.0, angle_count: 73, balloon: true, balloon_points_screen: 512, balloon_points_verify: 1024, gmres_tol: 1.0e-05, timeout_s: 900}
search: {algorithm: cma, sigma0: $sigma0, seed: $seed, budget: $budget, popsize: $popsize, tolfun: 0.001$search_extra}
$tail""")


def _write_config(path: Path, *, name: str, budget: int = 40, seed: int = 1234,
                  pinned: bool = False, links: bool = False,
                  brief: dict | None = None, sigma0: str = "0.25",
                  popsize: str = "null", fitness: str | None = None) -> Path:
    """One synthetic OSSE config; ``pinned``/``links`` reproduce the zero-dimension routes."""
    search_extra = ", links: {a_deg: {from: L_mm, scale: 1.0}}" if links else ""
    if fitness is not None:
        search_extra += f", fitness: {fitness}"
    text = _TEMPLATE.substitute(
        name=name, budget=int(budget), seed=int(seed), sigma0=sigma0, popsize=popsize,
        a_lo=30.0 if pinned else 10.0, a_hi=30.0 if pinned else 50.0,
        a_search="false" if pinned else "true",
        l_lo=260.0 if (pinned or links) else 200.0,
        l_hi=260.0 if (pinned or links) else 320.0,
        l_search="true" if not (pinned or links) else "false",
        n_lo=4.0 if (pinned or links) else 3.0,
        n_hi=4.0 if (pinned or links) else 5.0,
        n_search="false" if (pinned or links) else "true",
        search_extra=search_extra,
        tail="" if brief is None else f"brief: {json.dumps(brief)}\n",
    )
    path.write_text(text, encoding="utf-8")
    return path


def _mutate(source: Path, target: Path, old: str, new: str) -> Path:
    text = source.read_text(encoding="utf-8")
    assert old in text
    target.write_text(text.replace(old, new), encoding="utf-8")
    return target


def _write_crowe_x_variant(tmp_path: Path, filename: str, *,
                           old: str | None = None, new: str | None = None) -> Path:
    """A temp copy of the committed crowe_x config with an absolute brief and one edit."""
    text = CROWE_X_CMA.read_text(encoding="utf-8")
    brief_line = next(line for line in text.splitlines() if line.startswith("brief_file:"))
    relative = brief_line.split(":", 1)[1].strip()
    absolute = (CROWE_X_CMA.parent / relative).resolve()
    text = text.replace(brief_line, f"brief_file: {absolute.as_posix()}")
    if old is not None:
        assert old in text
        text = text.replace(old, new)
    path = tmp_path / filename
    path.write_text(text, encoding="utf-8")
    return path


def _run_json(capsys, argv) -> tuple[int, dict]:
    code = preflight.main(argv + ["--json"])
    out = capsys.readouterr().out
    return code, json.loads(out)


def _report(payload: dict, name: str) -> dict:
    return next(r for r in payload["configs"] if r["name"] == name)


def _warnings(report: dict) -> list[dict]:
    return [f for f in report["findings"] if f["severity"] == "WARN"]


# ------------------------------------------------------------------ brief identity

def test_same_name_different_brief_content_is_cross_brief(capsys, tmp_path):
    """Two briefs share ``name:`` but differ in content: the content hash must separate them."""
    a = _write_config(tmp_path / "a.yaml", name="brief_arm_a",
                      brief={"name": "same_brief", "description": "variant A"})
    b = _write_config(tmp_path / "b.yaml", name="brief_arm_b",
                      brief={"name": "same_brief", "description": "variant B"})
    code, payload = _run_json(capsys, [str(a), str(b), "--ab", str(a)])
    assert code == 0
    report = _report(payload, "brief_arm_b")
    assert report["ab"]["pair_kind"] == "cross_brief_diagnostic"
    warning = next(f for f in _warnings(report) if f["code"] == "ab_cross_brief")
    assert "brief content" in warning["message"]
    assert "same_brief" in warning["message"]
    # The human name is display only; the two content identities differ.
    assert report["brief"]["name"] == "same_brief"
    assert report["brief"]["content_hash"] != _report(payload, "brief_arm_a")[
        "brief"]["content_hash"]
    # The brief hash is the canonical replay helper, not a local re-implementation.
    from hornlab_search.objective.replay import brief_content_hash
    cfg = preflight.load_config(str(b))
    assert report["brief"]["content_hash"] == brief_content_hash(cfg.brief)


def test_identical_brief_content_is_matched(capsys, tmp_path):
    """Same content, different config names/paths: the pair is matched (no warning)."""
    brief = {"name": "one_task", "description": "identical"}
    a = _write_config(tmp_path / "a.yaml", name="identical_a", brief=brief)
    b = _write_config(tmp_path / "b.yaml", name="identical_b", brief=brief)
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = _report(payload, "identical_b")
    assert report["ab"]["pair_kind"] == "matched_ab"
    assert _warnings(report) == []


# ------------------------------------------------------------------ cross-family / physical

def test_two_different_freeform_generators_are_cross_family(capsys):
    """A v2p and a crowe_x config share family FREEFORM but not generator identity."""
    code, payload = _run_json(capsys, [str(V2P_CMA), "--ab", str(CROWE_X_CMA)])
    assert code == 0
    report = _report(payload, "fav010_v2p_cma_s99")
    ab = report["ab"]
    assert ab["pair_kind"] == "cross_family_benchmark"
    assert ab["identity"]["self"]["generator"]["rows_type"] == "sculpted_rosse_dir_v2p"
    assert ab["identity"]["other"]["generator"]["rows_type"] == "osse_rollback"
    warning = next(f for f in _warnings(report) if f["code"] == "ab_cross_family")
    assert "generator" in warning["message"]
    assert "rows_type" in warning["message"]


def test_driver_mismatch_warns_and_names_the_field(capsys, tmp_path):
    """A different brief driver is a physical mismatch; the warning must name the field."""
    a = _write_config(
        tmp_path / "a.yaml", name="driver_a",
        brief={"name": "driver_brief",
               "driver": {"exit_radius_mm": 17.78, "exit_angle_deg": 15.5}})
    b = _write_config(
        tmp_path / "b.yaml", name="driver_b",
        brief={"name": "driver_brief",
               "driver": {"exit_radius_mm": 12.7, "exit_angle_deg": 8.0}})
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = _report(payload, "driver_b")
    assert report["ab"]["pair_kind"] == "cross_brief_diagnostic"
    warning = next(f for f in _warnings(report) if f["code"] == "ab_cross_brief")
    assert "source.driver.exit_radius_mm" in warning["message"]
    assert "source.driver.exit_angle_deg" in warning["message"]
    assert "12.7" in warning["message"] and "17.78" in warning["message"]


# ------------------------------------------------------------------ budget / seed axes

def test_unequal_budgets_are_unmatched(capsys, tmp_path):
    a = _write_config(tmp_path / "a.yaml", name="budget_a", budget=40)
    b = _write_config(tmp_path / "b.yaml", name="budget_b", budget=41)
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = _report(payload, "budget_b")
    assert report["ab"]["pair_kind"] == "unmatched"
    warning = next(f for f in _warnings(report) if f["code"] == "ab_unmatched")
    assert "budget.budget" in warning["message"]


def test_same_config_different_cma_seed_is_seed_variance(capsys, tmp_path):
    a = _write_config(tmp_path / "a.yaml", name="seed_a", seed=1234)
    b = _write_config(tmp_path / "b.yaml", name="seed_b", seed=1235)
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = _report(payload, "seed_b")
    assert report["ab"]["pair_kind"] == "seed_variance_replication"
    warning = next(f for f in _warnings(report) if f["code"] == "ab_seed_variance")
    assert "search.seed 1235 != 1234" in warning["message"]


# ------------------------------------------------------------------ job kind

def test_searchable_config_is_optimization(capsys, tmp_path):
    cfg = _write_config(tmp_path / "search.yaml", name="searchable", budget=40)
    code, payload = _run_json(capsys, [str(cfg)])
    assert code == 0
    report = _report(payload, "searchable")
    assert report["job_kind"] == "optimization"
    assert len(report["free_search_keys"]) == 3
    assert "seed_baseline" not in [f["code"] for f in report["findings"]]


def test_all_pinned_config_is_seed_baseline_with_info(capsys, tmp_path):
    cfg = _write_config(tmp_path / "pinned.yaml", name="pinned", pinned=True, budget=1)
    code, payload = _run_json(capsys, [str(cfg)])
    assert code == 0
    report = _report(payload, "pinned")
    assert report["job_kind"] == "seed_baseline"
    assert report["free_search_keys"] == []
    info = next(f for f in report["findings"] if f["code"] == "seed_baseline")
    assert info["severity"] == "INFO"
    assert f"hornlab-search run --config {cfg} --mode screen" in info["message"]
    assert "REFUSES" in info["message"]
    assert "zero dimensions" in info["message"]
    assert not [f for f in payload["hards"] if f["code"] == "single_design_search_budget"]


def test_zero_dimension_config_with_budget_two_is_hard(capsys, tmp_path):
    cfg = _write_config(tmp_path / "pinned_b2.yaml", name="pinned_b2", pinned=True, budget=2)
    code, payload = _run_json(capsys, [str(cfg)])
    assert code == 1
    report = _report(payload, "pinned_b2")
    assert report["job_kind"] == "seed_baseline"
    hard = next(f for f in payload["hards"] if f["code"] == "single_design_search_budget")
    assert "search.budget 2" in hard["message"]


def test_links_away_dimension_is_seed_baseline(capsys, tmp_path):
    """The only searched bound is linked to a pinned parent: free dimensions come from the
    links-aware ``cma.free_search_keys``, not from the raw searched-bound count."""
    cfg = _write_config(tmp_path / "linked.yaml", name="linked", links=True, budget=1)
    code, payload = _run_json(capsys, [str(cfg)])
    assert code == 0
    report = _report(payload, "linked")
    assert report["job_kind"] == "seed_baseline"
    assert report["free_search_keys"] == []
    assert report["searched_keys"] == ["a_deg"]
    assert "single_design_search_budget" not in [f["code"] for f in payload["hards"]]


# ------------------------------------------------------------------ identity regressions (audit)

@pytest.mark.parametrize(
    "old,new,label",
    [
        ("span: quarter", "span: half", "span"),
        ("n_phi: 25", "n_phi: 49", "n_phi"),
        ("n_s: 40", "n_s: 48", "n_s"),
        ("wall_thickness_mm: 3.0", "wall_thickness_mm: 5.0", "wall_thickness_mm"),
    ],
)
def test_generator_block_edit_is_not_matched(capsys, tmp_path, old, new, label):
    """A generator block edit changes the seed design even when the family digest is null."""
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace

    base = _write_crowe_x_variant(tmp_path, "crowe_x_base.yaml")
    variant = _write_crowe_x_variant(tmp_path, f"crowe_x_{label}.yaml", old=old, new=new)
    base_hash = DesignSpace.from_config(load_config(str(base))).seed.hash()
    variant_hash = DesignSpace.from_config(load_config(str(variant))).seed.hash()
    assert variant_hash != base_hash

    code, payload = _run_json(capsys, [str(variant), "--ab", str(base)])
    assert code == 0
    report = payload["configs"][0]
    assert report["ab"]["pair_kind"] != "matched_ab"
    assert report["ab"]["identity"]["self"]["seed_design_hash"] == variant_hash
    assert report["ab"]["identity"]["other"]["seed_design_hash"] == base_hash
    assert "generator.block_hash" in report["ab"]["unmatched"]
    warns = _warnings(report)
    assert warns
    assert any("generator.block_hash" in w["message"] for w in warns)


def test_no_brief_target_change_is_not_matched(capsys, tmp_path):
    """With no brief, the config's own target/weights are the scoring identity."""
    a = _write_config(tmp_path / "target_a.yaml", name="target_a")
    b = _mutate(a, tmp_path / "target_b.yaml",
                "coverage_h_deg: 75.0", "coverage_h_deg: 80.0")
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = payload["configs"][0]
    assert report["ab"]["pair_kind"] == "unmatched"
    assert "target.coverage_h_deg" in report["ab"]["unmatched"]
    warning = next(f for f in _warnings(report) if f["code"] == "ab_unmatched")
    assert "target.coverage_h_deg" in warning["message"]


def test_sigma0_change_is_not_matched(capsys, tmp_path):
    a = _write_config(tmp_path / "sigma_a.yaml", name="sigma_a")
    b = _write_config(tmp_path / "sigma_b.yaml", name="sigma_b", sigma0="0.5")
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = payload["configs"][0]
    assert report["ab"]["pair_kind"] == "unmatched"
    assert "optimizer.sigma0" in report["ab"]["unmatched"]
    assert any("optimizer.sigma0" in f["message"] for f in _warnings(report))


def test_popsize_change_is_not_matched(capsys, tmp_path):
    a = _write_config(tmp_path / "popsize_a.yaml", name="popsize_a")
    b = _write_config(tmp_path / "popsize_b.yaml", name="popsize_b", popsize="20")
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = payload["configs"][0]
    assert report["ab"]["pair_kind"] == "unmatched"
    assert "optimizer.popsize" in report["ab"]["unmatched"]
    assert any("optimizer.popsize" in f["message"] for f in _warnings(report))


def test_fitness_change_is_not_matched(capsys, tmp_path):
    a = _write_config(tmp_path / "fitness_a.yaml", name="fitness_a")
    b = _write_config(tmp_path / "fitness_b.yaml", name="fitness_b",
                      fitness="home_w1_v1")
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = payload["configs"][0]
    assert report["ab"]["pair_kind"] == "unmatched"
    assert "optimizer.fitness" in report["ab"]["unmatched"]
    assert any("optimizer.fitness" in f["message"] for f in _warnings(report))


def test_bounds_only_change_is_still_matched(capsys, tmp_path):
    """The added identity must not turn a pure bounds treatment into an unmatched pair."""
    a = _write_config(tmp_path / "bounds_a.yaml", name="bounds_a")
    b = _mutate(a, tmp_path / "bounds_b.yaml",
                "a_deg: {lo: 10.0, hi: 50.0, search: true}",
                "a_deg: {lo: 15.0, hi: 50.0, search: true}")
    code, payload = _run_json(capsys, [str(b), "--ab", str(a)])
    assert code == 0
    report = payload["configs"][0]
    assert report["ab"]["pair_kind"] == "matched_ab"
    assert report["ab"]["changed_keys"] == ["a_deg"]
    assert _warnings(report) == []


# ------------------------------------------------------------------ batch behavior / globs

def test_mixed_batch_reports_every_artifact_and_exits_2(capsys, tmp_path):
    directory = tmp_path / "cfgs"
    directory.mkdir()
    _write_config(directory / "a_valid.yaml", name="mixed_a", budget=40)
    _write_config(directory / "b_valid.yaml", name="mixed_b", budget=40)
    missing = directory / "missing.yaml"
    pattern = str(directory / "*.yaml")

    code, payload = _run_json(capsys, [pattern, str(missing)])
    assert code == 2
    assert [a["status"] for a in payload["artifacts"]] == ["ok", "ok", "failed"]
    assert [Path(a["path"]).name for a in payload["artifacts"]] == [
        "a_valid.yaml", "b_valid.yaml", "missing.yaml"]
    assert {r["name"] for r in payload["configs"]} == {"mixed_a", "mixed_b"}
    assert len(payload["load_failures"]) == 1
    assert payload["load_failures"][0]["path"] == str(missing)
    assert payload["load_failures"][0]["error"]
    assert payload["exit_code"] == 2

    # The markdown report names the failure (path + error) and still shows the valid configs.
    capsys.readouterr()
    code = preflight.main([pattern, str(missing)])
    out = capsys.readouterr().out
    assert code == 2
    assert "### load failures" in out
    assert str(missing) in out
    assert "mixed_a" in out and "mixed_b" in out
    assert "Result: exit 2" in out


def test_literal_path_wins_over_glob_expansion(capsys, tmp_path):
    """An existing literal path is never expanded, so argument order is preserved exactly."""
    a = _write_config(tmp_path / "z_last.yaml", name="literal_first", budget=40)
    b = _write_config(tmp_path / "a_first.yaml", name="literal_second", budget=40)
    code, payload = _run_json(capsys, [str(a), str(b)])
    assert code == 0
    assert [Path(x["path"]).name for x in payload["artifacts"]] == [
        "z_last.yaml", "a_first.yaml"]
    assert [r["name"] for r in payload["configs"]] == [
        "literal_first", "literal_second"]


def test_load_failure_does_not_hide_hard_findings(capsys, tmp_path):
    """Exit 2 must not mask a HARD finding: both the failure and the hard code are reported."""
    fatal = _write_config(tmp_path / "pinned_b2.yaml", name="pinned_b2", pinned=True, budget=2)
    missing = tmp_path / "absent.yaml"
    code, payload = _run_json(capsys, [str(fatal), str(missing)])
    assert code == 2
    assert [f["code"] for f in payload["hards"]] == ["single_design_search_budget"]
    assert len(payload["load_failures"]) == 1


def test_malformed_yaml_is_a_load_failure_not_a_crash(capsys, tmp_path):
    """A YAMLError must be recorded per artifact (exit 2), never crash the batch."""
    valid = _write_config(tmp_path / "valid.yaml", name="valid_yaml")
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: [unclosed\nfamily: OSSE\n", encoding="utf-8")

    code, payload = _run_json(capsys, [str(valid), str(bad)])
    assert code == 2
    assert [a["status"] for a in payload["artifacts"]] == ["ok", "failed"]
    assert payload["load_failures"][0]["path"] == str(bad)
    assert payload["load_failures"][0]["error"]
    assert [r["name"] for r in payload["configs"]] == ["valid_yaml"]

    capsys.readouterr()
    code = preflight.main([str(valid), str(bad)])
    out = capsys.readouterr().out
    assert code == 2
    assert "### load failures" in out
    assert str(bad) in out
    assert "valid_yaml" in out

    # The --ab load path catches the same YAMLError instead of crashing.
    capsys.readouterr()
    code = preflight.main([str(valid), "--ab", str(bad), "--json"])
    out = capsys.readouterr().out
    assert code == 2
    payload = json.loads(out)
    assert [a["status"] for a in payload["artifacts"]] == ["ok", "failed"]
    assert [r["name"] for r in payload["configs"]] == ["valid_yaml"]


def test_report_writer_survives_an_unencodable_console():
    """A YAML error quoting a BOM/non-cp1252 line must not crash the reporter itself."""
    class _StrictStream:
        encoding = "cp1252"

        def __init__(self):
            self.writes = []

        def write(self, text):
            text.encode("cp1252")          # the Windows console codec
            self.writes.append(text)

        def flush(self):
            pass

    stream = _StrictStream()
    preflight._write_stream(stream, "bad \ufeff line\n")
    assert stream.writes == ["bad \\ufeff line\n"]


def test_file_brief_branch_is_readable(tmp_path):
    """A ``brief_file:`` brief must actually be parsed (the directivity guard depends on it).

    Regression: ``_load_brief_raw`` called ``yaml.safe_load`` without importing ``yaml``; the
    NameError was swallowed and the file branch silently disabled the directivity check.
    """
    from types import SimpleNamespace

    brief = tmp_path / "brief.yaml"
    brief.write_text("name: directivity_probe\ndirectivity: cd\n", encoding="utf-8")
    cfg = SimpleNamespace(raw={"brief_file": "brief.yaml"})
    loaded = preflight._load_brief_raw(cfg, str(tmp_path / "config.yaml"))
    assert isinstance(loaded, dict)
    assert loaded["name"] == "directivity_probe"
    assert loaded["directivity"] == "cd"
