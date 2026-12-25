"""Horn resonance in the stored solves: how far throat loads swing, and whether the scores notice. Read only, no solve.

    .venv/Scripts/python.exe tools/analysis/throat_swing_report.py [--root .] [--only census score grid driver replay]

`load swing` is `hornlab_search.metrics.throat_swing`: the largest fall of 10 log10 Re(z) after a peak, 700 Hz-8 kHz.
Every section prints what it could not read. The driver section uses the repo's INFERRED 1.4-inch driver bracket, not a
measured driver. Written for docs/research/THROAT_RESONANCE_2026-12-24.md.
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts")]

from hornlab_search.explorer.query import home_hold, load_snapshot  # noqa: E402
from hornlab_search.metrics.loading import ripple_flags  # noqa: E402
from hornlab_search.metrics.throat_swing import swing_rows  # noqa: E402

BINS = ((0, .5), (.5, 1), (1, 2), (2, 3), (3, 4), (4, 6), (6, 9), (9, 20))
SMALL_SCALE = 12.7 / 18                          # `_x18` fitness ids: the horn was solved 18/12.7 times too large


def share(x):
    return f"{100 * np.mean(x):.0f}%"


def rank_corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(spearmanr(a, b)[0]) if np.ptp(a) > 0 and np.ptp(b) > 0 else float("nan")


def normal_grid(snap):
    """The usual 18 search frequencies, 250 Hz-8 kHz."""
    return {g: np.asarray(a["freqs"], float) for g, a in snap.grids.items()
            if len(a["freqs"]) == 18 and a["freqs"][-1] > 7900 and a["freqs"][0] < 300}


def census(snap, root):
    sw = snap._cols["load_swing_db"]
    v = sw[np.isfinite(sw)]
    print(f"{v.size:,} of {len(sw):,} solves can be read; the others have no throat load here over 700 Hz-8 kHz")
    print("load swing, dB, at 5/25/50/75/95/99% of them:", *np.round(np.percentile(v, [5, 25, 50, 75, 95, 99]), 2))
    print("at least 1, 2, 3, 6 dB:", *(f"{100 * np.mean(v >= x):.1f}%" for x in (1, 2, 3, 6)))
    peak = np.full(len(sw), np.nan)
    for g in snap.grids.values():
        r = swing_rows(g["freqs"], g["re_z"]) if "re_z" in g else None
        if r is not None:
            peak[g["rows"].astype(int)] = r[1]
    print("of those with 3 dB or more, falling from the 700 Hz edge:", share(peak[sw >= 3] == 700))


def searches(snap):
    """(score version, horns, their scores) of every search with 40 or more readable horns. Horns are compared only inside
    one search: a score means nothing across briefs or versions."""
    sw, version = snap._cols["load_swing_db"], {t["tier_root"]: t.get("objective_version") for t in snap.tiers}
    runs = collections.defaultdict(list)
    for i, o in enumerate(snap.obs):
        if o["tier"] == "screen" and not o["dup_of"] and o["native_j"] is not None and np.isfinite(o["native_j"]) and np.isfinite(sw[i]):
            runs[o["run"]].append(i)
    return [(version.get(run), np.array(ix), np.array([snap.obs[i]["native_j"] for i in ix])) for run, ix in runs.items() if len(ix) >= 40]


def score(snap, root):
    sw, fit = snap._cols["load_swing_db"], snap._cols["home_fit_deg"]
    by, kind = collections.defaultdict(list), collections.defaultdict(list)
    for ver, ix, j in searches(snap):
        best = ix[int(np.argmin(j))]
        by[ver].append((rank_corr(j, sw[ix]), np.median(sw[ix]) < sw[best], sw[best]))
        kind[(ver, snap.obs[best]["family"])].append(sw[best])
    print("one row per score version, searches of 40 or more readable horns (plus: a worse score goes with more swing)")
    for ver, rows in sorted(by.items(), key=lambda t: -len(t[1])):
        if len(rows) < 5:
            continue
        a = np.array(rows, float)
        print(f"  v{ver}: {len(a)} searches | median rank correlation {np.nanmedian(a[:, 0]):+.2f} | best score swings more than its search's "
              f"typical horn in {share(a[:, 1])} | best score: median {np.median(a[:, 2]):.1f} dB, 3 dB or more in {share(a[:, 2] >= 3)}")
    for (ver, family), s in sorted(kind.items(), key=lambda t: -len(t[1])):
        if len(s) >= 5:
            print(f"    v{ver} {family}: {len(s)} winners, median {np.median(s):.1f} dB, 3 dB or more in {share(np.array(s) >= 3)}, most {max(s):.1f}")
    ok = np.isfinite(fit) & np.isfinite(sw)
    top = np.flatnonzero(ok)[np.argsort(fit[ok])[:200]]
    print(f"against the home two-way fit (constant angle): rank correlation {rank_corr(fit[ok], sw[ok]):+.2f} over {ok.sum():,} horns; "
          f"best 200: {np.sum(sw[top] < 1)} under 1 dB, {np.sum((sw[top] >= 1) & (sw[top] < 3))} at 1-3, {np.sum(sw[top] >= 3)} at 3 or more")
    steady = ok & (snap._cols["h_wobble_deg"] <= 5) & (snap._cols["v_wobble_deg"] <= 5)
    print(f"both planes within 5 degrees of wobble: {steady.sum():,} horns, swing at 50/75/95%",
          *np.round(np.percentile(sw[steady], [50, 75, 95]), 1), "dB, 3 dB or more in", share(sw[steady] >= 3))


def grid(snap, root):
    """A fine sweep against the straight line through the normal grid's points: what can sit between them."""
    std = next(iter(normal_grid(snap).values()))

    def widest(keys_of, quantities, lo, hi, added=()):
        seen, rows = set(), []
        for key in keys_of:
            if key.split("/")[-1] in seen:
                continue
            seen.add(key.split("/")[-1])
            m = json.loads((root / key / "metrics.json").read_text())
            f = np.asarray(m["freqs_hz"], float)
            g = np.unique([*std, *(f[int(np.argmin(np.abs(np.log(f / x))))] for x in added)])       # added: its nearest swept point
            g = g[(g >= f[0] - 1) & (g <= min(hi, f[-1]) + 1)]
            band = (f >= max(lo, g[0])) & (f <= g[-1])
            row = []
            for q in quantities:
                y = np.asarray(m[q], float)
                y = 10 * np.log10(np.maximum(y, 1e-3)) if q == "z_throat_real" else y
                miss = np.abs(y - np.interp(np.log(f), np.log(g), np.interp(np.log(g), np.log(f), y)))[band]
                row += [np.nanmax(miss), f[band][int(np.nanargmax(miss))]]
            rows.append(row)
        return np.array(rows)

    keys = collections.defaultdict(list)
    for o in snap.obs:
        keys[o["grid"]].append(o["key"])
    freqs = {g: a["freqs"] for g, a in snap.grids.items()}
    full = [k for g, f in freqs.items() if len(f) >= 45 for k in sorted(keys[g])]
    names = (("z_throat_real", "throat load, dB"), ("on_axis_db", "on axis, dB"), ("bw_h_deg", "H width, deg"), ("bw_v_deg", "V width, deg"))
    a = widest(full, [n for n, _ in names], 700, 8000)
    print(f"largest miss of the 18-point grid between its points, 700 Hz-8 kHz, on {len(a)} horns with a fine full sweep")
    for j, (_, label) in enumerate(names):
        i = int(np.argmax(a[:, 2 * j]))
        print(f"  {label}: median {np.median(a[:, 2 * j]):.2f}, most {a[i, 2 * j]:.2f} at {a[i, 2 * j + 1]:.0f} Hz")
    fine = [len(g["rows"]) for g in snap.grids.values() if ripple_flags(g["freqs"], np.ones(len(g["freqs"])))["testable_hz"]]
    high = [k for g, f in freqs.items() if len(f) in (23, 25) and f[0] >= 3900 for k in sorted(keys[g])]
    b = widest(high, ["bw_h_deg", "bw_v_deg"], 4000, 8000)
    wide = np.maximum(a[:, 4], a[:, 6]) > 5
    at = np.where(a[:, 4] >= a[:, 6], a[:, 5], a[:, 7])[wide]
    print(f"  either plane over 5 deg on {share(wide)}: {wide.sum()} horns, the widest miss at 1.5-3 kHz on {np.sum((at >= 1500) & (at < 3000))}, "
          f"above 5 kHz on {np.sum(at >= 5000)}, elsewhere on {np.sum((at < 1500) | ((at >= 3000) & (at < 5000)))}")
    print(f"4-8 kHz, {len(b)} horns the owner had swept at 1/12 octave (chosen horns, not a random sample)")
    for label, j in (("H", 0), ("V", 2)):
        x = b[:, j]
        print(f"  {label} width: over 5 deg on {share(x > 5)}, over 10 deg on {share(x > 10)}, most {x.max():.1f}; the ones over 5 deg sit at",
              *sorted({int(v) for v in b[x > 5, j + 1]}), "Hz")
    for added in ((7053,), (2000,), (2000, 7053)):
        out = [(keys_, lo, widest(keys_, ["bw_h_deg", "bw_v_deg"], lo, 8000, added)) for keys_, lo in ((high, 4000), (full, 700))]
        print(f"with {' and '.join(map(str, added))} Hz solved as well:", "; ".join(
            f"from {lo} Hz a miss over 5 deg on {share(np.maximum(w[:, 0], w[:, 2]) > 5)}, most {max(w[:, 0].max(), w[:, 2].max()):.1f}" for _, lo, w in out))
    print(f"solves whose points sit close enough for the design check 'ripple in throat loading': {sum(fine):,} of {sum(len(g['rows']) for g in snap.grids.values()):,}")


