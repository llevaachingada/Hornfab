"""Step 2: the pictures of the assembly. Needs pyvista and matplotlib.   python assembly_draw.py IN.npz OUTDIR
Writes assembly_labelled.png, assembly_next_to_celestion.png, assembly_over_12inch.png and assembly.json (sizes and clearances).
Same cut as Celestion's picture: near half of shell and walls taken away along the middle plane, core left whole, plates cut on the middle plane, one plate orange."""
import os, sys, json, numpy as np, pyvista as pv
D = np.load(sys.argv[1]); O = sys.argv[2]; I = json.loads(str(D['info'])); G, EDGE, SH, RA = I['gap'], I['core_edge'], I['shell'], I['slot_arc_radius']; AX = I['depth'] - RA
TEAL, SKY, SKYF, BLUE, BLUEF, OR, ORF, DK = '#5fb4cf', '#1597d4', '#7cc9ee', '#5a76ea', '#8ea2f5', '#f5a93b', '#c9821f', '#3a3d42'
mir = lambda X, sy, sz: np.array([X[0], sy * X[1], sz * X[2]])


def lift(X):
    """opens the sheet to the real slot width. Where a ripple would push the two halves into each other at the top and bottom seam the drawing keeps them 0.4 mm apart. A real part needs a real answer there"""
    a = np.linspace(0, 1, X.shape[1]); s = np.clip(a / .85, 0, 1); s = s * s * (3 - 2 * s); X = X.copy(); z = X[2] + ((G + EDGE) / 2 * s)[:, None]; X[2] = .4 + np.logaddexp(0, (z - .4) / .35) * .35; return X


