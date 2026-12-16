"""Explicit (stored point-grid) geometry through the installed session -- CPU only.

An explicit case builds its horn from the caller's arrays, not from the design recipe, so its
physical identity must carry the arrays' content digest.  These tests cover the session seams:
selection validation, the pose refusal when the arrays' own surface is missing, and the threading
of ``explicit_geometry`` into both the builder and the physical-input builder.  Nothing meshes,
solves or writes a stored run.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from conftest import requires_local_path
from hornlab_search.config import load_config
from hornlab_search.search import speaker_fitness as sf
from hornlab_search.system import installed_session as S
from hornlab_search.system import speaker_solve as ss

REPO = Path(__file__).resolve().parents[2]
CABINET_REL = "system_runs/two_way_library/cabinets/12in/exterior.msh"
CABINET = REPO / CABINET_REL
DH = "abcdef123456"


@dataclasses.dataclass
class _Design:
    design_hash: str

    def hash(self) -> str:
        return self.design_hash


def _cfg_with_declared_span(span: str | None):
    """A resolved config whose generator declares ``span`` (``None`` = the quarter default)."""
    base = load_config(REPO / "examples" / "search_smoke.yaml")
    brief = {
        "name": "explicit_geometry_test_brief",
        "driver": {"exit_radius_mm": 18.0, "exit_angle_deg": 2.0, "throat_angle_policy": "pin"},
        "source": {"cap": "auto"},
        "target": {"coverage_h_deg": 80.0, "coverage_v_deg": 50.0},
        "symmetry": "hv",
        "envelope": {"max_mouth_w_mm": 500.0, "max_mouth_h_mm": 390.0,
                     "max_depth_mm": 300.0, "enforce": False},
    }
    cfg = dataclasses.replace(base, brief=brief, mounting=None)
    raw = dict(cfg.raw or {})
    if span is not None:
        raw["generator"] = {"span": span}
    return dataclasses.replace(cfg, raw=raw)


def _half_cfg():
    return _cfg_with_declared_span("half")


def _quarter_cfg():
    return _cfg_with_declared_span(None)


def _explicit_geometry(shift_mm: float = 0.0):
    """The mapping ``build_installed``/``select_assembly`` take (millimetres, half surface)."""
    phi = np.linspace(-90.0, 90.0, 5)
    s = np.linspace(0.0, 1.0, 3)
    inner = np.zeros((phi.size, s.size, 3))
    for i, p in enumerate(phi):
        for j, t in enumerate(s):
            inner[i, j] = (70.0 + 30.0 * t + float(shift_mm),
                           (20.0 + 40.0 * t) * np.sin(np.radians(p)),
                           120.0 * t)
    return {"inner_points": inner,
            "meta": {"row_span": "half", "span": "half", "half_model": True, "quarter": False,
                     "symmetry_plane": "yz", "source_auto_angle_deg": 22.5},
            "wall_thickness_mm": 3.0, "kind": "e1_d80_half",
            "sha256": ss.explicit_geometry_digest(inner)}


def _resolved(tmp_path: Path | None = None, *, cfg=None):
    """The minimal ``resolve_case`` result the session consumes."""
    return SimpleNamespace(
        design=_Design(DH), cfg=_half_cfg() if cfg is None else cfg, design_hash=DH, box="12in",
        case_json=None, label="explicit synthetic", run_name="synthetic_run",
        cabinet_mesh=CABINET, stored_mesh=(Path(tmp_path) if tmp_path else REPO) / "stored.msh",
        pose_offset_mm=(0.0, 0.0, 0.0), pose_source="nominal")


def test_a_tampered_explicit_digest_is_refused_at_selection():
    with pytest.raises(S.SessionRefusal) as exc:
        S.select_assembly("synthetic", box="12in", model="half",
                          explicit_geometry=dict(_explicit_geometry(), sha256="0" * 64))
    assert exc.value.code == S.REFUSED_DESIGN
    assert "not the sha256 of the supplied" in exc.value.message


def test_an_explicit_selection_refuses_a_pose_without_its_own_surface(monkeypatch, tmp_path):
    """The design's stored mesh is the neutral recipe surface, so it may not resolve this pose."""
    monkeypatch.setattr(ss, "resolve_case", lambda *a, **k: _resolved(tmp_path))
    with pytest.raises(S.SessionRefusal) as exc:
        S.select_assembly("synthetic", box="12in", model="half",
                          pose_offset_mm=(0.0, -10.0, 0.0),
                          explicit_geometry=_explicit_geometry())
    assert exc.value.code == S.REFUSED_SOURCE_DATA
    assert "horn_mesh" in exc.value.remedy


