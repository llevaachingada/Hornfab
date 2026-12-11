"""Opt-in W1 (HOME_POLICY_V1) CMA-ME descriptor identity (``cma-me-archive-v4-w1``).

Offline, no GPU, no mesher, no solver. These tests pin:

* the archive ranges are the inclusive H 75-85 / V 45-55 deg windows and a 10x10 grid is a
  1-degree cell map (exact-bound and interior-boundary bin assignments);
* a complete row is admitted only when BOTH HOME_POLICY_V1 planes are ``valid`` and both means are
  inside the window; out-of-window / censored / missing / unsupported / failed rows get no
  coordinate, are excluded from both archives and are labelled;
* the legacy descriptor pair keeps ``cma-me-archive-v3`` and its 0-180 deg ranges unchanged;
* the W1 identity has its own resume marker: a legacy run cannot be resumed as W1 (or vice versa),
  mixed descriptor pairs are refused, and a strict-QD checkpoint records the W1 protocol;
* the deterministic equal-objective tie rule (ascending design hash) is order independent within a
  told batch; ribs' strict cross-batch improvement rule is preserved;
* an uninterrupted run and a stop/resume run rebuild the same archive, including an archived row
  read back from a real ``response.npz``.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from conftest import EXAMPLES, requires_local_path
from hornlab_search.config import ConfigError, load_config
from hornlab_search.metrics import home_measurement as hm
from hornlab_search.search import cma_me as qd_mod
from hornlab_search.search.evaluate import (append_ndjson, evaluation_to_row, read_ndjson,
                                            row_to_evaluation)
from hornlab_search.solve import cache as solve_cache
from hornlab_search.types import Evaluation, MetricSet, Response, SolveOutcome
from test_search_cma_me import knob_eval, qd_block, run_json, run_qd, two_knob_cfg

W1_NAMES = qd_mod.W1_DESCRIPTOR_PAIR
LEGACY_NAMES = ("mean_bw_h_deg", "mean_bw_v_deg")
THRESHOLD_DB = 20.0 * np.log10(0.5)     # exact half-pressure (-6.0206 dB), as metrics/polar.py


def w1_qd_block(**kw) -> dict:
    block = {"descriptor_h": "w1_h_mean_deg", "descriptor_v": "w1_v_mean_deg",
             "bins_h": 10, "bins_v": 10}
    block.update(kw)
    return block


def linear_cut(width_deg: float, angles: np.ndarray) -> np.ndarray:
    """A symmetric cut whose exact -6.0206 dB crossings are at +/- width_deg/2.

    The level is linear in |angle|, so the kernel's linear-in-dB crossing interpolation lands
    exactly on the requested width (no Gaussian sampling error). The measured W1 mean of a
    constant-width family is therefore exactly ``width_deg``.
    """
    half = 0.5 * float(width_deg)
    return THRESHOLD_DB * np.abs(angles) / half


def response_with_widths(h_width_deg, v_width_deg, *, freqs=None, angles=None,
                         flat_h=False, flat_v=False) -> Response:
    angles = np.arange(-90.0, 90.1, 1.0) if angles is None else np.asarray(angles, dtype=float)
    freqs = np.geomspace(500.0, 10000.0, 12) if freqs is None else np.asarray(freqs, dtype=float)
    h_cut = np.zeros_like(angles) if flat_h else linear_cut(h_width_deg, angles)
    v_cut = np.zeros_like(angles) if flat_v else linear_cut(v_width_deg, angles)
    return Response(
        freqs_hz=freqs.copy(), h_angles_deg=angles.copy(), v_angles_deg=angles.copy(),
        spl_h_db=np.tile(h_cut, (freqs.size, 1)),
        spl_v_db=np.tile(v_cut, (freqs.size, 1)),
        balloon_dirs=None, spl_balloon_db=None, z_throat=None, backend="test", meta={})


def lite_eval(resp: Response | None, *, design_hash: str = "aaaaaaaaaaaa", error: str = "",
              objective: float = 1.0) -> Evaluation:
    """A minimal complete Evaluation; W1 descriptors read the raw Response, not MetricSet."""
    metrics = None
    if resp is not None:
        n = int(np.asarray(resp.freqs_hz).size)
        metrics = MetricSet(
            freqs_hz=np.asarray(resp.freqs_hz, dtype=float).copy(),
            bw_h_deg=np.zeros(n), bw_v_deg=np.zeros(n), di_db=np.zeros(n),
            di_source="cuts_estimate", ripple_h_db=np.zeros(n), ripple_v_db=np.zeros(n),
            on_axis_db=np.zeros(n), z_throat_real=None, scalars={})
    return Evaluation(
        design_hash=design_hash, design=None, mesh_hash="fake-mesh", solve_hash="fake-solve",
        objective=float(objective), terms={"total": float(objective)}, metrics=metrics,
        mesh=None,
        outcome=SolveOutcome(resp is not None, resp, 0.0, None, "" if not error else error),
        cached=False, error=error)


def w1_knob_eval(cfg, log=None, *, h_width_fn=None):
    """Caching stand-in for ``evaluate`` over the two smoke knobs, with a raw-response width map.

    Normalized knob u1 in [0, 1] maps to the H mean 75 + 10*u1 deg (the inclusive archive window
    edges are exactly u=0 and u=1); u2 maps to the V mean 45 + 10*u2 deg. J is a smooth bowl. Every
    new evaluation writes its real ndjson row AND its raw ``response.npz``, so the resume tests
    exercise the same design-dir artifact production writes.
    """
    freqs = np.linspace(float(cfg.target_raw["band_lo_hz"]), float(cfg.target_raw["band_hi_hz"]), 9)

    def fake(design, space, cfg_, mode, run_dir, store, backend, *, ctx=None, **kw):
        key = f"{design.hash()}-fake-mesh-fake-solve"
        if ctx is not None and key in ctx.known:
            return dataclasses.replace(ctx.known[key], design=design)
        p = design.params
        u1 = (float(p["a_deg"]) - 5.0) / 50.0
        u2 = (float(p["aspect_ratio"]) - 1.0) / 1.0
        h_width = 75.0 + 10.0 * u1 if h_width_fn is None else float(h_width_fn(u1, u2))
        v_width = 45.0 + 10.0 * u2
        resp = response_with_widths(h_width, v_width)
        n = freqs.size
        metrics = MetricSet(
            freqs_hz=freqs.copy(), bw_h_deg=np.full(n, h_width), bw_v_deg=np.full(n, v_width),
            di_db=np.zeros(n), di_source="cuts_estimate", ripple_h_db=np.zeros(n),
            ripple_v_db=np.zeros(n), on_axis_db=np.zeros(n), z_throat_real=None, scalars={})
        j = float((u1 - 0.62) ** 2 + (u2 - 0.37) ** 2)
        ev = Evaluation(design_hash=design.hash(), design=design, mesh_hash="fake-mesh",
                        solve_hash="fake-solve", objective=j, terms={"total": j}, metrics=metrics,
                        mesh=None, outcome=SolveOutcome(True, resp, 0.0, None, ""), cached=False,
                        error="")
        if log is not None:
            log.append(design.hash())
        if ctx is not None and run_dir is not None:
            row = evaluation_to_row(ev, mode, ctx.n_rows,
                                    {"mesh": 0.0, "solve": 0.0, "total": 0.0})
            append_ndjson(Path(run_dir) / "search.ndjson", row)
            ctx.n_rows += 1
            ctx.known[key] = row_to_evaluation(row)
            design_dir = Path(run_dir) / "designs" / design.hash()
            design_dir.mkdir(parents=True, exist_ok=True)
            solve_cache.save_response(design_dir / "response.npz", resp)
        return ev

    return fake


def config_path(tmp_path, qd, name: str):
    raw = yaml.safe_load((EXAMPLES / "search_smoke.yaml").read_text(encoding="utf-8"))
    raw["search"] = {**raw["search"], "algorithm": "cma_me", "qd": qd}
    path = tmp_path / name
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return path


def test_legacy_identity_stays_v3_without_any_w1_fields(smoke_cfg, tmp_path, monkeypatch):
    """The existing ``search.qd`` behaviour is untouched: protocol, descriptors and ranges."""
    pytest.importorskip("ribs", reason="ribs not installed")
    cfg = two_knob_cfg(smoke_cfg, qd=qd_block(bins_h=5, bins_v=4))
    monkeypatch.setattr(qd_mod, "evaluate", knob_eval(cfg))
    rd = tmp_path / "legacy"
    run_qd(cfg, rd, 12)
    qd = run_json(rd)["qd"]
    assert qd["protocol"] == "cma-me-archive-v3"
    assert qd["descriptors"] == {"h": "mean_bw_h_deg", "v": "mean_bw_v_deg"}
    assert qd["ranges"] == {"h": [0.0, 180.0], "v": [0.0, 180.0]}
    assert "descriptor_admission" not in qd
    assert "HOME_POLICY" not in qd["descriptor_h_meaning"]
    arc = json.loads((rd / "archive.json").read_text(encoding="utf-8"))
    assert set(arc) == {"algorithm", "descriptors", "bins", "ranges", "cells", "stats"}
    assert arc["ranges"] == {"h": [0.0, 180.0], "v": [0.0, 180.0]}
    heat = json.loads((rd / "archive_heatmap.json").read_text(encoding="utf-8"))
    assert set(heat) == {"bins", "ranges", "descriptors", "cells"}


def test_w1_descriptor_pair_selects_v4_with_exact_home_ranges():
    protocol, ranges, is_w1 = qd_mod.qd_archive_identity(W1_NAMES)
    assert protocol == qd_mod.QD_PROTOCOL_W1 == "cma-me-archive-v4-w1"
    assert is_w1 is True
    assert tuple(tuple(float(v) for v in r) for r in ranges) == ((75.0, 85.0), (45.0, 55.0))
    # The archive windows and the measurement policy must not drift apart silently.
    assert qd_mod.W1_H_RANGE_DEG == (hm.HOME_POLICY_V1.h.angle_lo_deg,
                                     hm.HOME_POLICY_V1.h.angle_hi_deg)
    assert qd_mod.W1_V_RANGE_DEG == (hm.HOME_POLICY_V1.v.angle_lo_deg,
                                     hm.HOME_POLICY_V1.v.angle_hi_deg)

    legacy_protocol, legacy_ranges, legacy_is_w1 = qd_mod.qd_archive_identity(LEGACY_NAMES)
    assert legacy_protocol == qd_mod.QD_PROTOCOL == "cma-me-archive-v3"
    assert legacy_is_w1 is False
    assert tuple(tuple(float(v) for v in r) for r in legacy_ranges) == ((0.0, 180.0), (0.0, 180.0))

    # The legacy name pair is still accepted in either H/V assignment (byte-compatible).
    assert qd_mod.qd_archive_identity(("mean_bw_v_deg", "mean_bw_h_deg"))[0] == qd_mod.QD_PROTOCOL
    with pytest.raises(ConfigError, match="mixes or mis-orders"):
        qd_mod.qd_archive_identity(("mean_bw_h_deg", "w1_v_mean_deg"))
    with pytest.raises(ConfigError, match="mixes or mis-orders"):
        qd_mod.qd_archive_identity(("w1_v_mean_deg", "w1_h_mean_deg"))


def test_w1_admission_boundaries_are_inclusive_and_out_of_window_has_no_coordinate():
    names = W1_NAMES
    admitted = [(75.0, 45.0), (85.0, 55.0), (75.0, 55.0), (85.0, 45.0)]
    for h, v in admitted:
        adm = qd_mod.descriptor_admission(lite_eval(response_with_widths(h, v)), None, names)
        assert adm.status == qd_mod.W1_STATUS_IN_WINDOW, (h, v, adm)
        assert adm.values == pytest.approx((h, v), abs=1e-9)
        assert qd_mod.descriptor_values(lite_eval(response_with_widths(h, v)), None, names) \
            == pytest.approx((h, v), abs=1e-9)

    rejected = [(74.5, 50.0), (85.5, 50.0), (80.0, 44.5), (80.0, 55.5)]
    for h, v in rejected:
        ev = lite_eval(response_with_widths(h, v))
        adm = qd_mod.descriptor_admission(ev, None, names)
        assert adm.status == qd_mod.W1_STATUS_OUT_OF_WINDOW, (h, v, adm)
        assert adm.values is None                  # never a clipped/invented cell coordinate
        assert adm.h_deg == pytest.approx(h, abs=1e-9)
        assert adm.v_deg == pytest.approx(v, abs=1e-9)
        assert qd_mod.descriptor_values(ev, None, names) is None


def test_w1_missing_censored_unsupported_failed_and_not_complete_are_labelled():
    names = W1_NAMES
    missing = qd_mod.descriptor_admission(lite_eval(None), None, names)
    assert missing.status == qd_mod.W1_STATUS_MISSING_RESPONSE and missing.values is None

    censored = qd_mod.descriptor_admission(
        lite_eval(response_with_widths(80.0, 50.0, flat_h=True)), None, names)
    assert censored.status == "censored" and censored.values is None

    unsupported = qd_mod.descriptor_admission(
        lite_eval(response_with_widths(80.0, 50.0, freqs=np.array([500.0, 656.0]))),
        None, names)
    assert unsupported.status == "unsupported" and unsupported.values is None

    failed = lite_eval(response_with_widths(80.0, 50.0))
    failed.outcome.response.spl_h_db[:, 90] = -120.0        # 0 deg sample: sentinel floor
    failed.outcome.response.spl_v_db[:, 90] = -120.0
    assert qd_mod.descriptor_admission(failed, None, names).status == "failed"

    not_complete = qd_mod.descriptor_admission(
        lite_eval(response_with_widths(80.0, 50.0), error="solve_failed: synthetic"),
        None, names, complete=False)
    assert not_complete.status == qd_mod.W1_STATUS_NOT_COMPLETE and not_complete.values is None

    # A lite resumed row (no Response) reads the raw designs/<hash>/response.npz artifact.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        rd = Path(tmp)
        design_dir = rd / "designs" / "aaaaaaaaaaaa"
        design_dir.mkdir(parents=True)
        solve_cache.save_response(design_dir / "response.npz", response_with_widths(80.0, 50.0))
        resumed = qd_mod.descriptor_admission(lite_eval(None), None, names, run_dir=rd)
        assert resumed.status == qd_mod.W1_STATUS_IN_WINDOW
        assert resumed.values == pytest.approx((80.0, 50.0), abs=1e-9)
        assert resumed.source == "designs_response"


def test_w1_archive_bins_exact_boundaries_and_rejects_out_of_window_rows():
    pytest.importorskip("ribs", reason="ribs not installed")
    ranges = qd_mod.W1_DESCRIPTOR_RANGES_DEG
    arc = qd_mod.make_qd_archive(soft=False, solution_dim=2, bins=(10, 10), seed=7,
                                 ranges=ranges, design_hash_tiebreak=True)
    measures = np.asarray([[75.0, 45.0], [85.0, 55.0], [76.0, 46.0], [75.0, 55.0],
                           [70.0, 50.0]], dtype=float)
    objectives = np.asarray([1.0, 2.0, 3.0, 4.0, 99.0], dtype=float)
    hashes = np.asarray([0xA, 0xB, 0xC, 0xD, 0xE], dtype=np.int64)
    eligible = np.asarray([True, True, True, True, False])
    info = arc.add(solution=np.zeros((5, 2)), objective=objectives, measures=measures,
                   eligible=eligible, design_hash=hashes)
    assert list(np.asarray(info["status"])) == [2, 2, 2, 2, 0]

    data = arc.data()
    grid = [tuple(int(v) for v in row) for row in arc.int_to_grid_index(data["index"])]
    bins = {int(h): cell for h, cell in zip(np.asarray(data["design_hash"]), grid)}
    assert bins == {0xA: (0, 0), 0xB: (9, 9), 0xC: (1, 1), 0xD: (0, 9)}
    assert 0xE not in bins, "an out-of-window row must never become a cell elite"

    legacy = qd_mod.make_qd_archive(soft=False, solution_dim=2, bins=(8, 8), seed=7)
    assert [list(map(float, r)) for r in legacy.boundaries] == \
        [[0.0, 22.5, 45.0, 67.5, 90.0, 112.5, 135.0, 157.5, 180.0]] * 2
    assert "design_hash" not in legacy.data()


def test_w1_equal_objective_tie_is_design_hash_order_independent_within_a_batch():
    pytest.importorskip("ribs", reason="ribs not installed")
    hashes = np.asarray([0xBBBB, 0xAAAA], dtype=np.int64)
    sol = np.asarray([[1.0, 0.0], [0.0, 1.0]])
    meas = np.asarray([[80.0, 50.0], [80.1, 50.1]])       # same cell at 10x10
    for order in ([0, 1], [1, 0]):
        arc = qd_mod.make_qd_archive(soft=False, solution_dim=2, bins=(10, 10), seed=7,
                                     ranges=qd_mod.W1_DESCRIPTOR_RANGES_DEG,
                                     design_hash_tiebreak=True)
        arc.add(solution=sol[order], objective=np.asarray([10.0, 10.0]),
                measures=meas[order], eligible=np.asarray([True, True]),
                design_hash=hashes[order])
        data = arc.data()
        assert int(np.asarray(data["design_hash"]).reshape(-1)[0]) == 0xAAAA
        assert np.asarray(data["solution"]).reshape(-1).tolist() == [0.0, 1.0]

    # A later strictly better objective still replaces the incumbent (ribs' strict rule).
    arc = qd_mod.make_qd_archive(soft=False, solution_dim=2, bins=(10, 10), seed=7,
                                 ranges=qd_mod.W1_DESCRIPTOR_RANGES_DEG,
                                 design_hash_tiebreak=True)
    arc.add(solution=sol[:1], objective=np.asarray([10.0]), measures=meas[:1],
            eligible=np.asarray([True]), design_hash=hashes[:1])
    arc.add(solution=sol[1:], objective=np.asarray([11.0]), measures=meas[1:],
            eligible=np.asarray([True]), design_hash=hashes[1:])
    data = arc.data()
    assert int(np.asarray(data["design_hash"]).reshape(-1)[0]) == 0xAAAA

    # Legacy identity: the old "first in the batch wins" tie rule is unchanged.
    legacy = qd_mod.make_qd_archive(soft=False, solution_dim=2, bins=(10, 10), seed=7)
    legacy.add(solution=sol, objective=np.asarray([10.0, 10.0]), measures=meas,
               eligible=np.asarray([True, True]))
    assert np.asarray(legacy.data()["solution"]).reshape(-1).tolist() == [1.0, 0.0]


def test_w1_run_records_v4_identity_and_in_window_archive(smoke_cfg, tmp_path, monkeypatch):
    pytest.importorskip("ribs", reason="ribs not installed")
    cfg = two_knob_cfg(smoke_cfg, qd=w1_qd_block())
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg))
    rd = tmp_path / "r"
    run_qd(cfg, rd, 24)

    rj = run_json(rd)
    qd = rj["qd"]
    assert qd["protocol"] == qd_mod.QD_PROTOCOL_W1 == "cma-me-archive-v4-w1"
    assert qd["descriptors"] == {"h": "w1_h_mean_deg", "v": "w1_v_mean_deg"}
    assert qd["ranges"] == {"h": [75.0, 85.0], "v": [45.0, 55.0]}
    assert qd["bins"] == [10, 10]
    assert "HOME_POLICY_V1" in qd["descriptor_h_meaning"]
    admission = qd["descriptor_admission"]
    assert admission["policy"] == qd_mod.W1_ADMISSION_POLICY
    assert admission["bounds"] == "inclusive"
    assert admission["cell_quality"] == "scalar_search_objective"
    assert admission["counts"]["in_window"] > 0
    # The legacy failure-exclusion / split-archive contract is unchanged.
    assert qd["failure_exclusion"]["policy"] == qd_mod.QD_FAILURE_EXCLUSION_POLICY
    assert qd["result_archive"]["role"] == "best_in_cell"

    arc = json.loads((rd / "archive.json").read_text(encoding="utf-8"))
    assert arc["ranges"] == {"h": [75.0, 85.0], "v": [45.0, 55.0]}
    assert arc["descriptor_admission"]["counts"] == admission["counts"]
    for cell in arc["cells"]:
        assert 75.0 <= cell["center"][0] <= 85.0
        assert 45.0 <= cell["center"][1] <= 55.0
    heat = json.loads((rd / "archive_heatmap.json").read_text(encoding="utf-8"))
    assert heat["ranges"] == {"h": [75.0, 85.0], "v": [45.0, 55.0]}
    assert set(heat) == {"bins", "ranges", "descriptors", "cells"}   # GUI schema unchanged


def test_w1_out_of_window_rows_never_invent_an_archive_cell(smoke_cfg, tmp_path, monkeypatch):
    pytest.importorskip("ribs", reason="ribs not installed")
    cfg = two_knob_cfg(smoke_cfg, qd=w1_qd_block())
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg, h_width_fn=lambda u1, u2: 70.0))
    rd = tmp_path / "r"
    # 30 is several complete emitter generations, so every non-cached row is told (counted).
    run_qd(cfg, rd, 30)

    arc = json.loads((rd / "archive.json").read_text(encoding="utf-8"))
    assert arc["cells"] == []
    assert arc["stats"]["occupied_bins"] == 0
    qd = run_json(rd)["qd"]
    assert qd["descriptor_admission"]["counts"] == {"out_of_window": rj_non_cached(rd)}
    excluded = qd["descriptor_admission"]["excluded"]
    assert excluded and all(row["status"] == "out_of_window" for row in excluded)
    assert all(row["h_deg"] == pytest.approx(70.0, abs=1e-9) for row in excluded)
    heat = json.loads((rd / "archive_heatmap.json").read_text(encoding="utf-8"))
    assert heat["cells"] == []


def rj_non_cached(run_dir) -> int:
    return int(run_json(run_dir)["stats"]["non_cached"])


def test_w1_replay_resume_rebuilds_the_same_archive(smoke_cfg, tmp_path, monkeypatch):
    pytest.importorskip("ribs", reason="ribs not installed")
    cfg = two_knob_cfg(smoke_cfg, qd=w1_qd_block())
    budget = 24

    seen_u: list[str] = []
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg, seen_u))
    run_qd(cfg, tmp_path / "u", budget)

    seen_1: list[str] = []
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg, seen_1))
    run_qd(cfg, tmp_path / "r", budget // 2)
    seen_2: list[str] = []
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg, seen_2))
    run_qd(cfg, None, budget // 2, resume=tmp_path / "r")
    assert not (set(seen_1) & set(seen_2)), "a finished evaluation was evaluated again"

    au = json.loads((tmp_path / "u" / "archive.json").read_text(encoding="utf-8"))
    ar = json.loads((tmp_path / "r" / "archive.json").read_text(encoding="utf-8"))
    assert ar["cells"] == au["cells"]
    assert ar["ranges"] == au["ranges"] and ar["bins"] == au["bins"]
    assert ar["stats"] == au["stats"]
    assert ar["descriptor_admission"] == au["descriptor_admission"]
    hu = json.loads((tmp_path / "u" / "archive_heatmap.json").read_text(encoding="utf-8"))
    hr = json.loads((tmp_path / "r" / "archive_heatmap.json").read_text(encoding="utf-8"))
    assert hu["cells"] == hr["cells"]
    assert run_json(tmp_path / "r")["qd"]["protocol"] == qd_mod.QD_PROTOCOL_W1

    rows = read_ndjson(tmp_path / "r" / "search.ndjson")
    assert len(rows) == budget and not any(row["cached"] for row in rows)
    # The resumed replay really read the raw design-dir responses, not the ndjson metrics.
    assert (tmp_path / "r" / "designs" / rows[0]["design_hash"] / "response.npz").is_file()


def test_w1_replay_without_a_raw_response_is_refused_not_silently_rebuilt(
        smoke_cfg, tmp_path, monkeypatch):
    pytest.importorskip("ribs", reason="ribs not installed")
    cfg = two_knob_cfg(smoke_cfg, qd=w1_qd_block())
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg))
    rd = tmp_path / "r"
    run_qd(cfg, rd, 12)
    rows = read_ndjson(rd / "search.ndjson")
    victim = next(row for row in rows[1:] if row.get("ok"))       # a non-seed complete row
    (rd / "designs" / victim["design_hash"] / "response.npz").unlink()
    before_archive = (rd / "archive.json").read_bytes()
    before_heat = (rd / "archive_heatmap.json").read_bytes()

    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg))
    run_qd(cfg, None, 6, resume=rd)
    rj = run_json(rd)
    assert rj["status"] == "aborted"
    assert rj["stop_reason"].startswith("w1_replay_missing_response")
    assert victim["design_hash"] in rj["stop_reason"]
    admission = rj["qd"]["descriptor_admission"]
    assert admission["counts"].get("missing_response", 0) >= 1
    # The last valid atlas is preserved byte-for-byte instead of a silent partial rebuild.
    assert rj["qd"]["archive_preserved"] is True
    assert (rd / "archive.json").read_bytes() == before_archive
    assert (rd / "archive_heatmap.json").read_bytes() == before_heat


def test_w1_protocol_identity_refusal_paths(tmp_path, monkeypatch):
    pytest.importorskip("ribs", reason="ribs not installed")
    w1_cfg = two_knob_cfg(load_config(config_path(tmp_path, w1_qd_block(), "w1.yaml")),
                          qd=w1_qd_block())
    legacy_qd = {"descriptor_h": "mean_bw_h_deg", "descriptor_v": "mean_bw_v_deg",
                 "bins_h": 6, "bins_v": 6}
    legacy_cfg = two_knob_cfg(load_config(config_path(tmp_path, legacy_qd, "legacy.yaml")),
                              qd=legacy_qd)

    def boom(*a, **k):  # pragma: no cover - every refusal must happen before an evaluation
        raise AssertionError("evaluate ran before the archive-identity refusal")

    monkeypatch.setattr(qd_mod, "evaluate", boom)
    legacy_rd = tmp_path / "legacy"
    legacy_rd.mkdir()
    (legacy_rd / "run.json").write_text(
        json.dumps({"qd": {"algorithm": "cma_me", "protocol": qd_mod.QD_PROTOCOL}}),
        encoding="utf-8")
    with pytest.raises(ConfigError, match="identity mismatch"):
        run_qd(w1_cfg, legacy_rd, 4)

    w1_rd = tmp_path / "w1"
    w1_rd.mkdir()
    (w1_rd / "run.json").write_text(
        json.dumps({"qd": {"algorithm": "cma_me", "protocol": qd_mod.QD_PROTOCOL_W1}}),
        encoding="utf-8")
    with pytest.raises(ConfigError, match="identity mismatch"):
        run_qd(legacy_cfg, w1_rd, 4)

    unknown = tmp_path / "unknown"
    unknown.mkdir()
    (unknown / "run.json").write_text(
        json.dumps({"qd": {"algorithm": "cma_me", "protocol": "cma-me-archive-v9"}}),
        encoding="utf-8")
    with pytest.raises(ConfigError, match="incompatible"):
        run_qd(w1_cfg, unknown, 4)


def test_w1_interrupted_config_snapshot_carries_the_identity(tmp_path):
    """A run stopped before ``finish`` has no qd block; its config snapshot is the identity."""
    rd = tmp_path / "interrupted"
    rd.mkdir()
    w1_snapshot = {"config": {"search": {"qd": {"descriptor_h": "w1_h_mean_deg",
                                                "descriptor_v": "w1_v_mean_deg"}}}}
    (rd / "run.json").write_text(json.dumps(w1_snapshot), encoding="utf-8")
    (rd / "search.ndjson").write_text("{}\n", encoding="utf-8")
    qd_mod._refuse_incompatible_resume(rd, qd_mod.QD_PROTOCOL_W1)       # same identity: allowed
    with pytest.raises(ConfigError, match="identity mismatch"):
        qd_mod._refuse_incompatible_resume(rd, qd_mod.QD_PROTOCOL)

    legacy_snapshot = {"config": {"search": {"qd": {"descriptor_h": "mean_bw_h_deg",
                                                   "descriptor_v": "mean_bw_v_deg"}}}}
    (rd / "run.json").write_text(json.dumps(legacy_snapshot), encoding="utf-8")
    qd_mod._refuse_incompatible_resume(rd, qd_mod.QD_PROTOCOL)          # legacy: allowed
    with pytest.raises(ConfigError, match="identity mismatch"):
        qd_mod._refuse_incompatible_resume(rd, qd_mod.QD_PROTOCOL_W1)

    # No identity at all + non-empty history: a W1 resume is refused, never guessed.
    (rd / "run.json").write_text(json.dumps({"config": {"name": "legacy-no-qd"}}),
                                 encoding="utf-8")
    with pytest.raises(ConfigError, match="cannot establish"):
        qd_mod._refuse_incompatible_resume(rd, qd_mod.QD_PROTOCOL_W1)

    # A malformed mixed pair in the config snapshot is refused for BOTH identities.
    mixed = {"config": {"search": {"qd": {"descriptor_h": "mean_bw_h_deg",
                                          "descriptor_v": "w1_v_mean_deg"}}}}
    (rd / "run.json").write_text(json.dumps(mixed), encoding="utf-8")
    for expected in (qd_mod.QD_PROTOCOL, qd_mod.QD_PROTOCOL_W1):
        with pytest.raises(ConfigError, match="incompatible"):
            qd_mod._refuse_incompatible_resume(rd, expected)


def test_mixed_descriptor_pairs_are_refused_by_the_config_loader(tmp_path):
    raw = yaml.safe_load((EXAMPLES / "search_smoke.yaml").read_text(encoding="utf-8"))
    raw["search"] = {**raw["search"], "algorithm": "cma_me"}
    for block in (
        {"descriptor_h": "mean_bw_h_deg", "descriptor_v": "w1_v_mean_deg",
         "bins_h": 10, "bins_v": 10},
        {"descriptor_h": "w1_h_mean_deg", "descriptor_v": "mean_bw_v_deg",
         "bins_h": 10, "bins_v": 10},
        {"descriptor_h": "w1_v_mean_deg", "descriptor_v": "w1_h_mean_deg",
         "bins_h": 10, "bins_v": 10},
    ):
        raw["search"]["qd"] = block
        path = tmp_path / "mixed.yaml"
        path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        with pytest.raises(ConfigError, match=r"search\.qd"):
            load_config(path)
    raw["search"]["qd"] = w1_qd_block()
    path = tmp_path / "w1.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    cfg = load_config(path)
    assert cfg.search.qd == w1_qd_block()


def test_w1_strict_checkpoint_records_the_v4_protocol(smoke_cfg, tmp_path, monkeypatch):
    pytest.importorskip("ribs", reason="ribs not installed")
    cfg = two_knob_cfg(smoke_cfg, qd=w1_qd_block())
    cfg = dataclasses.replace(cfg, search=dataclasses.replace(
        cfg.search, error_policy="retry_same_then_stop"))
    monkeypatch.setattr(qd_mod, "evaluate", w1_knob_eval(cfg))
    rd = tmp_path / "strict"
    run_qd(cfg, rd, 4)
    state = json.loads((rd / "qd" / "strict_state.json").read_text(encoding="utf-8"))
    assert state["protocol"] == qd_mod.QD_PROTOCOL_W1
    assert state["identity"]["protocol"] == qd_mod.QD_PROTOCOL_W1


_LOCAL_RUN = Path(__file__).resolve().parents[1] / "runs" / "20261211T022459Z-screen-c0ec91"
_LOCAL_ROW = "296434a0914f"


@requires_local_path("runs/20261211T022459Z-screen-c0ec91/designs/"
                     "296434a0914f/response.npz")
def test_w1_archived_response_row_admits_into_its_cell(smoke_cfg):
    pytest.importorskip("ribs", reason="ribs not installed")
    cfg = two_knob_cfg(smoke_cfg, qd=w1_qd_block())
    rows = read_ndjson(_LOCAL_RUN / "search.ndjson")
    row = next(r for r in rows if r.get("design_hash") == _LOCAL_ROW)
    ev = row_to_evaluation(row)                        # lite: no Response in memory
    adm = qd_mod.descriptor_admission(ev, cfg, W1_NAMES, run_dir=_LOCAL_RUN,
                                      complete=not ev.error)
    assert adm.status == qd_mod.W1_STATUS_IN_WINDOW
    assert adm.values == pytest.approx((77.62598077117644, 54.0074394488725), abs=1e-9)

    arc = qd_mod.make_qd_archive(soft=False, solution_dim=2, bins=(10, 10), seed=7,
                                 ranges=qd_mod.W1_DESCRIPTOR_RANGES_DEG,
                                 design_hash_tiebreak=True)
    arc.add(solution=np.zeros((1, 2)), objective=np.asarray([-float(row["objective"])]),
            measures=np.asarray([adm.values]), eligible=np.asarray([True]),
            design_hash=np.asarray([int(_LOCAL_ROW, 16)], dtype=np.int64))
    data = arc.data()
    assert int(np.asarray(data["design_hash"]).reshape(-1)[0]) == int(_LOCAL_ROW, 16)
    assert tuple(int(v) for v in arc.int_to_grid_index(data["index"])[0]) == (2, 9)
