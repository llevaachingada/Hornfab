"""Figures for the evidence folder (static, light surface)."""
import sys, json; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from flex import *
BLUE, ORANGE, AQUA, INK, INK2, GRID, SURF = '#257de0', '#f47230', '#00b894', '#191919', '#666666', '#e4e4e4', '#ffffff'; FIG = Path('/tmp/claude-0/s/914143562866/scratchpad/work/figs')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'axes.edgecolor': GRID, 'axes.linewidth': 1, 'figure.facecolor': SURF, 'axes.facecolor': SURF, 'savefig.facecolor': SURF, 'axes.spines.top': False, 'axes.spines.right': False})
def grid(a, axis='both'): a.grid(True, axis=axis, color=GRID, lw=.8); a.set_axisbelow(True); a.tick_params(length=0)
def head(fig, t, s, x=.02, y=.975, dy=.055): fig.text(x, y, t, fontsize=13, fontweight='bold', va='top'); fig.text(x, y - dy, s, fontsize=9.5, color=INK2, va='top')
def blind():
    m = Free('base2'); m.fields(plane(archive_fields(m.h)[..., None] * unit_normal(m.P))); F0 = m.score()[0]; Rr = [json.loads(l) for l in open('/home/user/Hornfab/docs/evidence/spline_handles_2026-12-26/data/h12_fav13.jsonl')]; X, Y, N = [], [], []
    for r in Rr[1:13]: X.append(r['F'] - Rr[0]['F']); Y.append(m.score(np.array(r['x']))[0] - F0); N.append(r['kind'].split('_')[1])
    fig, a = plt.subplots(figsize=(7.4, 7.2)); fig.subplots_adjust(left=.11, right=.95, bottom=.09, top=.87); grid(a); l = [-.45, .65]; a.plot(l, l, color=INK2, lw=1.5, dashes=(4, 2.7)); a.text(-.02, .03, 'perfect prediction', color=INK2, fontsize=9, rotation=45, ha='left', va='bottom', rotation_mode='anchor')
    a.scatter(X, Y, s=80, color=BLUE, edgecolor=SURF, lw=2, zorder=3); a.set_xlim(l); a.set_ylim(l); a.set_aspect('equal'); a.set_xlabel('score change when the horn was really solved (GPU, one solve per handle)'); a.set_ylabel('score change predicted from one solve of the original horn')
    off = {'d3': (10, -4), 'd2': (10, -4), 'v1': (-10, 4), 'd1': (10, -9), 'v2': (10, -5), 'v3': (10, -5)}
    for x, y, n in zip(X, Y, N):
        if n in off: a.annotate({'d': '45°', 'h': 'side', 'v': 'top'}[n[0]] + f' wall, place {n[1]}', (x, y), xytext=off[n], textcoords='offset points', fontsize=8.5, color=INK2, ha='left' if off[n][0] > 0 else 'right')
    head(fig, 'One solve predicts all twelve handle probes', 'FAV-013, each handle moved 2 mm outward. Below zero = better horn. Two different solvers, simulation.'); fig.savefig(FIG / 'blind_test.png', dpi=200); print(np.corrcoef(X, Y)[0, 1])
def load(n):
    q = [np.load(SW / f'{n}_{t}.npz') for t in ('lo', 'hi')]; f = np.concatenate([z['f'] for z in q]); p = np.concatenate([z['p'] for z in q])[:, :74]; z_ = np.concatenate([z['z'] for z in q])
    for t in 'abc':
        if (SW / f'{n}_dense_{t}.npz').exists(): d = np.load(SW / f'{n}_dense_{t}.npz'); f = np.r_[f, d['f']]; p = np.r_[p, d['p'][:, :74]]; z_ = np.r_[z_, d['z']]
    f, i = np.unique(f, return_index=True); return f, p[i], z_[i].real
