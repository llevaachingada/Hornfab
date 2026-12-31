"""Charts of this folder.   figures.py [EVIDENCE_DIR]"""
import sys, os, csv; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from sheet import *; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.colors import LinearSegmentedColormap as LC
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(H); INK, MUT, GRID = '#1b1e23', '#5b626c', '#e6e8eb'; BL, OR, AQ = '#257de0', '#f47230', '#00b894'
plt.rcParams.update({'font.family': ['Inter', 'DejaVu Sans'], 'font.size': 12, 'axes.edgecolor': '#aab0b9', 'axes.linewidth': .8, 'text.color': INK})
rd = lambda p: list(csv.DictReader(open(os.path.join(D, p))))


def his_vs_ours():
    his = rd('data/his_chart_points.csv'); fig, ax = plt.subplots(2, 2, figsize=(13.5, 9.6)); fig.subplots_adjust(left=.06, right=.985, top=.835, bottom=.07, hspace=.33, wspace=.14)
    T = dict(channel_wedge=('Straight channel opening to a wedge', 'like one of our plate channels, his Figure 88'), circle_to_square=('Ring to slot', 'like our waveshaper, his Figure 100'), half_sine=('Gentle bend', 'his Figure 79'), s_bend=('S-bend', 'his Figure 90'))
    for a, (c, (t, s)) in zip(ax.ravel(), T.items()):
        for v, col in (('plain', BL), ('path', OR), ('both', AQ)):
            m = [(float(r['hz']), float(r['level_range_db'])) for r in rd('results/his_case_%s.csv' % c) if r['variant'] == v]; a.plot(*zip(*m), color=col, lw=2.2); h = [(float(r['hz']), float(r['level_range_db_read_off_chart'])) for r in his if r['case'] == c and r['variant'] == v]; a.plot(*zip(*h), 'o', ms=5.5, mfc=col, mec='white', mew=.9)
        a.set_xscale('log'); a.set_xlim(2000, 20500); a.set_ylim(0, None); a.set_xticks([2000, 5000, 10000, 20000], ['2k', '5k', '10k', '20k']); a.minorticks_off(); a.yaxis.set_major_locator(plt.MaxNLocator(6, integer=True)); a.grid(axis='y', color=GRID, lw=.8); a.spines[['top', 'right']].set_visible(False); a.tick_params(colors=MUT); a.set_title(t, loc='left', fontsize=14, fontweight='bold', pad=22); a.text(0, 1.03, s, transform=a.transAxes, fontsize=11.5, color=MUT)
    ax[1, 0].set_xlabel('Hz', color=MUT); ax[1, 1].set_xlabel('Hz', color=MUT); fig.supylabel('Loudest minus quietest spot at the outlet, dB', color=MUT, fontsize=12, x=.008)
    fig.text(.06, .958, 'The rebuild follows his published curves on all four shapes', fontsize=20, fontweight='bold'); x = .06
    for lab, col, w in (('no correction', BL, .115), ('ripples', OR, .075), ('ripples and gap', AQ, .13)): fig.add_artist(plt.Line2D([x, x + .02], [.918, .918], color=col, lw=3)); fig.text(x + .025, .918, lab, va='center', fontsize=12.5); x += w + .02
    fig.text(x, .918, 'Lines: this rebuild, CPU.  Dots: read off his charts.', va='center', fontsize=12.5, color=MUT); fig.savefig(D + '/figures/his_vs_ours.png', dpi=130); plt.close(fig)


