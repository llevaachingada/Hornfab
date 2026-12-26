"""Put the HornFab panel into Boundary Lab. Run once, and again after either program moves or updates.

    .venv\\Scripts\\python.exe integrations\\boundary_lab\\install.py
    .venv\\Scripts\\python.exe integrations\\boundary_lab\\install.py --boundary-lab "D:\\Boundary Lab"

It copies one folder into Boundary Lab's own plugin folder and notes where each program is. It changes nothing else in either.
To take it out, delete ``geometry_providers/hornfab`` in the Boundary Lab folder.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def places(root: Path) -> tuple[Path, list[str]] | None:
    """(plugin folder, start command) for a source checkout or an installed copy, or None when ``root`` is neither."""
    if (root / "src" / "blab").is_dir():
        python = next((p for p in (root / ".venv" / "Scripts" / "python.exe", root / ".venv" / "bin" / "python") if p.is_file()), None)
        return (root / "geometry_providers", [str(python), "-m", "blab.cli", "gui"]) if python else None
    exe = root / "Boundary Lab.exe"
    return (root / "resources" / "geometry_providers", [str(exe)]) if exe.is_file() else None


def find() -> list[Path]:
    """Every Boundary Lab on this computer that can be started, the ones too old to open a horn last and only if alone."""
    sys.path.insert(0, str(ROOT))
    from hornlab_search.system.boundarylab.probe import probe_boundarylab
    seen = [Path(r.path) for r in probe_boundarylab().roots]
    if os.environ.get("LOCALAPPDATA"):                   # where Boundary Lab's own Windows installer puts it
        seen.append(Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Boundary Lab")
    able = [p for p in dict.fromkeys(seen) if places(p)]
    return [p for p in able if has(p, "gui.py", ".blab.json") is not False] or able[:1]


def install(boundary_lab: Path, runs: Path, python: Path = Path(sys.executable)) -> Path:
    got = places(boundary_lab)
    if got is None:
        raise SystemExit(f"{boundary_lab} is not a Boundary Lab that can start. For a source folder, run its "
                         "01_install_update_boundary-lab.bat first.")
    if has(boundary_lab, "gui.py", ".blab.json") is False:
        raise SystemExit(f"{boundary_lab} is older than release 0.5.1 and can't be started with a horn in it. Nothing was changed.\n"
                         "Leave that folder as it is, HornFab's speaker tools are matched to its exact version. Install a newer\n"
                         "Boundary Lab next to it and run this again with --boundary-lab and the new folder.")
    plugins, command = got
    target = plugins / "hornfab"
    if target.exists():
        manifest = target / "provider.json"
        if not manifest.is_file() or json.loads(manifest.read_text(encoding="utf-8")).get("id") != "hornfab.link":
            raise SystemExit(f"{target} exists and is not the HornFab plugin. Nothing was changed.")
        shutil.rmtree(target)
    shutil.copytree(HERE / "hornfab", target, ignore=shutil.ignore_patterns("__pycache__", "hornfab.json"))
    # An installed Boundary Lab runs with its own PATH and Julia. What HornFab needs is what this window has now.
    env = {k: v for k, v in os.environ.items() if k.upper() == "PATH" or k.upper().startswith("JULIA_")}
    where = {"python": str(python), "root": str(ROOT), "runs": str(runs), "env": env}
    (target / "hornfab.json").write_text(json.dumps(where, indent=1), encoding="utf-8")
    shared = runs / ".boundary_lab"
    shared.mkdir(parents=True, exist_ok=True)
    (shared / "install.json").write_text(json.dumps({"command": command, "cwd": str(boundary_lab), "plugin": str(target)}, indent=1),
                                         encoding="utf-8")
    return target


def has(boundary_lab: Path, file: str, text: str) -> bool | None:
    """Whether a source checkout's ``src/blab/<file>`` contains ``text``; None for an installed copy, which has no source."""
    path = boundary_lab / "src" / "blab" / file
    return text in path.read_text(encoding="utf-8") if path.is_file() else None


def main() -> int:
    ap = argparse.ArgumentParser(description="Put the HornFab panel into Boundary Lab.")
    ap.add_argument("--boundary-lab", type=Path, help="Boundary Lab's folder, when it isn't found by itself")
    ap.add_argument("--runs", type=Path, default=ROOT / "runs", help="HornFab's runs folder (default: %(default)s)")
    a = ap.parse_args()
    found = [a.boundary_lab] if a.boundary_lab else find()
    if not found:
        print('Boundary Lab was not found. Say where it is:  install.py --boundary-lab "C:\\path\\to\\Boundary Lab"')
        return 1
    if len(found) > 1:
        print("More than one Boundary Lab was found. Run this again with --boundary-lab and one of these:")
        print("\n".join(f"  {p}" for p in found))
        return 1
    bl = found[0].resolve()
    print(f"HornFab panel installed in {install(bl, a.runs.resolve())}")
    if has(bl, "generators/base.py", "reduced: bool") is False:
        print("\nThis Boundary Lab is older than 2026-12-07. It works, but it solves the whole horn instead of a quarter, which is\n"
              "about four times slower. The change is newer than release 0.5.1.")
    print("\nLeft to do, once:\n  1. Start Boundary Lab (close it first if it is open).\n"
          "  2. Edit > Generator Plugins, tick HornFab, OK.\n"
          "  3. In the HornFab app, open a horn and press Open in Boundary Lab.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
