"""Exact offline run with a magnitude-only fixture, real catalog and real API handler."""
import json
import shutil
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from hornlab_search.system import fixed_preview as P
from hornlab_search.gui.server import App

DRIVER = "faitalpro_10pr320"


@pytest.fixture
def request_data(tmp_path):
    source = P.W.REPO_ROOT / "examples/systems"
    for sub in ("driver_ts", "driver_geometry"):
        folder = tmp_path / "examples/systems" / sub
        folder.mkdir(parents=True)
        shutil.copy(source / sub / f"{DRIVER}.yaml", folder)
    spec = yaml.safe_load((source / "two_way_80x50_700_research.yaml").read_text())
    run = tmp_path / "runs/old/fixture"
    d = run / "designs/abcdef123456"
    d.mkdir(parents=True)
    (d / "status.json").write_text('{"ok":true,"key":"abcdef123456-123456789abc-abcdefabcdef"}')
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
    spl = np.zeros((len(f), len(a)))
    np.savez(d / "response.npz", freqs_hz=f, h_angles_deg=a, v_angles_deg=a,
             spl_h_db=spl, spl_v_db=spl)
    return dict(run="old/fixture", design=d.name, spec=spec)


def test_pure_api_matches_cli_and_preserves_controls(request_data, tmp_path):
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    out = P.preview(tmp_path, request_data)
    link = App.post(SimpleNamespace(root=tmp_path), "/api/hw/fixed-asset",
                    {k: request_data[k] for k in ("run", "design")})
    assert link["preview_only"] and link["asset_id"] == out["asset_id"]
    row, = out["drivers"]
    assert row["representative"]["pose"]["status"] == "UNPROVEN"
    assert row["counts"]["pairs"] == len(row["boxes"]) * len(row["crossovers"]) > 0
    assert all(b["per_volt"]["samples"] == 241 and b["f3_hz"] <= 55 for b in row["boxes"])
    assert len({b["assembly_sha256"] for b in row["boxes"]}) == len(row["boxes"])
    assert out["quality"] == "MAGNITUDE_ONLY"
    json.dumps(out, allow_nan=False)
    web = App.post(SimpleNamespace(root=tmp_path), "/api/hw/fixed-preview", request_data)
    row.pop("boxes")
    assert web == out
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_one_sided_xo_refused(request_data, tmp_path):
    path = next(tmp_path.rglob("response.npz"))
    with np.load(path) as z:
        changes = {k: z[k] for k in z.files}
    changes["freqs_hz"] = np.array([900., 1000., 1100.])
    np.savez(path, **{k: v[:3] if k.startswith("spl_") else v for k, v in changes.items()})
    request_data["spec"]["dsp"]["xo_hz_range"] = [899, 901]
    row, = P.preview(tmp_path, request_data)["drivers"]
    assert row["counts"]["pairs"] == 0 and not row["crossovers"]
    assert "incomplete crossover" in str(row["reasons"])


@pytest.mark.parametrize("bad", [dict(drivers=[]), dict(drivers=["../"]), dict(launch=True),
                                  dict(asset_id="0"*16), dict(run="missing")])
def test_bad_request(request_data, tmp_path, bad):
    with pytest.raises((ValueError, FileNotFoundError)):
        P.web_preview(tmp_path, {**request_data, **bad})


def test_undercoverage_and_zero_result(request_data, tmp_path):
    spec = request_data["spec"]
    spec["target"]["listening_angle_h_deg"] = [-45, 45]
    with pytest.raises(ValueError, match="support"):
        P.preview(tmp_path, request_data)
    spec["target"]["listening_angle_h_deg"] = [-30, 30]
    spec["cabinet"]["net_volume_l_range"] = [800, 900]
    row, = P.preview(tmp_path, request_data)["drivers"]
    assert row["representative"] is None and row["reasons"]["empty enclosure sample"]


def test_catalog_mismatch(request_data, tmp_path):
    path = tmp_path / "examples/systems/driver_geometry" / (DRIVER + ".yaml")
    path.write_text(path.read_text(encoding="utf8").replace(DRIVER, "another_driver"), encoding="utf8")
    row, = P.preview(tmp_path, request_data)["drivers"]
    assert row["representative"] is None and "identity" in str(row["reasons"])


def test_busy_and_changed_input(request_data, tmp_path, monkeypatch):
    with P._SLOT, pytest.raises(ValueError, match="busy"):
        P.web_preview(tmp_path, request_data)
    keys = iter(["first", "second"])
    monkeypatch.setattr(P.identity, "observation_digest", lambda _: next(keys))
    with pytest.raises(ValueError, match="changed"):
        P.web_preview(tmp_path, request_data)


