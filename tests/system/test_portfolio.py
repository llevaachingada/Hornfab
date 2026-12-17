"""Stage 3 tests: diverse selection determinism, budget identity, alternate-screen honesty."""
from __future__ import annotations

import json
import math
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hornlab_search.compare.hornfab_side import canonical_to_accel  # noqa: E402
from hornlab_search.system import contracts as C  # noqa: E402
from hornlab_search.system import horn_assets as HA  # noqa: E402
from hornlab_search.system import horn_import, portfolio  # noqa: E402


def _asset(asset_id: str, family: str, brief: str, design: str,
           freqs=(700.0, 1000.0, 1300.0)) -> C.HornAsset:
    return C.HornAsset(
        asset_id=asset_id, design_hash=design, response_path=f"nonvirtual/{asset_id}/response.npz",
        mesh_path=None, geometry=C.GeometryMetadata(family=family, brief_id=brief),
        available_fields=frozenset({"p_balloon", "p_h", "p_v", "spl_balloon_db", "freqs_hz"}),
        quality="MAGNITUDE_ONLY", freqs_hz=tuple(freqs), source_basis=None,
    )


def test_selection_is_deterministic_and_diverse() -> None:
    assets = [
        _asset("a1", "OSSE", "brief1", "d1"),
        _asset("a2", "OSSE", "brief1", "d2"),
        _asset("a3", "OSSE", "brief2", "d3"),
        _asset("a4", "R-OSSE", "brief1", "d4"),
        _asset("a5", "FREEFORM", "lecleach", "d5"),
        _asset("a6", "ICW", "brief1", "d6"),
        _asset("a7", "ICW", "brief1", "d7"),
        _asset("a8", "OSSE", "brief3", "d8"),
        # ineligible: no balloon -> always reported as lost, never silently dropped
        C.HornAsset(asset_id="a9", design_hash="d9", response_path="x",
                    mesh_path=None, geometry=C.GeometryMetadata(family="OSSE"),
                    available_fields=frozenset({"spl_h_db"}), quality="MAGNITUDE_ONLY",
                    freqs_hz=(700.0,), source_basis=None),
    ]
    chosen, rejected = portfolio.select_diverse_assets(assets, k=4)
    buckets = {portfolio._bucket(a) for a in chosen}
    assert chosen == portfolio.select_diverse_assets(assets, k=4)[0]
    assert len(chosen) == 4
    assert len(buckets) >= 3, "round-robin must span distinct family|brief buckets"
    assert any(r["asset_id"] == "a9" and r["reason"].startswith("no p_balloon")
               for r in rejected)


def test_design_hash_duplicate_is_reported_not_silently_skipped() -> None:
    """A2 repro: a later asset with an already-selected design_hash is a lost row, not a gap.

    Same design_hash, different response path. Selection is unchanged (the first occurrence
    in asset_id order wins), but the skipped occurrence must appear in the rejected/lost
    output with an explicit reason and be counted in the reported totals.
    """
    def mk(aid: str, design: str, path: str) -> C.HornAsset:
        return C.HornAsset(
            asset_id=aid, design_hash=design, response_path=path, mesh_path=None,
            geometry=C.GeometryMetadata(family="OSSE", brief_id="b1"),
            available_fields=frozenset({"p_balloon", "p_h", "p_v", "spl_balloon_db", "freqs_hz"}),
            quality="MAGNITUDE_ONLY", freqs_hz=(700.0, 1000.0, 1300.0), source_basis=None,
        )

    assets = [
        mk("a1", "SAME", "runs/r1/designs/SAME/response.npz"),
        mk("a2", "SAME", "runs/r2/designs/SAME/response.npz"),
        mk("a3", "OTHER", "runs/r3/designs/OTHER/response.npz"),
    ]
    chosen, rejected = portfolio.select_diverse_assets(assets, k=3)
    assert [a.asset_id for a in chosen] == ["a1", "a3"]
    lost = [r for r in rejected if r["asset_id"] == "a2"]
    assert len(lost) == 1, rejected
    assert "design_hash" in lost[0]["reason"] and "SAME" in lost[0]["reason"], lost[0]
    assert "a1" in lost[0]["reason"], "the reason must name the selected occurrence"
    assert lost[0]["family"] == "OSSE"
    # nothing vanishes: every input occurrence is either selected or reported, so the
    # reported reject count is a complete account for this input
    assert {a.asset_id for a in chosen} | {r["asset_id"] for r in rejected} == {
        "a1", "a2", "a3"}
    assert len(chosen) + len(rejected) == len(assets)


def _inv(assets: tuple) -> HA.InventoryResult:
    return HA.InventoryResult(runs_root="virtual", runs_scanned=len(assets),
                              design_dirs_scanned=len(assets), skipped_dirs=0,
                              duplicates_collapsed=0, assets=tuple(assets))


