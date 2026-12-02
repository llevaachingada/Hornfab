"""Horn Explorer size backfill (WP15): authoritative dims from a stored mesh, CPU-only.

Every fixture is synthetic under ``tmp_path``: no solver, no mesher, no GPU, no job, and no real
run directory is opened. The mesh is a hand-written ASCII MSH 2.2 quarter domain, so the expected
mirrored extents are arithmetic, not observations.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from hornlab_search.explorer import size_backfill as SB

# A quarter-domain ("quadrants 1" -> yz+xz) mesh in metres: x 0..0.2, y 0..0.14, z -0.003..0.10.
# Mirrored full extents = 400.0 x 280.0 x 103.0 mm.
MESH_TEXT = """$MeshFormat
2.2 0 8
$EndMeshFormat
$PhysicalNames
1
2 1 "wall"
$EndPhysicalNames
$Nodes
4
1 0 0 -0.003
2 0.2 0 -0.003
3 0.2 0.14 0.1
4 0 0.14 0.1
$EndNodes
$Elements
2
1 2 2 1 1 1 2 3
2 2 2 1 1 1 3 4
$EndElements
"""
BBOX_M = [0.0, 0.0, -0.003, 0.2, 0.14, 0.1]
EXPECTED_MM = [400.0, 280.0, 103.0]


def _design(root: Path, rel: str, *, mesh_text: str | None = MESH_TEXT, meta=None, status=None):
    d = root / rel
    d.mkdir(parents=True)
    if mesh_text is not None:
        (d / "mesh.msh").write_text(mesh_text, encoding="utf-8", newline="\n")
    if meta is not None:
        (d / "mesh_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    if status is not None:
        (d / "status.json").write_text(json.dumps(status), encoding="utf-8")
    return d


def _meta(*, quadrants="1", plane="yz+xz", bbox=BBOX_M, mesher_quadrants=None, mounting=None):
    meta = {"key": "k", "result": {"path": "mesh.msh", "n_triangles": 2, "n_dof": None,
                                  "quadrants": quadrants, "symmetry_plane": plane,
                                  "res_mm": {"mouth": 7.0, "rear": 7.0, "throat": 3.5},
                                  "bbox_m": list(bbox), "seconds": 0.1}}
    if mesher_quadrants is not None:
        meta["mesher_config"] = {"mesh": {"quadrants": mesher_quadrants}}
    if mounting is not None:
        meta["mounting"] = mounting
    return meta


def _ndjson(root: Path, run_rel: str, rows: list[dict]) -> None:
    p = root / run_rel / "search.ndjson"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")


def _row(h: str, *, quadrants="1", plane="yz+xz", **extra) -> dict:
    return {"n": 0, "design_hash": h, "quadrants": quadrants, "symmetry_plane": plane, **extra}


def _tree_digest(root: Path) -> dict:
    return {str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def test_authority_from_search_ndjson_when_mesh_meta_is_absent(tmp_path):
    """The 1,839-row case: no mesh_meta.json, symmetry from the run's recorded row."""
    h = "aaaaaaaaaaaa"
    _design(tmp_path, f"runs/r1/designs/{h}")                       # mesh.msh only
    _ndjson(tmp_path, "runs/r1", [_row(h, mode="screen")])

    out = SB.recover_observation_size(tmp_path, "runs/r1", None, h)

    assert out["status"] == "ok"
    assert out["dims_mm"] == pytest.approx(EXPECTED_MM, abs=1e-9)
    assert out["dims_source"] == "mesh_bbox_backfill"
    p = out["provenance"]
    assert p["symmetry_source"] == "search_ndjson"
    assert p["quadrants"] == "1" and p["symmetry_plane"] == "yz+xz"
    assert p["mesh_meta_present"] is False
    assert p["scope"] == "unknown"                                  # nothing recorded a scope
    assert "product-fit claim" in out["reason"]