def test_archive_parity_resume_and_budget_independent_geometry(tmp_path, request_data):
    from hornlab_search.system.portfolio import preview_archive
    b = request_data
    first = P.preview(tmp_path, b, limit=14)
    single = dict(run=b["run"], design=b["design"])
    spec = dict(b["spec"], mode="horn_portfolio")
    one = preview_archive(tmp_path, [single], spec, limit=14)
    assert one["evidence"] == {first["observation_sha256"]: first}
    small = P.preview(tmp_path, b, limit=8)
    assert small["request_sha256"] != first["request_sha256"]
    assert set(x["assembly_sha256"] for x in small["drivers"][0]["boxes"]) <= {
        x["assembly_sha256"] for x in first["drivers"][0]["boxes"]}
    items = [single, single, dict(single, run="missing")]
    for name in ("other", "third"):
        shutil.copytree(tmp_path / "runs" / b["run"], tmp_path / "runs" / name)
        items.append(dict(single, run=name))
    checkpoint = {}

    def stop(i, n):
        if i == 1:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        preview_archive(tmp_path, items, spec, batch_size=1, checkpoints=checkpoint, progress=stop)
    assert len(checkpoint) == 1
    restored = preview_archive(tmp_path, items, spec, batch_size=3, checkpoints=checkpoint)
    assert restored["duplicate_observations"] == 1 and len(restored["refused"]) == 1
    assert len(restored["evidence"]) == 3
    assert restored == preview_archive(tmp_path, items[::-1], spec, batch_size=1)
    assert restored == preview_archive(tmp_path, items, spec, batch_size=len(items))
    next(iter(checkpoint.values()))[1]["quality"] = "tampered"
    with pytest.raises(ValueError, match="damaged"):
        preview_archive(tmp_path, items, spec, checkpoints=checkpoint)


def test_global_front_keeps_ties_and_late_improvements():
    from hornlab_search.system.portfolio import _preview_front
    rows = [dict(id=i, axes=[2, 2, 2, 2]) for i in range(520)]
    rows.extend([dict(id=521, axes=[2, 1, 2, 2]), dict(id=522, axes=[2, 1, 2, 2]),
                 dict(id=523, axes=[1, 2, 2, 2])])
    assert _preview_front(rows) == rows[-3:]
    assert _preview_front(rows[::-1]) == rows[-3:][::-1]


def test_archive_front_matches_bruteforce_over_every_group_candidate(tmp_path, request_data):
    """The pilot's one NOT TESTED item: intra-group fronts vs ALL candidate rows.

    ``include_candidates=True`` exposes the exact rows each front was computed from, so
    this compares the reducer's output against an independent O(N^2) non-dominated set
    over every candidate of every group -- no bucket key and no axis list is rebuilt
    here.  The three observations are identical copies, so their rows share one group
    key per XO band and the front must span more than one source run.
    """
    from hornlab_search.system import portfolio

    b = request_data
    names = ["old/fixture", "other", "third"]
    for name in names[1:]:
        shutil.copytree(tmp_path / "runs" / b["run"], tmp_path / "runs" / name)
    for name in names:
        (tmp_path / "runs" / name / "run.json").write_text(
            '{"family":"fixture","config":{"brief":{"name":"fixture_brief"}}}')
    items = [dict(run=name, design=b["design"]) for name in names]
    spec = dict(b["spec"], mode="horn_portfolio")
    out = portfolio.preview_archive(tmp_path, items, spec, limit=8,
                                    include_candidates=True)
    assert not out["refused"], out["refused"]
    assert len(out["evidence"]) == 3 and out["groups"]
    seen = set()
    for key, group in out["groups"].items():
        assert group["pairs"] == len(group["candidates"]) > 0
        # one group == one (brief, target, quality, support, XO band) key
        assert len({row["hz"] for row in group["candidates"]}) == 1, key
        assert len({row["observation"] for row in group["candidates"]}) >= 2, \
            "identical observations must merge into one comparable group"
        reference = portfolio.bruteset_front(group["candidates"])
        assert {row["placement"] for row in reference} == \
            {row["placement"] for row in group["front"]}, key
        assert len(group["front"]) <= group["pairs"]
        rows = {(row["observation"], row["placement"], row["hz"])
                for row in group["candidates"]}
        assert not (rows & seen), "a candidate row may belong to exactly one group"
        seen |= rows
    # no local top-k: the reported front is the front of the whole group, never a cap
    assert all(len(group["front"]) == len(portfolio.bruteset_front(group["candidates"]))
               for group in out["groups"].values())
