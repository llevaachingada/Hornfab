"""Whole speakers, tested: one HornFab speaker goes to Boundary Lab with its crossover, and the summed response is compared.

    .venv\\Scripts\\python.exe integrations\\boundary_lab\\speaker_gate.py wrap051 [more names] [--air on|off|both]

Twice per speaker. **Box air off** builds it HornFab's way, two ideal pistons and a shut port, so the two must agree within 0.2 dB.
**Box air on** has the real woofer, the port and the air in the box, so what differs then is physics.
Boundary Lab's own command line does the solving and its own channel code does the summing. Exit 0: every speaker passed.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from hornlab_search.gui.data_installed_directivity import _ORDER  # noqa: E402
from hornlab_search.meh import dsp as meh_dsp  # noqa: E402
from hornlab_search.search.gpulock import GpuBusyError, gpu_lock  # noqa: E402
from hornlab_search.system.boundarylab import link, speaker  # noqa: E402

LINE_DB = 0.2                      # the pass line of WP3. Never widen it here.
#: Run by Boundary Lab's Python: its own channel code on its own result. Prints one JSON line.
SUM = r"""
import json, sys
from pathlib import Path
import numpy as np
from blab.channel_synthesis import channel_configs_from_payload, channel_drive, channel_voltage_gain
run, project = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
man = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
dom = np.load(run / "domains.npz"); names = json.loads((run / "domains.json").read_text(encoding="utf-8"))
channels = {c.name: c for c in channel_configs_from_payload(project["channel_config_by_name"])}
route = project["component_channel_by_id"]; port = {p["id"]: p for p in project["physical_system"]["excitation_ports"]}
out = {"f": [], "ports": man["excitation_port_ids"], "p": {"horizontal": [], "vertical": []}, "drive": []}
for r in man["results"]:
    md = json.loads((run / r["metadata_file"]).read_text(encoding="utf-8")); z = np.load(run / r["arrays_file"]); f = float(md["freq_hz"])
    out["f"].append(f)
    for q in md["quantities"]:
        for k in out["p"]:
            if q["id"] == f"acoustic:pressure:{k}-polar": out["p"][k].append(z[q["key"]])
    d = []
    for pid in man["excitation_port_ids"]:
        c = channels[route[port[pid]["component_id"]]]
        d.append(channel_drive(c, f) * (channel_voltage_gain(c) if port[pid]["kind"] == "voltage" else 1.0))
    out["drive"].append(d)
