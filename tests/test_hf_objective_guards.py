"""``tools/hf/objective_guards.py``: term shares, dominant terms, regression and drift.

Synthetic ``search.ndjson`` fixtures only.  The fixtures deliberately include one
dominated case (a term above 40 % of the fitness), one vacuous case (a generation with
no scorable row -- the HELIOS failure mode), one all-failed run, and a v11-J run whose
stored terms are weighted by its run config.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL = REPO_ROOT / "tools" / "hf" / "objective_guards.py"

_spec = importlib.util.spec_from_file_location("hf_objective_guards", TOOL)
og = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(og)

SINCE = "2026-12-09"


def _write_run(root: Path, run_id: str, *, started="2026-12-10T00:00:00Z",
               rows=(), config=None, objective_version=11, strict=None):
    run = root / run_id
    run.mkdir(parents=True)
    run_json = {"mode": "screen", "objective_version": objective_version,
                "config": dict(config or {})}
    if started is not None:
        run_json["started_utc"] = started
    if strict is not None:
        run_json["strict"] = strict
    (run / "run.json").write_text(json.dumps(run_json), encoding="utf-8")
    (run / "search.ndjson").write_text(
        "\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""), encoding="utf-8")
    return run


def _home_terms(*, worst, sym, load=0.0, miss=0.0, size=0.0, h_mean=78.0, v_mean=50.0,
                h_rms=None, v_rms=None, min_re=0.9):
    h_rms = worst if h_rms is None else h_rms
    v_rms = 0.0 if v_rms is None else v_rms
    return {
        "fitness_id": "home_w1_v1",
        "fit_A1": 0.5 * worst / 3.0 + 0.5 * sym / 3.0,
        "w1_worst_rms_deg": worst, "w1_sym_rms_deg": sym,
        "w1_h_rms_deg": h_rms, "w1_v_rms_deg": v_rms,
        "fit_load": load, "fit_angle_miss": miss, "fit_size": size,
        "w1_h_mean_deg": h_mean, "w1_v_mean_deg": v_mean,
        "fit_load_min_re_z": min_re,
    }


def _home_row(n, objective, **terms):
    return {"n": n, "ok": True, "objective": objective, "terms": _home_terms(**terms),
            "objective_version": 11}


def _failed_row(n):
    return {"n": n, "ok": False, "objective": None, "terms": {}, "objective_version": 11}


HOME_CONFIG = {"search": {"popsize": 2, "fitness": "home_w1_v1"}}


def _dominated_rows():
    # A1 worst/sym are 0.2/0.158 and a size term of 2.0: size dominates, so exactly one
    # term crosses 40 %.  (In a pure-A1 row BOTH split parts always exceed 40 %; that is
    # the honest reading of the brief and is covered by its own test below.)
    gen0 = _home_row(0, 2.3581, worst=1.2, sym=0.9487, size=2.0,
                     h_rms=1.2, v_rms=0.6)
    gen0_other = _home_row(1, 3.0, worst=1.2, sym=0.9487, size=2.6,
                           h_rms=1.2, v_rms=0.6)
    gen1 = _home_row(2, 2.9581, worst=1.2, sym=0.9487, size=2.5, load=0.3,
                     h_mean=80.0, v_mean=51.0, h_rms=1.2, v_rms=0.6, min_re=0.8)
    gen1_other = _home_row(3, 3.5, worst=1.2, sym=0.9487, size=3.0,
                           h_rms=1.2, v_rms=0.6)
    return [gen0, gen0_other, gen1, gen1_other]


def test_dominant_term_above_40_percent_is_flagged():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_run(root, "20261210T000000Z-screen-aaaaaa", rows=_dominated_rows(),
                   config=HOME_CONFIG)
        payload = og.analyse(root, og._parse_since(SINCE))
    run = payload["runs"][0]
    assert run["status"] == "ok"
    assert run["term_model"] == "home_w1_v1"
    assert run["generation_basis"] == "config.search.popsize"
    assert run["popsize"] == 2
    assert run["n_generations"] == 2
    assert run["n_populated_generations"] == 2
    assert "size" in run["dominant_terms"]
    gen0 = run["generations"][0]
    assert gen0["best_n"] == 0
    assert gen0["term_shares"]["size"] > 0.40
    assert gen0["term_shares"]["A1_worst"] < 0.40
    assert gen0["dominant_terms"] == ["size"]


def test_scored_regression_and_held_out_drift_between_first_and_last():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_run(root, "20261210T000000Z-screen-aaaaaa", rows=_dominated_rows(),
                   config=HOME_CONFIG)
        payload = og.analyse(root, og._parse_since(SINCE))
    run = payload["runs"][0]
    regressions = {entry["term"]: entry for entry in run["scored_regression"]}
    assert regressions["size"]["first"] == pytest.approx(2.0)
    assert regressions["size"]["last"] == pytest.approx(2.5)
    assert regressions["size"]["pct"] == pytest.approx(0.25)
    assert regressions["LOAD/3"]["first"] == pytest.approx(0.0)
    assert regressions["LOAD/3"]["pct"] is None
    assert regressions["LOAD/3"]["note"] == "rose from zero"
    # A1 components did not regress.
    assert "A1_worst" not in regressions
    drift = run["held_out_drift"]
    assert drift["w1_h_mean_deg"]["delta"] == pytest.approx(2.0)
    assert drift["w1_v_mean_deg"]["delta"] == pytest.approx(1.0)
    assert drift["w1_v_rms_deg"]["delta"] == pytest.approx(0.0)
    assert drift["fit_load_min_re_z"]["delta"] == pytest.approx(-0.1)
    assert drift["size"]["delta"] == pytest.approx(0.5)
    assert all(entry["status"] == "ok" for entry in drift.values())


def test_pure_a1_row_flags_both_split_parts():
    # With only A1 non-zero the split parts are 0.586 / 0.414 of the fitness: BOTH exceed
    # 40 %.  The guard reports both; it does not pretend one of them is a lone winner.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        row = _home_row(0, 0.5 * 6.0 / 3.0 + 0.5 * 4.2426 / 3.0,
                        worst=6.0, sym=4.2426)
        _write_run(root, "20261210T000000Z-screen-pureaa", rows=[row],
                   config={"search": {"popsize": 1, "fitness": "home_w1_v1"}})
        payload = og.analyse(root, og._parse_since(SINCE))
    gen = payload["runs"][0]["generations"][0]
    assert set(gen["dominant_terms"]) == {"A1_worst", "A1_sym"}
    assert gen["term_shares"]["A1_worst"] > gen["term_shares"]["A1_sym"] > 0.40


def test_vacuous_generation_is_skipped_explicitly_and_never_scored():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        rows = [_failed_row(0), _failed_row(1),
                _home_row(2, 0.5667, worst=2.0, sym=1.4),
                _home_row(3, 0.85, worst=3.0, sym=2.1)]
        _write_run(root, "20261210T010000Z-screen-bbbbbb", rows=rows, config=HOME_CONFIG)
        payload = og.analyse(root, og._parse_since(SINCE))
    run = payload["runs"][0]
    assert run["n_populated_generations"] == 1
    assert run["skipped_empty_generations"] == [
        {"generation": 0, "reason": "no scorable row (all refused/failed or non-finite "
                                    "objective)"}]
    assert run["status"] == "not_assessable"
    assert run["scored_regression"] == []
    assert all(entry["status"] == "not_assessable"
               for entry in run["held_out_drift"].values())
    # The one real generation still yields shares; the empty one yields none.
    assert run["generations"][0]["skipped_empty"] is True
    assert "term_shares" not in run["generations"][0]
    assert run["generations"][1]["shares_defined"] is True


def test_all_failed_run_does_not_pass_vacuously():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_run(root, "20261210T020000Z-screen-cccccc",
                   rows=[_failed_row(0), _failed_row(1), _failed_row(2), _failed_row(3)],
                   config=HOME_CONFIG)
        payload = og.analyse(root, og._parse_since(SINCE))
    run = payload["runs"][0]
    assert run["n_populated_generations"] == 0
    assert len(run["skipped_empty_generations"]) == 2
    assert run["status"] == "not_assessable"
    assert run["dominant"] == []
    assert run["dominant_terms"] == []


def _v11_config():
    return {
        "search": {"popsize": 1},
        "weights": {"cov_profile": 1.0, "rip": 0.5, "flat": 0.5, "load": 1.0,
                    "dislope": 0.0, "di_roughness": 0.0, "flat_cv": 0.5},
        "objective": {
            "constancy": {"weight": 1.0, "tolerance": 0.165},
            "cd": {"lw": {"weight": 1.5}, "di_std": {"weight": 0.75},
                   "nacc": {"weight": 0.75}, "offaxis": {"weight": 1.0}},
        },
    }


def _v11_row(n, constancy):
    terms = {"cov_profile": 0.05, "rip": 0.05, "flat": 0.2, "load": 0.0, "dislope": 0.0,
             "di_roughness": 0.0, "flat_cv": 0.2, "constancy": constancy,
             "cd_lw": 0.1, "cd_di_std": 0.1, "cd_nacc": 0.1, "offaxis_smooth": 0.1,
             "size_penalty": 0.0}
    total = (0.05 * 1.0 + 0.05 * 0.5 + 0.2 * 0.5 + 0.2 * 0.5
             + constancy * 1.0 + 0.1 * 1.5 + 0.1 * 0.75 + 0.1 * 0.75 + 0.1 * 1.0)
    terms["total"] = total
    return {"n": n, "ok": True, "objective": total, "terms": terms,
            "objective_version": 11}


def test_v11_stored_terms_are_weighted_from_the_run_config():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_run(root, "20261210T030000Z-screen-dddddd",
                   rows=[_v11_row(0, 4.0), _v11_row(1, 5.5)], config=_v11_config())
        payload = og.analyse(root, og._parse_since(SINCE))
    run = payload["runs"][0]
    assert run["term_model"] == "v11"
    gen0 = run["generations"][0]
    total0 = 4.675
    assert gen0["components"]["constancy"] == pytest.approx(4.0)
    assert gen0["components"]["cd_lw"] == pytest.approx(0.15)        # 0.1 * 1.5
    assert gen0["components"]["cd_di_std"] == pytest.approx(0.075)   # 0.1 * 0.75
    assert gen0["components"]["offaxis_smooth"] == pytest.approx(0.1)
    assert gen0["unexplained"] is None
    assert gen0["term_shares"]["constancy"] == pytest.approx(4.0 / total0)
    assert "constancy" in gen0["dominant_terms"]
    regressions = {entry["term"]: entry for entry in run["scored_regression"]}
    assert regressions["constancy"]["pct"] == pytest.approx((5.5 - 4.0) / 4.0)


def test_zero_fitness_has_no_shares_and_no_dominant_term():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        row = _home_row(0, 0.0, worst=0.0, sym=0.0, h_rms=0.0, v_rms=0.0)
        _write_run(root, "20261210T040000Z-screen-eeeeee", rows=[row],
                   config={"search": {"popsize": 1, "fitness": "home_w1_v1"}})
        payload = og.analyse(root, og._parse_since(SINCE))
    gen = payload["runs"][0]["generations"][0]
    assert gen["shares_defined"] is False
    assert gen["term_shares"] == {}
    assert gen["dominant_terms"] == []
    assert any("zero/negative" in warning for warning in gen["warnings"])


def test_since_filter_and_missing_timestamp_are_reported():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_run(root, "20261208T000000Z-screen-oldddd", started="2026-12-08T00:00:00Z",
                   rows=[_home_row(0, 0.5667, worst=2.0, sym=1.4)], config=HOME_CONFIG)
        _write_run(root, "20261210T000000Z-screen-newddd", rows=_dominated_rows(),
                   config=HOME_CONFIG)
        _write_run(root, "20261210T010000Z-screen-notime", started=None,
                   rows=[_home_row(0, 0.5667, worst=2.0, sym=1.4)], config=HOME_CONFIG)
        payload = og.analyse(root, og._parse_since(SINCE))
    assert [run["run_id"] for run in payload["runs"]] == ["20261210T000000Z-screen-newddd"]
    skipped = {entry["run_id"]: entry["reason"] for entry in payload["skipped"]}
    assert "before --since" in skipped["20261208T000000Z-screen-oldddd"]
    assert "no parseable" in skipped["20261210T010000Z-screen-notime"]


def test_unsupported_objective_version_is_typed_not_guessed():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        row = {"n": 0, "ok": True, "objective": 1.0, "terms": {"cov": 0.1},
               "objective_version": 10}
        _write_run(root, "20261210T050000Z-screen-ffffff", rows=[row, dict(row, n=1)],
                   config={"search": {"popsize": 1}}, objective_version=10)
        payload = og.analyse(root, og._parse_since(SINCE))
    run = payload["runs"][0]
    assert run["term_model"] == "unsupported"
    assert run["status"] == "not_assessable"
    assert "v10" in run["status_reason"] or "10" in run["status_reason"]
    assert run["dominant_terms"] == []


def test_popsize_falls_back_to_the_strict_last_generation_then_rows():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        strict = {"generation": 1,
                  "last_generation": {"generation": 0, "design_hashes": ["a", "b", "c"]}}
        rows = [_home_row(i, 0.5667 + i * 0.1, worst=2.0, sym=1.4) for i in range(6)]
        _write_run(root, "20261210T060000Z-screen-strict",
                   rows=rows, config={"search": {"fitness": "home_w1_v1"}},
                   strict=strict)
        _write_run(root, "20261210T070000Z-screen-rows",
                   rows=[_home_row(i, 0.5667 + i * 0.1, worst=2.0, sym=1.4) for i in range(6)],
                   config={"search": {"fitness": "home_w1_v1"}})
        payload = og.analyse(root, og._parse_since(SINCE))
    by_id = {run["run_id"]: run for run in payload["runs"]}
    strict_run = by_id["20261210T060000Z-screen-strict"]
    assert strict_run["generation_basis"] == "strict.last_generation.design_hashes"
    assert strict_run["popsize"] == 3
    assert strict_run["n_generations"] == 2
    row_run = by_id["20261210T070000Z-screen-rows"]
    assert row_run["generation_basis"] == "row"
    assert row_run["popsize"] == 1
    assert row_run["n_generations"] == 6
    assert any("every row is its own generation" in w for w in row_run["warnings"])


def test_generation_best_is_the_lowest_objective_not_the_last_row():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        rows = [_home_row(0, 0.5667, worst=2.0, sym=1.4),
                _home_row(1, 1.7, worst=5.0, sym=3.5)]
        _write_run(root, "20261210T080000Z-screen-gggggg", rows=rows,
                   config={"search": {"popsize": 2, "fitness": "home_w1_v1"}})
        payload = og.analyse(root, og._parse_since(SINCE))
    gen = payload["runs"][0]["generations"][0]
    assert gen["best_n"] == 0
    assert gen["best_fitness"] == pytest.approx(0.5667)


def test_cli_writes_json_and_markdown_and_does_not_touch_the_run():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "runs"
        root.mkdir()
        run_dir = _write_run(root, "20261210T000000Z-screen-aaaaaa",
                             rows=_dominated_rows(), config=HOME_CONFIG)
        before = sorted(p.name for p in run_dir.iterdir())
        out = Path(tmp) / "guards"
        rc = og.main(["--runs-root", str(root), "--since", SINCE, "--out", str(out)])
        assert rc == 0
        assert sorted(p.name for p in run_dir.iterdir()) == before
        payload = json.loads((out / "guards.json").read_text(encoding="utf-8"))
        assert payload["tool"] == "objective_guards"
        assert payload["rules"]["dominant_share"] == 0.40
        assert payload["rules"]["regression_fraction"] == 0.10
        assert payload["summary"]["n_runs"] == 1
        text = (out / "GUARDS.md").read_text(encoding="utf-8")
        assert "20261210T000000Z-screen-aaaaaa" in text
        assert "Offenders" in text
        assert all(ord(ch) < 128 for ch in text)


def test_parse_since_accepts_a_date_and_rejects_garbage():
    parsed = og._parse_since("2026-12-09")
    assert parsed.year == 2026 and parsed.month == 12 and parsed.day == 9
    assert parsed.hour == 0 and parsed.tzinfo is not None
    with pytest.raises(ValueError):
        og._parse_since("yesterday")