def test_refuses_without_recorded_symmetry(tmp_path):
    """No mesh_meta and no usable search.ndjson row: refuse, never guess a plane."""
    h = "bbbbbbbbbbbb"
    _design(tmp_path, f"runs/r2/designs/{h}")
    _ndjson(tmp_path, "runs/r2", [{"n": 0, "design_hash": h, "quadrants": None, "symmetry_plane": None}])

    out = SB.recover_observation_size(tmp_path, "runs/r2", None, h)

    assert out["status"] == "unavailable" and out["dims_mm"] is None
    assert out["provenance"]["mesh_sha256"] is None                 # refused before measuring
    assert "no recorded symmetry" in out["reason"]

    # No search.ndjson at all is the same refusal, not a bbox-sign heuristic.
    h2 = "cccccccccccc"
    _design(tmp_path, f"runs/r2/designs/{h2}")
    out2 = SB.recover_observation_size(tmp_path, "runs/r2", None, h2)
    assert out2["status"] == "unavailable" and "no recorded symmetry" in out2["reason"]


def test_unknown_quadrant_value_is_refused(tmp_path):
    """A recorded value outside SYMMETRY_PLANE is an explicit refusal, not a silent default."""
    h = "dddddddddddd"
    _design(tmp_path, f"runs/r3/designs/{h}")
    _ndjson(tmp_path, "runs/r3", [_row(h, quadrants="24", plane=None)])

    out = SB.recover_observation_size(tmp_path, "runs/r3", None, h)

    assert out["status"] == "unavailable" and out["dims_mm"] is None
    assert "SYMMETRY_PLANE" in out["reason"] and "24" in out["reason"]


def test_conflict_when_mesh_meta_disagrees_with_recorded_quadrants(tmp_path):
    """mesh_meta says yz+xz ("1"), the run row says yz ("14"): refuse, do not pick one."""
    h = "eeeeeeeeeeee"
    _design(tmp_path, f"runs/r4/designs/{h}", meta=_meta())
    _ndjson(tmp_path, "runs/r4", [_row(h, quadrants="14", plane="yz")])

    out = SB.recover_observation_size(tmp_path, "runs/r4", None, h)

    assert out["status"] == "conflict" and out["dims_mm"] is None
    assert out["provenance"]["mesh_sha256"] is None
    assert "disagree" in out["reason"]


def test_mesh_sha_provenance_and_recorded_scope(tmp_path):
    """sha256 of the exact mesh bytes; scope only from recorded evidence; agreeing sources agree."""
    h = "ffffffffffff"
    rel = f"runs/r5/designs/{h}"
    d = _design(tmp_path, rel, meta=_meta(mesher_quadrants="1", mounting={"normalized": {}}),
                status={"mode": "screen", "size_feasibility": {"surface_scope": "mounted_solve_domain"}})
    _ndjson(tmp_path, "runs/r5", [_row(h)])

    out = SB.recover_observation_size(tmp_path, "runs/r5", rel, h)

    assert out["status"] == "ok"
    assert out["dims_mm"] == pytest.approx(EXPECTED_MM, abs=1e-9)
    assert set(out["provenance"]) == {"mesh_sha256", "mesh_path", "symmetry_source", "quadrants",
                                      "symmetry_plane", "scope", "mesh_meta_present"}
    p = out["provenance"]
    assert p["mesh_sha256"] == hashlib.sha256((d / "mesh.msh").read_bytes()).hexdigest()
    assert p["mesh_path"] == f"{rel}/mesh.msh"
    assert p["symmetry_source"] == "mesh_meta"                  # mesh_meta outranks the run row
    assert p["quadrants"] == "1" and p["symmetry_plane"] == "yz+xz"
    assert p["mesh_meta_present"] is True
    assert p["scope"] == "mounted_solve_domain"                 # read from status.json, not assumed
    assert "recorded sources agree" in out["reason"]


def test_scope_is_unknown_without_a_recorded_scope(tmp_path):
    """A mesh_meta without a mounting echo does NOT become "freestanding" by inference."""
    h = "111111111111"
    _design(tmp_path, f"runs/r6/designs/{h}", meta=_meta(), status={"mode": "screen"})
    _ndjson(tmp_path, "runs/r6", [_row(h)])

    out = SB.recover_observation_size(tmp_path, "runs/r6", None, h)

    assert out["status"] == "ok"
    assert out["provenance"]["scope"] == "unknown"
    assert "unknown" in out["reason"] and "solve-domain" in out["reason"]


