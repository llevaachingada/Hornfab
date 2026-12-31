"""corner_config.py OLD_CONFIG NEW_NAME [--share 0.10] [--solve RUN N]: put corner handles (record_handles_corner_v1) on a horn.

Host = the seed shape of OLD_CONFIG, or solve N of RUN if given. Every limit is SHARE of the handle's straight distance
from the centre of the driver exit, so one search unit (a twelfth of the range) is SHARE / 6 of that distance.
Checks that zero returns the host, then how many random shapes build. CPU only.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
from hornlab_search.config import load_config
from hornlab_search.design.generators import family_registry, record_handles_corner_family as C
from hornlab_search.design.generators.registry import GeneratorError
from tools.horn_sections import check
import handle_layout as HL
ap = argparse.ArgumentParser(); ap.add_argument("old"); ap.add_argument("name"); ap.add_argument("--share", type=float, default=.10); ap.add_argument("--solve", nargs=2); a = ap.parse_args()
E = ROOT / "docs/evidence/spline_handles_2026-12-26"; raw = yaml.safe_load((E / f"configs/{a.old}.yaml").read_text(encoding="utf8")); brief = load_config(E / f"configs/{a.old}.yaml").brief; rows = raw["generator"]["rows"]
old = next(f for f in family_registry.mesh_build_families() if f.is_family_spec(raw["generator"])); x, host = dict(raw["seed_params"]), rows["host_id"]
if a.solve:
    r = [json.loads(l) for l in (E / f"data/{a.solve[0]}.jsonl").read_text().splitlines()][int(a.solve[1])]; x.update(zip(json.loads((E / f"data/{a.solve[0]}.keys.json").read_text()), r["x"])); host = f"{a.solve[0]}/{r['hash']}"
P = old.resolve_grid(old.design_params(raw["generator"], x, brief)["grid"], brief)["inner_points"]
spec = C.spec_from_points(P, host_id=host, wall_thickness_mm=raw["generator"]["wall_thickness_mm"], source_auto_angle_deg=rows["source_auto_angle_deg"], outer_offset="grid")
corner = spec["rows"]["corner_deg"]; R = {"g_" + n["name"]: n["R"] for n in HL.nodes(P, C.KNOTS, corner)}
for e in HL.edges(P, corner): R["g_l" + e["wall"]] = R["g_o" + e["wall"]] = e["R"]
lim = {k: round(a.share * R[k], 2) for k in C.KNOBS}; zero = {k: 0.0 for k in C.KNOBS}
g = C.resolve_grid(C.design_params(spec, zero, brief)["grid"], brief); assert np.array_equal(g["inner_points"], P)
raw.update(name=a.name, description=f"corner handles on {host}, limits {a.share:.0%} of the distance to the driver, diagonal on the corner at {corner:.1f} deg", generator=spec, seed_params=zero, bounds={k: {"lo": -v, "hi": v} for k, v in lim.items()})
(E / f"configs/{a.name}.yaml").write_text(json.dumps(raw), encoding="utf8"); print("host", host, "corner %.2f" % corner, "| limits", lim); print("host shape", check(P)["edge_mm"], check(P)["warnings"])
rng = np.random.default_rng(1)
for s in (1 / 3, 1.0):
    ok = 0
    for _ in range(30):
        try: C.resolve_grid(C.design_params(spec, {k: float(rng.uniform(-v, v) * s) for k, v in lim.items()}, brief)["grid"], brief); ok += 1
        except GeneratorError: pass
    print(f"random shapes inside {s:.0%} of the limits: {ok}/30 build")