def _realish_asset(tmp_path: Path, asset_id: str, family: str, brief: str) -> C.HornAsset:
    """An asset backed by a real synthetic NPZ (balloon + cuts), like the stored layout."""
    freqs = np.array([700.0, 1000.0, 1300.0])
    theta = np.linspace(0.0, np.pi, 73)
    dirs = np.stack([np.sin(theta), np.zeros_like(theta), np.cos(theta)], axis=1)
    p_vel = np.ones((3, 1)) * np.exp(-0.5 * (theta / 1.2) ** 2)[None, :].astype(complex)
    ang = np.linspace(-90.0, 90.0, 73)
    shape = np.exp(-0.5 * (np.radians(ang) / 1.0) ** 2).astype(complex)
    pv = np.ones((3, 1)) * shape[None, :]
    path = tmp_path / f"{asset_id}.npz"
    np.savez(path, freqs_hz=freqs, h_angles_deg=ang, v_angles_deg=ang,
             spl_h_db=90.0 + 20.0 * np.log10(np.abs(pv)),
             spl_v_db=90.0 + 20.0 * np.log10(np.abs(pv)),
             spl_balloon_db=90.0 + 20.0 * np.log10(np.abs(p_vel)),
             balloon_dirs=dirs,
             p_h=canonical_to_accel(pv, freqs), p_v=canonical_to_accel(pv, freqs),
             p_balloon=canonical_to_accel(p_vel, freqs),
             meta=np.array(json.dumps({"distance_m": 2.0})), backend=np.array("synthetic"))
    return C.HornAsset(
        asset_id=asset_id, design_hash=f"d{asset_id}", response_path=str(path),
        mesh_path=None, geometry=C.GeometryMetadata(family=family, brief_id=brief),
        available_fields=frozenset({"p_balloon", "p_h", "p_v", "spl_balloon_db", "freqs_hz"}),
        quality="MAGNITUDE_ONLY", freqs_hz=(700.0, 1000.0, 1300.0), source_basis=None,
    )


def _spec(**overrides: Any) -> C.SystemSpecV1:
    fields: dict[str, Any] = dict(
        experiment_id="portfolio_test",
        mode="fixed_horn",
        horn=C.HornRef(asset_id="unused"),
        woofer=C.WooferRef(driver_id="faitalpro_12pr300"),
        cabinet=C.VentedBoxRanges(net_volume_l_range=(35.0, 60.0), tuning_hz_range=(30.0, 40.0),
                                  port_throat_area_cm2_range=(60.0, 100.0),
                                  port_nfr_range=(0.0, 0.0)),
        assembly=C.AssemblyRanges(),
        dsp=C.DspRanges(xo_hz_range=(700.0, 1300.0)),
        target=C.SystemTargets(listening_angle_h_deg=(-30.0, 30.0),
                               listening_angle_v_deg=(-15.0, 15.0), low_freq_f3_hz_max=55.0),
        fidelity="screen_only",
    )
    fields.update(overrides)
    return C.SystemSpecV1(**fields)


def test_portfolio_budget_identity_and_visibility(tmp_path: Path) -> None:
    """Same spec/limit/grid for every horn; lost candidates keep rows; never ranks horn J."""
    inv = _inv((_realish_asset(tmp_path, "p1", "OSSE", "b1"),
                _realish_asset(tmp_path, "p2", "FREEFORM", "b2"),
                # ineligible (no balloon field) -> reported as a lost candidate row
                C.HornAsset(asset_id="p3_no_balloon", design_hash="d3",
                            response_path="nonvirtual/p3/response.npz", mesh_path=None,
                            geometry=C.GeometryMetadata(family="ICW", brief_id="b3"),
                            available_fields=frozenset({"spl_h_db"}), quality="MAGNITUDE_ONLY",
                            freqs_hz=(700.0,), source_basis=None)))
    result = portfolio.run_portfolio(_spec(), driver_stems=("faitalpro_12pr300",),
                                     inventory=inv, k=2, limit_boxes=3)
    # budget identity: every (horn, driver) cell has exactly the same box-candidate count
    cells: dict[tuple[str, str], int] = {}
    for row in result.rows:
        if row.get("lost_candidate"):
            continue
        key = (row["portfolio"]["asset_id"], row["portfolio"]["driver"])
        cells[key] = cells.get(key, 0) + 1
    assert len(cells) == 2 and len(set(cells.values())) == 1, cells
    # lost-candidate rows exist and name their reason
    lost = [r for r in result.rows if r.get("lost_candidate")]
    assert lost and all("reason" in r["portfolio"] for r in lost)
    # the report never loads or ranks a horn objective value
    text = result.report["json"] + result.report["markdown"]
    assert '"objective"' not in text and "best J" not in text
    # deterministic: same inputs -> same study id and identical rows
    second = portfolio.run_portfolio(_spec(), driver_stems=("faitalpro_12pr300",),
                                     inventory=inv, k=2, limit_boxes=3)
    assert second.meta["study_id"] == result.meta["study_id"]
    assert second.rows == result.rows
    # rows carry top-level axis aliases for the renderer
    sample = next(r for r in result.rows if not r.get("lost_candidate"))
    assert sample["lf_headroom"] == sample["axes"]["lf_headroom"]


def test_portfolio_reports_screen_disagreement(tmp_path: Path, monkeypatch) -> None:
    """The alternate cuts screen runs beside the balloon screen; disagreement is a REPORT."""
    inv = _inv((_realish_asset(tmp_path, "p1", "OSSE", "b1"),))

    def fake_cuts(converted: Any, xo_points) -> dict[float, float | None]:
        return {float(x): 40.0 for x in xo_points}   # deliberately far from the balloon screen

    monkeypatch.setattr(portfolio, "cuts_beamwidth_by_xo", fake_cuts)
    result = portfolio.run_portfolio(_spec(), driver_stems=("faitalpro_12pr300",),
                                     inventory=inv, k=1, limit_boxes=2)
    flagged = [r for r in result.rows if not r.get("lost_candidate")
               and r["portfolio"]["screen_disagreement_flag"]]
    assert flagged, "a far alternate screen must be visible as disagreement rows"
    assert all(r["portfolio"]["alternate_screen_note"] for r in flagged)
    # the alternate is a report column, never a forced rejection or a score edit
    assert any(r["crossover_physics"] in ("SCREEN", "FAIL") for r in flagged)


