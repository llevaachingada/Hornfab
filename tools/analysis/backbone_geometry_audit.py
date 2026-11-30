"""Geometry audit of CD-backbone designs against their neutral parents (CPU only; outside every digest).

Applies the throat-sculpt study's acceptance checks (docs/research/typologies/sculpted_throat_2026-11-25/) to the
cd-backbone kinds (rolled_family_rect_bb_v1, klangfilm_lame_hv_bb_v1, rows_bb_v1):

* pinch: min over each row's pre-roll of r / r0 (r0 = throat radius); < 1 would be a true constriction;
* section area: quarter-section area at each station index (rows share the station index), checked non-decreasing
  up to the earliest forward (max-z) station; a dip is a waist even when no single meridian pinches;
* entrance: wall angle at the first two stations of the H and V rows vs the neutral parent (driver match);
* identity: max displacement at the throat station, from each row's forward station on (return), and at the rim;
* core extent: axial span of stations moved by more than 0.05 mm (the sculpt pilot's neutral-core caveat).

    .venv\\Scripts\\python.exe tools/analysis/backbone_geometry_audit.py CONFIG [CONFIG ...] --json out.json
The neutral parent is the same config with g_bb_h = g_bb_v = 0.
"""
from __future__ import annotations

import argparse, copy, json, math, sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def resolve(cfg_path: Path, neutral: bool):
    from hornlab_search.config import brief_for_envelope_adapter, load_config
    from hornlab_search.design.generators import cd_backbone_family, cd_backbone_rows_family
    cfg = load_config(cfg_path)
    gen = {k: v for k, v in cfg.generator.items() if k != 'seed_policy'}
    knobs = dict(cfg.seed_params)
    if neutral:
        knobs.update(g_bb_h=0.0, g_bb_v=0.0)
    brief = brief_for_envelope_adapter(cfg.brief)
    for fam in (cd_backbone_family, cd_backbone_rows_family):
        if fam.is_family_spec(gen):
            block = fam.design_params(gen, knobs, brief)['grid']
            return fam.resolve_grid(block, brief)['inner_points']
    raise SystemExit(f'{cfg_path}: not a cd-backbone kind ({gen.get("rows", {}).get("type")})')


def quarter_area(section_xy: np.ndarray) -> float:
    """Area of the quarter section bounded by the two symmetry axes and the row points (shoelace)."""
    pts = np.vstack(([0.0, 0.0], section_xy, [0.0, 0.0]))
    x, y = pts[:, 0], pts[:, 1]
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def entrance_deg(row: np.ndarray, plane: str) -> float:
    r = row[:, 0] if plane == 'H' else row[:, 1]
    return float(math.degrees(math.atan2(r[1] - r[0], row[1, 2] - row[0, 2])))


def audit(cfg_path: Path) -> dict:
    new = resolve(cfg_path, neutral=False)
    old = resolve(cfg_path, neutral=True)
    rho = np.hypot(new[..., 0], new[..., 1])
    fwd = [int(np.argmax(new[j, :, 2])) for j in range(new.shape[0])]
    r0 = float(np.hypot(*old[0, 0, :2]))
    pinch = min(float(rho[j, :fwd[j] + 1].min()) for j in range(new.shape[0])) / r0
    f_min = min(fwd)
    areas = np.array([quarter_area(new[:, s, :2]) for s in range(f_min + 1)])
    areas_old = np.array([quarter_area(old[:, s, :2]) for s in range(f_min + 1)])
    d = np.linalg.norm(new - old, axis=2)
    moved = np.where((d > 0.05).any(axis=0))[0]
    core = [float(new[0, moved.min(), 2]), float(new[0, moved.max(), 2])] if moved.size else None
    ret = max(float(d[j, fwd[j]:].max()) for j in range(new.shape[0]))
    return {
        'config': cfg_path.as_posix(),
        'min_r_over_r0': round(pinch, 6), 'pinch': bool(pinch < 1.0 - 1e-9),
        'area_monotone_to_forward': bool(np.all(np.diff(areas) >= -1e-6)),
        'area_min_step_mm2': round(float(np.diff(areas).min()), 4),
        'parent_area_monotone': bool(np.all(np.diff(areas_old) >= -1e-6)),
        'entrance_deg_H': [round(entrance_deg(old[0], 'H'), 3), round(entrance_deg(new[0], 'H'), 3)],
        'entrance_deg_V': [round(entrance_deg(old[-1], 'V'), 3), round(entrance_deg(new[-1], 'V'), 3)],
        'throat_station_max_delta_mm': float(d[:, 0].max()),
        'return_max_delta_mm': ret, 'rim_max_delta_mm': float(d[:, -1].max()),
        'max_displacement_mm': round(float(d.max()), 3),
        'core_extent_z_mm': [round(v, 2) for v in core] if core else None,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('configs', nargs='+', type=Path)
    ap.add_argument('--json', type=Path)
    args = ap.parse_args()
    rows = []
    for c in args.configs:
        try:
            rows.append(audit(c))
        except SystemExit as exc:
            rows.append({'config': c.as_posix(), 'skipped': str(exc)})
    for r in rows:
        if 'skipped' in r:
            print(f"{Path(r['config']).stem:34s} skipped: {r['skipped']}")
            continue
        print(f"{Path(r['config']).stem:34s} r_min/r0 {r['min_r_over_r0']:.4f} area_mono {r['area_monotone_to_forward']!s:5s} "
              f"(parent {r['parent_area_monotone']!s:5s}) entrH {r['entrance_deg_H']} entrV {r['entrance_deg_V']} "
              f"throat {r['throat_station_max_delta_mm']:.1e} return {r['return_max_delta_mm']:.1e} rim {r['rim_max_delta_mm']:.1e} "
              f"max {r['max_displacement_mm']} core z {r['core_extent_z_mm']}")
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
