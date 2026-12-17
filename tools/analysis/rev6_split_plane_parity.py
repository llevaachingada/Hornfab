"""B5 / App. A.4 WO-B2: split-plane neutral parity on the Crowe-X parent a9d9616a788a.

Builds the parent three ways and compares the generated geometry and the mesher output:

1. **absent** - ``g_s_v`` is not a knob at all (the historical recipe).  The archived
   ``xx_r55_sV_absent_check.yaml`` still carries a ``g_s_v`` *bound*, which ``DesignSpace``
   would silently fill with the bound midpoint; the tool strips that bound for this arm so
   "absent key" really means absent.
2. **neutral** - ``g_s_v = g_s``.
3. **neutral again** - a second, independent load+generate call of the same neutral recipe,
   to separate recipe parity from generator non-determinism.

Compares inner arrays (grid row points), mouth/span metadata, content hashes, then meshes both
and compares the ``mesh.msh`` bytes, topology and z extent.  No solve, no queue, no writes to
``runs``.  Classifies the result as A.4 outcome (i)/(ii)/(iii).

    .venv\\Scripts\\python.exe tools/analysis/rev6_split_plane_parity.py \
        --out docs/evidence/campaign_rev6_2026-12-12/science
"""
from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[2]
CFG_DIR = REPO / "examples" / "typologies" / "rev55_append_2026-12-11"
ABSENT = CFG_DIR / "xx_r55_sV_absent_check.yaml"
NEUTRAL = CFG_DIR / "r55_sV_neutral_sV045.yaml"