def _cuts_npz(tmp_path: Path, width_deg: float) -> Path:
    freqs = np.array([700.0, 1000.0, 1300.0])
    ang = np.linspace(-90.0, 90.0, 181)
    shape = np.exp(-0.5 * (np.radians(ang) / math.radians(width_deg)) ** 2)
    pv = np.ones((3, 1)) * shape[None, :]
    path = tmp_path / f"cuts_{width_deg:g}.npz"
    np.savez(path, freqs_hz=freqs, h_angles_deg=ang, v_angles_deg=ang,
             spl_h_db=90.0 + 20.0 * np.log10(pv), spl_v_db=90.0 + 20.0 * np.log10(pv),
             p_h=canonical_to_accel(pv, freqs), p_v=canonical_to_accel(pv, freqs),
             meta=np.array(json.dumps({"distance_m": 2.0})), backend=np.array("synthetic"))
    return path


def test_cuts_beamwidth_by_xo_matches_the_expected_width(tmp_path: Path) -> None:
    """A gaussian -6 dB half-width of ~53.6 deg reads ~107 degen wide in the cuts screen."""
    # exp(-0.5 (x/w)^2) falls 6 dB (factor 0.5) at |x| = w*sqrt(2 ln 2)
    asset = C.HornAsset(
        asset_id="cuts", design_hash="d", response_path=str(_cuts_npz(tmp_path, 53.6)),
        mesh_path=None, geometry=C.GeometryMetadata(family="OSSE"),
        available_fields=frozenset({"p_h", "p_v", "spl_h_db", "spl_v_db", "freqs_hz"}),
        quality="MAGNITUDE_ONLY", freqs_hz=(700.0, 1000.0, 1300.0), source_basis=None,
    )
    cuts = horn_import.convert_asset(asset, mode="cuts")
    by_xo = portfolio.cuts_beamwidth_by_xo(cuts, (700.0, 1000.0, 1300.0))
    # the chord spans -53.6*sqrt(2 ln 2) .. +... ; the alternate screen reports chord/2,
    # the same angular-radius quantity as the balloon screen
    expected = 53.6 * math.sqrt(2.0 * math.log(2.0))
    for value in by_xo.values():
        assert value is not None and value == pytest.approx(expected, rel=0.02)



def test_cut_diagnostic_uses_actual_angles_and_refuses_censored_or_out_of_band(tmp_path):
    f = np.array([700., 1000., 1300.])
    h = np.array([-90., -60., -23., 0., 12., 31., 60., 90.])
    v = np.array([-90., -40., -10., 0., 20., 50., 90.])
    hp = np.tile(np.exp(-.5*(np.radians(h)/.45)**2), (3,1))
    vp = np.tile(np.exp(-.5*(np.radians(v)/.60)**2), (3,1))
    vp[1] = 1.
    path = tmp_path / "asymmetric_sampling.npz"
    np.savez(path, freqs_hz=f, h_angles_deg=h, v_angles_deg=v,
             spl_h_db=20*np.log10(hp), spl_v_db=20*np.log10(vp),
             p_h=canonical_to_accel(hp.astype(complex), f),
             p_v=canonical_to_accel(vp.astype(complex), f),
             meta=np.array(json.dumps({"distance_m": 2.0})))
    asset = C.HornAsset(asset_id="actual_angles", design_hash="d", response_path=str(path),
                        mesh_path=None, geometry=C.GeometryMetadata(family="OSSE"),
                        available_fields=frozenset({"p_h","p_v","spl_h_db","spl_v_db","freqs_hz"}),
                        quality="MAGNITUDE_ONLY", freqs_hz=tuple(f), source_basis=None)
    from hornlab_search.metrics.polar import beamwidth_deg
    from hornlab_search.system.optimize import horn_cut_widths_by_xo
    widths = horn_cut_widths_by_xo(asset, (600.,700.,900.,1000.,1300.,1400.))
    assert widths["H"][700.] == pytest.approx(beamwidth_deg(h,20*np.log10(hp[0]))[0])
    assert widths["V"][700.] == pytest.approx(beamwidth_deg(v,20*np.log10(vp[0]))[0])
    assert widths["V"][900.] is None and widths["V"][1000.] is None
    assert widths["H"][600.] is None and widths["V"][1400.] is None
    alternate = portfolio.cuts_beamwidth_by_xo(horn_import.convert_asset(asset, mode="cuts"),
                                               (700.,1000.,1400.))
    assert alternate[700.] == pytest.approx(max(widths["H"][700.],widths["V"][700.])/2)
    assert alternate[1000.] is None and alternate[1400.] is None

# ----------------------------------------------------------------- archive fronts
# Pilot-verification surface (2026-12-14): intra-group Pareto fronts against every
# candidate row, group-key comparability, global (never local top-k) selection,
# checkpoint integrity and the bounded scaling of the reducer.

