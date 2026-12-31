"""Builds configurations 6 and 7: one closed skin, horn mouth level with the woofer. Geometry only, nothing is solved. Uses the project's own builder, one_body.py.
    python build_open.py ONE_SURFACE_DIR OUT_DIR open12 [size_mm] ['{"S": 260}']       one mesh in OUT_DIR
    python build_open.py ONE_SURFACE_DIR runs/open_2026-12-31/open12 open12 bands      the meshes speaker.py solves: low (20 mm, to 1.2 kHz), mid (14 mm, to 4 kHz), high (7 mm round the horn, to 8 kHz)
ONE_SURFACE_DIR = docs/evidence/one_surface_2026-12-27 of pull request 95. Shapes and sizes: ../bodies/layouts_open.json, ready to paste into the run sheet's layouts.json. Needs numpy, scipy, gmsh, on Linux also libGLU.
Frame: mm, x right, y up, z forward, horn axis at y = 0, front plane at z = 0. Only x >= 0 is built.
REFUSES a body with any part of the horn or front more than 1 mm forward of the woofer's edge, or with a covered cone (owner's rule of 2026-12-31).
Stored results: ../bodies/open12 and ../bodies/open10, 12 mm mesh."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]; EV = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(EV / "scripts")); sys.path.insert(0, str(HERE.parents[2])); sys.path.insert(0, str(HERE / "scripts"))
import one_body as ob, free_view
ref = EV.parent / "one_surface_tuning_2026-12-29/bodies/today"; Z = np.load(ref / "faces.npz"); S0 = json.loads((ref / "body.json").read_text(encoding="utf-8"))["p"]["S"]; BANDS = dict(low=(20., 2., None), mid=(14., 2., None), high=(7., 3.5, 250.))


def cone(p):
    """the 12-inch cone of the stored first body, scaled to this piston. The builder would read it from Boundary Lab's library cabinet, which a cloud machine does not have"""
    q = Z["X"][np.unique(Z["T"][Z["g"].astype(str) == "cone"])] * 1e3; r = np.hypot(q[:, 0], q[:, 1] + S0); z = q[:, 2] - q[r > r.max() - .5, 2].mean(); g = np.r_[0., np.linspace(8, r.max() - 4, 14)]; rc = ob.WOOFERS[p["woofer"]]["rc"]; k = rc / r.max()
    return np.r_[g * k, rc], np.r_[[float(np.median(z[np.argsort(abs(r - x))[:6]])) for x in g], 0.] * k


ob.cone = cone
out, name, how = Path(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "12"; L = json.loads((HERE / "bodies/layouts_open.json").read_text(encoding="utf-8"))[name]; p = dict(L["p"]); p.update(json.loads(sys.argv[5]) if len(sys.argv) > 5 else {})
I, _ = ob.horn_grid(HERE / "bodies" / Path(L["horn"]).name); b = ob.Body(p, I); f = b.facts(); print(json.dumps(f, default=str))
for band, (size, rear, reach) in (BANDS.items() if how == "bands" else [("", (float(how), 2., None))]):
    X, T, g = ob.build(b, size, rear=rear, reach=reach); c = ob.check(X, T, g, b, I); g = np.asarray(g).astype(str); assert c["closed"] and c["crossing_pairs"] == 0, c
    hidden, _, free = free_view.view(X, T, g, b.p["S"]); edge = X[np.unique(T[g == "cone"]), 2].max(); ahead = 1e3 * (X[np.unique(T[np.isin(g, ("horn", "front", "edge"))]), 2].max() - edge); assert hidden == 0 and ahead <= 1, f"NOT ALLOWED: {hidden:.1f} % of the cone hidden, {ahead:.0f} mm forward of the woofer"
    q = dict(b.p); q.pop("cap", None); ob.save(out / band, X, T, g, dict(shape=name, say=L["say"], horn=L["horn"], size_mm=size, p=q, facts=f, throat_radius_mm=float(np.hypot(*I[:, 0, :2].T).mean()), check=c)); print(f"{band or 'mesh'}: {len(X)} points, {len(T)} triangles, closed, no crossings, mouth {ahead:.1f} mm forward of the woofer, cone {hidden:.0f} % hidden, half volume {c['half_volume_l']} l, saved {out / band}")
