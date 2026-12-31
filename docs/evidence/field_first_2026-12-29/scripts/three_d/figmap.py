"""Picture of the wall map: looking straight into the horn. What a push of the wall does, per mm of push and per cm2 of wall."""
import sys; from figs import *; from matplotlib.colors import LinearSegmentedColormap; from scipy.spatial import cKDTree as KD
DIV = LinearSegmentedColormap.from_list('div', ['#a81f2b', '#ec4647', '#f5a3a0', '#efefef', '#9dc8f7', '#257de0', '#0f4a96']); NA_ = 37
def refine(P, up): 
    a, b_ = np.linspace(0, P.shape[0] - 1, (P.shape[0] - 1) * up + 1), np.linspace(0, P.shape[1] - 1, (P.shape[1] - 1) * up + 1); i, j = np.minimum(a.astype(int), P.shape[0] - 2), np.minimum(b_.astype(int), P.shape[1] - 2); u, v = (a - i)[:, None, None], (b_ - j)[None, :, None]; g = lambda s, t: P[np.ix_(s, t)]
    return (1 - u) * (1 - v) * g(i, j) + u * (1 - v) * g(i + 1, j) + (1 - u) * v * g(i, j + 1) + u * v * g(i + 1, j + 1)
def grid_maps(name, up=4):
    Zl, Zh = [np.load(SW / f'{name}_{t}.npz') for t in ('lo', 'hi')]; P = Zl['wall']; G = refine(P, up); n = unit_normal(G); out = []
    for Z, what in ((Zh, 'H'), (Zl, 'load')):
        V, T = Z['V'], Z['T']; X = V[T]; cr = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); A = np.linalg.norm(cr, axis=1) / 2; va = np.zeros(len(V))
        for i in range(3): np.add.at(va, T[:, i], A / 3)
        if what == 'H':
            i = len(Z['f']) - 1; p = Z['p'][i, :NA_]; S = Z['S'][i][:, :, :NA_]; L = 20 * np.log10(np.abs(p / p[0])); k = np.flatnonzero(L < -6)[0]; w = (L[k - 1] + 6) / (L[k - 1] - L[k]); dL = 8.686 * np.real(S / p[None, None, :] - S[:, :, :1] / p[0]); d6 = (1 - w) * dL[..., k - 1] + w * dL[..., k]; g = 2 * d6 / ((L[k - 1] - L[k]) / 2.5)
        else: g = np.real(Z['Sz'][0])
        d, j = KD(V).query(G.reshape(-1, 3) / 1e3, k=3); w = 1 / (d + 2e-4); w /= w.sum(1, keepdims=True); dens = (g / va[:, None])[j]; m = np.einsum('qk,qkc,qc->q', w, dens, n.reshape(-1, 3)) * 1e-3 * 1e-4; out.append(m.reshape(G.shape[:2]))
    return G, n, out
if __name__ == "__main__":
    name = sys.argv[1]; G, n, M = grid_maps(name); print('normal points away from the axis:', float(np.mean((n[..., :2] * G[..., :2]).sum(-1) > 0)))
    fig, ax = plt.subplots(1, 2, figsize=(11, 6.6)); fig.subplots_adjust(left=.03, right=.97, bottom=.15, top=.80, wspace=.06); T_ = ('Side-to-side beam at 12.7 kHz', 'Throat loading at 826 Hz'); U = ('degrees of beam per mm of push, for each cm² of wall', 'throat resistance per mm of push, for each cm² of wall')
    for a, m, t, u in zip(ax, M, T_, U):
        far = G[..., 2] < G[..., 2].max(1, keepdims=True) - 0.; lim = np.nanpercentile(np.abs(m[:, 12:-4]), 98); a.set_aspect('equal'); a.set_axis_off()
        for sx in (1, -1):
            for sy in (1, -1): a.pcolormesh(sx * G[..., 0], sy * G[..., 1], m, cmap=DIV, vmin=-lim, vmax=lim, shading='gouraud', rasterized=True)
        for sx in (1, -1):
            for sy in (1, -1): a.plot(sx * G[:, -1, 0], sy * G[:, -1, 1], color=INK2, lw=.8); a.plot(sx * G[:, 0, 0], sy * G[:, 0, 1], color=INK2, lw=.8)
        a.set_title(t, loc='left', fontsize=11.5, fontweight='bold', pad=8); b_ = a.get_position(); cx = fig.add_axes([b_.x0 + b_.width * .3, .095, b_.width * .4, .02]); cx.imshow(np.linspace(0, 1, 256)[None], aspect='auto', cmap=DIV, extent=(-lim, lim, 0, 1)); cx.set_yticks([]); cx.set_xticks([-lim, 0, lim]); cx.set_xticklabels([f'{-lim:.2g}', '0', f'{lim:.2g}'], fontsize=8.5); cx.tick_params(length=0); [s.set_visible(False) for s in cx.spines.values()]; c = b_.x0 + b_.width / 2; fig.text(c, .025, u, fontsize=8.5, color=INK2, ha='center'); fig.text(b_.x0 + b_.width * .285, .105, 'push IN raises it', fontsize=8.5, ha='right', va='center'); fig.text(b_.x0 + b_.width * .715, .105, 'push OUT raises it', fontsize=8.5, ha='left', va='center')
    head(fig, 'Where to push the wall: one solve shows every spot at once', 'Looking straight into the working horn (466 mm wide class). Red = move the wall into the horn, blue = move it outward. Simulation, flat 36 mm source.', y=.965, dy=.055); fig.savefig(FIG / f'wall_map_{name}.png', dpi=170); print([float(np.abs(m).max()) for m in M], G[:, -1, 0].max(), G[:, -1, 1].max())