SPEC_PATH = "examples/systems/two_way_80x50_700_research.yaml"
DRIVER = "faitalpro_10pr320"


def _archive_root(tmp_path: Path, names):
    """A runs/examples root with one exact, usable observation per run name."""
    source = Path(__file__).resolve().parents[2] / "examples/systems"
    for sub in ("driver_ts", "driver_geometry"):
        folder = tmp_path / "examples/systems" / sub
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(source / sub / f"{DRIVER}.yaml", folder)
    design = "abcdef123456"
    for name in names:
        run = tmp_path / "runs" / name
        d = run / "designs" / design
        d.mkdir(parents=True)
        (d / "status.json").write_text(
            '{"ok":true,"key":"abcdef123456-123456789abc-abcdefabcdef"}')
        (d / "design.json").write_text('{"family":"fixture"}')
        (run / "run.json").write_text('{"family":"fixture"}')
        (d / "mesh.msh").write_text("""$MeshFormat
2.2 0 8
$EndMeshFormat
$Nodes
3
1 0 0 0
2 0.2 0 0.26
3 0 0.14 0.26
$EndNodes
$Elements
1
1 2 2 1 1 1 2 3
$EndElements
""")
        f = np.arange(400., 1601., 100.)
        a = np.arange(-30., 31., 5.)
        np.savez(d / "response.npz", freqs_hz=f, h_angles_deg=a, v_angles_deg=a,
                 spl_h_db=np.zeros((len(f), len(a))),
                 spl_v_db=np.zeros((len(f), len(a))))
    return tmp_path, design


def _fake_payload(sha, catalog, *, brief="b1", quality="MAGNITUDE_ONLY",
                  target=None, support_angles=(0.0, 10.0), xo_hz=1000.0,
                  xo_bw=10.0, axes_rows=()):
    """A crafted but structurally real preview receipt (the evaluator is replaced).

    ``axes_rows`` are (vertical_spacing_mm, f3_hz, width_mm, depth_mm) per box; the
    worst-plane error (``xo_bw``) is an XO property, so every candidate in one group
    shares it -- exactly as the real receipt does.
    """
    target = target or {"low_freq_f3_hz_max": 55.0}
    boxes = []
    for i, (spacing, f3, width, depth) in enumerate(axes_rows):
        boxes.append(dict(
            box=dict(external_width_mm=width, external_depth_mm=depth),
            pose=dict(vertical_spacing_mm=spacing), f3_hz=f3,
            assembly_sha256=f"{sha[:8]}-{i:03d}"))
    return {
        "observation_sha256": sha, "catalog": catalog, "brief_id": brief,
        "target": target, "quality": quality,
        "support": {"H": {"source": "stored_spl_h_db",
                          "angles_deg": list(support_angles)},
                    "V": {"source": "stored_spl_v_db",
                          "angles_deg": list(support_angles)}},
        "drivers": [{"driver_id": DRIVER,
                     "crossovers": [dict(hz=xo_hz, band_hz=[900.0, 1000.0, 1100.0],
                                         null_fraction=[0.0, 0.0],
                                         h_db2=float(xo_bw), v_db2=float(xo_bw))],
                     "boxes": boxes}],
    }


def _archive_spec():
    root = Path(__file__).resolve().parents[2]
    return yaml.safe_load((root / SPEC_PATH).read_text(encoding="utf8"))


def _run_archive(tmp_path, names, rows_by_run, *, include_candidates=True,
                 batch_size=3, checkpoints=None, progress=None, **overrides):
    from hornlab_search.system import fixed_preview as fixed, portfolio as P

    spec = _archive_spec()

    def fake_preview(root, body, **kwargs):
        catalog = fixed._catalog_snapshot(Path(root) / "examples/systems", None)
        run = body["run"].split("/")[-1]
        sha = next(iter(obs_shas[run]))
        return dict(_fake_payload(sha, catalog, **rows_by_run[run]),
                    recipe_sha256=fixed._recipe())

    obs_shas = {}
    observations = []
    for name in names:
        asset = fixed.identity.exact_asset(tmp_path / "runs", name, "abcdef123456")
        sha = fixed.identity.observation_digest(asset)
        obs_shas[name] = {sha}
        observations.append(dict(run=name, design="abcdef123456"))
    monkeypatch_target = fixed
    original = monkeypatch_target._preview
    monkeypatch_target._preview = fake_preview
    try:
        return P.preview_archive(tmp_path, observations, spec, limit=8,
                                 batch_size=batch_size, checkpoints=checkpoints,
                                 progress=progress, include_candidates=include_candidates,
                                 **overrides)
    finally:
        monkeypatch_target._preview = original


