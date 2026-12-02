"""Local V4 integration regression; publish with the V4 provider and YAML."""
from hornlab_search.config import load_config
from tools.bo_compare.preflight_geometry import probe


def test_v4_seed_identity_only():
    cfg = load_config("examples/typologies/directional_throat_2026-11-30_finite_arc/dt_A4_finite_arc_s52.yaml")
    result = probe(cfg, n=0)
    assert result["status"] == "cheap_checks_passed", result
    assert result["design_hash"] == "ab59492b13e4"
    assert result["surface_hash"] == "d142baf3a0accc48c1ce"
    assert result["pool_status"] == result["study_lifecycle"] == "untested"
