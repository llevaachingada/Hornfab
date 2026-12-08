"""Content identity for installed authority dependencies."""
from __future__ import annotations

import csv
import hashlib
import io
from importlib import metadata, util
import os
from pathlib import Path
import platform
import sys

# These providers are reached by the record and sensitivity route. Missing and
# present-but-unverifiable packages have different outcomes.
_PROVIDERS = (
    ("numpy", "numpy"),
    ("scipy", "scipy"),
    ("yaml", "PyYAML"),
    ("hornlab_mesher", "hornlab-waveguide-mesher"),
    ("meshio", "meshio"),
    ("rich", "rich"),
    ("charset_normalizer", "charset-normalizer"),
)
_ENVIRONMENT = (
    "PATH", "PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
    "OPENBLAS_CORETYPE", "MKL_CBWR", "NPY_DISABLE_CPU_FEATURES",
    "SCIPY_ARRAY_API", "SCIPY_DEVICE",
)


def _hash_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _provider_identity(module: str, name: str) -> dict | None:
    spec = util.find_spec(module)
    if spec is None:
        return None
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError as exc:
        raise ValueError(f"authority provider {module} has no {name} distribution metadata") from exc
    # Distribution.files silently filters missing RECORD entries in Python 3.12.
    # Read the wheel inventory directly so a missing declared payload refuses.
    # Never cache across validations or accept an unverifiable installation.
    record = dist.read_text("RECORD")
    if not spec.origin or not record or not spec.submodule_search_locations:
        raise ValueError(f"authority provider {module} has no verifiable installed files")
    try:
        rows = list(csv.reader(io.StringIO(record), strict=True))
    except csv.Error as exc:
        raise ValueError(f"authority provider {module} has malformed RECORD") from exc
    if not rows or any(len(row) != 3 or not row[0] for row in rows):
        raise ValueError(f"authority provider {module} has malformed RECORD")
    files = [row[0] for row in rows]
    origin = Path(spec.origin).resolve(strict=True)
    site = Path(dist.locate_file("")).resolve(strict=True)
    declared = {str(entry).replace("\\", "/") for entry in files}
    if not origin.is_relative_to(site) or origin.relative_to(site).as_posix() not in declared:
        raise ValueError(f"authority provider {module} does not resolve to its distribution")
    locations = tuple(Path(location).resolve(strict=True) for location in spec.submodule_search_locations)
    if locations != (origin.parent,):
        raise ValueError(f"authority provider {module} has ambiguous package roots")

    # Delvewheel and auditwheel keep native dependencies in a sibling .libs directory.
    payload_roots = (locations[0], site / f"{module}.libs", site / f"{name.replace('-', '_')}.libs")
    payload = set()
    relative_roots = tuple(root.relative_to(site) for root in set(payload_roots))
    for root in set(payload_roots):
        if root.is_dir():
            for path in root.rglob("*"):
                relative = path.relative_to(site)
                if "__pycache__" not in relative.parts and path.is_file():
                    payload.add(relative.as_posix())
    for entry in files:
        relative = Path(str(entry))
        if (relative.parts and "__pycache__" not in relative.parts
                and any(relative.is_relative_to(root) for root in relative_roots)):
            payload.add(relative.as_posix())

    content = hashlib.sha256()
    for relative in sorted(payload):
        path = site / relative
        if not path.resolve(strict=True).is_relative_to(site):
            raise ValueError(f"authority provider file escapes its installation: {relative}")
        content.update(relative.encode("utf-8"))
        content.update(b"\0")
        content.update(bytes.fromhex(_hash_file(path)))
    return {"version": dist.version, "file_count": len(payload), "sha256": content.hexdigest()}


def runtime_identity() -> dict:
    executables = {"launcher": Path(sys.executable)}
    if sys.platform == "win32":
        base = Path(sys.base_prefix)
        executables["interpreter"] = base / "python.exe"
        executables["python_dll"] = base / f"python{sys.version_info.major}{sys.version_info.minor}.dll"
        for path in sorted((base / "DLLs").iterdir()):
            if path.suffix.lower() in {".pyd", ".dll"}:
                executables[f"DLLs/{path.name}"] = path
        for path in sorted(base.glob("vcruntime*.dll")):
            executables[path.name] = path
    environment = {
        key: None if key not in os.environ else hashlib.sha256(os.fsencode(os.environ[key])).hexdigest()
        for key in _ENVIRONMENT
    }
    return {
        "schema": "di-authority-runtime-v1",
        "python": platform.python_version(),
        "platform": [sys.platform, platform.machine(), platform.release()],
        "binaries": {name: _hash_file(path) for name, path in executables.items()},
        "environment": environment,
        "providers": {name: _provider_identity(module, name) for module, name in _PROVIDERS},
    }