def _fall(f, db):
    """Largest fall after a peak at the solved points only, 700 Hz-8.1 kHz: the driver comparison uses one rule for all."""
    p = db[(f >= 700) & (f <= 8100)]
    return float(np.max(np.maximum.accumulate(p) - p))


def driver(snap, root):
    import load_match

    from hornlab_search.driver.compression import CompressionDriver, drive, throat_area_m2
    from hornlab_search.solve.cache import load_response
    from tools.analysis.xo_loading_report import bracket_drivers
    drivers = [CompressionDriver.from_dict(p) for p in bracket_drivers()]
    sw, usual, rng = snap._cols["load_swing_db"], normal_grid(snap), np.random.default_rng(1)
    ix = np.array([i for i, o in enumerate(snap.obs) if o["grid"] in usual and np.isfinite(sw[i]) and (root / o["key"] / "response.npz").exists()])
    pick = np.concatenate([rng.choice(c, min(30, len(c)), replace=False) for lo, hi in BINS if len(c := ix[(sw[ix] >= lo) & (sw[ix] < hi)])])
    rows = []
    for i in pick:
        r = load_response(root / snap.obs[i]["key"] / "response.npz")
        if not np.isfinite(throat_area_m2(r)):
            continue
        f, z = np.asarray(r.freqs_hz, float), np.asarray(r.z_throat)
        matched = dataclasses.replace(r, z_throat=np.ones_like(z))
        out = [_fall(f, 10 * np.log10(drive(d, r)["acoustic_power_w"] / drive(d, matched)["acoustic_power_w"])) for d in drivers]
        cost, status = load_match.cost(f, z)
        rows.append((_fall(f, 10 * np.log10(np.maximum(z.real, 1e-4))), np.median(out), min(out), max(out), cost if status == "ok" else np.nan))
    a = np.array(rows)
    print(f"{len(a)} horns times {len(drivers)} INFERRED 1.4-inch drivers: how much of the load's fall is left in the acoustic output")
    for lo, hi in BINS:
        m = (a[:, 0] >= lo) & (a[:, 0] < hi)
        if m.sum() >= 3:
            print(f"  load {np.median(a[m, 0]):.1f} dB -> output {np.median(a[m, 1]):.1f} dB (drivers range {np.median(a[m, 2]):.1f} to {np.median(a[m, 3]):.1f}), {m.sum()} horns")
    print(f"  rank correlation, load against output: {rank_corr(a[:, 0], a[:, 1]):.2f}")
    ok, plain = np.isfinite(a[:, 4]), []
    for i in rng.choice(ix, min(700, len(ix)), replace=False):
        r = load_response(root / snap.obs[i]["key"] / "response.npz")
        cost, status = load_match.cost(r.freqs_hz, r.z_throat)
        plain += [(cost, sw[i])] if status == "ok" else []
    plain = np.array(plain)
    print(f"the owner's experimental loading cost L (load_match.py) against the swing: rank correlation {rank_corr(a[ok, 4], a[ok, 0]):+.2f} on these horns, "
          f"{rank_corr(plain[:, 0], plain[:, 1]):+.2f} on {len(plain)} drawn at random; "
          f"it charges a resistance of 0.5 and of 2 the same ({load_match.mismatch(.5):.3f}, {load_match.mismatch(2.):.3f})")


