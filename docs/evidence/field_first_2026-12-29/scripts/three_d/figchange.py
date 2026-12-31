"""figchange.py BEFORE AFTER OUT TITLE SUB: where the wall moved, looking into the horn, and the side and top profiles."""
import sys; from figmap import *
b0, a0, out, title, sub = sys.argv[1:6]; P0, P1 = (np.load(SW / f'{n}_wall.npy') for n in (b0, a0)); G0, G1 = refine(P0, 4), refine(P1, 4); d = np.einsum('ijc,ijc->ij', G1 - G0, unit_normal(G0)); lim = float(np.ceil(np.abs(d).max()))
fig = plt.figure(figsize=(12, 6.2)); a = fig.add_axes([.02, .13, .47, .66]); a.set_aspect('equal'); a.set_axis_off()
for sx in (1, -1):
    for sy in (1, -1):
        a.pcolormesh(sx * G0[..., 0], sy * G0[..., 1], d, cmap=DIV, vmin=-lim, vmax=lim, shading='gouraud', rasterized=True)
        for c in (0, -1): a.plot(sx * G0[:, c, 0], sy * G0[:, c, 1], color=INK2, lw=.8)
cx = fig.add_axes([.155, .10, .2, .02]); cx.imshow(np.linspace(0, 1, 256)[None], aspect='auto', cmap=DIV, extent=(-lim, lim, 0, 1)); cx.set_yticks([]); cx.set_xticks([-lim, 0, lim]); cx.set_xticklabels([f'{lim:.0f} mm', '0', f'{lim:.0f} mm'], fontsize=8.5); cx.tick_params(length=0); [s.set_visible(False) for s in cx.spines.values()]; fig.text(.148, .110, 'moved IN', fontsize=9, ha='right', va='center'); fig.text(.362, .110, 'moved OUT', fontsize=9, ha='left', va='center'); fig.text(.03, .80, 'Looking into the horn', fontsize=10.5, fontweight='bold')
for k, (row, col, nm) in enumerate(((0, 0, 'Side wall'), (-1, 1, 'Top wall'))):
    q = fig.add_axes([.56, .47 - .39 * k, .42, .31]); grid(q)
    for P, c, l in ((P0, ORANGE, 'before'), (P1, BLUE, 'after')): q.plot(P[row, :, 2], P[row, :, col], color=c, lw=2, label=l)
    q.set_xlim(0, 245); q.set_ylim(0, 245 if k == 0 else 170); q.set_title(nm + ', distance from the axis in mm', loc='left', fontsize=10.5, fontweight='bold', pad=5)
    if k == 0: q.legend(loc='upper left', frameon=False, fontsize=9)
    else: q.set_xlabel('mm from the driver')
head(fig, title, sub, y=.965, dy=.06); fig.savefig(FIG / out, dpi=170); print('largest move along the normal', round(float(d.min()), 1), round(float(d.max()), 1))
