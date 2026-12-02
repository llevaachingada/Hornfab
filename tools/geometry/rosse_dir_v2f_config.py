r"""Write sculpted_rosse_dir_v2f configs (v2 + mouth finish knobs) from a v2 config; --set overrides seed knobs.

    .venv\Scripts\python.exe -B -m tools.geometry.rosse_dir_v2f_config V2.yaml --name N --seed S --out DIR [--set k=v ...]
Finish knobs default to zero setback/projection/roundover and finish_start 0.76 (= v2 geometry exactly).
"""
from __future__ import annotations
import argparse, copy
from pathlib import Path
import yaml

FINISH_BOUNDS = {"g_h_setback_mm": (-20.0, 60.0), "g_v_projection_mm": (-20.0, 40.0), "g_roundover_mm": (-10.0, 40.0),
                 "g_finish_start": (0.55, 0.9)}
FINISH_ZERO = {"g_h_setback_mm": 0.0, "g_v_projection_mm": 0.0, "g_roundover_mm": 0.0, "g_finish_start": 0.76}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("base", type=Path); ap.add_argument("--name", required=True)
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--set", action="append", default=[]); a = ap.parse_args(argv)
    c = copy.deepcopy(yaml.safe_load(a.base.read_text()))
    if c["generator"]["rows"]["type"] != "sculpted_rosse_dir_v2":
        raise SystemExit("base must be a sculpted_rosse_dir_v2 config")
    c["generator"]["rows"]["type"] = "sculpted_rosse_dir_v2f"
    seed = {**c["seed_params"], **FINISH_ZERO}
    for it in a.set:
        k, _, v = it.partition("="); seed[k] = float(v)
    for k, (lo, hi) in FINISH_BOUNDS.items():
        c["bounds"][k] = {"lo": lo, "hi": hi, "search": True}
    for k, v in seed.items():
        b = c["bounds"][k]
        if not b["lo"] <= v <= b["hi"]:
            raise SystemExit(f"{k}={v} outside [{b['lo']}, {b['hi']}]")
    c["seed_params"] = seed; c["name"] = a.name; c["search"]["seed"] = a.seed
    c["description"] = f"v2f (v2 + mouth finish) from {a.base.name}; overrides {a.set}; separate identity"
    a.out.mkdir(parents=True, exist_ok=True); p = a.out / f"{a.name}.yaml"
    p.write_text(yaml.safe_dump(c, sort_keys=False)); print(p.as_posix())


if __name__ == "__main__":
    main()