np.savez(sys.argv[3], f=out["f"], drive=out["drive"], **{k: np.array(v) for k, v in out["p"].items()})
print("ANSWER " + json.dumps({"ports": out["ports"], "domains": sorted(names if isinstance(names, dict) else [n.get("id") for n in names]), "phasor": man.get("phasor_convention")}))
"""


def db(x):
    return 20 * np.log10(np.abs(x) + 1e-30)


def hornfab_sum(sp, setting, p_horn=None, p_woofer=None):
    """(horn, woofer) branches as HornFab sums them, on fields that may come from elsewhere. Same formula as the Speakers page."""
    s, f = sp.settings[setting], sp.freqs
    h0, w0 = sp.horn if p_horn is None else p_horn, sp.woofer if p_woofer is None else p_woofer
    n = int(np.argmin(abs(f - s["ref_hz"])))
    h = meh_dsp.lr(f, s["horn_hz"], _ORDER[s["horn_slope"]], "hp") * 10 ** (s["horn_gain_db"] / 20) / abs(h0[n])
    w = meh_dsp.lr(f, s["woofer_hz"], _ORDER[s["woofer_slope"]], "lp") * s["polarity"] * np.exp(-2j * np.pi * f * s["delay_ms"] * 1e-3) / abs(w0[n])
    return h0 * h, w0 * w


def solve(about, freqs, folder, installed):
    """Boundary Lab's own command line, on the graphics card. Returns (arrays, port ids, seconds)."""
    folder.mkdir(parents=True, exist_ok=True)
    ask, run = folder / "request.json", folder / "run"
    ask.write_text(json.dumps({"schema_version": 1, "frequencies_hz": [float(f) for f in freqs]}), encoding="utf-8")
    t0 = time.time()
    if not (run / "manifest.json").is_file():
        done = subprocess.run([installed["command"][0], "-m", "blab.cli", "project", "solve", about["project"], "--request", str(ask), "--backend", "beat_cuda",
                               "--output", str(run), "--events", "ndjson"], cwd=installed["cwd"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        (folder / "solve.log").write_text(done.stdout + "\n--- stderr\n" + done.stderr, encoding="utf-8")
        if done.returncode:
            raise RuntimeError(f"Boundary Lab's solve failed: {(done.stderr or done.stdout).strip()[-500:]}")
        (folder / "seconds.txt").write_text(f"{time.time() - t0:.1f}")
    done = subprocess.run([installed["command"][0], "-c", SUM, str(run), about["project"], str(folder / "sum.npz")], cwd=installed["cwd"], capture_output=True, text=True)
    line = next((x for x in done.stdout.splitlines() if x.startswith("ANSWER ")), None)
    if line is None:
        raise RuntimeError(done.stderr[-800:])
    return np.load(folder / "sum.npz"), json.loads(line[7:])["ports"], float((folder / "seconds.txt").read_text())


def compare(sp, about, z, ports):
    """On-axis sum against HornFab's. Without box air both are per 1 m/s, so one factor of iw comes off the whole sum. With it the sum
    stands as Boundary Lab shows it: the woofer is on a voltage and the horn's channel already turns velocity into acceleration."""
    order = np.argsort(z["f"])
    f, mid = z["f"][order], z["horizontal"].shape[-1] // 2
    p, drive, per_velocity = z["horizontal"][order][:, :, mid], z["drive"][order], 2j * np.pi * f
    h, w = hornfab_sum(sp, about["setting"])
    i, j = ports.index(speaker.HORN + "/velocity"), next(k for k, x in enumerate(ports) if x.startswith(speaker.BOX))
    level = lambda x: x - x[(f >= 300) & (f <= 3000)].mean()  # noqa: E731
    air = about["box_air"]
    theirs, ours = level(db((p * drive).sum(1) / (1 if air else per_velocity))), level(db(h + w))
    alone = {"horn": p[:, i] / per_velocity, "woofer": p[:, j] / (1 if air else per_velocity)}
    one = {name: level(db(alone[name])) - level(db(q)) for name, q in (("horn", sp.horn), ("woofer", sp.woofer))}
    return {"f": f.tolist(), "theirs_db": theirs.tolist(), "ours_db": ours.tolist(), "largest_db": float(np.abs(theirs - ours).max()),
            "at_hz": float(f[np.abs(theirs - ours).argmax()]), "horn_alone_db": float(np.abs(one["horn"]).max()), "woofer_alone_db": float(np.abs(one["woofer"]).max()),
            "woofer_gap_db": one["woofer"].tolist(), "rms_db": float(np.sqrt(np.mean((theirs - ours) ** 2)))}


def main() -> int:
    ap = argparse.ArgumentParser(description="Compare whole speakers between HornFab and Boundary Lab.")
    ap.add_argument("names", nargs="+")
    ap.add_argument("--air", choices=("on", "off", "both"), default="both")
    ap.add_argument("--runs", type=Path, default=ROOT / "runs")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    runs = a.runs.resolve()
    installed, ok = link._read(link.folder(runs) / "install.json"), True
    try:
        with gpu_lock("boundary lab speaker gate", runs, "refuse"):
            for name in a.names:
                sp = speaker.find(ROOT, name)
                for air in {"on": (True,), "off": (False,), "both": (False, True)}[a.air]:
                    folder = link.folder(runs) / "speakers" / f"{name}_{'air' if air else 'no_air'}"
                    about = speaker.project(ROOT, runs, name, box_air=air, out=folder / "speaker.blab.json", installed=installed)
                    z, ports, seconds = solve(about, sp.freqs, folder, installed)
                    got = compare(sp, about, z, ports) | {"seconds": seconds, "speaker": name, "setting": about["setting"], "box_air": air}
                    (folder / "compare.json").write_text(json.dumps(got, indent=1), encoding="utf-8")
                    passed = got["largest_db"] <= LINE_DB
                    ok &= passed or air
                    print(f"{'PASS' if passed else 'info' if air else 'FAIL'}  {name} at {about['setting']}, box air {'on ' if air else 'off'}: sum within {got['largest_db']:.3f} dB "
                          f"(worst at {got['at_hz']:.0f} Hz, rms {got['rms_db']:.3f}); horn alone {got['horn_alone_db']:.3f}, woofer alone {got['woofer_alone_db']:.3f}; "
                          f"{seconds:.0f} s", flush=True)
    except GpuBusyError as exc:
        print(exc)
        return 3
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
