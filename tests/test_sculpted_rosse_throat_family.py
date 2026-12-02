"""CPU-only FAV008 throat overlay invariants and mesh parity."""
import copy
from pathlib import Path
import numpy as np
import pytest
import yaml
from hornlab_search.config import load_config, mesh_spec
from hornlab_search.design.space import DesignSpace
from hornlab_search.design.generators import sculpted_rosse_family as P
from hornlab_search.design.generators import sculpted_rosse_throat_family as T
from hornlab_search.design.generators.registry import GeneratorError
from hornlab_search.mesh.build import build_mesh

D=Path(__file__).resolve().parents[1]/"examples/typologies/fav008_compact_xo1000_2026-11-29"

def test_neutral_geometry_and_mesh(tmp_path):
    parent=load_config(D/"03_return_1p0.yaml")
    raw=yaml.safe_load((D/"t01_mild.yaml").read_text())
    raw["generator"]["rows"]["terms"]={}
    raw["seed_params"]={}
    raw["bounds"]={}
    path=tmp_path/"neutral.yaml"
    path.write_text(yaml.safe_dump(raw))
    child=load_config(path)
    spaces=[DesignSpace.from_config(c) for c in (parent,child)]
    a=P.resolve_grid(spaces[0].seed.params["grid"],parent.brief)
    b=T.resolve_grid(spaces[1].seed.params["grid"],child.brief)
    for k in ("inner_points","outer_points"):
        np.testing.assert_array_equal(a[k],b[k])
    meshes=[build_mesh(s.seed,mesh_spec("screen",c),c,tmp_path/str(i),mode="screen")
            for i,(s,c) in enumerate(zip(spaces,(parent,child)))]
    assert Path(meshes[0].path).read_bytes()==Path(meshes[1].path).read_bytes()

def test_throat_invariants_and_digest():
    c=load_config(D/"t02_long.yaml")
    block=DesignSpace.from_config(c).seed.params["grid"]
    a=P.resolve_grid(block["rows"]["parent_spec"],c.brief)
    b=T.resolve_grid(block,c.brief)
    x,y=a["inner_points"],b["inner_points"]
    np.testing.assert_array_equal(x[:,0],y[:,0])
    np.testing.assert_array_equal(x[24:],y[24:])
    assert np.linalg.norm(x-y)>1
    for i,j in enumerate(np.argmax(x[...,2],axis=1)):
        np.testing.assert_array_equal(x[i,j-1:],y[i,j-1:])
    assert b["meta"]["neck"]["r_h_min_mm"]==pytest.approx(16,abs=.01)
    bad=copy.deepcopy(block);bad["rows"]["implementation_sha256"]="bad"
    with pytest.raises(GeneratorError):
        T.resolve_grid(bad,c.brief)
