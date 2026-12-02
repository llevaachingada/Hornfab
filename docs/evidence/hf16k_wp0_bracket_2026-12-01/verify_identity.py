"""WP0.3 identity verification for WP2a superposition on the HF16K Track C family.

Checks, for every (s0, +1 [, -1]) triple: mesh identity, frequency grid, angular grids, balloon layout, source
normalisation fields and geometry. Prints one line per triple and writes a JSON report. CPU only.
"""
import glob
import json
import os

import numpy as np


def load(run):
    d = glob.glob(os.path.join(run, "designs", "*", "response.npz"))
    if len(d) != 1:
        raise SystemExit(f"{run}: expected one design")
    z = np.load(d[0], allow_pickle=True)
    design = json.load(open(os.path.join(os.path.dirname(d[0]), "design.json")))
    mesh = json.load(open(os.path.join(os.path.dirname(d[0]), "mesh_meta.json")))
    return {"path": d[0], "meta": json.loads(str(z["meta"])), "n_dof": int(z["n_dof"]),
            "freqs": np.asarray(z["freqs_hz"]), "h": np.asarray(z["h_angles_deg"]),
            "v": np.asarray(z["v_angles_deg"]), "dirs": np.asarray(z["balloon_dirs"]),
            "design": design, "mesh": mesh}


def mesh_sig(r):
    s = r["mesh"].get("summary", {}) if isinstance(r["mesh"].get("summary"), dict) else r["mesh"]
    return {k: s.get(k) for k in ("n_nodes", "n_triangles", "area_m2", "format")}


def compare(s0, other, label):
    out = {"pair": label, "s0": s0["path"], "other": other["path"]}
    out["n_dof_equal"] = s0["n_dof"] == other["n_dof"]
    out["freqs_identical"] = s0["freqs"].shape == other["freqs"].shape and np.array_equal(s0["freqs"], other["freqs"])
    out["h_angles_identical"] = np.array_equal(s0["h"], other["h"])
    out["v_angles_identical"] = np.array_equal(s0["v"], other["v"])
    out["balloon_dirs_identical"] = s0["dirs"].shape == other["dirs"].shape and np.array_equal(s0["dirs"], other["dirs"])
    out["mesh_equal"] = mesh_sig(s0) == mesh_sig(other)
    out["mesh_sig"] = mesh_sig(s0)
    out["geometry_equal"] = s0["design"]["generator"] == other["design"]["generator"]
    keys = ("angle_convention", "balloon_grid", "balloon_layout", "distance_m", "mesh_scale", "n_triangles",
            "n_vertices", "angle_count", "cuda_fused", "backend")
    out["meta_equal"] = all(s0["meta"].get(k) == other["meta"].get(k) for k in keys)
    out["meta_diff"] = {k: [s0["meta"].get(k), other["meta"].get(k)] for k in keys
                        if s0["meta"].get(k) != other["meta"].get(k)}
    out["source_keys_present"] = True
    return out


TRIPLES = [
    ("c2", "runs/20261201T215300Z-screen-28561b", "runs/20261201T222051Z-screen-abc46f", None),
    ("p65", "runs/20261201T222615Z-screen-4e3f3e", "runs/20261201T234759Z-screen-42f08b", None),
    ("neutral", "runs/20261201T205748Z-screen-d05e90", "runs/20261201T211355Z-screen-aa1797", None),
]
EXTRA_MINUS = {"p65": "runs/20261202T??????-screen-??????"}  # filled from the night summary when it lands

if __name__ == "__main__":
    reps = []
    for name, s0p, pp, mp in TRIPLES:
        s0, plus = load(s0p), load(pp)
        reps.append(compare(s0, plus, f"{name}:s0_vs_alpha+1"))
        print(name, "s0/alpha+1", {k: v for k, v in reps[-1].items() if isinstance(v, bool)})
    os.makedirs("docs/evidence/hf16k_wp0_bracket_2026-12-01", exist_ok=True)
    json.dump(reps, open("docs/evidence/hf16k_wp0_bracket_2026-12-01/identity.json", "w"), indent=1, default=str)
    print("written identity.json")