def _load_raw(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _design(raw: dict, *, drop_sv_bound: bool, work: Path, name: str):
    from hornlab_search.config import load_config
    from hornlab_search.design.space import DesignSpace

    data = json.loads(json.dumps(raw))
    if drop_sv_bound:
        data.get("bounds", {}).pop("g_s_v", None)
        data.get("seed_params", {}).pop("g_s_v", None)
    p = work / f"{name}.yaml"
    p.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    cfg = load_config(str(p))
    design = DesignSpace.from_config(cfg).seed
    return cfg, design


def _generate(raw: dict, knobs: dict, cfg) -> tuple[np.ndarray, dict]:
    from hornlab_search.design.generators import grid

    spec = {k: v for k, v in raw["generator"].items() if k != "seed_policy"}
    pts, meta = grid.rows_grid_points(spec, dict(knobs), cfg.brief)
    return np.asarray(pts, float), meta


def _arr_cmp(a: np.ndarray, b: np.ndarray) -> dict:
    if a.shape != b.shape:
        return {"same_shape": False, "shape_a": list(a.shape), "shape_b": list(b.shape)}
    d = np.abs(a - b)
    scale = max(float(np.abs(a).max()), float(np.abs(b).max()), 1e-30)
    ulp = float(np.spacing(np.float64(scale)))
    return {
        "same_shape": True,
        "exact_equal": bool(np.array_equal(a, b)),
        "max_abs_diff": float(d.max()),
        "max_ulp_diff": float(d.max() / ulp) if ulp else None,
        "n_diff": int(np.count_nonzero(d)),
        "sha_a": hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest(),
        "sha_b": hashlib.sha256(np.ascontiguousarray(b).tobytes()).hexdigest(),
    }


def _mesh(cfg, design, work: Path, name: str) -> dict:
    from hornlab_search.config import mesh_spec
    from hornlab_search.mesh import build

    out = work / f"mesh_{name}"
    m = build.build_mesh(design, mesh_spec("screen", cfg), cfg, out, mode="screen")
    data = Path(m.path).read_bytes()
    pts, tris = build.read_msh(Path(m.path)) if hasattr(build, "read_msh") else (None, None)
    info = {
        "path": str(m.path),
        "sha256": hashlib.sha256(data).hexdigest(),
        "n_triangles": int(m.n_triangles),
        "n_dof": m.n_dof,
        "quadrants": m.quadrants,
        "symmetry_plane": m.symmetry_plane,
        "bbox_m": [float(v) for v in m.bbox_m],
        "z_extent_mm": float(m.bbox_m[5] - m.bbox_m[2]) * 1000.0,
        "terminal_rim_wh_mm": [float(v) for v in m.terminal_rim_wh_mm] if m.terminal_rim_wh_mm else None,
    }
    if pts is not None:
        info["mesh_points"] = int(np.asarray(pts).shape[0])
        info["mesh_triangles"] = int(np.asarray(tris).shape[0])
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="rev6_split_"))
    raw_abs = _load_raw(ABSENT)
    raw_neu = _load_raw(NEUTRAL)

    cfg_a, des_a = _design(raw_abs, drop_sv_bound=True, work=work, name="absent")
    cfg_n, des_n = _design(raw_neu, drop_sv_bound=False, work=work, name="neutral_a")
    cfg_n2, des_n2 = _design(raw_neu, drop_sv_bound=False, work=work, name="neutral_b")

    ka = des_a.params["grid"]["knobs"]
    kn = des_n.params["grid"]["knobs"]
    kn2 = des_n2.params["grid"]["knobs"]

    pa, ma = _generate(raw_abs, ka, cfg_a)
    pn, mn = _generate(raw_neu, kn, cfg_n)
    pn2, mn2 = _generate(raw_neu, kn2, cfg_n2)

    cmp_an = _arr_cmp(pa, pn)
    cmp_nn = _arr_cmp(pn, pn2)
    mesh_a = _mesh(cfg_a, des_a, work, "absent")
    mesh_n = _mesh(cfg_n, des_n, work, "neutral_a")
    mesh_n2 = _mesh(cfg_n2, des_n2, work, "neutral_b")

    rows_deterministic = (cmp_nn.get("exact_equal") and mesh_n["sha256"] == mesh_n2["sha256"])
    same_arrays = bool(cmp_an.get("exact_equal"))
    same_mesh = mesh_a["sha256"] == mesh_n["sha256"]
    if same_arrays and same_mesh:
        outcome = "iii: identical arrays and meshes -> the archived 0.324 vs 0.396 gap is a cohort difference"
    elif same_arrays and not same_mesh:
        outcome = "i: bit-identical arrays, different meshes -> mesher non-determinism; request a matched re-solve"
    else:
        outcome = ("ii: different arrays -> the split path is a different law/discretisation; keep it a "
                   "separate identity, no equality fast path in grid.py")

    result = {
        "parent_recipe": "a9d9616a788a (Rev 5.5 Crowe-X parent)",
        "absent_config": str(ABSENT.relative_to(REPO)),
        "neutral_config": str(NEUTRAL.relative_to(REPO)),
        "knobs_absent": ka, "knobs_neutral": kn,
        "absent_has_g_s_v": "g_s_v" in ka, "neutral_g_s_v_equals_g_s": float(kn.get("g_s_v", -1)) == float(kn.get("g_s", -2)),
        "inner_absent_vs_neutral": cmp_an,
        "inner_neutral_repeat": cmp_nn,
        "meta_absent": {k: ma.get(k) for k in ("mouth_w_mm", "mouth_h_mm", "x_span_mm", "n", "s", "k", "q",
                                               "a_h_deg", "a_v_deg", "rows_type", "span", "n_phi", "n_s")},
        "meta_neutral": {k: mn.get(k) for k in ("mouth_w_mm", "mouth_h_mm", "x_span_mm", "n", "s", "k", "q",
                                                "a_h_deg", "a_v_deg", "rows_type", "span", "n_phi", "n_s")},
        "mesh_absent": mesh_a, "mesh_neutral": mesh_n, "mesh_neutral_repeat": mesh_n2,
        "rows_deterministic": bool(rows_deterministic),
        "same_inner_arrays": same_arrays, "same_mesh_bytes": same_mesh,
        "outcome": outcome,
    }
    (a.out / "SPLIT_PLANE_PARITY.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")

    md = ["# B5 / WO-B2 - split-plane neutral parity (Crowe-X parent recipe)", "",
          f"Outcome: **{outcome}**", "",
          f"- absent knob set has g_s_v: {result['absent_has_g_s_v']}; "
          f"neutral g_s_v == g_s: {result['neutral_g_s_v_equals_g_s']}",
          f"- inner arrays absent vs neutral: exact={cmp_an.get('exact_equal')} "
          f"max|d|={cmp_an.get('max_abs_diff')} max_ulp={cmp_an.get('max_ulp_diff')} "
          f"n_diff={cmp_an.get('n_diff')}",
          f"- inner arrays neutral vs neutral (second call): exact={cmp_nn.get('exact_equal')} "
          f"max|d|={cmp_nn.get('max_abs_diff')}",
          f"- mouth absent {ma.get('mouth_w_mm'):.4f} x {ma.get('mouth_h_mm'):.4f} mm, "
          f"neutral {mn.get('mouth_w_mm'):.4f} x {mn.get('mouth_h_mm'):.4f} mm",
          f"- x_span absent {ma.get('x_span_mm'):.4f} vs neutral {mn.get('x_span_mm'):.4f} mm",
          f"- mesh sha absent `{mesh_a['sha256'][:16]}` neutral `{mesh_n['sha256'][:16]}` "
          f"repeat `{mesh_n2['sha256'][:16]}`",
          f"- mesh triangles {mesh_a['n_triangles']} / {mesh_n['n_triangles']}, "
          f"z extent {mesh_a['z_extent_mm']:.3f} / {mesh_n['z_extent_mm']:.3f} mm",
          f"- rows_deterministic (same neutral twice): {rows_deterministic}",
          "", "No GPU solve was run; WO-B2 needs one only under outcome (i)."]
    (a.out / "SPLIT_PLANE_PARITY.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("outcome", "same_inner_arrays", "same_mesh_bytes",
                                             "rows_deterministic")}, indent=1))
    print((a.out / "SPLIT_PLANE_PARITY.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
