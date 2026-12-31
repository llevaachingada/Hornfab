"""Wrapped speaker horns, rebuilt from the recipe of wrap_speakers.py (2026-12-17) without touching the project's run folders.
X08 body (1-inch, OSSE rollback) -> lower lip pulled round the woofer -> top and bottom centreline pinched. Half span: rows phi -90..+90, x >= 0."""
import sys, json, copy, shutil; sys.path.insert(0, '/home/user/Hornfab'); sys.path.insert(0, '/home/user/Hornfab/docs/evidence/reference_speaker_2026-12-14/scripts')
from pathlib import Path; import numpy as np, yaml
from hornlab_search.config import load_config; from hornlab_search.geometry.record import record_for_design, SurfaceRecord; from hornlab_search.design.space import DesignSpace
from hornlab_search.design.generators import record_body as rb, grid as GR
from pull_up import pull, half, smooth as S5
def dense(a, n=3):                                                                      # as pull_fit.py (which needs pandas)
    for ax in (0, 1):
        s = a.shape[ax]; t = np.linspace(0, s-1, (s-1)*n+1); i = np.minimum(t.astype(int), s-2); w = (t-i).reshape([-1 if k == ax else 1 for k in range(3)]); a = np.take(a, i, ax)*(1-w)+np.take(a, i+1, ax)*w
    return a.reshape(-1, 3)
W = Path('/tmp/claude-0/s/914143562866/scratchpad/work/wrap'); C = Path('/home/user/Hornfab/docs/evidence/crowex_1in_loading_2026-12-14/configs')
BX = {"10": dict(box="10in_28L", w=300, h=470, d=320, y=94., r=130.5), "12": dict(box="12in", w=420, h=620, d=420, y=140., r=157.6)}
X0 = dict(g_L_mm=190., g_a_h_deg=39.6, g_a_v_deg=25., g_k_v=1., g_sf_amt=.1504, g_sf_ab=.7095, g_r_lip_mm=20.39, g_wrap_deg=157.12)
PARENT = dict(X0, t=.6, cut=0., u0=.25, S=220., dp=0., pin_tb=.15)                      # published: J 2.22, H 80 (3.0), V 55 (6.3)
CONTROL = dict(X0, t=.6, cut=0., u0=.25, S=220., dp=0.)                                 # published: J 2.56, H 78 (5.3), V 53 (7.5)
def body(x):
    d = W / 'cfg'; d.mkdir(exist_ok=True); shutil.copyfile(C / 'brief_r12p7_a2.yaml', d / 'brief.yaml'); y = yaml.safe_load((C / 'X08_kv1_ah39p6_av25_L190.yaml').read_text()); y['brief_file'] = 'brief.yaml'
    for k in [k for k in x if k.startswith('g_')]: v = float(x[k]); y['seed_params'][k] = v; y['bounds'].setdefault(k, {'search': False}).update(lo=v, hi=v)
    (d / 'body.yaml').write_text(yaml.safe_dump(y, sort_keys=False)); cfg = load_config(d / 'body.yaml'); r = record_for_design(DesignSpace.from_config(cfg).seed, cfg, n_phi=121, n_s=97); return half(np.asarray(r.inner, float)[::4])
def horn(x, woofer='10'):
    b = BX[woofer]; H, D = pull(body(x), x['S'], b['r'], x['t'], u0=x['u0'], cut=x['cut']); H = H.copy(); n = len(H); ph = np.linspace(-np.pi / 2, np.pi / 2, n); sv, ch = np.sin(ph) ** 2, np.cos(ph) ** 2
    for i in range(n):
        z = H[i, :, 2].copy(); j = int(z.argmax()); u = np.where(np.arange(len(z)) <= j, z / z[j], 1.)
        H[i, :, :2] *= (1 - x.get('pin_tb', 0.) * sv[i] ** 3 * S5(u / .35) * (1 - S5((u - .4) / .5)) - x.get('pin_s', 0.) * ch[i] ** 3 * S5(u / .12) * (1 - S5((u - .15) / .45)))[:, None]; H[i, :, 2] = z + x.get('lead', 0.) * sv[i] ** 2 * S5(u)
    return H
def position(H, S=220., dp=0., woofer='10', t=3.):                                     # smallest forward projection (5 mm steps) with 11.5 mm to the box and 31.5 mm in front of the cone; also returns the exact gaps
    O = GR.grid_outer_points(H, t, half=True); b = BX[woofer]; P = np.vstack([dense(H), dense(O)]); P = P + [0, b['y'] + S, -P[:, 2].max()]; rr = np.hypot(P[:, 0], P[:, 1] - b['y'])
    for p in range(30, 141, 5):
        Q = P[:, 2] + p; d = np.maximum(np.c_[abs(P[:, 0]) - b['w'] / 2, abs(P[:, 1]) - b['h'] / 2, np.maximum(Q, -b['d'] - Q)], 0); g = np.sqrt((d ** 2).sum(1)).min(); c = Q[rr <= b['r']].min() if (rr <= b['r']).any() else 999.
        if g >= 11.5 and c >= 31.5: return dict(p=p + dp, gap=float(g), over=float(c), w=2 * O[..., 0].max(), h=O[..., 1].max() - O[..., 1].min(), depth=np.ptp(O[..., 2]), low=float(-H[0, :, 1].min()), top=float(H[-1, :, 1].max()))
    raise RuntimeError('no legal position within 140 mm')
def config(H, name, t=3., epw=6., out=None):                                           # the same config the project's speaker_loop writes for a wrapped horn
    d = Path(out or W / 'cfg'); br = yaml.safe_load((C / 'brief_r12p7_a2.yaml').read_text()); r0 = float(np.hypot(*H[len(H) // 2, 0, :2])); br['driver'] = dict(br['driver'], exit_radius_mm=round(r0, 3), exit_angle_deg=2.0); (d / f'{name}_brief.yaml').write_text(yaml.safe_dump(br, sort_keys=False))
    sp = rb.spec_from_record(SurfaceRecord(inner=H, arc_length_mm=np.zeros(H.shape[:2]), route='loop', meta={'edit': name}), wall_thickness_mm=t, source_auto_angle_deg=2.0, row_span='half'); y = yaml.safe_load((C / 'X08_kv1_ah39p6_av25_L190.yaml').read_text())
    y.update(name=name, brief_file=f'{name}_brief.yaml', description='wrapped speaker horn ' + name, generator=dict(sp, seed_policy='explicit'), seed_params={}, bounds={}); y['mesh']['quadrants'] = '14'; y['mesh']['epw'] = epw; (d / f'{name}.yaml').write_text(yaml.safe_dump(y, sort_keys=False)); return d / f'{name}.yaml'
if __name__ == "__main__":
    from tools.horn_sections import check
    for n, x in (('control', CONTROL), ('parent', PARENT)):
        H = horn(x); c = check(H); print(n, H.shape, {k: (round(float(v), 1)) for k, v in position(H).items()}, '\n   edge', c['edge_mm'], 'bulge top', c['bulge_pct']['top'], 'bottom', c['bulge_pct']['bottom'], 'side', c['bulge_pct']['side'], c['warnings'] or 'no warning', '| throat r', round(float(np.hypot(*H[30, 0, :2])), 2)); np.save(W / f'{n}_wall.npy', H)
