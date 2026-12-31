"""The project's working horn: FAV-013 with front-edge handles, h15_fav13 solve 40 (ledger L24), rebuilt from the archived handle values."""
import json; from walls import *; from hornlab_search.design.generators import record_handles_lip_family as LIP, grid as GR; from tools.horn_sections import check
E = Path('/home/user/Hornfab/docs/evidence/spline_handles_2026-12-26')
def rebuild(run='h15_fav13', n=40):
    cfg = load_config(str(E / f'configs/{run}.yaml')); r = [json.loads(l) for l in open(E / f'data/{run}.jsonl')][n]; keys = json.load(open(E / f'data/{run}.keys.json')); rows = cfg.generator['rows']; P = np.asarray(rows['points'], float)
    return LIP.deform(P, dict(zip(keys, r['x'])), rows['knots']), r, float(cfg.generator['wall_thickness_mm'])
if __name__ == "__main__":
    P, r, t = rebuild(); c = check(P); print(r['hash'], 'F', round(r['F'], 3), 'edge', c['edge_mm'], c['warnings']); print('bulge', c['bulge_pct'], 'thickness', t, 'size mm', 2 * P[..., 0].max(), 2 * P[..., 1].max(), P[..., 2].max(), 'narrowest', np.hypot(P[..., 0], P[..., 1]).min())
    np.save('/tmp/claude-0/s/914143562866/scratchpad/work/sweeps/w24_wall.npy', P); a = lame_shell.offset_quarter_surface(P, t)[0]; b_ = GR.grid_outer_points(P, t); print('skin normal vs grid: largest difference mm', np.linalg.norm(a - b_, axis=-1).max())
    P2, r2, _ = rebuild('h15_fav13_wide', 17) if False else (None, None, None)