def test_group_key_is_the_only_comparability_scope():
    """brief / target / quality / support / XO band each split the key; equal inputs merge."""
    out = {"brief_id": "b1", "target": {"low_freq_f3_hz_max": 55.0},
           "quality": "MAGNITUDE_ONLY",
           "support": {"H": {"source": "stored_spl_h_db", "angles_deg": [0.0, 10.0]},
                       "V": {"source": "stored_spl_v_db", "angles_deg": [0.0, 10.0]}}}
    xo = {"hz": 1000.0, "band_hz": [900.0, 1000.0, 1100.0], "null_fraction": [0.0, 0.0]}
    base = portfolio._group_key(out, xo, "sha")
    assert base == portfolio._group_key(dict(out), dict(xo), "sha")
    variants = {
        "brief": (dict(out, brief_id="b2"), xo),
        "target": (dict(out, target={"low_freq_f3_hz_max": 60.0}), xo),
        "quality": (dict(out, quality="EXACT_COMPLEX"), xo),
        "support": (dict(out, support={"H": {"source": "stored_spl_h_db",
                                             "angles_deg": [0.0, 12.0]},
                                       "V": out["support"]["V"]}), xo),
        "xo_hz": (out, dict(xo, hz=1100.0)),
        "xo_band": (out, dict(xo, band_hz=[800.0, 1000.0, 1200.0])),
        "xo_null": (out, dict(xo, null_fraction=[0.0, 0.5])),
    }
    keys = {name: portfolio._group_key(o, x, "sha") for name, (o, x) in variants.items()}
    assert len(set(keys.values()) | {base}) == len(keys) + 1, keys


def test_archive_front_is_global_over_all_group_candidates(tmp_path):
    """The reported front is the non-dominated set over EVERY candidate in the group.

    Observation A contributes 200 mutually non-dominated rows; observation B
    contributes one row that dominates 199 of them.  A local top-k (per-observation
    cap or per-observation front union) would report ~200 rows; the global front is
    exactly the two survivors, and it equals a brute-force comparison.
    """
    names = ("runA", "runB")
    _archive_root(tmp_path, names)
    # axes = [worst-plane dBA (XO-wide), spacing mm, F3 Hz, footprint mm2]
    rows = {
        "runA": dict(xo_bw=10.0,
                     # spacing and footprint trade off, so all 199 are non-dominated
                     axes_rows=[(200.0 + 0.001 * i, 60.0, 1.0, 100000.0 - 0.1 * i)
                                for i in range(199)]
                     + [(1.0, 80.0, 1000.0, 1000.0)]),
        "runB": dict(xo_bw=10.0, axes_rows=[(150.0, 60.0, 1.0, 99980.0)]),
    }
    result = _run_archive(tmp_path, names, rows)
    assert len(result["groups"]) == 1, result["groups"]
    (key, group), = result["groups"].items()
    assert group["pairs"] == 201 and len(group["candidates"]) == 201
    assert len(group["front"]) == 2, len(group["front"])
    assert {tuple(row["axes"]) for row in group["front"]} == {
        (10.0, 1.0, 80.0, 1000000.0), (10.0, 150.0, 60.0, 99980.0)}
    reference = portfolio.bruteset_front(group["candidates"])
    assert {row["placement"] for row in reference} == {
        row["placement"] for row in group["front"]}
    # A per-observation front union (local top-k) would keep ~200 rows, not 2.
    local = set()
    for observation in {row["observation"] for row in group["candidates"]}:
        subset = [row for row in group["candidates"] if row["observation"] == observation]
        local |= {row["placement"] for row in portfolio._preview_front(subset)}
    assert len(local) == 201, len(local)  # 200 (runA) + 1 (runB), no pruning


def test_candidates_are_opt_in_and_receipt_shape_is_unchanged(tmp_path):
    names = ("runA",)
    _archive_root(tmp_path, names)
    rows = {"runA": dict(xo_bw=5.0,
                         axes_rows=[(10.0, 50.0, 400.0, 300.0),
                                    (20.0, 55.0, 420.0, 320.0)])}
    plain = _run_archive(tmp_path, names, rows, include_candidates=False)
    with_rows = _run_archive(tmp_path, names, rows, include_candidates=True)
    assert len(plain["groups"]) == 1, plain["groups"]
    assert len(with_rows["groups"]) == 1, with_rows["groups"]
    group_plain = next(iter(plain["groups"].values()))
    group_rows = next(iter(with_rows["groups"].values()))
    assert set(group_plain) == {"pairs", "front"}
    assert set(group_rows) == {"pairs", "front", "candidates"}
    assert group_rows["pairs"] == len(group_rows["candidates"])
    assert group_rows["front"] == group_plain["front"]
    front_ids = {row["placement"] for row in group_rows["front"]}
    assert front_ids <= {row["placement"] for row in group_rows["candidates"]}


def test_archive_checkpoints_keep_integrity_and_resume_identically(tmp_path):
    names = ("runA", "runB")
    _archive_root(tmp_path, names)
    rows = {
        "runA": dict(xo_bw=5.0, axes_rows=[(10.0, 50.0, 400.0, 300.0),
                                           (20.0, 55.0, 420.0, 320.0)]),
        "runB": dict(xo_bw=5.0, axes_rows=[(9.0, 51.0, 410.0, 310.0)]),
    }
    one_shot = _run_archive(tmp_path, names, rows)
    checkpoint = {}

    def stop(i, n):
        if i == 1:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        _run_archive(tmp_path, names, rows, batch_size=1, checkpoints=checkpoint,
                     progress=stop)
    assert len(checkpoint) == 1
    resumed = _run_archive(tmp_path, names, rows, batch_size=2, checkpoints=checkpoint)
    assert resumed == one_shot
    next(iter(checkpoint.values()))[1]["quality"] = "tampered"
    with pytest.raises(ValueError, match="damaged"):
        _run_archive(tmp_path, names, rows, checkpoints=checkpoint)


