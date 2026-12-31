"""Pictures of the sizing example. Needs pyvista.   render_waveshaper.py IN.npz OUTDIR
first_pass.png: core and opened shell on top, the wave on the smooth and on the rippled sheet below. The nose and the driver are drawn, not designed."""
import sys, numpy as np, pyvista as pv, matplotlib
from matplotlib.colors import LinearSegmentedColormap
D = np.load(sys.argv[1]); O = sys.argv[2]; G, EDGE, WALL = 4., 1., 4.; CM = LinearSegmentedColormap.from_list('p', ['#174f9c', '#257de0', '#a9cdf5', '#f3f2ef', '#f9b9a0', '#ec4647', '#9c1c22'])
mir = lambda X, sy, sz: np.array([X[0], sy * X[1], sz * X[2]])


def loop(X, off=0., half=None, narc=9):
    """Closed ring of points for every step along the way. X in mm, quarter +y +z. half: only the -z side.
    Where a ripple would push the two halves into each other at the top and bottom seam, the drawing keeps them 0.4 mm off the middle plane. A real part needs a real answer there."""
    a = np.linspace(0, 1, X.shape[1]); s = np.clip(a / .85, 0, 1); s = s * s * (3 - 2 * s); X = X.copy(); X[2] = np.maximum(X[2] + ((G + EDGE) / 2 * s)[:, None], .4 * (X[2] + 1 > 0) + 0 * X[2]); z0 = X[2, :, -1]; f = np.linspace(0, np.pi, narc + 2)[1:-1]
    top = np.array([np.repeat(X[0, :, -1:], narc, 1), X[1, :, -1:] + z0[:, None] * np.sin(f), z0[:, None] * np.cos(f)]); q = [X, top, mir(X, 1, -1)[:, :, ::-1], mir(X, -1, -1)[:, :, 1:], mir(top, -1, 1)[:, :, ::-1], mir(X, -1, 1)[:, :, ::-1][:, :, :-1]]
    if half: t = top[:, :, narc // 2:]; q = [t, mir(X, 1, -1)[:, :, ::-1], mir(X, -1, -1)[:, :, 1:], mir(t, -1, 1)[:, :, ::-1]]
    return np.concatenate(q, 2)


def surf(P, close=False): return pv.StructuredGrid(*[np.r_['1', q, q[:, :1]][:, :, None] if close else q[:, :, None] for q in P]).extract_surface(algorithm='dataset_surface')
def shoot(q, out, cam, foc, ang, zoom=1.):
    q.camera_position = [cam, foc, (0, 1, 0)]; q.camera.view_angle = ang
    for pos, i in (((-1., 1.3, 1.), .9), ((1.2, -.2, .8), .4), ((.3, 1., -1.2), .3)): q.add_light(pv.Light(position=pos, focal_point=(0, 0, 0), light_type='camera light', intensity=i))
    q.enable_anti_aliasing('ssaa'); q.camera.zoom(zoom); q.screenshot(out); q.close()


scene = lambda s: (lambda q: (q.set_background('white'), q)[1])(pv.Plotter(off_screen=True, window_size=s, lighting='none'))
for nm in ('smooth', 'rippled'):
    X = D[nm + '_x'] * 1e3; p = D[nm + '_p']; p = p / np.sqrt((np.abs(p) ** 2).mean(1, keepdims=True)); v = np.real(p * np.exp(1j * (np.pi / 2 - np.angle(p[-1].mean())))); q = scene((1500, 1150))
    for sy in (1, -1):
        for sz in (1, -1): m = pv.StructuredGrid(*[k[:, :, None] for k in mir(X, sy, sz)]); m['p'] = v.ravel(order='F'); q.add_mesh(m, scalars='p', cmap=CM, clim=(-2., 2.), show_scalar_bar=False, smooth_shading=True, ambient=.62, diffuse=.42)
    shoot(q, '%s/wave_%s.png' % (O, nm), (300, 120, 190), (42, 0, 0), 24, 1.28)
X, N, h = D['rippled_x'] * 1e3, D['rippled_n'], D['rippled_h']; inner, outer = X - h * G / 2 * N, X + h * G / 2 * N; back = X + (h * G / 2 + WALL) * N; q = scene((2000, 1350)); TEAL, BLUE, FACE = '#2ba3b5', '#2d62c9', '#9db9ec'
q.add_mesh(surf(loop(inner), True), color=TEAL, smooth_shading=True, ambient=.34, diffuse=.72, specular=.25, specular_power=20)
c = loop(inner); r0 = np.hypot(c[1, 0], c[2, 0]); th = np.arctan2(c[2, 0], c[1, 0]); t = np.linspace(0, 1, 40)[:, None]; nose = np.array([-15 * np.cos(t * np.pi / 2) + 0 * th, r0 * np.sin(t * np.pi / 2) * np.cos(th), r0 * np.sin(t * np.pi / 2) * np.sin(th)]); q.add_mesh(surf(nose, True), color=TEAL, smooth_shading=True, ambient=.34, diffuse=.72, specular=.25)
i, o = loop(outer, half=True), loop(back, half=True); P = dict(color=BLUE, smooth_shading=True, ambient=.36, diffuse=.7); F = dict(color=FACE, ambient=.6, diffuse=.45)
q.add_mesh(surf(i), **P); q.add_mesh(surf(o), **P)
for e in (0, -1): q.add_mesh(surf(np.stack([i[:, :, e], o[:, :, e]], 2)), **F); q.add_mesh(surf(np.stack([i[:, e], o[:, e]], 2)), **F)
a0 = np.linspace(np.pi / 2, 3 * np.pi / 2, 91); cone = lambda x, r: np.array([np.repeat(np.array(x, float)[:, None], 91, 1), np.array(r, float)[:, None] * np.sin(a0), np.array(r, float)[:, None] * np.cos(a0)])
q.add_mesh(surf(cone([-20, 0], [18, 22])), **P); q.add_mesh(surf(cone([-20, 0], [22, 26])), **P)
for s in (1, -1): q.add_mesh(pv.PolyData(np.array([[-20, s * 18, 0], [0, s * 22, 0], [0, s * 26, 0], [-20, s * 22, 0]], float), [4, 0, 1, 2, 3]), **F)
for x0, x1, r in ((-28, -20, 46), (-70, -28, 40)): q.add_mesh(pv.Cylinder(center=((x0 + x1) / 2, 0, 0), direction=(1, 0, 0), radius=r, height=x1 - x0, resolution=120).triangulate().clean().clip_closed_surface(normal=(0, 0, -1), origin=(0, 0, 0)), color='#4a4e55', ambient=.4, diffuse=.6)
q.add_mesh(pv.Disc(center=(-19.9, 0, 0), inner=0, outer=18, normal=(1, 0, 0), c_res=80).clip(normal=(0, 0, 1), origin=(0, 0, 0)), color='#f2a65a', ambient=.7, diffuse=.4)
q.enable_ssao(radius=8., bias=.4, kernel_size=96, blur=True); shoot(q, O + '/part.png', (265, 95, 300), (18, -1, 0), 24, 1.3)

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': ['Inter', 'DejaVu Sans']}); INK, MUT, AC = '#1b1e23', '#5b626c', '#f47230'; fig = plt.figure(figsize=(14, 15.2)); a = fig.add_axes([0, .40, 1, .545]); im = plt.imread(O + '/part.png'); a.imshow(im); a.axis('off'); a.set_xlim(120, 1980); a.set_ylim(1335, 60)
fig.text(.03, .972, 'His recipe at our size grows a core like Celestion\'s teal part', fontsize=25, fontweight='bold', color=INK, va='center'); fig.text(.03, .947, 'First pass from the dissertation\'s method, sizing example, not a design. Near half of the shell removed. Ring 40 mm, depth 85 mm, 5 ripples.', fontsize=13.5, color=MUT, va='center')
def tag(xy, at, t, s='', ha='left'): a.annotate('', xy=xy, xytext=at, arrowprops=dict(arrowstyle='-', color=INK, lw=1.3, shrinkA=4)); a.plot(*xy, 'o', color=INK, ms=5); a.text(at[0] + (12 if ha == 'left' else -12), at[1], t, fontsize=15.5, fontweight='bold', color=INK, ha=ha, va='center'); a.text(at[0] + (12 if ha == 'left' else -12), at[1] + 42, s, fontsize=12.5, color=MUT, ha=ha, va='top', linespacing=1.3) if s else None
tag((1230, 640), (1700, 330), 'Core', 'solid, slim, ripples tallest\nat top and bottom'); tag((1085, 330), (1060, 108), 'Shell', ha='right'); tag((1618, 720), (1700, 640), 'Slot', '95 mm along a 50° arc,\nabout 9 mm wide'); tag((1220, 1066), (1010, 1225), 'Gap for the sound, 4 mm', 'runs around both sides of the core', 'right'); tag((716, 640), (470, 1010), 'Nose', 'drawn by hand,\nnot designed yet', 'right'); a.text(520, 520, 'driver', color='white', fontsize=15, ha='center')
for k, (n, t, s) in enumerate((('smooth', 'Same shape without ripples: up to 10.7 dB uneven', '2 to 16 kHz, 4 mm gap. The sound piles up in the middle of the slot'), ('rippled', 'With 5 ripples: at most 3.5 dB', '2 to 16 kHz, 4 mm gap. Under a quarter dB at half of all frequencies'))):
    b = fig.add_axes([.03 + .49 * k, .03, .45, .30]); im = plt.imread(O + '/wave_%s.png' % n); m = im[..., :3].min(2) < .985; r, c = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0)); b.imshow(im[r[0] - 10:r[-1] + 10, c[0] - 10:c[-1] + 10]); b.axis('off'); fig.text(.03 + .49 * k, .375, t, fontsize=14, fontweight='bold', color=INK); fig.text(.03 + .49 * k, .355, s, fontsize=12.5, color=MUT)
fig.text(.03, .012, 'Sound pressure at 12.7 kHz, red high, blue low. CPU model, even push at the ring, open end at the slot. Top and bottom seam not solved yet.', fontsize=12, color=MUT); fig.savefig(O + '/first_pass.png', dpi=120)