@requires_local_path(CABINET_REL)
def test_a_nominal_explicit_selection_carries_the_hash_only_binding(monkeypatch):
    monkeypatch.setattr(ss, "resolve_case", lambda *a, **k: _resolved())
    explicit = _explicit_geometry()
    selection = S.select_assembly("synthetic", box="12in", model="half",
                                  explicit_geometry=explicit)
    assert selection.pose_offset_mm == (0.0, 0.0, 0.0)
    assert selection.explicit_geometry["sha256"] == explicit["sha256"]
    payload = selection.to_dict()
    assert payload["explicit_geometry"] == {
        "sha256": explicit["sha256"], "kind": "e1_d80_half", "shape": [5, 3, 3],
        "row_span": "half", "declared_span": "half"}
    # the session payload stays hash-only: the arrays themselves are never serialised
    assert "inner_points" not in json.dumps(payload)
    manifest = sf.resolved_physical_inputs(
        _resolved().design, _half_cfg(), box="12in", model="half", design_hash=DH,
        explicit_geometry=selection.explicit_geometry)
    assert manifest["geometry"]["explicit_geometry"] == payload["explicit_geometry"]


@requires_local_path(CABINET_REL)
def test_a_quarter_declared_recipe_binds_half_arrays_without_changing_them(monkeypatch):
    """The X04 shape at the session seam: quarter recipe, half arrays, both spans bound."""
    monkeypatch.setattr(ss, "resolve_case", lambda *a, **k: _resolved(cfg=_quarter_cfg()))
    explicit = _explicit_geometry()
    selection = S.select_assembly("synthetic", box="12in", model="half",
                                  explicit_geometry=explicit)
    binding = selection.to_dict()["explicit_geometry"]
    assert binding["row_span"] == "half"          # the arrays decide the mesh
    assert binding["declared_span"] == "quarter"  # the recipe is recorded, not obeyed
    manifest = sf.resolved_physical_inputs(
        _resolved().design, _quarter_cfg(), box="12in", model="half", design_hash=DH,
        explicit_geometry=selection.explicit_geometry)
    assert manifest["geometry"]["explicit_geometry"] == binding


@requires_local_path(CABINET_REL)
def test_the_session_builds_the_explicit_surface_and_binds_it_into_the_identity(tmp_path,
                                                                               monkeypatch):
    explicit = _explicit_geometry()
    resolved = _resolved(tmp_path)
    monkeypatch.setattr(ss, "resolve_case", lambda *a, **k: resolved)
    selection = S.select_assembly("synthetic", box="12in", model="half",
                                  explicit_geometry=explicit)

    seen: dict = {}
    real_inputs = sf.resolved_physical_inputs

    def spy(*args, **kwargs):
        manifest = real_inputs(*args, **kwargs)
        seen["manifest"] = manifest
        return manifest

    monkeypatch.setattr(sf, "resolved_physical_inputs", spy)

    class _Stop(Exception):
        pass

    captured: dict = {}

    def fake_build(design, cfg, box, out_dir, **kwargs):
        captured.update(kwargs)
        raise _Stop()

    monkeypatch.setattr(ss, "build_installed", fake_build)
    with pytest.raises(_Stop):
        S.run_installed_session(selection, out_dir=tmp_path / "out", source="synthetic",
                                mode="build")

    # the builder receives the selection's arrays, and the identity carries their digest
    assert captured["explicit_geometry"] is selection.explicit_geometry
    assert captured["half"] is True
    bound = seen["manifest"]
    assert bound["geometry"]["explicit_geometry"]["sha256"] == explicit["sha256"]
    neutral = real_inputs(resolved.design, resolved.cfg, box="12in", model="half",
                          design_hash=DH)
    assert sf.physical_identity_digest(bound) != sf.physical_identity_digest(neutral)
    assert sf.physical_identity_digest(bound) == sf.physical_identity_digest(
        real_inputs(resolved.design, resolved.cfg, box="12in", model="half", design_hash=DH,
                    explicit_geometry=_explicit_geometry(shift_mm=0.0)))
    other = real_inputs(resolved.design, resolved.cfg, box="12in", model="half", design_hash=DH,
                        explicit_geometry=_explicit_geometry(shift_mm=1.0))
    assert sf.physical_identity_digest(other) != sf.physical_identity_digest(bound)