def test_front_scaling_is_bounded_quadratic_time_linear_memory():
    """Report time/peak memory against N and pin the bound.

    ``_preview_front`` holds one global front: O(N^2) worst-case time (linear pass
    to 512 rows, then a divide-and-conquer merge that is quadratic in survivors)
    and O(N) live memory.  The input rows are the worst case -- every row is
    non-dominated, so the front equals N and no pruning hides the cost.
    """
    table = portfolio.front_scaling_table((128, 256, 512, 1024, 2048), repeats=2)
    assert [row["rows"] for row in table] == [128, 256, 512, 1024, 2048]
    assert all(row["front_rows"] == row["rows"] for row in table), table
    assert [row["path"] for row in table] == ["linear_nds", "linear_nds", "linear_nds",
                                             "divide_and_conquer", "divide_and_conquer"]
    by_n = {row["rows"]: row for row in table}
    # Quadratic bound: doubling N may cost at most 8x (4x expected, headroom for noise).
    for small, large in ((128, 256), (256, 512), (512, 1024), (1024, 2048)):
        assert by_n[large]["seconds"] <= 8.0 * by_n[small]["seconds"] + 0.01, (small, large)
    # Linear memory bound: peak bytes per row must not grow with N.
    assert all(row["peak_bytes_per_row"] <= 20000 for row in table), table
    assert by_n[2048]["peak_bytes_per_row"] <= 2.0 * by_n[128]["peak_bytes_per_row"], table
    # The reference set and the reported reducer agree on both paths.
    for n in (300, 600):
        rows = portfolio._scaling_rows(n)
        assert [r["id"] for r in portfolio._preview_front(rows)] == \
            [r["id"] for r in portfolio.bruteset_front(rows)]


# --------------------------------------------------------------------------- cohort discovery
def _cohort_assets(tmp_path: Path, specs):
    """In-memory assets under ``tmp_path/runs`` with distinct designs and buckets."""
    assets = []
    for index, (family, brief) in enumerate(specs):
        aid = f"asset{index:02d}"
        run = tmp_path / "runs" / f"20261214T0000{index:02d}Z-screen-{aid}"
        assets.append(C.HornAsset(
            asset_id=aid, design_hash=f"design{index:04d}", response_path=f"nonvirtual/{aid}/response.npz",
            mesh_path=None, geometry=C.GeometryMetadata(
                family=family, brief_id=brief, run_dir=str(run)),
            available_fields=frozenset({"p_balloon", "freqs_hz"}),
            quality="MAGNITUDE_ONLY", freqs_hz=(700.0, 1000.0, 1300.0), source_basis=None))
    return assets


def _inventory(tmp_path, assets):
    return HA.InventoryResult(str(tmp_path / "runs"), 1, len(assets), 0, 0, tuple(assets))


def test_select_cohort_is_deterministic_bounded_and_disclosed(tmp_path, monkeypatch):
    from hornlab_search.system import preview_identity as ids_mod

    specs = ([("OSSE", "b1")] * 4 + [("FREEFORM", "b2")] * 3
             + [("R-OSSE", "b3")] * 2 + [("FREEFORM", "b1")] * 2)
    assets = _cohort_assets(tmp_path, specs)
    monkeypatch.setattr(portfolio.HA, "inventory_runs",
                        lambda root, limit=None: _inventory(tmp_path, assets))
    monkeypatch.setattr(ids_mod, "observation_digest",
                        lambda asset: f"digest-{asset.asset_id}")
    first = portfolio.select_cohort(tmp_path, n=6)
    second = portfolio.select_cohort(tmp_path, n=6)
    assert first["policy"] == portfolio.COHORT_POLICY_ID
    assert first["policy_sha256"] == second["policy_sha256"]
    assert [o["observation_digest"] for o in first["observations"]] == \
        [o["observation_digest"] for o in second["observations"]]
    assert first["n"] == 6 and len(first["observations"]) == 6
    assert len({o["design"] for o in first["observations"]}) == 6, "one occurrence per design"
    assert len({o["bucket"] for o in first["observations"]}) >= 2, "round-robin spans buckets"
    assert all(o["run"].startswith("2026") and "\\" not in o["run"] for o in first["observations"])
    # A different n is a different cohort identity, and out-of-range requests refuse.
    assert portfolio.select_cohort(tmp_path, n=7)["policy_sha256"] != first["policy_sha256"]
    for bad in (0, 25, -1):
        with pytest.raises(ValueError, match="1-24 cohort"):
            portfolio.select_cohort(tmp_path, n=bad)
    # A window that cannot supply n distinct designs refuses instead of returning fewer.
    with pytest.raises(ValueError, match="supplies 11"):
        portfolio.select_cohort(tmp_path, n=12)


