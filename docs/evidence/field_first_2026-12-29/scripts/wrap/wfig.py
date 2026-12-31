"""Pictures of wrapped speaker horns.   wfig.py side NAME:LABEL:PROJ [NAME:LABEL:PROJ] TITLE SUB OUT | beam NAME:LABEL ... TITLE SUB OUT | slices NAME:LABEL NAME:LABEL TITLE SUB OUT"""
import sys; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from hmodel import *; from hstep import section, dents
BLUE, ORANGE, AQUA, INK, INK2, GRID_, SURF = '#257de0', '#f47230', '#00b894', '#191919', '#666666', '#e4e4e4', '#ffffff'; FIG = W / 'figs'; FIG.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'axes.edgecolor': GRID_, 'axes.linewidth': 1, 'figure.facecolor': SURF, 'axes.facecolor': SURF, 'savefig.facecolor': SURF, 'axes.spines.top': False, 'axes.spines.right': False})
def grid(a, axis='both'): a.grid(True, axis=axis, color=GRID_, lw=.8); a.set_axisbelow(True); a.tick_params(length=0)
def head(fig, t, s, x=.03, y=.975, dy=.055): fig.text(x, y, t, fontsize=13, fontweight='bold', va='top'); fig.text(x, y - dy, s, fontsize=9.5, color=INK2, va='top')
def side(items, title, sub, out):
    b = BX['10']; fig, ax = plt.subplots(1, 2, figsize=(12.4, 7.4), gridspec_kw=dict(width_ratios=[1, 1.02])); fig.subplots_adjust(left=.05, right=.99, bottom=.06, top=.83, wspace=.1); a, c = ax
    for q in ax: grid(q); q.set_aspect('equal')
    a.fill([-b['d'], 0, 0, -b['d']], [-b['h'] / 2, -b['h'] / 2, b['h'] / 2, b['h'] / 2], color='#ececec', zorder=1); a.plot([0, -40, -40, 0], [b['y'] - 105, b['y'] - 25, b['y'] + 25, b['y'] + 105], color=INK2, lw=2); a.text(-160, -60, 'box, 30 litre', ha='center', color=INK2, fontsize=9.5); a.text(-48, b['y'], '10-inch\nwoofer', ha='right', va='center', color=INK2, fontsize=9.5)
    c.fill([-b['w'] / 2, b['w'] / 2, b['w'] / 2, -b['w'] / 2], [-b['h'] / 2, -b['h'] / 2, b['h'] / 2, b['h'] / 2], color='#ececec', zorder=1); t = np.linspace(0, 2 * np.pi, 200); c.plot(105 * np.cos(t), b['y'] + 105 * np.sin(t), color=INK2, lw=2); c.plot(b['r'] * np.cos(t), b['y'] + b['r'] * np.sin(t), color=INK2, lw=1, dashes=(4, 3)); c.text(0, b['y'] - 20, 'woofer', ha='center', color=INK2, fontsize=9.5)
    for (n, lb, p), col in zip(items, (ORANGE, BLUE)):
        P = np.load(W / f'{n}_wall.npy'); O = GR.grid_outer_points(P, 3., half=True); z0 = p - P[..., 2].max(); y0 = b['y'] + 220
        for i, r in enumerate((0, -1)):
            for X in (P, O): a.plot(X[r, :, 2] + z0, X[r, :, 1] + y0, color=col, lw=2, label=lb if i == 0 and X is P else None, solid_capstyle='round')
        a.plot([z0, z0], [y0 - 12.7, y0 + 12.7], color=col, lw=4); tip = P[np.arange(len(P)), np.hypot(P[..., 0], P[..., 1]).argmax(1)]; c.plot(np.r_[tip[:, 0], -tip[::-1, 0]], np.r_[tip[:, 1], tip[::-1, 1]] + y0, color=col, lw=2); c.plot(np.r_[P[:, 0, 0], -P[::-1, 0, 0]], np.r_[P[:, 0, 1], P[::-1, 0, 1]] + y0, color=col, lw=2)
    a.set_title('Cut through the middle, seen from the side', loc='left', fontsize=11, fontweight='bold', pad=6); c.set_title('From the front', loc='left', fontsize=11, fontweight='bold', pad=6); a.set_xlabel('mm in front of the baffle'); a.set_xlim(-335, 115); a.set_ylim(-250, 485); c.set_xlim(-260, 260); c.set_ylim(-250, 485); h_, l_ = a.get_legend_handles_labels(); fig.legend(h_, l_, loc='upper left', bbox_to_anchor=(.045, .905), ncols=3, frameon=False, fontsize=9.5); head(fig, title, sub, dy=.04); fig.savefig(FIG / out, dpi=170)