def loop(X, half=None, narc=9):
    """closed ring of points for every step along the way, see render_waveshaper.py. half: only the far side (z < 0)"""
    X = lift(X); z0 = X[2, :, -1]; f = np.linspace(0, np.pi, narc + 2)[1:-1]
    top = np.array([np.repeat(X[0, :, -1:], narc, 1), X[1, :, -1:] + z0[:, None] * np.sin(f), z0[:, None] * np.cos(f)]); q = [X, top, mir(X, 1, -1)[:, :, ::-1], mir(X, -1, -1)[:, :, 1:], mir(top, -1, 1)[:, :, ::-1], mir(X, -1, 1)[:, :, ::-1][:, :, :-1]]
    if half: t = top[:, :, narc // 2:]; q = [t, mir(X, 1, -1)[:, :, ::-1], mir(X, -1, -1)[:, :, 1:], mir(t, -1, 1)[:, :, ::-1]]
    return np.concatenate(q, 2)


surf = lambda P, close=False: pv.StructuredGrid(*[np.r_['1', q, q[:, :1]][:, :, None] if close else q[:, :, None] for q in P]).extract_surface(algorithm='dataset_surface')
kw = lambda c, **k: dict(dict(color=c, smooth_shading=True, ambient=.36, diffuse=.7, specular=.2, specular_power=25), **k); fl = lambda c: dict(color=c, ambient=.55, diffuse=.5)


def waveshaper(q):
    X, N, h = D['ws_rippled_x'] * 1e3, D['ws_rippled_n'], D['ws_rippled_h']; inner, outer, back = X - h * G / 2 * N, X + h * G / 2 * N, X + (h * G / 2 + SH) * N; c = loop(inner); q.add_mesh(surf(c, True), **kw(TEAL, specular=.45))
    r0 = np.hypot(c[1, 0], c[2, 0]); th = np.arctan2(c[2, 0], c[1, 0]); t = np.linspace(0, 1, 40)[:, None] * np.pi / 2; q.add_mesh(surf(np.array([-15 * np.cos(t) + 0 * th, r0 * np.sin(t) * np.cos(th), r0 * np.sin(t) * np.sin(th)]), True), **kw(TEAL, specular=.45))
    i, o = loop(outer, True), loop(back, True); q.add_mesh(surf(i), **kw(SKY)); q.add_mesh(surf(o), **kw(SKY)); [q.add_mesh(surf(np.stack([i[:, :, e], o[:, :, e]], 2)), **fl(SKYF)) for e in (0, -1)]
    a = np.linspace(np.pi / 2, 3 * np.pi / 2, 91); cone = lambda x, r: np.array([np.repeat(np.array(x, float)[:, None], 91, 1), np.array(r, float)[:, None] * np.sin(a), np.array(r, float)[:, None] * np.cos(a)]); [q.add_mesh(surf(cone([-20, 0], r)), **kw(SKY)) for r in ((18, 22), (22, 26))]
    [q.add_mesh(pv.PolyData(np.array([[-20, s * 18, 0], [0, s * 22, 0], [0, s * 26, 0], [-20, s * 22, 0]], float), [4, 0, 1, 2, 3]), **fl(SKYF)) for s in (1, -1)]


def driver(q):
    """1.4-inch driver, whole, about 130 mm across and 78 deep. A stand-in, not a product"""
    p = np.array([[-20, 18], [-20, 60], [-26, 62], [-34, 62], [-34, 64], [-48, 64], [-48, 61], [-70, 57], [-88, 44], [-96, 26], [-98, 0]], float); a = np.linspace(0, 2 * np.pi, 121)
    for j, c in ((slice(0, 5), '#c9ccd1'), (slice(4, 7), '#8d9299'), (slice(6, 11), DK)): s = p[j]; q.add_mesh(surf(np.array([np.repeat(s[:, :1], 121, 1), s[:, 1:] * np.sin(a), s[:, 1:] * np.cos(a)])), **kw(c, smooth_shading=False, specular=.3))


def skins(upto=None):
    W = D['walls'][:, :upto] if upto else D['walls']; W = np.moveaxis(W, 2, 0); d = np.gradient(W, axis=2); d /= np.linalg.norm(d, axis=0); e = W[:, :, -40 if not upto else -1] * np.array([0, 1, 1])[:, None]; e = e / np.linalg.norm(e, axis=0); b = np.cross(d[:, :, 60 if not upto else upto // 2], e, axis=0); b /= np.linalg.norm(b, axis=0); n = np.cross(b[:, :, None], d, axis=0); n /= np.linalg.norm(n, axis=0); B = W + I['wall'] * n; B[1, 0] = 0; B[2, -1] = 0; return W, B


def horn(q, upto=None):
    W, B = skins(upto)
    for sy in (1, -1):
        [q.add_mesh(surf(mir(Q, sy, -1)), **kw(BLUE)) for Q in (W, B)]; q.add_mesh(surf(mir(np.stack([W[:, -1], B[:, -1]], 2), sy, -1)), **fl(BLUEF)); q.add_mesh(surf(mir(np.stack([W[:, :, -1], B[:, :, -1]], 2), sy, -1)), **kw(BLUE))


def plates(q, mark=5):
    X, r, t = D['plate'], D['r'], D['thick']; u, v, h = X; N = I['channels']; keep = u[:, 0] <= I['plate_end'] + .5; u, v, h = u[keep], v[keep], h[keep]; st = np.interp(u[:, 0], r - RA, t)[:, None] / 2
    for i in range(1, N):
        be = np.radians(-I['half_v'] + 2 * I['half_v'] * i / N); c, s = np.cos(be), np.sin(be); f = lambda k: np.array([AX + (RA + u) * c - (h + k * st) * s, (RA + u) * s + (h + k * st) * c, -v]); a, b = f(1), f(-1); C, F = (OR, ORF) if i == N - mark else (BLUE, '#3f55b5')
        q.add_mesh(surf(a), **kw(C)); q.add_mesh(surf(b), **kw(C)); q.add_mesh(surf(np.stack([a[:, :, 0], b[:, :, 0]], 2)), **fl(F)); [q.add_mesh(surf(np.stack([a[:, e], b[:, e]], 2)), **fl(F)) for e in (0, -1)]


def shoot(name, cam, foc, ang, size, parts):
    q = pv.Plotter(off_screen=True, window_size=size, lighting='none'); q.set_background('white'); [p(q) for p in parts]; q.camera_position = [cam, foc, (0, 1, 0)]; q.camera.view_angle = ang
    for pos, i in (((-1., 1.3, 1.), .85), ((1.2, -.2, .8), .4), ((.3, 1., -1.2), .3)): q.add_light(pv.Light(position=pos, focal_point=(0, 0, 0), light_type='camera light', intensity=i))
    q.enable_anti_aliasing('ssaa'); q.enable_ssao(radius=10., bias=.4, kernel_size=64, blur=True); q.screenshot('%s/%s.png' % (O, name)); q.close()


shoot('side', (-10, 190, 900), (78, 0, 0), 26, (2400, 1700), (waveshaper, driver, horn, plates))
shoot('like_theirs', (-330, 95, 620), (25, 0, 0), 20, (1600, 1300), (waveshaper, driver, lambda q: horn(q, 62), plates))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.patches import Polygon, Rectangle
plt.rcParams.update({'font.family': ['Inter', 'DejaVu Sans']}); INK, MUT, AC = '#1b1e23', '#5b626c', '#d9480f'


def crop(n, m=25):
    im = plt.imread('%s/%s.png' % (O, n)) if '/' not in n else plt.imread(n); k = im[..., :3].min(2) < .985; r, c = np.flatnonzero(k.any(1)), np.flatnonzero(k.any(0)); return im[max(r[0] - m, 0):r[-1] + m, max(c[0] - m, 0):c[-1] + m]


# ---- 1. labelled
im = crop('side', 0); h, w = im.shape[:2]; fig = plt.figure(figsize=(16, 10.6)); a = fig.add_axes([.02, .02, .96, .86]); a.imshow(im); a.axis('off'); a.set_xlim(-190, w + 330); a.set_ylim(h + 170, -110)
fig.text(.03, .955, "Our whole assembly, same parts as Celestion's", fontsize=27, fontweight='bold', color=INK, va='center'); fig.text(.03, .915, 'Near half of the shell and walls cut away. First-pass sizes from the method, not optimized yet.', fontsize=14.5, color=MUT, va='center')
def tag(xy, at, n, t, s, frm):
    """label at `at`, line from its top, foot or left side to the point xy"""
    k = 40 * (s.count('\n') + 1); st = dict(top=(at[0] + 60, at[1] - 30), foot=(at[0] + 60, at[1] + 30 + k), left=(at[0] - 14, at[1]))[frm]; a.plot([st[0], xy[0]], [st[1], xy[1]], color=INK, lw=1.3, clip_on=False); a.plot(*xy, 'o', mfc=INK, mec='white', mew=1.2, ms=8, clip_on=False)
    a.text(*at, '%d  %s' % (n, t), fontsize=16, fontweight='bold', color=INK, va='center'); a.text(at[0], at[1] + 26, s, fontsize=12.5, color=MUT, va='top', linespacing=1.3)
Q = lambda x, y: (w * x, h * y)
tag(Q(.11, .68), Q(-.03, .90), 1, 'Compression driver', '1.4-inch exit, a stand-in', 'top')
tag(Q(.305, .55), Q(.255, 1.0), 2, 'Nose', 'drawn by hand,\nnot designed yet', 'top')
tag(Q(.455, .57), Q(.44, .90), 3, 'Rippled core', 'solid, sound runs\naround both sides', 'top')
tag(Q(.407, .456), Q(.14, .15), 4, 'Shell and gap', '4 mm gap between\nshell and core', 'foot')
tag(Q(.592, .455), Q(.33, -.05), 5, 'Slot', '%.0f mm tall on a\n%.0f degree arc, %.0f mm wide' % (I['slot'], 2 * I['half_v'], I['slot_width']), 'foot')
tag(Q(.74, .435), Q(1.03, .20), 6, 'Corrugated plates', '%d plates, %d channels,\nripples grow toward\nthe side walls' % (I['channels'] - 1, I['channels']), 'left')
tag(Q(.84, .60), Q(1.03, .72), 7, 'Walls and mouth', '80 x 50 degrees,\nabout 460 x 310 mm outside', 'left'); fig.savefig(O + '/assembly_labelled.png', dpi=115); plt.close()

# ---- 2. next to Celestion's
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../library/images/celestion_02_cutaway_driver_side.png'); fig, ax = plt.subplots(1, 2, figsize=(16, 8.6)); fig.subplots_adjust(.02, .09, .98, .82, .03)
for b, q in zip(ax, (crop(L), crop('like_theirs'))): b.imshow(q); b.axis('off')
fig.text(.02, .94, 'Same parts, same order', fontsize=26, fontweight='bold', color=INK, va='center')
for x, t, s in ((.02, "Celestion's", 'Straight slot, for stacking in line arrays'), (.52, 'Ours, walls cut short here', 'Slot and plates fan out 50 degrees up and down')): fig.text(x, .875, t, fontsize=17, fontweight='bold', color=INK); fig.text(x, .84, s, fontsize=13.5, color=MUT)
fig.text(.02, .03, "Left: Celestion press picture. Right: our drawing, first pass, not optimized. Not to the same scale.", fontsize=12, color=MUT); fig.savefig(O + '/assembly_next_to_celestion.png', dpi=105); plt.close()

# ---- 3. over the 12-inch, to scale
Xs, N, hh = D['ws_rippled_x'] * 1e3, D['ws_rippled_n'], D['ws_rippled_h']; ci, so, sb = (Xs + (k * hh * G / 2 + e) * N for k, e in ((-1, 0), (1, 0), (1, SH))); W, B = skins(); SP, BOXW, TOP, BH, BD, RF, RC = 330., 420., 170., 620., 420., 157.6, 130.3
P = np.concatenate([B.reshape(3, -1), W.reshape(3, -1)], 1); P[1] *= -1; ytop = -SP + TOP; xb = float(P[0].max())                      # owner, 2026-12-31: the horn's front edge never sits ahead of the box
lip = -P[1].min(); R = dict(I, front_edge_x={k: round(float(v), 1) for k, v in (('side', W[0, 0].max()), ('top', W[0, -1].max()), ('furthest_corner', W[0].max()))}, axis_spacing=SP, box=[BOXW, BH, BD], woofer_axis_to_box_top=TOP, front_edge_ahead_of_box=0., gap_horn_to_box_top=round(float(SP - TOP - lip), 1), lip_to_cone_edge_seen_from_front=round(float(SP - RC - lip), 1), smallest_spacing_one_shared_front=round(float(RF + lip + 5)), driver_back_to_front_edge=round(float(P[0].max() + 98), 1), spacing_in_wavelengths={str(f): round(SP * f / 343e3, 2) for f in (600, 650, 700, 750, 800)}); json.dump(R, open(O + '/assembly.json', 'w'), indent=1); print({k: R[k] for k in list(R)[-9:]}); assert SP - TOP - lip > 0
fig = plt.figure(figsize=(16, 11.4)); a = fig.add_axes([.03, .05, .50, .80]); b = fig.add_axes([.56, .10, .42, .66]); fig.text(.03, .955, 'Over the 12-inch, to scale', fontsize=27, fontweight='bold', color=INK, va='center'); fig.text(.03, .915, 'Starting layout for the two-way. Horn edge flush with the box front, woofer in the open.', fontsize=14.5, color=MUT, va='center')
poly = lambda ax, x, y, c, e='none', **k: ax.add_patch(Polygon(np.c_[x, y], closed=True, fc=c, ec=e, lw=.8, **k))
def band(ax, p, q, c): poly(ax, np.r_[p[0], q[0][::-1]], np.r_[p[1], q[1][::-1]], c)
t = np.linspace(0, np.pi / 2, 30); dr = np.array([[-20, 0], [-20, 60], [-26, 62], [-34, 64], [-48, 64], [-70, 57], [-88, 44], [-96, 26], [-98, 0]], float)
for ax, side in ((a, 1), (b, 0)):
    if side: g = lambda Q, inn: loop(Q, not inn)[:2, :, 0] if not inn else np.array([loop(Q)[0, :, Xs.shape[2] + 4], loop(Q)[1, :, Xs.shape[2] + 4]])
    else: g = lambda Q, inn: (lambda q: np.array([q[0, :, 0], q[2, :, 0]]))(lift(Q))
    c_, o_, k_ = g(ci, 1), g(so, 0), g(sb, 0); wl = (W[:2, -1], B[:2, -1]) if side else (W[[0, 2], 0], B[[0, 2], 0])
    for s in (1, -1):
        m = np.array([[1], [s]]); poly(ax, dr[:, 0], s * dr[:, 1], DK); band(ax, o_ * m, k_ * m, SKY); band(ax, np.array([[-20, 0], [18, 22]]) * m, np.array([[-20, 0], [22, 26]]) * m, SKY); band(ax, wl[0] * m, wl[1] * m, BLUE)
    edge = loop(ci)[:, -1, :]; yy = np.linspace(-I['half_v'], I['half_v'], 40); tip = (AX + RA * np.cos(np.radians(yy)), RA * np.sin(np.radians(yy))) if side else ([85, 85], [-.5, .5]); poly(ax, np.r_[-15 * np.cos(t), c_[0], tip[0][::-1], c_[0][::-1], -15 * np.cos(t[::-1])], np.r_[c_[1, 0] * np.sin(t), c_[1], tip[1][::-1], -c_[1][::-1], -c_[1, 0] * np.sin(t[::-1])], TEAL)
u, v, h_ = D['plate']; keep = u[:, 0] <= I['plate_end'] + .5; u, v, h_ = u[keep], v[keep], h_[keep]; st = np.interp(u[:, 0], D['r'] - RA, D['thick']) / 2
for i in range(1, I['channels']):
    be = np.radians(-I['half_v'] + 2 * I['half_v'] * i / I['channels']); c, s = np.cos(be), np.sin(be); q = [np.array([AX + (RA + u[:, 0]) * c - k * st * s, (RA + u[:, 0]) * s + k * st * c]) for k in (1, -1)]; band(a, *q, OR if i == I['channels'] - 5 else '#3f55b5')
for s in (1, -1): b.pcolormesh(85 + u, s * v, h_, cmap='Oranges', vmin=-4, vmax=4, shading='gouraud', zorder=0); b.plot(85 + u[-1], s * v[-1], color=ORF, lw=1.5)
a.add_patch(Rectangle((xb - BD, ytop - BH), BD, BH, fc='#efe7dc', ec='#a08a6d', lw=1.2)); a.add_patch(Rectangle((xb - BD + 18, ytop - BH + 18), BD - 36, BH - 36, fc='#faf7f2', ec='none')); CY = -SP
for s in (1, -1): poly(a, [xb, xb, xb - 10, xb - 45, xb - 48, xb - 12], [CY + s * RF, CY + s * 128, CY + s * 124, CY + s * 45, CY + s * 48, CY + s * RF], '#555b64')
a.add_patch(Rectangle((xb - 140, CY - 60), 90, 120, fc=DK)); a.plot([xb - 45, xb - 36, xb - 45], [CY - 45, CY, CY + 45], color='#555b64', lw=3); a.text(xb - 230, CY - 200, '12-inch, box %.0f x %.0f x %.0f mm' % (BOXW, BH, BD), fontsize=13, color='#7a654a', ha='center')
dim = lambda ax, p, q, tx, ty, s, **k: (ax.annotate('', xy=p, xytext=q, arrowprops=dict(arrowstyle='<->', color=AC, lw=1.5)), ax.text(tx, ty, s, color=AC, fontsize=13.5, fontweight='bold', **k)); F = P[0].max(); xd = F + 125
for y in (0, CY): a.plot([-120 if y == 0 else xb - 150, xd + 12], [y, y], color=AC, lw=.8, ls=(0, (6, 4)))
dim(a, (xd, 0), (xd, CY), xd + 8, CY / 2, '%.0f mm\naxis to axis' % SP, va='center'); dim(a, (-98, 205), (F, 205), (F - 98) / 2, 212, '%.0f mm deep' % (F + 98), ha='center'); a.plot([F, F], [160, 212], color=AC, lw=.8); a.plot([-98, -98], [70, 212], color=AC, lw=.8)
fe = np.concatenate([W[:, :, :].max(2)[0][None], W[1, np.arange(W.shape[1]), W[0].argmax(1)][None]]); [a.plot(fe[0], k * fe[1], color=BLUE, lw=1.2, ls=(0, (3, 2))) for k in (1, -1)]; a.plot([xb, xb], [-SP - 170, 175], color=AC, lw=1.1, ls=(0, (6, 4))); a.annotate('horn edge flush\nwith the box front', xy=(xb, 100), xytext=(xb + 14, 96), fontsize=12.5, color=AC, va='center'); dim(a, (xb + 16, -lip), (xb + 16, CY + RC), xb + 24, (-lip + CY + RC) / 2, '%.0f mm\nto cone' % (SP - RC - lip), va='center')
a.set_xlim(xb - BD - 15, xd + 122); a.set_ylim(ytop - BH - 15, 245); b.set_xlim(-110, F + 25); b.set_ylim(-255, 262); [q.set_aspect('equal') or q.axis('off') for q in (a, b)]
fig.text(.56, .845, 'Seen from above, cut through the middle', fontsize=16, fontweight='bold', color=INK); fig.text(.56, .785, 'Orange: a plate, dark and light bands are its ripples, none on the\ncentre line. The core is slim here and tall in the side cut.', fontsize=13, color=MUT, va='center', linespacing=1.35); b.text(178, 0, '80°', fontsize=17, color=INK, ha='center', va='center', fontweight='bold')
path = 20 + 88.4 + W[0, -1].max() - I['depth']; fig.text(.56, .025, 'Crossover: near 700 Hz to start, where %.0f mm is %.2f of a wavelength.\nDelay: the sound travels %.0f mm inside the horn, so the woofer waits\n%.2f ms, plus the path inside the real driver. Each 10 mm the horn\nmoves back adds 0.03 ms, forward takes 0.03 ms off.' % (SP, SP * 700 / 343e3, path, path / 343 - .032), fontsize=13, color=MUT, linespacing=1.4); fig.savefig(O + '/assembly_over_12inch.png', dpi=110)
