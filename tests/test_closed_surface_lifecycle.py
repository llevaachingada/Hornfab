"""CPU-only surface capability/identity fixture; no BEM or historical runs."""
import json
from pathlib import Path
import pytest
from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.design.generators import family_registry, directional_throat_v2_family as V2
from hornlab_search.bo import data, surface_contract
from hornlab_search.bo.encoding import ActiveProjection
from hornlab_search.types import Design

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("kind,path", [
    ("v2", "directional_throat_2026-11-29/dt_A2v2_s21.yaml"),
    ("v4", "directional_throat_2026-11-30_finite_arc/dt_A4_finite_arc_s52.yaml"),
])
def test_closed_recipe_surface_proof(kind, path, monkeypatch):
    if kind == "v2":
        # Explicit local opt-in, not a production registry mutation.
        registered = family_registry.bo_surface_families()
        monkeypatch.setattr(family_registry, "bo_surface_families", lambda: (*registered,V2))
    cfg = load_config(ROOT/"examples/typologies"/path)
    sp = DesignSpace.from_config(cfg)
    enc = ActiveProjection.from_space(sp)
    d = sp.seed
    x = enc.normalize_design(d, verify_round_trip=True)
    assert sp.denormalize(x).hash() == d.hash()
    # The durable pool recipe must stay a structured object.
    params = json.loads(json.dumps(data._jsonable_params(d.params)))
    restored = Design(d.family,params)
    assert restored.hash() == d.hash()
    assert isinstance(params["grid"],dict)
    mat = data.materialize_geometry(restored,cfg)
    assert data.geometry_checks(mat,cfg,params)[1:] == (True,True)
    gh = data.materialized_geometry_hash(mat)
    assert gh == ("e943f1ec838989c607e0" if kind == "v2" else "d142baf3a0accc48c1ce")
    assert surface_contract.verified_hash(restored,cfg,claimed=gh,require_claim=True) == gh
    with pytest.raises(ValueError,match="identity mismatch"):
        surface_contract.verified_hash(restored,cfg,claimed="0"*20,require_claim=True)
    with pytest.raises(ValueError,match="identity missing"):
        surface_contract.verified_hash(restored,cfg,require_claim=True)


def test_closed_proposal_rejects_missing_recipe_and_wrong_vector_before_backend(monkeypatch):
    import numpy as np
    from types import SimpleNamespace
    from hornlab_search.studies.evaluator import PipelineStudyEvaluator
    from hornlab_search.studies.runner import ContractError
    from hornlab_search.design.generators import directional_throat_v4_family as V4
    grid = {"rows": {"type": V4.KIND}}
    cfg = SimpleNamespace(family="FREEFORM", generator=grid)
    design = Design("FREEFORM", {"grid":grid})
    x = np.array([.2,.4])
    enc = SimpleNamespace(normalize_design=lambda d, **kwargs:x.copy())
    ev = PipelineStudyEvaluator(None, {}, config=cfg, encoding=enc,
        evaluate_fn=lambda *args: pytest.fail("backend must not be called"))
    raw = {"candidate_id":"c", "geometry_hash":"a"*20, "design_hash":design.hash(),
           "active_vector":x.tolist(), "params":{}}
    with pytest.raises(ContractError, match="registered recipe"):
        ev._normalise(raw,kind="screen")
    raw["params"] = design.params
    candidate = ev._normalise(raw,kind="screen")
    candidate["x"] = [.2,.8]
    with pytest.raises(ValueError,match="projection mismatch"):
        ev.evaluate(candidate,"attempt")
    candidate["x"] = x.tolist()
    candidate["design_hash"] = "wrong"
    with pytest.raises(ValueError,match="design hash mismatch"):
        ev.evaluate(candidate,"attempt")


def test_closed_verification_reuses_measured_design_identity():
    from types import SimpleNamespace
    from hornlab_search.studies.evaluator import PipelineStudyEvaluator
    from hornlab_search.design.generators import directional_throat_v4_family as V4
    grid = {"rows": {"type": V4.KIND}}
    design = Design("FREEFORM", {"grid": grid})
    gh = "a" * 20
    ev = PipelineStudyEvaluator(None, {}, config=SimpleNamespace(family="FREEFORM", generator=grid))
    ev._screens_exhausted = True
    ev._plan = [("verify", gh)]
    ev._measured = [{"geometry_id": gh, "design_hash": design.hash(),
                     "params": design.params, "x": [0.2, 0.4]}]
    candidate = ev.next_candidate({})
    assert candidate["design_hash"] == design.hash()
    assert candidate["geometry_hash"] == gh
    assert candidate["params"] == design.params
    assert candidate["x"] == [0.2, 0.4]