def beam_(items, title, sub, out):
    fig, ax = plt.subplots(3, 1, figsize=(9.4, 11), sharex=True); fig.subplots_adjust(left=.075, right=.80, bottom=.05, top=.885, hspace=.2); T = [(75, 85, 'Side to side (H)', 'beam width at -6 dB, degrees', 'wanted: one angle inside 75 to 85\u00b0', (40, 122)), (45, 55, 'Up and down (V)', 'beam width at -6 dB, degrees', 'wanted: one angle inside 45 to 55\u00b0', (30, 92)), (None, None, 'Throat resistance (loading), 1 = perfect', 'Re z', '', None)]; D = []
    for n, lb in items: f, p, z, _ = load(n); H, V, h = beam(p); D.append((f, (H, V, z.real), lb))
    for k, (a, (w0, w1, nm, yl, tx, lim)) in enumerate(zip(ax, T)):
        grid(a, 'y'); lim = lim or (0, max(d[1][2].max() for d in D) * 1.12); ends = []
        if w0: a.axhspan(w0, w1, color='#efefef', zorder=0); a.text(840, w1 - .7 if k == 0 else w0 + .6, tx, fontsize=8.5, color=INK2, va='top' if k == 0 else 'bottom')
        for (f, y, lb), c in zip(D, (ORANGE, BLUE, AQUA)): a.plot(f, y[k], color=c, lw=2, label=lb, solid_joinstyle='round'); ends.append([y[k][-1], lb, c, f[-1]])
        ends.sort(key=lambda e: e[0]); y = [e[0] for e in ends]; gap = (lim[1] - lim[0]) * .075
        for i in range(1, len(y)): y[i] = max(y[i], y[i - 1] + gap)
        for yy, e in zip(y, ends): a.plot([e[3]], [e[0]], 'o', ms=8, color=e[2], mec=SURF, mew=2, zorder=5, clip_on=False); a.annotate(f'{e[1]}: {e[0]:.0f}\u00b0' if k < 2 else e[1], (e[3], e[0]), xytext=(e[3] * 1.05, yy), fontsize=9, va='center', annotation_clip=False)
        a.set_ylim(*lim); a.set_xscale('log'); a.set_xlim(800, 12900); a.set_xticks([1000, 2000, 4000, 8000, 12699], ['1 kHz', '2', '4', '8', '12.7']); a.minorticks_off(); a.set_title(nm, loc='left', fontsize=11, fontweight='bold', pad=6); a.set_ylabel(yl, fontsize=9)
    ax[0].legend(loc='upper center', ncols=3, frameon=False, fontsize=9); head(fig, title, sub, dy=.035); fig.savefig(FIG / out, dpi=170)
def slices(items, title, sub, out):
    Z = (180, 150, 120, 90, 60, 30); ramp = ['#0e3d7e', '#1757ac', '#257de0', '#519ced', '#f5a873', '#f47230']; fig, ax = plt.subplots(1, 2, figsize=(12, 5.0)); fig.subplots_adjust(left=.05, right=.99, bottom=.075, top=.74, wspace=.09)
    for a, (n, lb) in zip(ax, items):
        P = np.load(W / f'{n}_wall.npy'); grid(a); a.set_aspect('equal')
        for i, z in enumerate(Z): s = section(P, P[..., 2].max() - z); s = s[~np.isnan(s).any(1)]; a.plot(np.r_[s[:, 0], -s[::-1, 0]], np.r_[s[:, 1], s[::-1, 1]], color=ramp[i], lw=2, label=f'{z} mm')
        a.set_title(lb, loc='left', fontsize=11, fontweight='bold', pad=6); a.set_xlim(-200, 200); a.set_ylim(-130, 130)
    h_, l_ = ax[0].get_legend_handles_labels(); fig.legend(h_, l_, loc='upper left', bbox_to_anchor=(.045, .87), ncols=6, frameon=False, fontsize=9); head(fig, title, sub, y=.97, dy=.062); fig.savefig(FIG / out, dpi=170)
if __name__ == "__main__":
    kind, *r, title, sub, out = sys.argv[1:]; it = [x.split(':') for x in r]
    if kind == 'side': side([(n, l, float(p)) for n, l, p in it], title, sub, out)
    if kind == 'beam': beam_([x[:2] for x in it], title, sub, out)
    if kind == 'slices': slices([x[:2] for x in it], title, sub, out)