def test_ledger_dims_are_never_overwritten(tmp_path):
    """Steady state: a present ledger value wins, is returned as-is, and no mesh is read."""
    h = "222222222222"
    _design(tmp_path, f"runs/r7/designs/{h}")          # the mesh would say 400 x 280 x 103 mm

    out = SB.recover_observation_size(tmp_path, "runs/r7", None, h,
                                      ledger_dims=[452.0, 294.0, 304.0],
                                      ledger_dims_source="declared_symmetry")

    assert out["status"] == "ok"
    assert out["dims_mm"] == [452.0, 294.0, 304.0]
    assert out["dims_source"] == "declared_symmetry"
    assert out["provenance"]["mesh_sha256"] is None      # nothing was read
    assert out["provenance"]["symmetry_source"] == "ledger_row"
    assert "not overwritten" in out["reason"]

    # Even with no artifact at all: a ledger value needs no disk read.
    out2 = SB.recover_observation_size(tmp_path, "runs/does-not-exist", None, "000000000000",
                                      ledger_dims=(300.0, 200.0, 150.0))
    assert out2["status"] == "ok" and out2["dims_mm"] == [300.0, 200.0, 150.0]
    assert out2["provenance"]["mesh_path"] is None


def test_validate_against_metadata_agrees_with_mesh_meta(tmp_path):
    """The reference is mesh_meta's own bbox+plane: both sides are the same measurement."""
    h1, h2 = "333333333333", "444444444444"
    _design(tmp_path, f"runs/r8/designs/{h1}", meta=_meta(), status={"mode": "screen"})
    _design(tmp_path, f"runs/r8/designs/{h2}", meta=_meta(quadrants="1234", plane=None))
    _ndjson(tmp_path, "runs/r8", [_row(h1), _row(h2, quadrants="1234", plane=None)])

    out = SB.validate_against_metadata(tmp_path, [("runs/r8", h1), ("runs/r8", h2)], cap=40)

    assert out["sampled"] == 2 and out["matched"] == 2 and out["mismatched"] == 0
    assert out["failures"] == []
    assert out["max_abs_diff_mm"] == pytest.approx(0.0, abs=1e-9)


def test_validate_reports_refusals_and_honours_cap(tmp_path):
    """A missing mesh_meta and a disputed symmetry are failures with reasons, not silent drops."""
    h1, h2, h3 = "555555555555", "666666666666", "777777777777"
    _design(tmp_path, f"runs/r9/designs/{h1}", meta=_meta(), status={"mode": "screen"})
    _design(tmp_path, f"runs/r9/designs/{h2}", meta=_meta())        # no status.json: fine for sizing
    _design(tmp_path, f"runs/r9/designs/{h3}")                      # no mesh_meta -> not a sample
    _ndjson(tmp_path, "runs/r9", [_row(h1), _row(h2, quadrants="14", plane="yz")])

    full = SB.validate_against_metadata(tmp_path, [("runs/r9", h1), ("runs/r9", h2), ("runs/r9", h3)],
                                       cap=10)
    assert full["sampled"] == 3 and full["matched"] == 1 and full["mismatched"] == 2
    reasons = {f["design_hash"]: (f["status"], f["reason"]) for f in full["failures"]}
    assert reasons[h2][0] == "conflict" and "disagree" in reasons[h2][1]
    assert reasons[h3][0] == "unavailable" and "mesh_meta.json" in reasons[h3][1]

    capped = SB.validate_against_metadata(tmp_path, [("runs/r9", h1), ("runs/r9", h2),
                                                     ("runs/r9", h3)], cap=1)
    assert capped["sampled"] == 1 and capped["matched"] == 1


def test_recovery_reads_are_read_only(tmp_path):
    """No source byte changes across either API, refusals included."""
    h1, h2 = "888888888888", "999999999999"
    _design(tmp_path, f"runs/ra/designs/{h1}", meta=_meta(), status={"mode": "screen"})
    _design(tmp_path, f"runs/ra/designs/{h2}")
    _ndjson(tmp_path, "runs/ra", [_row(h1), _row(h2, quadrants="14", plane="yz")])
    before = _tree_digest(tmp_path)

    for h in (h1, h2):
        SB.recover_observation_size(tmp_path, "runs/ra", None, h)
    SB.recover_observation_size(tmp_path, "runs/ra", None, h2, ledger_dims=[1.0, 2.0, 3.0])
    SB.validate_against_metadata(tmp_path, [("runs/ra", h1), ("runs/ra", h2)])

    assert _tree_digest(tmp_path) == before
