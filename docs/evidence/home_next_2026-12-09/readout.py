"""Read-only campaign analysis. Report screens, verify, and installed fields separately."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "reseed_2026-12-08"))
import follow_on as base

NIGHT = ROOT / "runs/nights/home_next_2026-12-09"
STUDY = ROOT / "system_runs/home_next_2026-12-09_epw8/cases"
SOURCES = {
    "A": "20261209T200205Z-screen-43e8c1",
    "B": "20261209T204746Z-screen-fad467",
    "meridian A": "20261209T214122Z-screen-85fc28",
    "meridian B": "20261209T215726Z-screen-365927",
    "2 inch rollback": "20261209T221230Z-screen-042322",
    "beak": "20261209T224138Z-screen-b9bc90",
    "native": "20261209T224740Z-screen-e3f217",
    "finish": "20261209T230747Z-screen-cc188d",
}


def eligible(m):
    return m["angle_miss"] == 0 and all(
        v <= cap for v, cap in zip(m["size_mm"], (500, 390, 300), strict=True)
    )


def order(m):
    return (not eligible(m), m["size_mm"][0] > 500, m["angle_miss"],
            m["worst_rms_deg"], np.hypot(m["h_rms_deg"], m["v_rms_deg"]), m["design"])


def measures(run):
    # Ignore an unterminated write at the active snapshot boundary.
    with (run / "search.ndjson").open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.endswith("\n") or not line.strip():
                continue
            row = json.loads(line)
            if row.get("ok") and (m := base.measure(row)):
                yield row, m


def trace(name, run):
    rows = list(measures(run))
    if name.startswith("pair_x_"):
        for _, m in rows:
            m["angle_miss"] = max(0,abs(m["h_deg"]-75)-5) + max(0,abs(m["v_deg"]-55)-5)
    if not rows:
        return f"| {name} | no measurable rows |"
    raw, m = min(rows, key=lambda pair: order(pair[1]))
    def progress(chunk):
        return min((r["worst_rms_deg"] for _, r in chunk if eligible(r)), default=None)
    trend = " → ".join("—" if x is None else f"{x:.2f}" for x in
                       [progress(rows[:20]), progress(rows[:len(rows)//2]), progress(rows)])
    dims = " × ".join(f"{v:.1f}" for v in m["size_mm"])
    planes = [f"{m[p+'_deg']:.2f} ± {m[p+'_rms_deg']:.2f}" for p in "hv"]
    f = np.asarray(raw["metrics"]["freqs_hz"])
    values = []
    for freq, plane in [(900,"v"),(8000,"h")]:
        ix = np.flatnonzero(np.isclose(f,freq))
        values.append(f"{raw['metrics']['bw_'+plane+'_deg'][ix[0]]:.1f}" if len(ix) else "—")
    resistance = raw["terms"].get("rez_min_from_fx")
    load = "—" if resistance is None else f"{resistance:.3f}"
    return (f"| {name} | {len(rows)} | {trend} | {m['design']} | {dims} | {planes[0]} | "
            f"{planes[1]} | {' / '.join(values)} | {load} | "
            f"{'eligible' if eligible(m) else 'diagnostic only'} |")


def crossover(case):
    """Mirror 09_woofer.py ideal acoustic LR4 on each case's own frequency grid."""
    record = json.loads((case / "case.json").read_text())
    if record["status"] != "solved":
        return f"| {case.name} | {record['status']} |"
    with np.load(case / "fields.npz", allow_pickle=False) as z:
        f, a, tags = z["freqs_hz"], z["angles_deg"], list(z["channel_tags"])
        pressure = z["pressure"].astype(complex)
    zero = np.flatnonzero(a == 0).item()
    horn, cone = [pressure[:, tags.index(t)] for t in (2, 3)]
    if any(not np.isfinite(p).all() or np.any(abs(p[:,1,zero]) == 0) for p in (horn, cone)):
        raise ValueError("undefined phase or level")
    horn = horn / horn[:,1,zero,None,None]
    cone = cone / cone[:,1,zero,None,None]
    def db(x):
        return 20 * np.log10(np.maximum(abs(x), 1e-30))
    gaps = []
    for fc in (800, 900, 1000, 1100):
        k = np.argmin(abs(np.log(f/fc)))
        s = 1j*f[k]/fc
        total = (cone[k,1] + s**4*horn[k,1])/(s*s + np.sqrt(2)*s + 1)**2
        level = db(total/total[zero])
        gaps.append(f"{level[abs(a)<=10.1].min():.2f}")
        if fc == 900:
            mask = (f >= fc/np.sqrt(2)*.99) & (f <= fc*np.sqrt(2)*1.01)
            angles = np.min(abs(abs(a[:,None])-np.array([15,30,45,60])),axis=1)<1.3
            delta = (db(horn)-db(cone))[mask][:,:,angles]
            mismatch = np.sqrt(np.mean(delta**2,axis=(0,2)))
            slope = np.polyfit(np.log2(f[mask]), delta[:,1],1)[0]
            rms_slope = np.sqrt(np.mean(slope**2))
            within = np.flatnonzero(abs(a)<=60)
            null = within[level[within].argmin()]
            dip = f"{level[null]:.1f} at {a[null]:+.1f}°"
    space = (record["frame_origin_m"][1]-record["cone_center_m"][1])*1000
    return (f"| {case.name} | {space:.0f} | {' / '.join(gaps)} | "
            f"{mismatch[0]:.2f} / {mismatch[1]:.2f} | {rms_slope:.2f} | {dip} |")


