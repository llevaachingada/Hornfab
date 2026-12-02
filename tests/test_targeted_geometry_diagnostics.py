import numpy as np
import pytest
from tools.analysis.geometry_effects import local_radius_authority
from tools.geometry.check_sculpted_mesh_fidelity import region_mask, region_summary


def test_authority_detects_null_and_collinear_without_pruning():
    def sample(x):
        return np.array([x[0]+2*x[1], 2*x[0]+4*x[1], 1.])
    r = local_radius_authority(sample, [.5,.5,0.], ["a","b","null"])
    assert r["status"] == "ok"
    assert r["columns"]["null"]["rms_mm_per_1pct"] == 0
    assert r["pairs"][0]["abs_cosine"] == pytest.approx(1)
    assert r["relative_singular_values"][-1] < 1e-12


def test_refused_perturbation_not_a_null_column():
    def sample(x):
        if x[0] > .5:
            raise ValueError("guard")
        return x
    r = local_radius_authority(sample, [.5,.5], ["a","b"])
    assert r["status"] == "partial"
    assert r["columns"]["a"]["status"] == "refused"
    assert len(r["relative_singular_values"]) == 1


def test_crest_mask_and_actual_triangle_edges():
    xyz = np.array([[10.,0.,20.],[13.,0.,20.],[10.,0.,24.],
                    [0.,10.,20.],[0.,13.,20.],[0.,10.,24.]])
    tri = np.array([[0,1,2],[3,4,5]])
    assert region_mask(xyz, [19,25], 20).tolist() == [True,True,True,False,False,False]
    r = region_summary(xyz,tri,[19,25],20)
    assert r["triangles"] == 1 and r["edge_p50_mm"] == 4 and r["edge_max_mm"] == 5
    assert region_summary(xyz,tri,[40,50],20)["status"] == "missing"
