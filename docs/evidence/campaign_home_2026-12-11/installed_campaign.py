"""Campaign 2026-12-11 copy of home_next installed.py: stage/solve the W1 leaders in 10/12-inch cabinets."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.system import two_way_library as lib

PARENTS = {   # campaign_home_2026-12-11: current W1 leaders (fixed-pose controls, not WP7a placement)
    "LEAD-500": ("20261210T081511Z-screen-cb8e6f", "04d3561b8b20"),
    "LEAD-420": ("20261209T204746Z-screen-fad467", "d5f665f17c37"),
}
CABINETS = lib.LIBRARY / "cabinets"
LIBRARY = ROOT / "system_runs/campaign_home_2026-12-11_epw8"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["stage", "solve"])
    parser.add_argument("horn", choices=PARENTS)
    parser.add_argument("box", choices=lib.BOXES)
    args = parser.parse_args()
    run, design = PARENTS[args.horn]
    lib.LIBRARY = LIBRARY
    case = LIBRARY / "cases" / f"{args.horn}__{args.box}"
    if args.action == "stage":
        if (case / "fields.npz").exists():
            raise FileExistsError(case)
        original = CABINETS / args.box / "exterior.msh"
        target = LIBRARY / "cabinets" / args.box / "exterior.msh"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(original, target)
        assert sha(target) == sha(original)
        entry = dict(id=args.horn, title=f"Home {design}", design_hash=design,
                     runs={"screen": {"run_dir": run}})
        lib.favorites = lambda: {args.horn: entry}
        # Refine only the horn. Retain the original cabinet and its grid.
        cabinet_epw = lib.EPW
        lib.EPW = 8.0
        if "/" in run:
            # The favorites loader drops nested run components. Resolve the exact tier first.
            from hornlab_search.system.horn_full_domain import discover_asset
            from hornlab_search.config import load_config, mesh_spec
            from hornlab_search.mesh.build import build_mesh
            from dataclasses import replace
            import numpy as np
            asset = discover_asset(ROOT / "runs", run, design)
            cfg = load_config(asset.config_path)
            spec = replace(mesh_spec("screen", cfg), epw=lib.EPW, f_max_hz=lib.F_MAX_HZ, quadrants="1")
            folder = LIBRARY / "horns" / f"{args.horn}_{design}"
            if not (folder / "mesh.msh").exists():
                built = build_mesh(asset.design, spec, cfg, folder / "quarter", mode="screen")
                points, tris, tags = lib.read_mesh(Path(built.path))
                stored = lib.read_mesh(asset.mesh_path)[0]
                for limit in (np.min, np.max):
                    if np.max(abs(limit(points, axis=0) - limit(stored, axis=0))) > .002:
                        raise ValueError("stored bounds differ by over 2 mm")
                lib.write_mesh(folder / "mesh.msh", *lib.mirror_quarter(points, tris, tags))
        else:
            lib.horn_mesh(entry)
        lib.EPW = cabinet_epw
        lib.build(args.horn, args.box)
        record = json.loads((case / "case.json").read_text())
        record["horn_epw"] = 8.0
        (case / "case.json").write_text(json.dumps(record, indent=2))
        (case / "mesh.sha256").write_text(sha(case / "mesh.msh"))
    data = json.loads((case / "case.json").read_text())
    if (data["design_hash"] != design or data["box"] != args.box
            or data["box_parameters"] != lib.BOXES[args.box]
            or sha(case / "mesh.msh") != (case / "mesh.sha256").read_text()):
        raise ValueError("staged identity mismatch")
    print(case.name, data["mesh"]["points"], data["status"], flush=True)
    if args.action == "solve":
        lib.solve(args.horn, args.box)


if __name__ == "__main__":
    main()