def test_archive_discovery_projects_no_evidence_and_is_single_flight(tmp_path, monkeypatch):
    cohort = {"policy": portfolio.COHORT_POLICY_ID, "policy_sha256": "p" * 64,
              "inventory_sha256": "i" * 64, "n": 1, "scan_limit": 200,
              "observations": [{"run": "r1", "design": "d1", "asset_id": "a1",
                                "observation_digest": "obs1", "family": "OSSE",
                                "brief_id": "b1", "bucket": "OSSE|b1",
                                "quality": "MAGNITUDE_ONLY",
                                "freq_lo_hz": 700.0, "freq_hi_hz": 1300.0}]}
    monkeypatch.setattr(portfolio, "select_cohort", lambda root, **kw: cohort)
    captured = {}

    def fake_preview(root, observations, spec, **kwargs):
        captured.update(kwargs)
        captured["observations"] = observations
        # The process-wide lock must reject a re-entrant call, not stack a second preview.
        with pytest.raises(ValueError, match="already running"):
            portfolio.archive_discovery(root, {"n": 1, "spec": spec})
        return {"evidence": {"obs1": {"secret": "payload"}}, "refused": [],
                "duplicate_observations": 0,
                "groups": {"k1": {"pairs": 3, "front": [
                    {"placement": "asm1", "driver": "drv", "hz": 900.0,
                     "axes": [1.0, 200.0, 40.0, 100000.0], "observation": "obs1"}]}}}

    monkeypatch.setattr(portfolio, "preview_archive", fake_preview)
    out = portfolio.archive_discovery(tmp_path, {"n": 1, "spec": {"mode": "fixed_horn"}})
    assert "evidence" not in out and "secret" not in json.dumps(out)
    assert out["counts"] == {"observations": 1, "groups": 1, "pairs": 3, "front_rows": 1,
                             "unique_assemblies_global": 1, "refused": 0}
    assert out["groups"][0]["front"][0]["placement"] == "asm1"
    assert out["cohort"]["policy_sha256"] == "p" * 64
    assert out["sources"]["obs1"]["run"] == "r1"
    assert 0.0 < captured["budget_s"] <= 120.0, "the preview gets only the remaining budget"
    assert captured["limit"] == 8
    assert captured["placement_profile"] == "freestanding"
    assert out["request"]["placement_policy_id"].startswith("geometry_first_placement_")
    assert any("No job is created" in note for note in out["notes"])

    with pytest.raises(ValueError, match="needs a system spec"):
        portfolio.archive_discovery(tmp_path, {"n": 1})


def test_discovery_bounds_its_public_request_inputs(tmp_path: Path) -> None:
    """A POST cannot ask for an unbounded scan, an out-of-range cohort or budget."""
    spec = {"mode": "fixed_horn"}
    for bad in (None, 0, -3, portfolio.COHORT_SCAN_LIMIT_MAX + 1, "200", 200.5, True):
        with pytest.raises(ValueError, match="scan limit"):
            portfolio.archive_discovery(tmp_path, {"spec": spec, "scan_limit": bad})
    for bad_n in (0, 25, -1, "12", 12.0, True):
        with pytest.raises(ValueError, match="1-24"):
            portfolio.archive_discovery(tmp_path, {"n": bad_n, "spec": spec})
    for bad_budget in (4.9, 900.1, "120", None, True):
        with pytest.raises(ValueError, match="5-900"):
            portfolio.archive_discovery(tmp_path, {"spec": spec, "budget_s": bad_budget})


def test_select_cohort_cooperative_deadline_and_internal_full_scan(tmp_path, monkeypatch):
    """Selection shares the request deadline; the library keeps its explicit full scan."""
    from hornlab_search.system import preview_identity as ids_mod

    assets = _cohort_assets(tmp_path, [("OSSE", "b1"), ("FREEFORM", "b2")])
    monkeypatch.setattr(ids_mod, "observation_digest", lambda asset: f"digest-{asset.asset_id}")
    seen: list[int | None] = []

    def inventory(root, limit=None):
        seen.append(limit)
        time.sleep(0.05)
        return _inventory(tmp_path, assets)

    monkeypatch.setattr(portfolio.HA, "inventory_runs", inventory)
    with pytest.raises(TimeoutError, match="deadline"):
        portfolio.select_cohort(tmp_path, n=1, deadline=time.monotonic() - 1.0)
    assert seen == [], "an expired deadline refuses before the scan starts"
    with pytest.raises(TimeoutError, match="deadline"):
        portfolio.select_cohort(tmp_path, n=1, deadline=time.monotonic() + 0.01)
    assert seen == [200], "the scan itself is charged to the cooperative budget"
    out = portfolio.select_cohort(tmp_path, n=1, scan_limit=None)
    assert out["scan_limit"] is None and seen[-1] is None, "internal research keeps None"


def _one_row_cohort(sha: str = "obs1", asset_id: str = "assetA") -> dict:
    return {"policy": portfolio.COHORT_POLICY_ID, "policy_sha256": "p" * 64,
            "inventory_sha256": "i" * 64, "n": 1, "scan_limit": 200,
            "runs_scanned": 1, "assets_total": 1, "buckets": [], "rejected": [],
            "observations": [{"run": "runA", "design": "abcdef123456", "asset_id": asset_id,
                              "observation_digest": sha, "family": "fixture", "brief_id": "b1",
                              "bucket": "fixture|b1", "quality": "MAGNITUDE_ONLY",
                              "freq_lo_hz": 400.0, "freq_hi_hz": 1600.0}]}


