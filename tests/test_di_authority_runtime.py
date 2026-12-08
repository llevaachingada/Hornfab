"""Geometry authority must bind installed payload bytes and runtime selectors."""
from pathlib import Path
from types import SimpleNamespace

import pytest

from hornlab_search.design_intelligence import authority_runtime as runtime


def test_provider_identity_tracks_native_bytes_and_unrecorded_files(tmp_path, monkeypatch):
    package = tmp_path / "geom_provider"
    package.mkdir()
    init = package / "__init__.py"
    init.write_bytes(b"# packaged geometry provider\n")
    libraries = tmp_path / "geom_provider.libs"
    libraries.mkdir()
    native = libraries / "kernel.dll"
    native.write_bytes(b"kernel-a")
    declared = [Path("geom_provider/__init__.py"), Path("geom_provider.libs/kernel.dll")]
    dist = SimpleNamespace(version="1.0", read_text=lambda _: "".join(f"{path.as_posix()},,\n" for path in declared),
                           locate_file=lambda name: tmp_path / name)
    spec = SimpleNamespace(origin=str(init), submodule_search_locations=[str(package)])
    monkeypatch.setattr(runtime.metadata, "distribution", lambda _name: dist)
    monkeypatch.setattr(runtime.util, "find_spec", lambda _name: spec)

    before = runtime._provider_identity("geom_provider", "geom-provider")
    assert before["file_count"] == 2
    declared.reverse()
    assert runtime._provider_identity("geom_provider", "geom-provider") == before

    native.write_bytes(b"kernel-b")
    changed = runtime._provider_identity("geom_provider", "geom-provider")
    assert changed["sha256"] != before["sha256"]
    assert changed["version"] == before["version"]

    (package / "table.json").write_text("[]", encoding="utf-8")
    added = runtime._provider_identity("geom_provider", "geom-provider")
    assert added["file_count"] == 3
    assert added["sha256"] != changed["sha256"]

    native.unlink()
    with pytest.raises(FileNotFoundError):
        runtime._provider_identity("geom_provider", "geom-provider")
    spec.origin = str(tmp_path / "shadow.py")
    Path(spec.origin).touch()
    with pytest.raises(ValueError, match="does not resolve to its distribution"):
        runtime._provider_identity("geom_provider", "geom-provider")


def test_runtime_identity_records_selector_changes_without_raw_values(monkeypatch):
    monkeypatch.setattr(runtime, "_PROVIDERS", ())
    monkeypatch.delenv("SCIPY_DEVICE", raising=False)
    before = runtime.runtime_identity()
    monkeypatch.setenv("SCIPY_DEVICE", "different-selector")
    after = runtime.runtime_identity()
    assert before["environment"]["SCIPY_DEVICE"] is None
    assert len(after["environment"]["SCIPY_DEVICE"]) == 64
    assert after["binaries"] == before["binaries"]


def test_provider_enumerates_once_per_validation_and_detects_same_size_rewrite(tmp_path, monkeypatch):
    import os

    package = tmp_path / "geom_provider"
    package.mkdir()
    init = package / "__init__.py"
    init.write_bytes(b"provider-a")

    class Distribution:
        version = "1.0"
        reads = 0

        def read_text(self, name):
            assert name == "RECORD"
            self.reads += 1
            return "geom_provider/__init__.py,,\n"

        def locate_file(self, name):
            return tmp_path / name

    dist = Distribution()
    spec = SimpleNamespace(origin=str(init), submodule_search_locations=[str(package)])
    monkeypatch.setattr(runtime.metadata, "distribution", lambda _name: dist)
    monkeypatch.setattr(runtime.util, "find_spec", lambda _name: spec)
    before = runtime._provider_identity("geom_provider", "geom-provider")
    assert dist.reads == 1
    stat = init.stat()
    init.write_bytes(b"provider-b")
    os.utime(init, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    after = runtime._provider_identity("geom_provider", "geom-provider")
    assert dist.reads == 2
    assert init.stat().st_size == stat.st_size
    assert init.stat().st_mtime_ns == stat.st_mtime_ns
    assert after["sha256"] != before["sha256"]


def test_real_wheel_inventory_refuses_missing_declared_payload(tmp_path, monkeypatch):
    from importlib.metadata import PathDistribution

    package = tmp_path / "geom_provider"
    package.mkdir()
    init = package / "__init__.py"
    init.write_bytes(b"provider")
    native = package / "kernel.dll"
    native.write_bytes(b"native")
    info = tmp_path / "geom_provider-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Name: geom-provider\nVersion: 1.0\n", encoding="utf-8")
    record = info / "RECORD"
    record.write_text("geom_provider/__init__.py,,\ngeom_provider/kernel.dll,,\n", encoding="utf-8")
    dist = PathDistribution(info)
    spec = SimpleNamespace(origin=str(init), submodule_search_locations=[str(package)])
    monkeypatch.setattr(runtime.metadata, "distribution", lambda _name: dist)
    monkeypatch.setattr(runtime.util, "find_spec", lambda _name: spec)
    assert runtime._provider_identity("geom_provider", "geom-provider")["file_count"] == 2
    native.unlink()
    with pytest.raises(FileNotFoundError):
        runtime._provider_identity("geom_provider", "geom-provider")
    record.write_text("geom_provider/__init__.py,invalid\n", encoding="utf-8")
    with pytest.raises(ValueError, match="malformed RECORD"):
        runtime._provider_identity("geom_provider", "geom-provider")
    record.unlink()
    with pytest.raises(ValueError, match="no verifiable installed files"):
        runtime._provider_identity("geom_provider", "geom-provider")
