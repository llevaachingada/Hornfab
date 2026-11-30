"""Rotation and field sampling contracts for the isolated 3D research viewer."""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools/visualizations"))
import acoustic_field_3d as m


@pytest.mark.parametrize("angle", [0, 45, 90, 180, 270])
def test_plane_basis(angle):
    b = m.basis(angle)
    np.testing.assert_allclose(b @ b.T, np.eye(3), atol=1e-14)
    assert np.linalg.det(b) == pytest.approx(1)
    np.testing.assert_allclose(b[2], [0,0,1])
    np.testing.assert_allclose(b[0], [np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle)),0])


def test_rotated_samples_evaluated_in_world_coordinates(monkeypatch):
    seen = []
    def evaluate(t, pts, freqs):
        seen.append(pts.copy())
        return np.array([pts[:,0]+2j*pts[:,1]])
    monkeypatch.setattr(m, "field_from_traces", evaluate)
    monkeypatch.setattr(m, "section", lambda *a: np.array([[[0,0],[1,0]]]))
    monkeypatch.setattr(m, "plane_mask", lambda uv,*a: np.ones(len(uv),bool))
    monkeypatch.setattr(m, "clearance_mask", lambda pts,*a: np.ones(len(pts),bool))
    v = np.zeros((3,3))
    f = np.array([[0,1,2]])
    q = m.sample_rotated({},v,f,90,1000,3,.1,.01,(-1,1),1)
    np.testing.assert_allclose(seen[0][:,0], -.1)
    np.testing.assert_allclose(seen[0][:,1], np.repeat([-1,0,1],3), atol=1e-14)
    np.testing.assert_allclose(q["re"], -.1)
    np.testing.assert_allclose(q["im"], 2*seen[0][:,1])


def test_clearance_3d_face_edge_vertex():
    from acoustic_field_clearance import clearance_mask, triangle_distance2
    v = np.array([[0,0,0],[1,0,0],[0,1,0]],float)
    f = np.array([[0,1,2]])
    pts = np.array([[.2,.2,.03],[.2,.2,.2],[.5,-.03,0],[-.03,-.03,0],[2,2,0]])
    np.testing.assert_array_equal(clearance_mask(pts,v,f,.05),[False,True,False,False,True])
    assert triangle_distance2(np.array([.2,.2,.03]),v[f])[0] == pytest.approx(.0009)


def test_cache_identity_and_atomic_write(tmp_path):
    import json
    assert m.digest({"angle":0,"samples":61}) != m.digest({"angle":45,"samples":61})
    assert m.digest({"angle":0,"samples":61}) != m.digest({"angle":0,"samples":101})
    p = tmp_path/"test.json"
    m.atomic_json(p,{"value":[1,2,3]})
    assert json.loads(p.read_text()) == {"value":[1,2,3]}
    assert list(tmp_path.iterdir()) == [p]
