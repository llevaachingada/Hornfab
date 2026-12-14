"""CPU only. One-basis H/V first-connected -6 dB widths, home_w1_12k7_v1 and throat loading for key HF solves; writes widths.png."""
import glob, json, sys
from pathlib import Path
from types import SimpleNamespace as N
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from hornlab_search.metrics.home_measurement import PlanePolicy, measure_plane
from hornlab_search.search.home_fitness import home_w1_fitness, load_deficit
K = ('freqs_hz','h_angles_deg','v_angles_deg','spl_h_db','spl_v_db','z_throat')
HF = '.claude/worktrees/hf-research/research_runs/hf_speed_2026-12-11/laneA/A10/ext_priority/'
F1 = 'runs/analysis/senior_review_2026-12-14/hf/f1/'
C = {  # label: ordered parts, later parts add only frequencies above the earlier ones
 'e914 finalist, 36 mm': ['runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736/response.npz', HF+'e914a2d42736/bands/A/response.npz', HF+'e914a2d42736/bands/B/response.npz'],
 'Crowe-X 7432, 36 mm': ['runs/20261214T174608Z*/designs/*/response.npz', F1+'7432736f593c/bands/B/response.npz'],
 'Crowe-X, 25.4 mm exit': ['runs/20261214T175112Z*/designs/*/response.npz'],
 'FAV-001, 36 mm': ['runs/20261201T223542Z*/designs/*/response.npz'],
 'Waist p60, 36 mm': ['runs/20261201T234231Z*/designs/*/response.npz'],
 'Waist p65, 36 mm': ['runs/*/designs/16a81e811ebf/response.npz'],
 'Roll V2, 36 mm': ['runs/20261214T043434Z*/designs/*/response.npz'],
}
def rd(p): z = np.load(p, allow_pickle=True); return {k: z[k] for k in K}
def resp(parts):
    rs = []
    for g in parts:
        fs = sorted(glob.glob(str(ROOT/g)))
        rs += [rd(f) for f in fs] if 'designs/16a8' in g else [rd(fs[0])] if fs else []
        if not fs: print('MISSING', g)
    rs.sort(key=lambda r: r['freqs_hz'][0])
    if len(rs) > 2 and 'designs/16a8' in parts[0]: rs = [rs[0], max(rs[1:], key=lambda r: r['freqs_hz'][-1])]
    o = dict(rs[0])
    for r in rs[1:]:
        m = r['freqs_hz'] > o['freqs_hz'][-1] + 1
        for k in ('freqs_hz','spl_h_db','spl_v_db','z_throat'): o[k] = np.concatenate([o[k], r[k][m]])
    return N(**o)
def width(r, c):
    m = measure_plane(r.freqs_hz, getattr(r, c+'_angles_deg'), getattr(r, f'spl_{c}_db'), PlanePolicy(max(r.freqs_hz[0], 900), r.freqs_hz[-1], *((75,85) if c == 'h' else (45,55))), plane=c)
    return np.array(m.bin_freqs_hz), np.array([np.nan if w is None else w for w in m.bin_widths_deg])
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(10, 8.5), sharex=True); col = ['#c0392b','#e08e0b','#1b7f3b','#2d6cdf','#7b3fb5','#b48be0','#888888']
    for (n, parts), cc in zip(C.items(), col):
        r = resp(parts); f = r.freqs_hz; line = f'{n:24s} {f[0]:.0f}-{f[-1]:.0f} n{len(f)} '
        for a, c in zip(ax, 'hv'):
            x, w = width(r, c); a.semilogx(x, w, color=cc, lw=2.6 if '25.4' in n or 'e914' in n else 1.6, label=n)
            line += c.upper() + ' ' + '/'.join('%.0f' % np.interp(np.log(t), np.log(x[np.isfinite(w)]), w[np.isfinite(w)]) for t in (1600,3000,5000,8000,10000,12700) if x[0]*.99 <= t <= x[-1]*1.01) + '  '
        try:
            F, t = home_w1_fitness(r, fitness_id='home_w1_12k7_v1'); line += 'F12k7 %.2f H %.1f+/-%.1f V %.1f+/-%.1f load %.2f' % (F, t['w1_h_mean_deg'], t['w1_h_rms_deg'], t['w1_v_mean_deg'], t['w1_v_rms_deg'], load_deficit(f, r.z_throat)[0])
        except Exception: line += 'F12k7 n/a (band not covered)'
        if f[0] < 901: line += ' ReZ900 %.2f ReZ1200 %.2f' % tuple(np.interp((900,1200), f, np.real(r.z_throat)))
        print(line)
    for a, t, b in zip(ax, ('Horizontal','Vertical'), ((75,85),(45,55))):
        a.axhspan(*b, color='#2ecc71', alpha=.15); a.axvline(12700, color='k', ls='--', lw=1); a.axvspan(11620, 18000, color='#999', alpha=.10)
        a.set_ylabel(t+' -6 dB width (deg)'); a.grid(alpha=.3, which='both'); a.set_ylim(*((35,110) if t[0]=='H' else (25,100)))
    ax[0].legend(fontsize=8, ncol=2); ax[0].set_title('Green: target window. Dashed: 12.7 kHz limit. Grey: real-driver dependent (36 mm)')
    ax[1].set_xticks([1000,2000,4000,8000,12700,16000]); ax[1].set_xticklabels(['1k','2k','4k','8k','12.7k','16k']); ax[1].set_xlim(900,18000); ax[1].set_xlabel('Hz'); ax[1].minorticks_off()
    fig.tight_layout(); fig.savefig(Path(__file__).parent/'widths.png', dpi=120)
