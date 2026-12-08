import json
import zipfile

import pytest

from tools.data import explorer_bundle as B

GEN = "20260101T000000Z-0000000000"


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "src"
    for name, data in {"runs/explorer/CURRENT": f"snapshot-{GEN}.json.gz",
                       f"runs/explorer/snapshot-{GEN}.json.gz": "snap",
                       f"runs/explorer/snapshot-{GEN}.curves.npz": "curves",
                       f"runs/explorer/di/{GEN}/MANIFEST.json": "{}",
                       f"runs/explorer/di/{GEN}/authority.json.gz": "retired",
                       "runs/pilot/config.yaml": "a: 1", "runs/private/config.yaml": "b: 2"}.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(data, encoding="utf-8")
    return root


def test_round_trip_packs_only_the_listed_data_and_is_repeatable(source, tmp_path):
    bundle, clone = tmp_path / "b.zip", tmp_path / "clone"
    assert B.pack(source, bundle, runs=("pilot",))["files"] == 5
    assert B.unpack(clone, bundle) == {"root": str(clone.resolve()), "written": 5, "already_present": 0}
    assert (clone / "runs/pilot/config.yaml").read_text() == "a: 1"
    assert not (clone / "runs/private").exists()
    assert not (clone / f"runs/explorer/di/{GEN}/authority.json.gz").exists()
    assert B.unpack(clone, bundle)["already_present"] == 5


def test_unpack_never_overwrites_a_different_file(source, tmp_path):
    bundle, clone = tmp_path / "b.zip", tmp_path / "clone"
    B.pack(source, bundle, runs=("pilot",))
    (clone / "runs/pilot").mkdir(parents=True)
    (clone / "runs/pilot/config.yaml").write_text("mine")
    with pytest.raises(FileExistsError):
        B.unpack(clone, bundle)
    assert [p.name for p in clone.rglob("*") if p.is_file()] == ["config.yaml"]


@pytest.mark.parametrize("name", ["../evil", "runs/../evil", "C:/evil", "runs\\..\\evil", "hornlab_search/cli.py"])
def test_unpack_refuses_paths_outside_runs(tmp_path, name):
    bundle = tmp_path / "bad.zip"
    with zipfile.ZipFile(bundle, "w") as z:
        z.writestr(B.MANIFEST, json.dumps({"schema": B.SCHEMA, "files": {name: "0" * 64}}))
        z.writestr(name, "x")
    with pytest.raises(ValueError):
        B.unpack(tmp_path / "clone", bundle)
    assert not (tmp_path / "evil").exists() and not (tmp_path / "clone").exists()