def beam(names, labels, out, title, sub, colors=(ORANGE, BLUE, AQUA), loading=True, ylim=((40, 122), (30, 92))):
    k_ = 3 if loading else 2; fig, ax = plt.subplots(k_, 1, figsize=(9.4, 3.3 * k_ + 1.1), sharex=True); fig.subplots_adjust(left=.075, right=.80, bottom=.055, top=.885 if loading else .86, hspace=.2); D = [load(n) for n in names]
    P_ = [(75, 85, 'Side to side (H)', 'beam width at -6 dB, degrees', 'wanted: one angle inside 75 to 85\u00b0'), (45, 55, 'Up and down (V)', 'beam width at -6 dB, degrees', 'wanted: one angle inside 45 to 55\u00b0'), (None, None, 'Throat resistance (loading), 1 = perfect', 'Re z', '')][:k_]
    for k, (a, (w0, w1, nm, yl, txt)) in enumerate(zip(ax, P_)):
        grid(a, 'y'); ends = []
        if w0: a.axhspan(w0, w1, color='#efefef', zorder=0); a.text(840, w1 - .7 if k == 0 else w0 + .6, txt, fontsize=8.5, color=INK2, va='top' if k == 0 else 'bottom', ha='left')
        for (f, p, z_), lb, c in zip(D, labels, colors): y = widths(p)[k] if k < 2 else z_; a.plot(f, y, color=c, lw=2, solid_capstyle='round', solid_joinstyle='round', label=lb, zorder=2 + (c == BLUE)); ends.append([y[-1], lb, c, f[-1]])
        lo, hi = ylim[k] if k < 2 else (0, max(d[2].max() for d in D) * 1.12); a.set_ylim(lo, hi); ends.sort(key=lambda e: e[0]); y = [e[0] for e in ends]; gap = (hi - lo) * .075
        for i in range(1, len(y)): y[i] = max(y[i], y[i - 1] + gap)
        for yy, e in zip(y, ends): a.plot([e[3]], [e[0]], 'o', ms=8, color=e[2], mec=SURF, mew=2, zorder=5, clip_on=False); a.annotate(f'{e[1]}: {e[0]:.0f}\u00b0' if k < 2 else e[1], (e[3], e[0]), xytext=(e[3] * 1.05, yy), fontsize=9, va='center', annotation_clip=False)
        a.set_xscale('log'); a.set_xlim(800, 12900); a.set_ylabel(yl, fontsize=9); a.set_title(nm, loc='left', fontsize=10.5, fontweight='bold', pad=6)
    ax[-1].set_xticks([1000, 2000, 4000, 8000, 12700]); ax[-1].set_xticklabels(['1 kHz', '2', '4', '8', '12.7']); ax[-1].minorticks_off(); ax[0].legend(loc='upper center', frameon=False, ncols=3, fontsize=9); head(fig, title, sub, x=.03, y=.985, dy=.034 if loading else .055); fig.savefig(FIG / out, dpi=170); plt.close(fig)
def leak():
    J_ = np.array([[49, 49, 22, 38, 33], [49, 22, 37, 30, 20], [22, 37, 24, 17, 11], [37, 24, 13, 9, 5], [29, 16, 8, 6, 3]]); from matplotlib.colors import LinearSegmentedColormap; cm = LinearSegmentedColormap.from_list('s', ['#ffffff', '#cce3fd', '#84b9f3', '#338ced', '#1757ac', '#0e3d7e']); fig, a = plt.subplots(figsize=(7.6, 5.0)); fig.subplots_adjust(left=.13, right=.97, bottom=.12, top=.80); a.imshow(J_, cmap=cm, vmin=0, vmax=60, aspect='auto')
    for i in range(5):
        for j in range(5): a.text(j, i, f'{J_[i, j]} %', ha='center', va='center', color='#ffffff' if J_[i, j] > 26 else INK, fontsize=11)
    a.set_xticks(range(5)); a.set_xticklabels(['25 mm', '50', '100', '150', '250']); a.set_yticks(range(5)); a.set_yticklabels(['1 kHz', '2 kHz', '4 kHz', '8 kHz', '12.7 kHz']); a.tick_params(length=0); a.set_xlabel('distance from the point the beam comes from'); [s_.set_visible(False) for s_ in a.spines.values()]; a.set_xticks(np.arange(4) + .5, minor=True); a.set_yticks(np.arange(4) + .5, minor=True); a.grid(which='minor', color=SURF, lw=2); a.tick_params(which='minor', length=0)
    head(fig, 'Air that would cross the "no-flow" wall of a picked 80\u00b0 beam', 'Share of the local air speed. A rigid wall needs 0 %. Only the outer horn at the top of the band comes close.', dy=.07); fig.savefig(FIG / 'literal_idea_leak.png', dpi=170); plt.close(fig)
if __name__ == "__main__":
    if sys.argv[1] == 'blind': blind()
    if sys.argv[1] == 'ff1': beam(['base2', 'ff1'], ['before', 'after one step'], 'fav013_one_step.png', 'Original FAV-013: one step, checked by a real solve', 'Score 2.78 to 0.63. The wall moved at most 3.2 mm. Simulation, flat 36 mm source.')
    if sys.argv[1] == 'leak': leak()
    if sys.argv[1] == 'working': beam(['w24', sys.argv[2]], ['before', sys.argv[3]], 'working_horn_before_after.png', 'Working horn (FAV-013 L24): before and after the free-wall steps', sys.argv[4])
