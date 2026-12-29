"""figsections.py BEFORE AFTER: slices through two horns, driver to mouth"""
import sys; from figs import *; from tools.horn_sections import as_half, section
b0, a0, t0, t1, sub = sys.argv[1:6]; Z = (30, 50, 66, 82, 108, 150, 175); fig, ax = plt.subplots(1, 2, figsize=(12, 5.0)); fig.subplots_adjust(left=.05, right=.99, bottom=.075, top=.74, wspace=.09); ramp = ['#0e3d7e', '#1757ac', '#257de0', '#519ced', '#84b9f3', '#f5a873', '#f47230']
for a, n, t in ((ax[0], b0, t0), (ax[1], a0, t1)):
    h = as_half(np.load(SW / f'{n}_wall.npy')); grid(a); a.set_aspect('equal')
    for i, z in enumerate(Z): s = section(h, z); s = s[~np.isnan(s).any(1)]; a.plot(np.r_[s[:, 0], -s[::-1, 0]], np.r_[s[:, 1], s[::-1, 1]], color=ramp[i], lw=2, label=f'{z} mm')
    a.set_title(t, loc='left', fontsize=11, fontweight='bold', pad=6); a.set_xlim(-200, 200); a.set_ylim(-105, 105)
h_, l_ = ax[0].get_legend_handles_labels(); fig.legend(h_, l_, loc='upper left', bbox_to_anchor=(.045, .87), ncols=7, frameon=False, fontsize=9); head(fig, 'Slices through the working horn, by distance from the driver', sub, x=.03, y=.97, dy=.062); fig.savefig(FIG / 'working_horn_sections.png', dpi=170)
