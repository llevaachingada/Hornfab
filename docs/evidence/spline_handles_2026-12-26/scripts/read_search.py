"""read_search.py NAME [--png OUT]: host against best, prediction quality, handle values, beam-width plot."""
import argparse, json, sys, types
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
from handle_search import features, fitness
from hornlab_search.explorer.query import plane_hold
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--png"); ap.add_argument("--pick", type=int, help="solve number to show instead of the lowest score"); a = ap.parse_args()
run = ROOT / "runs/spline_handles_2026-12-26" / a.name
rows = [json.loads(l) for l in (run / "ledger.jsonl").read_text().splitlines()]
ok = [r for r in rows if r["ok"]]; host, best = ok[0], min(ok, key=lambda r: r["F"]) if a.pick is None else rows[a.pick]
M = lambda r: json.loads((run / "designs" / r["hash"] / "metrics.json").read_text())
Z = lambda r: np.load(run / "designs" / r["hash"] / "response.npz", allow_pickle=True)
print(f"{len(rows)} solves, {len(rows)-len(ok)} failed")
print("| | F 12.7k | F 8k | H | V | H 8/9/10/11.3/12.7k | V 8/9/10/11.3/12.7k | min Re z 0.8-5.6k |\n|---|---|---|---|---|---|---|---|")
for n, r in (("host", host), ("best", best)):
    m, z = M(r), Z(r); f = np.array(m["freqs_hz"]); g = types.SimpleNamespace(f=z["freqs_hz"], h=z["h_angles_deg"], v=z["v_angles_deg"])
    t8 = fitness(features(z), g, r["fit_size"] or 0, "home_w1_v1")[0]; hi = f >= 7900; k = (f > 800) & (f < 5700)
    w = lambda p: "/".join(f"{x:.0f}" for x in np.array(m[f"bw_{p}_deg"], float)[hi])
    print(f"| {n} #{r['n']} `{r['hash']}` | {r['F']:.3f} | {t8:.3f} | {r['w1_h_mean_deg']:.1f} +-{r['w1_h_rms_deg']:.2f} | {r['w1_v_mean_deg']:.1f} +-{r['w1_v_rms_deg']:.2f} | {w('h')} | {w('v')} | {np.array(m['z_throat_real'])[k].min():.2f} |")
keys = json.loads((run / "keys.json").read_text())
print("best knobs:", {k: round(v, 2) for k, v in sorted(zip(keys, best["x"]))})
print("probes F-host:", {r["kind"][6:]: round(r["F"] - host["F"], 2) for r in ok if r["kind"].startswith("probe")})
b = host["F"]
for r in ok:
    if r["kind"].startswith("probe"): b = min(b, r["F"])
    if r["kind"] == "step":
        print(f"  #{r['n']} r={r['radius']:.2f} base {b:.3f} predicted {r['pred']:.3f} solved {r['F']:.3f} {'KEEP' if r['F'] < b else ''}"); b = min(b, r["F"])
if a.png:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for x, p, band, name in ((ax[0], "h", (75, 85), "Horizontal"), (ax[1], "v", (45, 55), "Vertical")):
        x.axhspan(*band, color="0.9")
        for r, c, l in ((host, "0.45", "host"), (best, "tab:blue", "best")):
            m = M(r); x.semilogx(m["freqs_hz"], np.array(m[f"bw_{p}_deg"], float), "o-", ms=3, color=c, label=l)
        x.set(title=f"{name} beam width, degrees", xlim=(800, 13000), ylim=(20, 120), xlabel="Hz"); x.set_xticks([1000, 2000, 4000, 8000, 12700], ["1k", "2k", "4k", "8k", "12.7k"]); x.minorticks_off(); x.grid(alpha=.3); x.legend()
    fig.tight_layout(); fig.savefig(a.png, dpi=130)