def report(snapshot):
    lines = ["# Home measurements", "",
             "Stored-bin mean ± RMS in degrees. First 20, halfway and final best worst-plane RMS require both mean windows and the 500 × 390 × 300 mm box. A dash means none qualified. For short runs the first column uses all available rows. Diagnostic picks minimize width failure then angle miss. The last columns show V at 900 Hz, H at 8 kHz and normalized loaded-band minimum resistance.", "",
             "| Arm | Rows | RMS trend | Design | W × H × D mm | H | V | V900 / H8k | Min Re z | Status |",
             "|---|---:|---|---|---|---|---|---|---|---|"]
    failures = []
    loading = []
    if snapshot:
        for name, run in SOURCES.items():
            lines.append(trace(name, ROOT/"runs"/run))
        for name in ("fav008","crowe_x"):
            lines.append(trace(name+" verify", base.bench.OUT/name/"verify"))
        cases = sorted((ROOT/"system_runs/two_way_library/cases").glob("FAV-*__*in"))
    else:
        import yaml
        expected = yaml.safe_load((HERE/"night.yaml").read_text())["jobs"]
        jobs = {j["id"]: j for j in base.ndjson(NIGHT/"summary.jsonl")}
        for job in expected:
            key = job["id"]
            if key == "readout":
                continue
            row = jobs.get(key,{})
            if row.get("status") != "ok":
                failures.append(f"{key} {row.get('status','missing')}")
            try:
                if row.get("run_dir"):
                    run = Path(row["run_dir"])
                    lines.append(trace(key,run))
                    if key.startswith("pair_"):
                        raw, m = next(measures(run))
                        metrics = raw["metrics"]
                        f = np.asarray(metrics["freqs_hz"])
                        z = np.asarray(metrics["z_throat_real"],float)
                        ix = [np.flatnonzero(f == hz).item() for hz in range(800,1101,25)]
                        band = z[ix]
                        if not np.isfinite(band).all():
                            raise ValueError("incomplete resistance")
                        loading.append(f"| {key} | {band[4]:.3f} | {min(band):.3f} | {max(band):.3f} | "
                                       f"{raw['terms'].get('lfp50_hz')} | {m['worst_rms_deg']:.2f} |")
                elif key.startswith(("cma_", "pair_")):
                    failures.append(key+" lacks a run directory")
            except Exception as e:
                failures.append(f"{key} {e}")
        for path in sorted((NIGHT/"refine").glob("*/turbo.json")):
            bo = json.loads(path.read_text())
            if bo.get("run"):
                lines.append(trace("TuRBO "+bo["arm"],Path(bo["run"])))
            else:
                failures.append(str(bo))
        for folder in sorted((NIGHT/"refine").glob("*/verify/*")):
            if (folder/"search.ndjson").exists():
                lines.append(trace("verify "+folder.parent.parent.name,folder))
        cases = [STUDY/f"HOME-{a}__{b}in" for a in "ABX" for b in (10,12)]
    if loading:
        lines.extend(["", "## Loading comparisons", "",
                      "X uses 75 × 55°, A and B use 80 × 50°. Each plane has ±5° freedom for its mean. Compare each family with its own control. The 50.8 mm exit is a separate source.",
                      "", "| Case | Re z 900 | Min 800–1100 | Max 800–1100 | LFP50 Hz | Worst RMS ° |",
                      "|---|---:|---:|---:|---:|---:|", *loading])
    lines.extend(["", "## Installed system simulations", "",
                  "Ideal phase-aligned acoustic LR4. Worst vertical level within ±10° at nearest bin to 800 / 900 / 1000 / 1100 Hz. Level and slope mismatch over the octave centered at 900 Hz. Deepest vertical dip within ±60° near 900 Hz. Unit-normalized complex fields, port omitted.", "",
                  "| Case | Spacing mm | Levels dB | H / V mismatch dB | V slope mismatch dB/oct | Dip dB |",
                  "|---|---:|---|---|---|---|"])
    for case in cases:
        try:
            lines.append(crossover(case))
        except Exception as e:
            failures.append(f"{case.name} {e}")
    lines.extend(["","## Exceptions",""] + (["- "+x for x in failures] or ["None recorded."]))
    path = HERE/"SNAPSHOT.md" if snapshot else NIGHT/"RESULTS.md"
    tmp = path.with_suffix(".tmp")
    tmp.write_text("\n".join(lines)+"\n",encoding="utf-8")
    tmp.replace(path)
    print(path, failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", action="store_true")
    report(parser.parse_args().snapshot)
