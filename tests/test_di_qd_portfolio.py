"""Focused tests for the additive QD archive selection sidecar (CPU-only)."""
from __future__ import annotations

import copy
import gzip
import json
import math
import random
import zlib

import numpy as np
import pytest

from hornlab_search.design_intelligence import qd_acoustics as A
from hornlab_search.design_intelligence import qd_geometry as G
from hornlab_search.design_intelligence import qd_portfolio as P
from hornlab_search.design_intelligence import qd_selection as S


def _profile(profile="home_80x50"):
    return dict(P.PROFILES[profile])


def _metrics(h_mean=80.0, h_rms=2.0, v_mean=50.0, v_rms=2.0, *,
             loading=0.6, width=450.0, hf_status="ok", hf_h_mean=80.0, hf_v_mean=50.0,
             outside=-6.5):
    def plane(mean, rms, lo, hi):
        return {"status": A.STATUS_VALID, "mean_deg": mean, "rms_deg": rms,
                "window_miss_deg": max(0.0, lo - mean, mean - hi),
                "largest_abs_residual_deg": rms * 1.5, "largest_abs_residual_hz": 1000.0}
    hf_state = A.STATUS_VALID if hf_status == "ok" else A.STATUS_UNSUPPORTED
    return {
        "evidence_tier": "verified_16k" if hf_status == "ok" else "provisional_8k",
        "w1_h": plane(h_mean, h_rms, 75.0, 85.0),
        "w1_v": plane(v_mean, v_rms, 45.0, 55.0),
        "hf_8_127": {
            "h": {"status": hf_state, "min_deg": hf_h_mean - 3, "mean_deg": hf_h_mean,
                  "worst_window_excursion_deg": max(0.0, 75 - (hf_h_mean - 3), (hf_h_mean - 3) - 85)
                  if hf_state == A.STATUS_VALID else None},
            "v": {"status": hf_state, "min_deg": hf_v_mean - 3, "mean_deg": hf_v_mean,
                  "worst_window_excursion_deg": max(0.0, 45 - (hf_v_mean - 3), (hf_v_mean - 3) - 55)
                  if hf_state == A.STATUS_VALID else None},
        },
        "hf_127_16": {
            "h": {"status": hf_state, "min_deg": hf_h_mean - 3, "mean_deg": hf_h_mean,
                  "worst_window_excursion_deg": 0.0 if hf_state == A.STATUS_VALID else None},
            "v": {"status": hf_state, "min_deg": hf_v_mean - 3, "mean_deg": hf_v_mean,
                  "worst_window_excursion_deg": 0.0 if hf_state == A.STATUS_VALID else None},
        },
        "loading_700_1000": {"status": A.STATUS_VALID, "min_re_z": loading, "mean_re_z": loading},
        "loading_800_1100": {"status": A.STATUS_VALID, "min_re_z": loading, "mean_re_z": loading},
        "offaxis": {"cut_out_h_max_db": outside, "cut_out_v_max_db": outside,
                    "lobe_out_max_db": outside, "di_fdi": None, "di_mean_db": 10.0,
                    "islands_max": 0.0},
    }


def _desc(dh="a" * 12, *, w=450.0, h=350.0, depth=260.0, throat=18.0, flare=1.0,
          rollback=False, angle=20.0, shape=0.75, aspect=1.3):
    """Synthetic descriptor with the record_descriptor schema."""
    n = 32
    s = np.linspace(0.0, 1.0, n)
    widths = throat + (w / 2.0 - throat) * (s ** flare)
    heights = throat + (h / 2.0 - throat) * (s ** flare)
    diag = np.sqrt((widths ** 2 + heights ** 2) / 2.0)
    angles = angle + 30.0 * s
    fz = {}
    for z in (5.0, 10.0, 20.0, 30.0, 40.0, 55.0, 70.0):
        ok = z <= depth
        r = throat + (w / 2.0 - throat) * (z / max(depth, 1.0)) if ok else None
        fz[str(z)] = {"halfwidth_mm": r, "wall_angle_deg": angle + 20.0 * (z / max(depth, 1.0)) if ok else None,
                      "supported": bool(ok)}
    planes = {}
    for name, arr in (("h", widths), ("v", heights), ("diag", diag)):
        planes[name] = {"fixed_z": copy.deepcopy(fz),
                        "halfwidth_mm": (arr if name == "h" else
                                         heights if name == "v" else diag).tolist(),
                        "z_mm": (s * depth).tolist(),
                        "wall_angle_deg": (angles if name != "diag" else angles * 0.9).tolist()}
    return {
        "schema": G.SCHEMA, "design_hash": dh, "family": "FREEFORM", "generator_type": "grid",
        "sampler_version": "record-v2.0", "descriptor_version": "desc-v1.0",
        "record_sha256": "rec-" + dh, "route": "grid_rows", "wall_thickness_mm": 3.0,
        "shape": [61, 65], "rollback": bool(rollback),
        "span": "quarter", "symmetry": "hv",
        "source_exit_radius_mm": 18.0, "source_exit_angle_deg": 2.0,
        "construction_label": "fixture", "parent_id": None, "recipe_type": None,
        "mouth_width_mm": w, "mouth_height_mm": h, "depth_mm": depth,
        "terminal_width_mm": float(2.0 * widths[-1]), "terminal_height_mm": float(2.0 * heights[-1]),
        "terminal_area_mm2": float(4.0 * widths[-1] * heights[-1] * shape),
        "terminal_aspect": float(aspect), "terminal_shape_index": float(shape),
        "mouth_area_mm2": w * h * shape,
        "areas_mm2": (4.0 * widths * heights * shape).tolist(),
        "aspect": [float(aspect)] * n, "shape_index": [float(shape)] * n,
        "planes": planes, "z_min_mm": 0.0, "z_max_mm": depth,
    }


