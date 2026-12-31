"""tools/cad/sawmod.py and the Rev 1.03 waveguide config. Offline; no JW Sound file is needed or stored."""
import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("sawmod_tool", ROOT / "tools" / "cad" / "sawmod.py")
sawmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sawmod)


def test_waveguide_config_carries_the_authors_ath_values():
    p = yaml.safe_load((ROOT / "examples/typologies/sawmod_v103_waveguide.yaml").read_text(encoding="utf-8"))["seed_params"]
    want = {"L_mm": 115.5, "r0_mm": 12.7, "a0_deg": 0, "s": 0.8, "q": 0.996, "n": 4, "k": 1,
            "gcurve_type": 2, "gcurve_width_mm": 55, "gcurve_dist": 0.5, "gcurve_aspect_ratio": 1, "gcurve_rot_deg": 0,
            "gcurve_sf_a": 1, "gcurve_sf_b": 1.2, "gcurve_sf_m1": 4, "gcurve_sf_n1": 1.5, "gcurve_sf_n2": 14,
            "gcurve_sf_n3": 2.5, "morph_width_mm": 362, "morph_height_mm": 218, "morph_target": 1,
            "morph_fixed": 0, "morph_rate": 4, "morph_corner_mm": 10, "morph_allow_shrinkage": 1}
    assert {k: p[k] for k in want} == want


def _source(tmp_path, monkeypatch, member):
    src = tmp_path / "src.zip"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr(member, "x")
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    monkeypatch.setattr(sawmod, "FILES", {sawmod.PACK: (src.as_uri(), digest)})
    return src


def test_fetch_verifies_and_unpacks(tmp_path, monkeypatch):
    _source(tmp_path, monkeypatch, "Advanced/athscript.cfg")
    sawmod.fetch(tmp_path / "d")
    assert (tmp_path / "d/cad/Advanced/athscript.cfg").read_text() == "x"


def test_fetch_refuses_a_changed_file(tmp_path, monkeypatch):
    src = _source(tmp_path, monkeypatch, "a")
    monkeypatch.setattr(sawmod, "FILES", {sawmod.PACK: (src.as_uri(), "0" * 64)})
    with pytest.raises(SystemExit, match="newer SAWMOD revision"):
        sawmod.fetch(tmp_path / "d")
    assert not (tmp_path / "d" / sawmod.PACK).exists()


def test_fetch_refuses_a_path_outside_the_folder(tmp_path, monkeypatch):
    _source(tmp_path, monkeypatch, "../../out.txt")
    with pytest.raises(SystemExit, match="unsafe path"):
        sawmod.fetch(tmp_path / "d")


def test_project_swaps_the_top_slot_for_the_rear_one_and_keeps_drivers():
    old = {"channel_config_by_name": {"LF": {"polarity": -1}, "MF": {"polarity": -1}},
           "imported_meshes": [{"source_file": "exteriorBEM.msh", "cleaned_file": "exteriorBEM_interface_conformed.msh"}],
           "physical_system": {"name": "x", "components": [{"name": "10RS430"}],
                               "meshes": [{"file": "exteriorBEM_interface_conformed.msh"}],
                               "boundaries": [{"group": {"name": "topinterface"}}, {"group": {"name": "Topinterface"}}]}}
    new = sawmod.make_project(json.loads(json.dumps(old)))
    assert [b["group"]["name"] for b in new["physical_system"]["boundaries"]] == ["rearinterface", "Rearinterface"]
    assert new["physical_system"]["meshes"][0]["file"] == "exteriorBEM.msh"
    assert new["imported_meshes"][0]["cleaned_file"] is None
    assert [new["channel_config_by_name"][c]["polarity"] for c in ("LF", "MF")] == [1, -1]
    assert new["physical_system"]["components"] == old["physical_system"]["components"]


def test_written_mesh_reads_back(tmp_path):
    meshio = pytest.importorskip("meshio")
    points = np.array([[9., 9, 9], [0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    sawmod._write(tmp_path / "m.msh", points, [(2, "LF", np.array([[1, 2, 3]])), (3, "air", np.array([[1, 2, 3, 4]]))])
    m = meshio.read(tmp_path / "m.msh")
    groups = sawmod._groups(m)
    assert set(groups) == {(2, "LF"), (3, "air")}
    assert np.allclose(m.points[groups[3, "air"][0]], points[1:])


def test_no_jw_sound_file_is_tracked_by_the_tool():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "third_party/" in ignored
    assert sawmod.DEST.relative_to(ROOT).parts[0] == "third_party"


def test_air_volumes_are_rewritten_as_msh41(tmp_path):
    """The solver refused 2.2 volumes on 2026-12-27 although the project validated and opened."""
    pytest.importorskip("gmsh")
    meshio = pytest.importorskip("meshio")
    points = np.array([[0., 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    path = tmp_path / "air.msh"
    sawmod._write(path, points, [(2, "LF", np.array([[0, 2, 1]])), (3, "air", np.array([[0, 1, 2, 3]]))])
    sawmod._to_msh41([path])
    assert path.read_text().split()[1:3] == ["4.1", "0"]
    m = meshio.read(path)
    groups = sawmod._groups(m)
    assert set(groups) == {(2, "LF"), (3, "air")}
    assert np.allclose(m.points[groups[2, "LF"][0]], points[[0, 2, 1]])