def slot_width():
    R = rd('results/plate_channel_beam.csv'); g = lambda s, n: zip(*[(float(r['hz']), float(r['beam_deg'])) for r in R if float(r['slot_mm']) == s and int(r['ripples']) == n]); fig, a = plt.subplots(figsize=(11.5, 6.4)); fig.subplots_adjust(left=.07, right=.80, top=.80, bottom=.1)
    x, y = g(20, 6); a.plot(x, y, color='#c3c7cd', lw=9, solid_capstyle='round'); ends = []
    for s, col, lw in ((10, '#86b6ef', 2.4), (15, '#257de0', 2.8), (20, '#174f9c', 2.8), (30, '#0b2c5c', 2.8)): x, y = map(list, g(s, 0)); a.plot(x, y, color=col, lw=lw); ends.append([y[-1], '%d mm slot, no plates' % s, col])
    x, y = map(list, g(20, 6)); ends.append([y[-1], 'rippled plates,\n20 mm slot', '#c3c7cd']); ends.sort()
    for i in range(1, len(ends)): ends[i][0] = max(ends[i][0], ends[i - 1][0] + (6.5 if i < len(ends) - 1 else 8))
    for y1, lab, col in ends: a.text(1.045, (y1 - 20) / 90, lab, transform=a.transAxes, va='center', fontsize=12); a.plot([1.012, 1.036], [(y1 - 20) / 90] * 2, transform=a.transAxes, color=col, lw=4, clip_on=False)
    a.set_xscale('log'); a.set_xlim(4000, 20000); a.set_ylim(20, 110); a.set_xticks([4000, 6000, 8000, 10000, 12700, 16000, 20000], ['4k', '6k', '8k', '10k', '12.7k', '16k', '20k']); a.minorticks_off(); a.grid(axis='y', color=GRID, lw=.8); a.spines[['top', 'right']].set_visible(False); a.tick_params(colors=MUT); a.set_xlabel('Hz', color=MUT); a.set_ylabel('Beam width in one plane, degrees', color=MUT)
    fig.text(.07, .935, 'The narrower the slot, the less there is for the plates to do', fontsize=20, fontweight='bold'); fig.text(.07, .872, 'Slot opening to 80 degrees. Without plates the beam falls away above 10 kHz from a 30 mm slot and above 15 kHz from a\n20 mm slot. A 15 mm slot keeps up with the plates to 18 kHz. Flat 2D model, 80 mm outlet arc, ideal slot wave, no horn.', fontsize=12, color=MUT, va='center', linespacing=1.4); fig.savefig(D + '/figures/slot_width.png', dpi=130); plt.close(fig)


