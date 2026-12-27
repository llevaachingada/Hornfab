"""Do the throat-loading scores follow what a driver delivers? Read only, no solve, about a minute.

    python docs/handoffs/one_surface_speaker_2026-12-27/scripts/loading_vs_output.py

Streams ONE shard of the published solves (nothing is kept on disk), takes every distinct throat impedance that covers
800-5600 Hz, and compares three numbers per horn:
  today    LOAD/3 as home_w1_12k7_v1 adds it (hornlab_search/search/home_fitness.py)
  planned  weighted mean mismatch |(z-1)/(z+1)|^2, 800-5600 Hz, weight 1 + 2 exp(-1/2 (log2(f/1025)/0.55)^2)
  output   acoustic power at fixed voltage against the same driver on z = 1, 800-1400 Hz mean, median of the 32 INFERRED
           1.4-inch drivers in tools/analysis/xo_loading_report.py. No driver here was measured.
"""
import io, itertools, sys, tarfile, types, urllib.request
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[2]))
import tools.analysis.xo_loading_report as X  # noqa: E402
from hornlab_search.driver import compression as C  # noqa: E402
from hornlab_search.search.home_fitness import load_deficit  # noqa: E402

SHARD = "https://huggingface.co/datasets/chingadalleva/hornlab-search-data/resolve/main/solve-004.tar"
F = np.geomspace(800, 5600, 57)
XO = F <= 1400
AREA = np.pi * .018 ** 2                                            # 36 mm throat
C.throat_area_m2 = lambda r: AREA                                   # this process only: no mesh and no far field needed
C.onaxis_pressure_per_accel = lambda r: np.ones(len(r.freqs_hz))
DRIVERS = [C.CompressionDriver.from_dict(dict(name="bracket", **X.BRACKET_FIXED, **dict(zip(X.BRACKET, c))))
           for c in itertools.product(*X.BRACKET.values())]


def power(d, z, f=F):
    return C.drive(d, types.SimpleNamespace(z_throat=z, freqs_hz=f, meta={"distance_m": 2.}, p_h=None, axis_index=0))["acoustic_power_w"]


REF = [power(d, np.ones(len(F), complex)) for d in DRIVERS]


def output_loss(z):
    return -np.median([10 * np.log10(power(d, z) / r) for d, r in zip(DRIVERS, REF)], 0)


def throats(url):
    seen = set()
    with urllib.request.urlopen(url, timeout=60) as r, tarfile.open(fileobj=r, mode="r|", bufsize=1 << 20) as t:
        for m in t:
            if not m.name.endswith("response.npz"):
                continue
            with np.load(io.BytesIO(t.extractfile(m).read()), allow_pickle=False) as d:
                f, z = np.asarray(d["freqs_hz"], float), np.asarray(d["z_throat"], complex)
            o = np.argsort(f); f, z = f[o], z[o]; key = np.round(z, 5).tobytes()
            if key in seen or len(f) < 12 or f[0] > 800 or f[-1] < 5600 or not np.isfinite(z).all() or z.real.min() <= 0:
                continue
            seen.add(key); yield f, z


rows = []
for f, z in throats(SHARD):
    q = np.interp(np.log(F), np.log(f), z.real) + 1j * np.interp(np.log(F), np.log(f), z.imag)
    m = abs((q - 1) / (q + 1)) ** 2; w = 1 + 2 * np.exp(-.5 * (np.log2(F / 1025) / .55) ** 2)
    rows.append((load_deficit(f, z)[0] / 3, (m * w).sum() / w.sum(), output_loss(q)[XO].mean(), -10 * np.log10(q.real[XO]).mean(), q.real[XO].min()))
R = np.array(rows); today, planned, loss, logr, rmin = R.T
print(f"{len(R)} distinct horns")
for n, v in (("today", today), ("planned", planned), ("-10 log10 R alone", logr)):
    print(f"rank correlation with output loss 800-1400 Hz: {n:18s} {spearmanr(v, loss)[0]:+.3f}")
z0 = today == 0
print(f"today's loading cost is exactly 0 for {100 * z0.mean():.0f} % of horns; their output loss 5/50/95 %: {np.percentile(loss[z0], [5, 50, 95]).round(1)} dB, "
      f"cone travel for equal output against R = 1: {np.percentile(10 ** (logr[z0] / 20), [5, 50, 95]).round(2)}")
for a, b in ((-3, 0), (0, 1), (1, 2), (2, 3), (3, 4), (4, 6), (6, 9)):
    s = (loss >= a) & (loss < b)
    print(f"  output loss {a:+d} to {b:+d} dB: {s.sum():5d} horns, median today {np.median(today[s]):.3f}, median planned {np.median(planned[s]):.3f}")
print("single loads at 841 Hz, median driver: dB against z = 1, travel for equal output, planned mismatch")
for z in (.12 + .5j, .22 + .7j, .43, .43 + .5j, .5, .69, .69 + .5j, .69 + 1j, 2.):
    g = np.median([10 * np.log10(power(d, np.array([z], complex), np.array([841.])) / power(d, np.ones(1, complex), np.array([841.])))[0] for d in DRIVERS])
    print(f"  z = {complex(z):.2f}: {g:+.1f} dB, x{1 / np.sqrt(complex(z).real):.2f}, {abs((z - 1) / (z + 1)) ** 2:.3f}")

try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
except ImportError:
    sys.exit("matplotlib missing: no figure")
plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#c3c2b7", "text.color": "#0b0b0b", "axes.labelcolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e"})
fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), facecolor="#fcfcfb", layout="constrained")
for a, v, t in ((ax[0], today, "Today: flat zero until 1.5 to 3 dB is lost"), (ax[1], planned, "Planned score: always counts, loose below 2 dB")):
    a.set_facecolor("#fcfcfb"); a.scatter(loss, v, s=9, c="#2a78d6", alpha=.28, lw=0); a.set_title(t, fontsize=12, loc="left", weight="bold")
    a.set_xlabel("Crossover output lost, 800-1400 Hz (dB, against an ideal load)"); a.grid(color="#e1e0d9", lw=.6); a.set_axisbelow(True); a.spines[["top", "right"]].set_visible(False)
    a.set_ylim(bottom=-.01); a.set_xlim(-2.5, 9)
ax[0].set_ylabel("Loading cost added to the horn score"); ax[1].set_ylabel("Planned mismatch cost, before its weight")
ax[0].text(.03, .93, f"{100 * z0.mean():.0f} % of these {len(R):,} horns\npay exactly zero", transform=ax[0].transAxes, va="top")
fig.supxlabel("Each dot is one stored horn from one data shard. Output is calculated with inferred drivers, not measured.", fontsize=9, color="#52514e")
fig.savefig(HERE / "loading_vs_output.png", dpi=150)