def test_discovery_rejects_an_occurrence_that_changed_after_selection(tmp_path, monkeypatch):
    """The selected occurrence digest must be the evaluated one, byte-for-byte."""
    from hornlab_search.system import fixed_preview as fixed

    _archive_root(tmp_path, ("runA",))
    asset = fixed.identity.exact_asset(tmp_path / "runs", "runA", "abcdef123456")
    selected_sha = fixed.identity.observation_digest(asset)
    monkeypatch.setattr(portfolio, "select_cohort",
                        lambda root, **kw: _one_row_cohort(selected_sha, asset.asset_id))

    def fake_preview(root, body, **kwargs):
        current = fixed.identity.exact_asset(Path(root) / "runs", body["run"], body["design"],
                                             body.get("asset_id"))
        sha = fixed.identity.observation_digest(current)
        catalog = fixed._catalog_snapshot(Path(root) / "examples/systems", None)
        return dict(_fake_payload(sha, catalog, axes_rows=[(10.0, 50.0, 400.0, 300.0)]),
                    recipe_sha256=fixed._recipe())

    monkeypatch.setattr(fixed, "_preview", fake_preview)
    spec = _archive_spec()
    ok = portfolio.archive_discovery(tmp_path, {"n": 1, "spec": spec, "budget_s": 60})
    assert ok["counts"] == {"observations": 1, "groups": 1, "pairs": 1, "front_rows": 1,
                            "unique_assemblies_global": 1, "refused": 0}
    assert ok["sources"][selected_sha]["run"] == "runA"
    assert ok["groups"][0]["front"][0]["observation"] == selected_sha

    response = tmp_path / "runs" / "runA" / "designs" / "abcdef123456" / "response.npz"
    with np.load(response) as stored:
        data = {name: stored[name] for name in stored.files}
    data["spl_h_db"] = data["spl_h_db"] + 0.5
    np.savez(response, **data)
    with pytest.raises(ValueError, match="changed between selection and evaluation"):
        portfolio.archive_discovery(tmp_path, {"n": 1, "spec": spec, "budget_s": 60})


def test_discovery_fails_closed_on_unreadable_or_collapsed_cohort_rows(tmp_path, monkeypatch):
    spec = {"mode": "fixed_horn"}
    monkeypatch.setattr(portfolio, "select_cohort", lambda root, **kw: _one_row_cohort())
    # Refused row whose real identity cannot be re-read (no such run in tmp_path) -> changed.
    body = {"evidence": {}, "refused": [{"run": "runA", "design": "abcdef123456",
                                         "reason": "gone"}],
            "duplicate_observations": 0, "groups": {}}
    monkeypatch.setattr(portfolio, "preview_archive", lambda *a, _out=body, **k: _out)
    with pytest.raises(ValueError, match="changed between selection and evaluation"):
        portfolio.archive_discovery(tmp_path, {"n": 1, "spec": spec})
    # Collapsed input set (duplicate evaluation of one digest) -> fail closed.
    body = {"evidence": {"obs1": {}}, "refused": [], "duplicate_observations": 1,
            "groups": {}}
    monkeypatch.setattr(portfolio, "preview_archive", lambda *a, _out=body, **k: _out)
    with pytest.raises(ValueError, match="did not account for every selected occurrence"):
        portfolio.archive_discovery(tmp_path, {"n": 1, "spec": spec})


def test_discovery_reports_a_legitimate_preview_refusal(tmp_path, monkeypatch):
    """An unchanged selected occurrence that the evaluator refuses is reported, not fatal."""
    from hornlab_search.system import fixed_preview as fixed

    _archive_root(tmp_path, ("runA",))
    asset = fixed.identity.exact_asset(tmp_path / "runs", "runA", "abcdef123456")
    selected_sha = fixed.identity.observation_digest(asset)
    monkeypatch.setattr(portfolio, "select_cohort",
                        lambda root, **kw: _one_row_cohort(selected_sha, asset.asset_id))
    monkeypatch.setattr(portfolio, "preview_archive", lambda *a, **k: {
        "evidence": {}, "duplicate_observations": 0, "groups": {},
        "refused": [{"run": "runA", "design": "abcdef123456", "asset_id": asset.asset_id,
                     "reason": "no stored mesh.msh"}]})
    out = portfolio.archive_discovery(tmp_path, {"n": 1, "spec": {"mode": "fixed_horn"}})
    assert out["counts"] == {"observations": 1, "groups": 0, "pairs": 0, "front_rows": 0,
                             "unique_assemblies_global": 0, "refused": 1}
    assert out["sources"][selected_sha]["run"] == "runA"
    assert out["refused"][0]["reason"] == "no stored mesh.msh"


def test_discovery_timeout_is_bounded_and_releases_the_lock(tmp_path, monkeypatch):
    spec = {"mode": "fixed_horn"}

    def late(*args, **kwargs):
        raise TimeoutError("late")

    monkeypatch.setattr(portfolio, "select_cohort", lambda root, **kw: _one_row_cohort())
    monkeypatch.setattr(portfolio, "preview_archive", late)
    with pytest.raises(ValueError, match="120 s budget"):
        portfolio.archive_discovery(tmp_path, {"n": 1, "spec": spec})
    monkeypatch.setattr(portfolio, "select_cohort",
                        lambda root, **kw: (_ for _ in ()).throw(TimeoutError("late")))
    with pytest.raises(ValueError, match="120 s budget"):
        portfolio.archive_discovery(tmp_path, {"n": 1, "spec": spec})
    # A refusal must release the single-flight guard: the retry is served, not blocked.
    monkeypatch.setattr(portfolio, "select_cohort", lambda root, **kw: _one_row_cohort())
    monkeypatch.setattr(portfolio, "preview_archive", lambda *a, **k: {
        "evidence": {"obs1": {}}, "refused": [], "duplicate_observations": 0, "groups": {}})
    retried = portfolio.archive_discovery(tmp_path, {"n": 1, "spec": spec})
    assert retried["counts"]["observations"] == 1 and retried["counts"]["groups"] == 0
