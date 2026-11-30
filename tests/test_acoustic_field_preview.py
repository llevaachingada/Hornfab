"""Offline tests for the isolated archived-BEM field preview."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location(
    "field_preview", Path(__file__).resolve().parents[1] /
    "tools/visualizations/acoustic_field_preview.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_complex_phase_and_magnitude():
    p = np.array([1+2j, -2+1j])
    np.testing.assert_allclose(m.instantaneous(p, 0), p.real)
    np.testing.assert_allclose(m.instantaneous(p, np.pi/2), p.imag)
    np.testing.assert_allclose(m.instantaneous(p, np.pi), -p.real)
    np.testing.assert_allclose(m.spl(np.array([20e-6, 200e-6j])), [0, 20])


def test_mirror_preserves_pressure_and_winding():
    v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
    f = np.array([[0, 1, 2]])
    p = np.array([1+1j, 2+3j, 4-1j])
    vv, ff, pp = m.expand(v, f, p, "yz+xz")
    assert vv.shape == (12, 3) and ff.shape == (4, 3)
    np.testing.assert_array_equal(pp, np.tile(p, 4))
    tri = vv[ff]
    assert np.all(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])[:,2] > 0)


def test_mask_solid_hollow_and_clearance():
    def square(r):
        p = np.array([[-r,-r],[r,-r],[r,r],[-r,r]])
        return np.stack([p, np.roll(p,-1,axis=0)], axis=1)
    s = np.concatenate([square(2),square(1)])
    pts = np.array([[0,0],[1.5,0],[3,0],[2.05,0],[.95,0]])
    np.testing.assert_array_equal(m.plane_mask(pts,s,.1), [True,False,True,False,False])


def test_section_refuses_open_boundary():
    v = np.array([[0,-1,0],[1,1,0],[0,1,1]],float)
    f = np.array([[0,1,2]])
    with pytest.raises(ValueError, match="closed loops"):
        m.section(v,f,0,.123)


def test_closed_cube_section():
    # A non-coplanar cut through a closed box must produce a closed loop.
    v = np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                  [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]], float)
    f = np.array([[0,1,2],[0,2,3],[4,6,5],[4,7,6],
                  [0,4,5],[0,5,1],[1,5,6],[1,6,2],
                  [2,6,7],[2,7,3],[3,7,4],[3,4,0]])
    for axis in (0,1):
        s = m.section(v,f,axis,.123)
        assert s.shape == (8,2,2)
        np.testing.assert_array_equal(m.plane_mask(np.array([[0,0],[2,0],[0,2]]),s,.1),
                                      [False,True,True])
