"""Pack or unpack the Explorer + Design Intelligence data a fresh clone needs.

    .venv\\Scripts\\python.exe tools/data/explorer_bundle.py pack --out <bundle.zip>
    .venv\\Scripts\\python.exe tools/data/explorer_bundle.py unpack <bundle.zip>

The bundle holds the CURRENT Explorer snapshot and its curves, the matching DI index and the pilot
runs. Every file is listed with its sha256 in BUNDLE.json. Unpack checks all of them first, then
writes only under ``runs/`` and never overwrites a different file. Guide:
docs/guides/EXPLORER_DATA_BUNDLE.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path, PurePosixPath

SCHEMA = "hornlab-explorer-bundle-v1"
MANIFEST = "BUNDLE.json"
CURRENT = "runs/explorer/CURRENT"
#: Three horns that complete the DI walkthrough, and one CAD horn that is refused on purpose.
PILOT_RUNS = ("20261120T185416Z-verify-9d392f", "20261120T185520Z-verify-fec2a6",
              "20261120T185832Z-verify-e5de4a", "20261025T112519Z-screen-c6b2d8")


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def collect(root: Path, runs=PILOT_RUNS) -> list[Path]:
    snapshot = (root / CURRENT).read_text(encoding="utf-8").strip()
    if not (snapshot.startswith("snapshot-") and snapshot.endswith(".json.gz")):
        raise ValueError(f"unexpected CURRENT pointer {snapshot!r}")
    gen = snapshot[len("snapshot-"):-len(".json.gz")]
    files = [root / CURRENT, root / "runs/explorer" / snapshot,
             root / f"runs/explorer/snapshot-{gen}.curves.npz"]
    for folder in (root / "runs/explorer/di" / gen, *(root / "runs" / r for r in runs)):
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        # authority.json.gz is the retired saved knob table; nothing reads it any more.
        files += sorted(p for p in folder.rglob("*") if p.is_file() and p.name != "authority.json.gz")
    for p in files:
        if not p.is_file():
            raise FileNotFoundError(p)
    return files


def pack(root: Path, out: Path, runs=PILOT_RUNS) -> dict:
    files = collect(root, runs)
    listing = {p.relative_to(root).as_posix(): _sha(p) for p in files}
    with zipfile.ZipFile(out, "x", zipfile.ZIP_DEFLATED) as z:
        z.writestr(MANIFEST, json.dumps({"schema": SCHEMA, "files": listing}, indent=1, sort_keys=True))
        for p in files:
            z.write(p, p.relative_to(root).as_posix())
    return {"bundle": str(out), "files": len(files), "bytes": out.stat().st_size, "sha256": _sha(out)}


def _target(root: Path, name: str) -> Path:
    parts = PurePosixPath(name).parts
    if not parts or parts[0] != "runs" or ".." in parts or "\\" in name or ":" in name:
        raise ValueError(f"bundle path outside runs/: {name!r}")
    path = root.joinpath(*parts)
    if (root / "runs").resolve() not in path.resolve().parents:
        raise ValueError(f"bundle path outside runs/: {name!r}")
    return path


def unpack(root: Path, bundle: Path) -> dict:
    root = root.resolve()
    written = kept = 0
    with zipfile.ZipFile(bundle) as z:
        manifest = json.loads(z.read(MANIFEST))
        if manifest.get("schema") != SCHEMA:
            raise ValueError(f"not a {SCHEMA} bundle")
        files = manifest["files"]
        if sorted(z.namelist()) != sorted([MANIFEST, *files]):
            raise ValueError("bundle contents do not match its file list")
        for name, digest in files.items():              # check everything before writing anything
            target = _target(root, name)
            if hashlib.sha256(z.read(name)).hexdigest() != digest:
                raise ValueError(f"damaged file in bundle: {name}")
            if target.exists() and _sha(target) != digest:
                raise FileExistsError(f"{target} exists with different content; nothing was written")
        for name in sorted(files, key=lambda n: n == CURRENT):      # the pointer goes last
            target = _target(root, name)
            if target.exists():
                kept += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(name))
            written += 1
    return {"root": str(root), "written": written, "already_present": kept}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pack").add_argument("--out", type=Path, required=True)
    sub.add_parser("unpack").add_argument("bundle", type=Path)
    a = ap.parse_args(argv)
    try:
        result = pack(a.root.resolve(), a.out) if a.cmd == "pack" else unpack(a.root, a.bundle)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        sys.stderr.write(f"{type(exc).__name__}: {exc}\n")
        return 1
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