def replay(snap, root, since="20261214", free_db=1.5, weights=(0, .25, .5, 1.)):
    """What a soft tie-breaker would have picked: own score + w * max(0, swing - free_db). Nothing is re-solved."""
    import yaml
    sw_all, hw, vw = (snap._cols[k] for k in ("load_swing_db", "h_wobble_deg", "v_wobble_deg"))
    home = [(ix, j) for ver, ix, j in searches(snap) if str(ver) in ("7", "10", "11")]
    print(f"score + w x max(0, swing - {free_db} dB) over the {len(home)} searches scored by v7, v10 or v11")
    for w in weights[1:]:
        rows = []
        for ix, j in home:
            a, b = int(np.argmin(j)), int(np.argmin(j + w * np.maximum(0, sw_all[ix] - free_db)))
            rows.append((a != b, sw_all[ix[a]], sw_all[ix[b]], (j[b] - j[a]) / max(j[a], 1e-9), hw[ix[b]] - hw[ix[a]], vw[ix[b]] - vw[ix[a]]))
        r = np.array(rows, float)
        c, bad = r[r[:, 0] == 1], r[r[:, 1] >= 3]
        print(f"  w={w}: another horn picked in {len(c)}; there the swing goes {np.median(c[:, 1]):.1f} -> {np.median(c[:, 2]):.1f} dB, the score gets {100 * np.median(c[:, 3]):.1f}% worse, "
              f"wobble changes H {np.nanmedian(c[:, 4]):+.1f}, V {np.nanmedian(c[:, 5]):+.1f} deg (medians)")
        print(f"         the {len(bad)} searches whose best score swings 3 dB or more: {np.median(bad[:, 1]):.1f} -> {np.median(bad[:, 2]):.1f} dB for a {100 * np.median(bad[:, 3]):.1f}% worse score")
    print(f"each search since {since}, with its own fitness")
    for run in sorted(p for p in (root / "runs").iterdir() if p.name[:8] >= since and "-screen-" in p.name):
        rows = []
        cfg = yaml.safe_load((run / "config.yaml").read_text(encoding="utf-8")) if (run / "config.yaml").exists() else {}
        fitness = str((cfg.get("search") or {}).get("fitness") or "")
        for p in sorted((run / "designs").glob("*/metrics.json")):
            m, st = json.loads(p.read_text()), json.loads((p.parent / "status.json").read_text()) if (p.parent / "status.json").exists() else {}
            if not st.get("ok") or st.get("objective") is None or not m.get("z_throat_real"):
                continue
            f = np.asarray(m["freqs_hz"], float) / (SMALL_SCALE if fitness.endswith("_x18") else 1)
            s = swing_rows(f, np.asarray(m["z_throat_real"], float)[None])
            if s is not None and np.isfinite(s[0][0]):
                rows.append((st["objective"], s[0][0], p.parent.name, home_hold(f.tolist(), m["bw_h_deg"], m["bw_v_deg"])))
        if len(rows) < 20:
            continue
        j, sw = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
        first = int(np.argmin(j))
        print(f"{cfg.get('name') or run.name} ({fitness or 'brief score'}): {len(rows)} horns, typical swing {np.median(sw):.1f} dB, score/swing correlation {rank_corr(j, sw):+.2f}")
        last = None
        for w in weights:
            i = int(np.argmin(j + w * np.maximum(0, sw - free_db)))
            if i != last:
                h = rows[i][3]
                angle = f"H {h['h_deg']:.0f} +-{h['h_wobble']:.1f}, V {h['v_deg']:.0f} +-{h['v_wobble']:.1f}" if "h_deg" in h else h["reason"]
                print(f"    from w={w}: {rows[i][2]} score +{j[i] - j[first]:.2f}, swing {sw[i]:.1f} dB, {angle}")
            last = i


SECTIONS = {"census": census, "score": score, "grid": grid, "driver": driver, "replay": replay}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--only", nargs="*", choices=list(SECTIONS), default=list(SECTIONS))
    args = ap.parse_args(argv)
    snap = load_snapshot(args.root)
    print("archive snapshot", snap.generation)
    for name in args.only:
        print(f"\n== {name}")
        SECTIONS[name](snap, args.root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