def _row(i, *, cohort="primary_36mm_80x50_g500", profile="home_80x50", run=None,
         design_hash=None, **over):
    r = {
        "key": f"runs/r{i}/designs/{design_hash or (f'{i:012x}')}",
        "run": run or f"runs/r{i}", "design_hash": design_hash or (f"{i:012x}"),
        "cohort_id": cohort, "profile": profile, "tier": "screen",
        "grid": "500093b8cb6508f2", "distance_m": 10.0, "driver_exit_radius_mm": 18.0,
        "family": "FREEFORM", "brief_name": "home_two_way_80x50_xo900_w500_steady",
        "t_symmetry": "hv", "symmetry": "hv", "objective_version": "11", "native_j": 2.0,
        "state": "scorable", "dup_of": None, "response_conflict": 0,
        "has_response": 1, "has_mesh": 1, "quarantined": 0,
        "dims": [450.0, 350.0, 260.0],
        "features_meta": {"conv_key": "04050540f2f7", "size": {"scope": "freestanding_solve_domain"},
                          "source_motion": "normal"},
        "metrics_indexed": _metrics(),
    }
    r.update(over)
    return r


def _item(row, desc, view=None, metrics=None):
    view = view or {"profile": _profile(row.get("profile", "home_80x50")),
                    "quality_floor": {"max_rms_deg": 5.0},
                    "severe_failure": {"hf_excursion_deg": 15.0, "hf_min_deg": 20.0,
                                       "lobe_outside_db": -1.0, "loading_min_re_z": 0.0},
                    "selection": {"regret_band_deg": 1.0}}
    metrics = metrics or row["metrics_indexed"]
    pref = S.preference_key(row, metrics, desc, view)
    return {"key": row["key"], "row": row, "metrics": metrics, "descriptor": desc,
            "descriptor_entry": {"status": "ok", "descriptor": desc, "record_sha256": desc["record_sha256"]},
            "preference": pref}


# ------------------------------------------------------------------ acoustic screening

