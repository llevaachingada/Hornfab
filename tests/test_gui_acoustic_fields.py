"""Offline integration tests for the archived field GUI bridge."""
import json
import numpy as np
import pytest

from hornlab_search.gui.field_bridge import catalog, trace_path, viewer_html
from hornlab_search.gui.field_symmetry import canonical_plane, restore_plane
from hornlab_search.gui.server import App


def test_catalog_and_path_scope(tmp_path):
    d=tmp_path/"dataset"/"traces"
    d.mkdir(parents=True)
    p=d/"0123456789ab.npz"
    p.write_bytes(b"fixture")
    (d/"0123456789ab-1.npz").write_bytes(b"fixture")
    (d/"ignored.npz").write_bytes(b"fixture")
    (d.parent/"index.jsonl").write_text(json.dumps(
        {"traces":True,"design_hash":"0123456789ab","family":"OSSE","mode":"screen"})+"\n")
    data=catalog(tmp_path)
    assert data["count"]==2
    assert all(r["family"]=="OSSE" for r in data["traces"])
    assert trace_path(tmp_path,"dataset:0123456789ab.npz")==p
    for invalid in ("dataset:../0123456789ab.npz","other:0123456789ab.npz","dataset:foo"):
        with pytest.raises(ValueError):
            trace_path(tmp_path,invalid)
    with pytest.raises(FileNotFoundError):
        trace_path(tmp_path,"dataset_cpu:0123456789ab.npz")


def test_empty_catalog_main_gui_route(tmp_path):
    app=App(tmp_path)
    try:
        assert app.get("/api/acoustic-fields/catalog",{})["count"]==0
        assert app.fields.proc is None
    finally:
        app.fields.close()


def test_viewer_html_same_origin_routes(tmp_path):
    d=tmp_path/"dataset"/"traces";d.mkdir(parents=True)
    (d/"0123456789ab.npz").touch()
    p=tmp_path/"tools"/"visualizations";p.mkdir(parents=True)
    (p/"acoustic_field_3d_v3.html").write_text('href="/gui-style.css" /api/meta /api/field /api/surface')
    data=viewer_html(tmp_path,"dataset:0123456789ab.npz").decode()
    for k in ("meta","field","surface"):
        assert "/api/acoustic-fields/dataset%3A0123456789ab.npz/"+k in data
    assert 'href="/app.css"' in data


@pytest.mark.parametrize("angle",[0,30,90,120,180,225,270,315,359])
@pytest.mark.parametrize("off",[-.123,.123])
def test_quarter_symmetry_coordinate_identity(angle,off):
    a,d,reverse=canonical_plane(angle,off,"yz+xz")
    assert 0<=a<=90 and d>0
    def points(a,d,l):
        t=np.deg2rad(a);u=np.array([np.cos(t),np.sin(t)])
        n=np.array([-np.sin(t),np.cos(t)])
        return l[:,None]*u+d*n
    lateral=np.array([-.1,.04,.23])
    original=points(angle,off/1000,lateral)
    canonical=points(a,d/1000,-lateral if reverse else lateral)
    np.testing.assert_allclose(np.abs(original),np.abs(canonical),atol=1e-14)


def test_restore_reverses_rows_and_section():
    q=dict(angle=45,offset=.000123,z=[0,1],lateral=[-1,0,1],
           re=[1,2,3,4,5,6],im=[7,8,9,10,11,12],valid=[True,False,True,True,False,False],
           section=[[[0,1],[1,2]]],source="disk")
    out=restore_plane(q,135,.123,True)
    assert out["re"]==[5,6,3,4,1,2]
    assert out["im"]==[11,12,9,10,7,8]
    assert out["section"]==[[[0,-1],[1,-2]]]
    assert out["angle"]==135 and out["symmetry_reuse"]
    assert q["re"]==[1,2,3,4,5,6]


def test_portable_mesh_exact_suffix(tmp_path):
    from hornlab_search.gui.field_bridge import portable_mesh
    runs=tmp_path/"relocated_runs"
    mesh=runs/"run-a"/"designs"/"0123456789ab"/"mesh.msh"
    mesh.parent.mkdir(parents=True)
    mesh.touch()
    assert portable_mesh(r"C:\old\hornfab\runs\run-a\designs\0123456789ab\mesh.msh",runs)==mesh
    assert portable_mesh("/old/hornfab/runs/run-a/designs/0123456789ab/mesh.msh",runs)==mesh
    assert portable_mesh("/old/hornfab/runs/run-b/designs/0123456789ab/mesh.msh",runs) is None


def test_catalog_enrichment_scoped_exact_origin(tmp_path):
    from hornlab_search.gui.field_bridge import catalog
    h="0123456789ab"
    runs=tmp_path/"runs"
    d=runs/"run-a"
    mesh=d/"designs"/h/"mesh.msh"
    mesh.parent.mkdir(parents=True)
    mesh.touch()
    (mesh.parent/"response.npz").touch()
    (d/"config.yaml").write_text("name: rolled_demo\nfamily: FREEFORM\ngenerator:\n  name: grid\n  rows:\n    type: rolled_shape\nobjective:\n  version: 11\nbrief:\n  name: demo_brief\n")
    row={"design_hash":h,"ok":True,"objective":4.25,"key":"a-b-c","mode":"screen","family":"FREEFORM","n":3,"bbox_m":[0,0,0,.2,.1,.15],"quadrants":"1"}
    (d/"search.ndjson").write_text(json.dumps(row)+"\n")
    archive=tmp_path/"dataset"/"traces"
    archive.mkdir(parents=True)
    np.savez(archive/(h+".npz"),mesh_path=str(mesh),freqs_hz=[1000.,2000.])
    np.savez(archive/"111111111111.npz",mesh_path=str(mesh),freqs_hz=[1000.,2000.])
    result=catalog(tmp_path,runs,h)
    assert result["count"]==1
    x=result["traces"][0]
    assert x["run_id"]=="run-a" and x["best"] and x["score"]==4.25
    assert x["objective_version"]==11 and x["typology"]=="rolled_shape"
    assert x["dims"]["mouth_w_mm"]==400
    assert x["frequency_range"]==[1000.,2000.,2]
    with pytest.raises(ValueError):
        catalog(tmp_path,runs,"../*")


def test_nested_preview_uses_only_coincident_points(tmp_path):
    import sys
    from pathlib import Path
    from types import SimpleNamespace
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"/"visualizations"))
    from acoustic_field_3d import digest
    from hornlab_search.gui.field_symmetry import nested_grid
    spec={"zlim":[-1.,2.],"side":1.}
    viewer=SimpleNamespace(freqs=[1000.],presets={"near":spec},clearance=.005,
                           cache={},cache_dir=tmp_path)
    m=61
    key=digest(dict(angle=0.,freq=1000.,n=m,offset=.000123,clearance=.005,**spec))
    q=dict(key=key,angle=0.,frequency=1000.,offset=.000123,z=np.linspace(-1,2,m).tolist(),
           lateral=np.linspace(-1,1,m).tolist(),re=list(range(m*m)),im=[0.]*(m*m),
           valid=[True]*(m*m),section=[],parity={})
    viewer.cache[key]=q
    out=nested_grid(viewer,0.,1000.,"near",31,.123)
    assert out["derived_from_samples"]==61
    np.testing.assert_array_equal(np.array(out["re"]).reshape(31,31),np.arange(m*m).reshape(m,m)[::2,::2])
    assert nested_grid(viewer,0.,1000.,"near",41,.123) is None
    assert nested_grid(viewer,45.,1000.,"near",31,.123) is None
