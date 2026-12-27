"""rebase_config.py OLD_CONFIG RUN_NAME SOLVE_NO NEW_NAME [SHELL_MODE]: freeze a solved handle horn as the new host, all handles at zero.

Gives every handle its full range again around the winner, without touching the digest-bound family and its fixed
+-12 mm limit. SHELL_MODE "grid" builds the outside skin so that it does not fold at tight corners
(the wall gets thinner there); default is the mode of the old config. Units (one twelfth of the range) stay the same, so probe sizes mean the same as in the first run.
Then checks that the wall and shell are unchanged and how many random shapes over the new range are valid.
"""
import json, sys
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from hornlab_search.config import load_config
from hornlab_search.design.generators import family_registry
from hornlab_search.design.generators.registry import GeneratorError
from tools.horn_sections import check
old, run, n, name = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
E = ROOT / "docs/evidence/spline_handles_2026-12-26"; D = ROOT / "runs/spline_handles_2026-12-26" / run
raw = yaml.safe_load((E / f"configs/{old}.yaml").read_text(encoding="utf8")); brief = load_config(E / f"configs/{old}.yaml").brief
r = [json.loads(l) for l in (D / "ledger.jsonl").read_text().splitlines()][n]
R = next(f for f in family_registry.mesh_build_families() if f.is_family_spec(raw["generator"])); rows = raw["generator"]["rows"]
grid = lambda spec, k: R.resolve_grid(R.design_params(spec, k, brief)["grid"], brief)
was = grid(raw["generator"], dict(zip(json.loads((D / "keys.json").read_text()), r["x"])))
spec = R.spec_from_points(was["inner_points"], host_id=f"{run}/{r['hash']}", wall_thickness_mm=raw["generator"]["wall_thickness_mm"],
                          source_auto_angle_deg=rows["source_auto_angle_deg"], outer_offset=sys.argv[5] if len(sys.argv) > 5 else rows["outer_offset"], knots=rows["knots"])
zero = {k: 0.0 for k in R.KNOBS}; now = grid(spec, zero)
print(r["hash"], "F", r["F"], "| inner exact", np.array_equal(now["inner_points"], was["inner_points"]), "| outer max diff mm", float(np.abs(now["outer_points"] - was["outer_points"]).max()))
half = {k: (raw["bounds"][k]["hi"] - raw["bounds"][k]["lo"]) / 2 for k in R.KNOBS}
raw.update(name=name, description=f"handles again from {run} solve {n} ({r['hash']}), every range recentred", generator=spec, seed_params=zero,
           bounds={k: {"lo": -h, "hi": h} for k, h in half.items()})
(E / f"configs/{name}.yaml").write_text(json.dumps(raw), encoding="utf8")
print("check", json.dumps(check(now["inner_points"]), default=lambda v: np.round(v, 1).tolist())[:900])
rng = np.random.default_rng(1)
for share in (1 / 3, 1.0):
    ok, why = 0, set()
    for _ in range(20):
        try: grid(spec, {k: float(rng.uniform(-h, h) * share) for k, h in half.items()}); ok += 1
        except GeneratorError as e: why.add(str(e)[:120])
    print(f"random shapes at {share:.2f} of the range: {ok}/20 valid", why)
for k, v in (("g_lh", half["g_lh"]), ("g_d2", half["g_d2"])):
    try: grid(spec, {**zero, k: v}); print(k, v, "alone: valid")
    except GeneratorError as e: print(k, v, e)