def test_plane_screen_constant_and_wobble():
    f = np.array([900.0, 1065.04, 1200.0, 1370.35, 1550.0, 1763.18, 2000.0, 2268.63,
                  2573.0, 2918.96, 3311.0, 3755.72, 4260.0, 4832.36, 5500.0, 6217.63,
                  7000.0, 8000.0])
    constant = np.full(len(f), 47.0)
    wobble = np.tile([75.0, 85.0], len(f) // 2)
    c = A.plane_screen(f, constant, np.zeros(len(f)), 900.0, 8000.0)
    w = A.plane_screen(f, wobble, np.zeros(len(f)), 900.0, 8000.0)
    assert c["status"] == "valid" and c["rms_deg"] == pytest.approx(0.0, abs=1e-9)
    assert c["mean_deg"] == pytest.approx(47.0)
    assert w["rms_deg"] > 4.0  # wobbling 75-85 is much worse than constant 47/50


def test_plane_screen_censored_missing_support():
    f = np.array([900.0, 1200.0, 1600.0, 2200.0, 3000.0, 4100.0, 5600.0, 6500.0, 8000.0])
    y = np.full(len(f), 50.0)
    assert A.plane_screen(f, y, np.array([0, 0, 0, 0, 0, 0, 0, 0, 1]), 900, 8000)["status"] == "censored"
    assert A.plane_screen(f, y, np.array([0, 0, 0, 1, 0, 0, 0, 0, 0]), 900, 8000)["status"] == "censored"
    # non-finite is missing/censored, not zero
    y2 = y.copy()
    y2[2] = np.nan
    assert A.plane_screen(f, y2, np.zeros(len(f)), 900, 8000)["status"] == "censored"
    # gap > 0.5 octave unsupported
    f_gap = np.array([900.0, 1000.0, 4000.0, 8000.0])
    assert A.plane_screen(f_gap, np.full(4, 50.0), np.zeros(4), 900, 8000)["status"] == "unsupported"
    # too few bins
    assert A.plane_screen(np.array([900.0, 2000.0]), np.ones(2), np.zeros(2), 900, 8000)["status"] == "unsupported"
    # boundary interpolation: V band 1600 bracketed by 1550 and 1763
    fv = np.array([900.0, 1200.0, 1550.0, 1763.18, 2200.0, 3000.0, 4100.0, 5600.0, 6500.0, 8000.0])
    wv = np.array([70.0, 65.0, 60.0, 55.0, 52.0, 50.0, 50.0, 50.0, 50.0, 50.0])
    r = A.plane_screen(fv, wv, np.zeros(len(fv)), 1600.0, 8000.0)
    assert r["status"] == "valid" and r["interpolated_edges"] == [True, False]
    assert r["bin_freqs_hz"][0] == 1600.0
    t = (math.log2(1600.0) - math.log2(1550.0)) / (math.log2(1763.18) - math.log2(1550.0))
    assert r["bin_widths_deg"][0] == pytest.approx(60.0 + t * (55.0 - 60.0))


def test_hf_band_unavailable_never_assumed():
    f = np.array([900.0, 2000.0, 4000.0, 8000.0])
    y = np.array([80.0, 80.0, 80.0, 80.0])
    hf = A.hf_band_screen(f, y, np.zeros(4), 8000.0, 12700.0, 75, 85)
    assert hf["status"] == "unsupported" and hf["n_bins"] == 0
    # 8k alone is not 16k evidence
    assert hf["mean_deg"] is None


def test_hf_narrowing_and_lobe_flags():
    f = np.array([8000.0, 10000.0, 12700.0, 16000.0])
    narrow = np.array([80.0, 70.0, 40.0, 35.0])
    hf = A.hf_band_screen(f, narrow, np.zeros(4), 12700.0, 16000.0, 75, 85)
    assert hf["status"] == "valid"
    assert hf["worst_window_excursion_deg"] >= 40.0  # severe, cannot hide in mean
    metrics = _metrics(hf_h_mean=40.0)
    row = _row(1)
    q = S.acoustic_qualification(row, metrics, {"profile": _profile(),
                                                 "quality_floor": {"max_rms_deg": 5.0},
                                                 "severe_failure": {"hf_excursion_deg": 15.0,
                                                                    "hf_min_deg": 20.0,
                                                                    "lobe_outside_db": -1.0,
                                                                    "loading_min_re_z": 0.0}})
    assert not q["qualified"]
    assert any("severe" in x for x in q["reasons"])


def test_acoustic_qualification_reasons_and_equal_hv():
    policy = {"profile": _profile(), "quality_floor": {"soft_rms_reference_deg": 5.0},
              "severe_failure": {"hf_excursion_deg": 15.0, "hf_min_deg": 20.0,
                                 "lobe_outside_db": -1.0, "loading_min_re_z": 0.0}}
    assert S.acoustic_qualification(_row(1), _metrics(), policy)["qualified"]
    # outside allowed mean window is never promoted
    q = S.acoustic_qualification(_row(1), _metrics(h_mean=90.0), policy)
    assert not q["qualified"] and "mean_h_outside_window" in q["reasons"]
    # crossing 5 deg alone neither rejects nor qualifies (owner 2026-12-14 amendment)
    q = S.acoustic_qualification(_row(1), _metrics(h_rms=5.1, v_rms=2.0), policy)
    assert q["qualified"] and "soft_rms_h_above_5deg" in q["soft_flags"]
    qv = S.acoustic_qualification(_row(1), _metrics(h_rms=2.0, v_rms=5.1), policy)
    assert qv["qualified"] and "soft_rms_v_above_5deg" in qv["soft_flags"]
    # an explicit diagnostic RMS floor lane can reject, but is not the default policy
    floor_policy = dict(policy, quality_floor={"max_rms_deg": 5.0})
    assert not S.acoustic_qualification(_row(1), _metrics(h_rms=5.1, v_rms=2.0), floor_policy)["qualified"]
    # conflict / quarantine / missing mesh / multilobe never qualify
    for key in ("quarantined", "response_conflict", "has_mesh"):
        r = _row(1)
        r[key] = 0 if key == "has_mesh" else 1
        assert not S.acoustic_qualification(r, _metrics(), policy)["qualified"]
    m_isl = _metrics()
    m_isl["offaxis"]["islands_max"] = 1.0
    assert "multilobe_island_in_band" in S.acoustic_qualification(_row(1), m_isl, policy)["reasons"]
    # known control design is not promoted even if its midband numbers look strong
    r_ctl = _row(1, design_hash="e914a2d42736")
    pol_ctl = dict(policy, known_controls={"e914a2d42736": {"qualified": False, "label": "hf_fail"}})
    qc = S.acoustic_qualification(r_ctl, _metrics(), pol_ctl)
    assert not qc["qualified"] and any("known_control" in x for x in qc["reasons"])


# ------------------------------------------------------------------ geometry

def _gp(policy="P1"):
    return G.DISTANCE_POLICIES[policy]


def test_geometry_exact_scale_throat_flare_hv_swap():
    a = _desc("a")
    b = _desc("a")
    d = G.geometry_distance(a, b, _gp())
    assert d["exact"] and d["distance"] == 0.0 and d["comparable"]
    # absolute scale difference
    scaled = _desc("b", w=540.0, h=420.0, depth=300.0)
    ds = G.geometry_distance(a, scaled, _gp())
    assert ds["comparable"] and ds["distance"] > 1.0
    # same bbox, different throat: must not merge
    throat = _desc("c", throat=11.0, flare=1.0)
    dt = G.geometry_distance(a, throat, _gp())
    assert dt["groups"]["throat"] is not None and dt["distance"] > 1.0
    # same mouth, different flare/body
    flare = _desc("d", flare=2.5)
    df = G.geometry_distance(a, flare, _gp())
    assert df["distance"] > 1.0
    # H/V swap
    swapped = _desc("e", w=350.0, h=450.0)
    dv = G.geometry_distance(a, swapped, _gp())
    assert dv["distance"] > 1.0


def test_geometry_rollback_and_unknown_groups_not_collapsed():
    a = _desc("a", rollback=False)
    rb = _desc("b", rollback=True)
    d = G.geometry_distance(a, rb, _gp())
    assert d["groups"]["rim"] is not None and d["distance"] >= 1.0
    # short horn lacks fixed-z throat targets -> partial geometry, never collapsed
    short = _desc("s", depth=8.0)
    ds = G.geometry_distance(a, short, _gp())
    assert not ds["comparable"] and ds["distance"] is not None
    # symmetry mismatch is not comparable, never collapsed, but not silently dropped
    dm = G.geometry_distance(a, _desc("m"), _gp(), symmetry_a="hv", symmetry_b="asym")
    assert not dm["comparable"] and dm["distance"] is not None


def test_acoustic_veto_blocks_false_merge():
    a = _desc("a")
    b = _desc("b")
    b["record_sha256"] = "different"  # force approximate path
    # make b very close but acoustic difference material
    for p in ("h", "v", "diag"):
        b["planes"][p]["halfwidth_mm"] = list(a["planes"][p]["halfwidth_mm"])
        b["planes"][p]["wall_angle_deg"] = list(a["planes"][p]["wall_angle_deg"])
    b["planes"]["h"]["fixed_z"] = copy.deepcopy(a["planes"]["h"]["fixed_z"])
    b["planes"]["v"]["fixed_z"] = copy.deepcopy(a["planes"]["v"]["fixed_z"])
    b["aspect"] = list(a["aspect"])
    b["shape_index"] = list(a["shape_index"])
    b["areas_mm2"] = list(a["areas_mm2"])
    d = G.geometry_distance(a, b, _gp())
    assert d["comparable"] and d["distance"] == 0.0 and not d["exact"]
    veto, why = G.acoustic_veto(_metrics(h_mean=80.0), _metrics(h_mean=86.0), _gp())
    assert veto and "h_mean_diff" in why
    # selection relation must keep both when acoustic veto applies
    reps = {"k1": {"descriptor": a, "metrics": _metrics(h_mean=80.0)},
            "k2": {"descriptor": b, "metrics": _metrics(h_mean=86.0)}}
    rel = S._relation(reps, "k1", "k2", _gp(), {"k1": "hv", "k2": "hv"})
    assert rel["redundant"] is False and rel["acoustic_veto"] is True


# ------------------------------------------------------------------ CVT

def test_cvt_hash_stability_and_assignment():
    vecs = [[i * 0.1, (i % 5) * 0.2, 0.5, 1.0, 1.0, 2.0, 2.0, 1.0, 0.7, 0.0] for i in range(30)]
    c1 = S.fit_cvt(vecs, 5, seed=7)
    c2 = S.fit_cvt(vecs, 5, seed=7)
    assert c1["centroid_sha256"] == c2["centroid_sha256"]
    assert c1["k"] == 5 and c1["centroids"].shape == (5, 10)
    a = S.assign_cvt_vector(vecs[0], c1["centroids"])
    b = S.assign_cvt_vector(vecs[0], c1["centroids"])
    assert a == b and 0 <= a < 5
    assert S.assign_cvt_vector(None, c1["centroids"]) is None
    # k larger than n clamps deterministically
    assert S.fit_cvt(vecs[:2], 5)["k"] == 2


def test_cvt_vector_requires_real_supported_descriptor():
    d = _desc("a")
    v = G.normalized_cvt_vector(d)
    assert v is not None and len(v) == len(G.CVT_FEATURE_NAMES)
    short = _desc("s", depth=4.0)
    # z=10 is unsupported on a 4 mm deep horn
    assert G.normalized_cvt_vector(short) is None
    assert G.normalized_cvt_vector(None) is None


# ------------------------------------------------------------------ selection

def _build_items(n=12, *, seed=0):
    rng = random.Random(seed)
    items = []
    for i in range(n):
        r = _row(i + 1)
        # distinct shapes and slightly varying quality
        d = _desc(f"{i+1:012x}", w=380.0 + i * 35.0, h=280.0 + i * 28.0,
                  depth=200.0 + i * 24.0, throat=11.0 + i * 2.5)
        m = _metrics(h_mean=79.0 + (i % 5), h_rms=2.0 + 0.1 * (i % 4),
                     v_mean=48.0 + (i % 4), v_rms=1.8 + 0.1 * (i % 3),
                     width=440.0 + i * 9.0)
        r["metrics_effective"] = m
        r["descriptor_entry"] = {"status": "ok", "descriptor": d,
                                 "record_sha256": d["record_sha256"]}
        r["cvt_vector"] = G.normalized_cvt_vector(d)
        r["geometry_status"] = "ok"
        r["acoustic_qualification_final"] = {"qualified": True, "reasons": []}
        items.append(_item(r, d, metrics=m))
    return items


def _view():
    return {"profile": _profile(), "quality_floor": {"max_rms_deg": 5.0},
            "severe_failure": {"hf_excursion_deg": 15.0, "hf_min_deg": 20.0,
                               "lobe_outside_db": -1.0, "loading_min_re_z": 0.0},
            "selection": {"regret_band_deg": 1.0}}


def test_selection_deterministic_and_no_duplicate_vote():
    items = _build_items(14)
    res1 = S.select_portfolio(items, policy=_view(), geom_policy=_gp(), limit=8, regret_band=3.0)
    perm = list(items)
    random.Random(3).shuffle(perm)
    res2 = S.select_portfolio(perm, policy=_view(), geom_policy=_gp(), limit=8, regret_band=3.0)
    assert res1["selected"] == res2["selected"]
    # exact duplicate observation does not get a second slot
    dup = copy.deepcopy(items[0])
    dup["row"]["key"] = "runs/dup/designs/x"
    dup["row"]["design_hash"] = "dupdesign"
    dup["row"]["run"] = "runs/dup"
    dup["key"] = dup["row"]["key"]
    res = S.select_portfolio(items + [dup], policy=_view(), geom_policy=_gp(), limit=8,
                             regret_band=3.0)
    assert dup["key"] not in res["selected"]
    assert res["status"][dup["key"]]["reason"] in ("exact_geometry_duplicate", "same_design_duplicate")


def test_selection_fewer_than_k_and_budget_limit_and_anchors():
    items = _build_items(4)
    res = S.select_portfolio(items, policy=_view(), geom_policy=_gp(), limit=30, regret_band=3.0)
    assert len(res["selected"]) == 4
    # all redundant with one representative -> fewer slots, not weak fill
    same = [items[0]]
    for i in range(3):
        d = copy.deepcopy(items[0]["descriptor"])
        d["record_sha256"] = f"near{i}"
        r = copy.deepcopy(items[0])
        r["row"]["key"] = f"runs/near{i}/designs/n{i}"
        r["row"]["design_hash"] = f"near{i}"
        r["key"] = r["row"]["key"]
        r["descriptor"] = d
        r["descriptor_entry"] = {"status": "ok", "descriptor": d, "record_sha256": f"near{i}"}
        same.append(r)
    res = S.select_portfolio(same, policy=_view(), geom_policy=_gp(), limit=30, regret_band=3.0)
    assert len(res["selected"]) == 1
    reasons = {v["reason"] for k, v in res["status"].items() if v["status"] == "rejected"}
    assert "redundant_with_selected" in reasons
    # budget limit reason when cap reached
    items8 = _build_items(10)
    res8 = S.select_portfolio(items8, policy=_view(), geom_policy=_gp(), limit=3, regret_band=5.0)
    assert len(res8["selected"]) == 3
    assert any(v["reason"] == "budget_limit" for v in res8["status"].values())


def test_baselines_and_jaccard():
    items = _build_items(16)
    res = S.select_portfolio(items, policy=_view(), geom_policy=_gp(), limit=6, regret_band=3.0)
    for fn in (S.baseline_score_ordered, S.baseline_top_quality, S.baseline_one_per_run,
               S.baseline_dimension_only):
        b = fn(items, policy=_view(), geom_policy=_gp(), limit=6)
        assert len(b["selected"]) <= 6
        assert S.jaccard(b["selected"], b["selected"]) == 1.0
    cvt = S.baseline_cvt(items, policy=_view(), geom_policy=_gp(), limit=6, k_cells=4)
    assert len(cvt["selected"]) <= 6
    assert cvt["cvt"]["k"] == 4
    ev = S.evaluate_selection(res, items, _gp(), _view())
    assert ev["selected_count"] == len(res["selected"])
    assert ev["redundant_pairs"] == 0


def test_preference_equal_hv_and_views():
    row = _row(1)
    # swapping H and V RMS yields identical worst/symmetric entries: H and V count equally
    a = S.preference_key(row, _metrics(h_rms=2.0, v_rms=4.0), None, _view())
    b = S.preference_key(row, _metrics(h_rms=4.0, v_rms=2.0), None, _view())
    assert a[:3] == b[:3]
    # lexicographic quality key puts lower worst RMS first
    assert S.preference_key(row, _metrics(h_rms=2.0, v_rms=2.0), None, _view())[:2] < \
        S.preference_key(row, _metrics(h_rms=2.5, v_rms=2.5), None, _view())[:2]
    # missing window miss is worse, never treated as best; a real 0.0 is best
    m_zero = _metrics(h_mean=80.0, v_mean=50.0)
    m_missing = _metrics()
    m_missing["w1_h"]["window_miss_deg"] = None
    assert S.preference_key(row, m_zero, None, _view())[0] == 0.0
    assert S.preference_key(row, m_missing, None, _view())[0] == 999.0


def test_partial_geometry_still_selectable_but_never_collapsed():
    items = _build_items(3)
    # make item 1 partial (no throat targets) but clearly different scale
    d = copy.deepcopy(items[1]["descriptor"])
    for z in d["planes"]["h"]["fixed_z"]:
        d["planes"]["h"]["fixed_z"][z]["supported"] = False
        d["planes"]["v"]["fixed_z"][z]["supported"] = False
    d["record_sha256"] = "partial-1"
    items[1]["descriptor"] = d
    items[1]["descriptor_entry"] = {"status": "ok", "descriptor": d, "record_sha256": "partial-1"}
    res = S.select_portfolio(items, policy=_view(), geom_policy=_gp(), limit=5, regret_band=5.0)
    assert len(res["selected"]) >= 2
    # partial geometry must never make a pair redundant
    rel = S._relation(res["reps"], res["selected"][0], res["selected"][1], _gp(),
                      {k: "hv" for k in res["reps"]})
    assert rel["redundant"] is False


def test_pareto_extremes_and_stable_tie():
    items = _build_items(6)
    axes = lambda it: S.pareto_axes(it["row"], it["metrics"], _view())
    ext = S.epsilon_nondominated(items, axes, S.PARETO_EPS)
    assert 1 <= len(ext) <= len(items)


def test_canonical_serialization_and_manifest_hash():
    obj = {"b": 1, "a": [2, 3]}
    assert S.canonical_json(obj) == S.canonical_json({"a": [2, 3], "b": 1})
    assert S.sha256_json(obj) == S.sha256_json({"a": [2, 3], "b": 1})
    with pytest.raises(ValueError):
        S.canonical_json({"x": float("nan")})


def test_geometry_extract_missing_design_typed_error(tmp_path):
    e = G.extract_one(tmp_path, {"key": "runs/nope/designs/aaaaaaaaaaaa",
                                 "run": "runs/nope", "design_hash": "aaaaaaaaaaaa"})
    assert e["status"] == "error" and "missing" in e["reason"]


def test_abc_chaining_is_not_transitive_collapse():
    # P2 tolerances: A-B and B-C are redundant, but A-C is not (no single-linkage chaining)
    a = _desc("a", w=390.0, h=290.0, depth=260.0, throat=18.0)
    b = _desc("b", w=410.0, h=310.0, depth=260.0, throat=18.0)
    c = _desc("c", w=430.0, h=330.0, depth=260.0, throat=18.0)
    pol = _gp("P2")
    ab = G.geometry_distance(a, b, pol)
    bc = G.geometry_distance(b, c, pol)
    ac = G.geometry_distance(a, c, pol)
    assert ab["comparable"] and ab["distance"] <= 1.0
    assert bc["comparable"] and bc["distance"] <= 1.0
    assert ac["distance"] > 1.0
    reps = {k: {"descriptor": d, "metrics": _metrics()} for k, d in
            (("a", a), ("b", b), ("c", c))}
    assert S._relation(reps, "a", "b", pol, {"a": "hv", "b": "hv"})["redundant"]
    assert S._relation(reps, "b", "c", pol, {"b": "hv", "c": "hv"})["redundant"]
    assert not S._relation(reps, "a", "c", pol, {"a": "hv", "c": "hv"})["redundant"]


def test_context_filters_do_not_mix_source_distance_or_profile():
    pol = P.default_policy()
    ids = {c["id"]: c["filters"] for c in pol["cohorts"]}
    assert ids["primary_36mm_80x50_g500"]["driver_exit_radius_mm"] == 18.0
    assert ids["primary_36mm_80x50_g500"]["distance_m"] == 10.0
    assert ids["x12p7_80x50_g526f"]["driver_exit_radius_mm"] == 12.7
    assert ids["x25p4_2in_80x50_control"]["driver_exit_radius_mm"] == 25.4
    # no cohort pools 2m with 10m or mixes grids
    assert all("distance_m" in f for f in ids.values())
    assert all("grid" in f for k, f in ids.items() if k != "x25p4_2in_80x50_control")
    # 80x60 uses a declared research view, never a registered Home policy id
    assert pol["profiles"]["research_80x60"]["band_id"] == "research_80x60_proposed_view"
    assert P.PROFILES["home_80x50"] != P.PROFILES["research_80x60"]
    # known cache-collision runs are quarantined by exact run prefix
    assert "20261214T173611Z-screen-b2e150" in pol["quarantine_run_prefixes"]
    assert "20261026T020452Z-screen-03ede0" in pol["quarantine_run_prefixes"]


def test_complex_z_signed_reactance_sparse_peak():
    f = np.array([700.0, 850.0, 1000.0, 1500.0])
    z = np.array([0.4 - 0.3j, 0.9 - 0.8j, 0.2 + 0.5j, 0.1 - 0.1j])
    s = A.complex_z_stats(f, z, 700.0, 1000.0)
    assert s["status"] == "valid" and s["n_bins"] == 3
    assert s["min_re_z"] == pytest.approx(0.2)
    assert s["max_abs_im_z"] == pytest.approx(0.8)
    # signed reactance retains both signs: a high-Re resonance is not automatically "good"
    assert s["min_im_z"] == pytest.approx(-0.8) and s["max_im_z"] == pytest.approx(0.5)
    # sparse/unavailable band returns no invented value
    empty = A.complex_z_stats(np.array([300.0, 500.0]), np.array([1.0, 1.0]), 700.0, 1000.0)
    assert empty["status"] == "unsupported" and empty["min_re_z"] is None


def test_raw_replay_missing_response_typed(tmp_path):
    rec = A.replay_raw(tmp_path, {"key": "runs/x/designs/aaaaaaaaaaaa", "run": "runs/x",
                                  "design_hash": "aaaaaaaaaaaa"}, P.default_policy())
    assert rec["status"] == "failed" and rec["reason"] == "missing_response_npz"


def test_partial_geometry_identical_supported_groups_never_redundant():
    a = _desc("a")
    b = _desc("b")
    b["record_sha256"] = "different"
    for z in a["planes"]["h"]["fixed_z"]:
        a["planes"]["h"]["fixed_z"][z]["supported"] = False
        a["planes"]["v"]["fixed_z"][z]["supported"] = False
        b["planes"]["h"]["fixed_z"][z] = copy.deepcopy(a["planes"]["h"]["fixed_z"][z])
        b["planes"]["v"]["fixed_z"][z] = copy.deepcopy(a["planes"]["v"]["fixed_z"][z])
    for p in ("h", "v", "diag"):
        b["planes"][p]["halfwidth_mm"] = list(a["planes"][p]["halfwidth_mm"])
        b["planes"][p]["wall_angle_deg"] = list(a["planes"][p]["wall_angle_deg"])
    b["aspect"] = list(a["aspect"])
    b["shape_index"] = list(a["shape_index"])
    b["areas_mm2"] = list(a["areas_mm2"])
    d = G.geometry_distance(a, b, _gp())
    assert not d["comparable"] and d["distance"] == 0.0
    reps = {"a": {"descriptor": a, "metrics": _metrics()},
            "b": {"descriptor": b, "metrics": _metrics()}}
    rel = S._relation(reps, "a", "b", _gp(), {"a": "hv", "b": "hv"})
    assert rel["redundant"] is False


def test_same_design_and_exact_geometry_mirror_do_not_vote():
    items = _build_items(3)
    dup_design = copy.deepcopy(items[0])
    dup_design["row"]["key"] = "runs/mirror/designs/" + dup_design["row"]["design_hash"]
    dup_design["row"]["run"] = "runs/mirror"
    dup_design["key"] = dup_design["row"]["key"]
    res = S.select_portfolio(items + [dup_design], policy=_view(), geom_policy=_gp(),
                             limit=10, regret_band=5.0)
    pair = {items[0]["key"], dup_design["key"]}
    assert len(pair & set(res["selected"])) == 1  # mirror is not a second vote
    other = next(k for k in pair if k not in set(res["selected"]))
    assert res["status"][other]["reason"] in ("same_design_duplicate",
                                              "exact_geometry_duplicate")


def test_known_control_and_scaled_identity_not_eligible():
    policy = dict(_view(), known_controls={
        "024a01a2a8da": {"qualified": False, "label": "scale_identity_unresolved"},
        "e914a2d42736": {"qualified": False, "label": "known_hf_failure"},
    })
    r = _row(1, design_hash="024a01a2a8da")
    q = S.acoustic_qualification(r, _metrics(), policy)
    assert not q["qualified"] and any("known_control" in x for x in q["reasons"])
    r2 = _row(2, design_hash="e914a2d42736")
    assert not S.acoustic_qualification(r2, _metrics(), policy)["qualified"]


def test_symmetry_mismatch_never_collapses_even_at_zero_distance():
    a = _desc("a")
    b = _desc("b")
    b["record_sha256"] = "different"
    for p in ("h", "v", "diag"):
        b["planes"][p]["halfwidth_mm"] = list(a["planes"][p]["halfwidth_mm"])
        b["planes"][p]["wall_angle_deg"] = list(a["planes"][p]["wall_angle_deg"])
    for plane in ("h", "v"):
        b["planes"][plane]["fixed_z"] = copy.deepcopy(a["planes"][plane]["fixed_z"])
    b["aspect"] = list(a["aspect"])
    b["shape_index"] = list(a["shape_index"])
    b["areas_mm2"] = list(a["areas_mm2"])
    reps = {"a": {"descriptor": a, "metrics": _metrics()},
            "b": {"descriptor": b, "metrics": _metrics()}}
    rel = S._relation(reps, "a", "b", _gp(), {"a": "hv", "b": "unknown"})
    assert rel["comparable"] is False and rel["redundant"] is False


def test_policy_hash_includes_pareto_epsilon():
    p1 = P.default_policy()
    p2 = copy.deepcopy(p1)
    p2["selection"]["pareto_eps"][0] = 0.3
    assert S.sha256_json(p1) != S.sha256_json(p2)


def test_exact_record_digest_requires_symmetry_compatibility():
    a = _desc("a")
    b = _desc("a")  # same record digest
    assert G.geometry_distance(a, b, _gp(), symmetry_a="hv", symmetry_b="hv")["exact"]
    d = G.geometry_distance(a, b, _gp(), symmetry_a="hv", symmetry_b="unknown")
    assert d["exact"] is False and d["symmetry_ok"] is False and not d["comparable"]
    reps = {"a": {"descriptor": a, "metrics": _metrics()},
            "b": {"descriptor": b, "metrics": _metrics()}}
    rel = S._relation(reps, "a", "b", _gp(), {"a": "hv", "b": "unknown"})
    assert rel["redundant"] is False


def test_distance_boundary_is_indeterminate_not_collapse():
    a = _desc("a")
    b = copy.deepcopy(a)
    b["record_sha256"] = "boundary"
    # P1 scale tolerance 20 mm; change only terminal width by exactly 20 mm
    b["terminal_width_mm"] = float(a["terminal_width_mm"]) + 20.0
    d = G.geometry_distance(a, b, _gp())
    assert d["comparable"] and abs(d["distance"] - 1.0) < 1e-9
    reps = {"a": {"descriptor": a, "metrics": _metrics()},
            "b": {"descriptor": b, "metrics": _metrics()}}
    rel = S._relation(reps, "a", "b", _gp(), {"a": "hv", "b": "hv"})
    assert rel["redundant"] is False and rel.get("indeterminate") is True


def test_source_exit_mismatch_blocks_exact_collapse():
    a = _desc("a")
    b = copy.deepcopy(a)
    b["source_exit_radius_mm"] = 12.7
    d = G.geometry_distance(a, b, _gp())
    assert d["source_ok"] is False and not d["exact"] and not d["comparable"]
    reps = {"a": {"descriptor": a, "metrics": _metrics()},
            "b": {"descriptor": b, "metrics": _metrics()}}
    rel = S._relation(reps, "a", "b", _gp(), {"a": "hv", "b": "hv"})
    assert rel["redundant"] is False


def test_v2_source_identity_keeps_separate_observations_and_never_collapses():
    a = _desc("same")
    b = copy.deepcopy(a)
    b["source_exit_radius_mm"] = 12.7  # same record digest, different source exit
    r1 = _row(1, design_hash="same", key="runs/r1/designs/same")
    r2 = _row(2, design_hash="same", key="runs/r2/designs/same")
    it1 = _item(r1, a, metrics=_metrics())
    it2 = _item(r2, b, metrics=_metrics())
    res = S.select_portfolio([it1, it2], policy=_view(), geom_policy=_gp(), limit=5,
                             regret_band=5.0)
    assert len(res["selected"]) == 2  # source identity keeps them separate and non-redundant


def test_v2_mechanism_lineage_soft_caps():
    from hornlab_search.design_intelligence import qd_portfolio_v2 as V2
    items = _build_items(12)
    for i, it in enumerate(items):
        r = it["row"]
        if i < 6:
            r["lineage_broad"] = "FAV-010"; r["mechanism_class"] = "M1"
        elif i < 9:
            r["lineage_broad"] = "FAV-008"; r["mechanism_class"] = "M2"
        else:
            r["lineage_broad"] = "OSSE_native"; r["mechanism_class"] = "M3"
    view = _view()
    counts = {}
    for label, frac in (("20pct", 0.2), ("30pct", 0.3), ("40pct", 0.4), ("unrestricted", None)):
        res = V2.select_mechanism_hierarchical(
            items, policy=view, geom_policy=_gp(), limit=6, regret_band=5.0,
            variant="quality", lineage_cap_fraction=frac)
        c = sum(1 for k in res["selected"] if res["reps"][k]["row"]["lineage_broad"] == "FAV-010")
        counts[label] = c
        if frac is not None:
            cap = max(1, math.ceil(frac * 6))
            assert c <= cap, (label, c, cap)
    assert counts["unrestricted"] >= counts["20pct"]
    # determinism under shuffle
    perm = list(items)
    random.Random(11).shuffle(perm)
    a = V2.select_mechanism_hierarchical(items, policy=view, geom_policy=_gp(), limit=6,
                                         regret_band=5.0, variant="quality",
                                         lineage_cap_fraction=0.3)
    b = V2.select_mechanism_hierarchical(perm, policy=view, geom_policy=_gp(), limit=6,
                                         regret_band=5.0, variant="quality",
                                         lineage_cap_fraction=0.3)
    assert a["selected"] == b["selected"]


def test_v2_quality_first_require_loading_and_caps():
    from hornlab_search.design_intelligence import qd_portfolio_v2 as V2
    items = _build_items(5)
    items[0]["metrics"]["loading_700_1000"]["status"] = A.STATUS_UNSUPPORTED
    items[0]["metrics"]["loading_700_1000"]["min_re_z"] = None
    res = V2.select_quality_first(items, policy=_view(), geom_policy=_gp(), limit=5,
                                  variant="compact_loading", ignore_regret=True,
                                  require_loading=True)
    assert items[0]["key"] not in res["selected"]
    assert len(res["selected"]) == 4


def test_v2_classify_profile_lineage_mechanism():
    from hornlab_search.design_intelligence import qd_portfolio_v2 as V2
    assert V2.classify_profile("room_landscape_80x50_700_hf1440_v7") == "80x50"
    assert V2.classify_profile("room_80x60_700_hf1440_v7") == "80x60"
    assert V2.classify_profile("b3bt_pa_90x60_600_load_tall_v5") == "other"
    d = _desc("a")
    d["parent_id"] = "FAV-010"; d["construction_label"] = "sculpted-rosse-dir-v2p"
    assert V2.classify_lineage(d) == "FAV-010"
    assert "sculpted_rosse_v2p" in V2.classify_mechanism(d)
    d2 = _desc("b"); d2["family"] = "OSSE"; d2["parent_id"] = None; d2["construction_label"] = None
    assert V2.classify_lineage(d2) == "OSSE"


def test_v2_common_band_requires_exact_shared_bins():
    from hornlab_search.design_intelligence import qd_portfolio_v2 as V2
    prof = _profile()
    f = np.asarray(A.COMMON_BAND_FREQS, dtype=float)
    yh = np.full(len(f), 80.0)
    yv = np.full(len(f), 50.0)
    c = A.common_band_w1(f, yh, np.zeros(len(f)), yv, np.zeros(len(f)), prof)
    assert c["status"] == A.STATUS_VALID and c["w1_h"]["rms_deg"] == 0.0
    # dropping a shared bin -> unavailable (never interpolate a missing protocol bin)
    keep = np.arange(len(f)) != 5
    c2 = A.common_band_w1(f[keep], yh[keep], np.zeros(len(f) - 1),
                          yv[keep], np.zeros(len(f) - 1), prof)
    assert c2["status"] == A.STATUS_UNSUPPORTED
    pol = V2.corrective_policy()
    assert sum(pol["portfolio_context_caps"].values()) == 30
    assert pol["selection"]["lineage_cap_fractions"] == [0.2, 0.3, 0.4, None]


def test_loading_preference_does_not_reward_high_re_resonance():
    row = _row(1)
    high_re = _metrics(loading=1.5)
    high_re["loading_700_1000"]["max_abs_im_z"] = 2.0
    sane = _metrics(loading=0.55)
    sane["loading_700_1000"]["max_abs_im_z"] = 0.5
    k_high = S.preference_key(row, high_re, None, _view(), variant="loading")
    k_sane = S.preference_key(row, sane, None, _view(), variant="loading")
    assert k_sane < k_high  # deficit 0 both; lower |Im| wins, not the high-Re resonance