def loop():
    mm = 1e-3; S = Sheet(ring_to_slot(40 * mm, 95 * mm, 85 * mm, fan=25, push=.22, belly=2.4 * mm, wing=-2.5 * mm)); f = S.fronts(); R, i = S.ripple(5, fr=f, gap='smooth'); X = f['X'] * 1e3; hgt = np.linalg.norm(R.X - f['X'], axis=0) * 1e3 * np.sign(np.sin(2 * np.pi * 5 * np.linspace(0, 1, X.shape[1])))[:, None]; gap = R.h(np.linspace(0, 1, X.shape[1]), np.linspace(0, 1, X.shape[2])) * 4
    P = [S, R]; w = []
    for s, G in ((S, S.X * 1e3), (R, R.X * 1e3)):
        fr = 12700.; k = 2 * np.pi * fr / C; wt = lambda u, v, w: (lambda q: q[3] * np.sqrt(q[2]))(s._metric(w.x)) * u * v; l = lambda v, w: (lambda q: q[3] * np.sqrt(q[2]))(s._metric(w.x)) * v; bo, bi = (fem.FacetBasis(s.m, s.e, facets=s.fac[z], intorder=4) for z in ('outlet', 'inlet'))
        p = splu((s.K - k * k * s.M + 1j * k * fem.BilinearForm(wt).assemble(bo).tocsc()).tocsc()).solve(1j * k * fem.LinearForm(l).assemble(bi).astype(complex)); A, B = np.meshgrid(np.linspace(0, 1, 201), np.linspace(0, 1, 61), indexing='ij'); q = (s.B.probes(np.array([A.ravel(), B.ravel()])) @ p).reshape(A.shape); q = q / np.sqrt((abs(q) ** 2).mean(1, keepdims=True)); Z = np.array([z.ev(A.ravel(), B.ravel()).reshape(A.shape) for z in s.S]) * 1e3; w.append((Z, np.real(q * np.exp(1j * (np.pi / 2 - np.angle(q[-1].mean()))))))
    seq = LC.from_list('s', ['#0b2c5c', '#257de0', '#a9cdf5', '#f1f5fa']); div = LC.from_list('d', ['#174f9c', '#257de0', '#a9cdf5', '#f3f2ef', '#f9b9a0', '#ec4647', '#9c1c22']); fig, ax = plt.subplots(1, 5, figsize=(17.5, 6.9)); fig.subplots_adjust(left=.012, right=.99, top=.70, bottom=.145, wspace=.10)
    def put(a, Z, v, cm, lo, hi, lab, ticks, tl=None):
        for s in (1, -1): m = a.pcolormesh(Z[0], s * Z[1], v, cmap=cm, vmin=lo, vmax=hi, shading='gouraud', rasterized=True)
        cb = fig.colorbar(m, ax=a, orientation='horizontal', fraction=.05, pad=.03, aspect=22, ticks=ticks); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=11, colors=MUT, length=0); cb.set_label(lab, color=MUT, fontsize=11.5); (cb.ax.set_xticklabels(tl) if tl else None); cb.ax.set_visible(bool(lab))
    for j in np.linspace(0, X.shape[1] - 1, 13).astype(int): [ax[0].plot(X[0, j], s * X[1, j], color=BL, lw=1.7) for s in (1, -1)]
    [ax[0].plot(X[0, :, -1], s * X[1, :, -1], color=INK, lw=1.8) for s in (1, -1)]; cb0 = fig.text(.104, .15, 'blue: the wave fronts', ha='center', fontsize=11.5, color=MUT)
    put(ax[0], X, 0 * f['sn'] + np.nan, seq, 85, 100, '', [])
    put(ax[1], X, f['sn'] * 100, seq, 85, 100, 'length compared with the longest way, %', [85, 90, 95, 100]); put(ax[2], X, hgt, div, -3, 3, 'ripple height, mm', [-3, 0, 3]); put(ax[3], X, gap, LC.from_list('g', ['#f1f5fa', '#a9cdf5', '#257de0', '#0b2c5c']), 3.6, 4.4, 'gap, mm', [3.6, 4., 4.4]); put(ax[4], w[1][0], w[1][1], div, -2, 2, 'sound pressure at 12.7 kHz', [-2, 0, 2], ['low', '', 'high'])
    for a, n, t, s in zip(ax, '12345', ('Find the fronts', 'Find the short ways', 'Add ripples there', 'Trim the gap', 'Check with sound'), ('One cheap solve without any\nfrequency, seconds', 'Dark means too short: the\ntop and the bottom', 'Taller where it is shorter,\ncrests along the fronts', 'So the passage grows evenly\neverywhere on a front', 'Fronts now fit the slot.\nIf not good enough: back to 1')):
        a.set_aspect('equal'); a.axis('off'); a.set_xlim(-4, 88); a.set_ylim(-50, 50); x0 = a.get_position().x0; fig.text(x0, .84, n, fontsize=26, fontweight='bold', color=OR, va='top'); fig.text(x0 + .02, .835, t, fontsize=15.5, fontweight='bold', va='top'); fig.text(x0 + .02, .79, s, fontsize=12, color=MUT, va='top', linespacing=1.3)
    fig.text(.012, .945, 'His loop in five steps, shown on our own waveshaper', fontsize=21, fontweight='bold'); fig.text(.012, .898, 'Side view: sound enters at the ring on the left and leaves at the 95 mm slot on the right. The same five steps make a plate.', fontsize=13, color=MUT); fig.savefig(D + '/figures/loop_in_five_steps.png', dpi=120); plt.close(fig)


for q in (sys.argv[2].split(',') if len(sys.argv) > 2 else ('his_vs_ours', 'slot_width', 'loop')): globals()[q]()
