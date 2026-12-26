"""R3: does the air in the box, the port and the real woofer change which December speaker wins? Report only, no scoring change.

    solve   box_air_ranking.py solve ARM NAME [NAME ...]  Boundary Lab solves each speaker with box air at HornFab's own 28 frequencies and points
    score   box_air_ranking.py score ARM                  the December scoring code on both sound fields, crossover as solved and solved again

ARM is ``bare`` (an empty box, as Boundary Lab's plugin draws it) or ``damped`` (its air with a bulk loss factor of 0.2, a stand-in for lining).

Only the two sound fields are swapped, the horn's and the woofer's. Every rule, weight and penalty is wrap_speakers.py's own.
Needs three hours of card time at most: ``solve`` refuses to start another speaker once the time used passes that.
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT), str(ROOT / "integrations" / "boundary_lab"), str(ROOT / "docs/evidence/reference_speaker_2026-12-14/scripts")]
RUNS = ROOT / "runs"
BASE = RUNS / ".boundary_lab" / "r3"
ARMS = {"bare": 0.0, "damped": 0.2}
ARM = sys.argv[2] if len(sys.argv) > 2 else "bare"
OUT = BASE / ARM
CAP_S = 3 * 3600.0
SPLIT = r"""
import json, sys
from pathlib import Path
import numpy as np
run = Path(sys.argv[1]); man = json.loads((run / "manifest.json").read_text(encoding="utf-8")); out = {"f": [], "p": []}
for r in man["results"]:
    md = json.loads((run / r["metadata_file"]).read_text(encoding="utf-8")); z = np.load(run / r["arrays_file"]); out["f"].append(float(md["freq_hz"]))
    q = [x for x in md["quantities"] if "hornfab" in (x["id"] + str(x.get("target_id")))]
    if len(q) != 1: raise SystemExit("probe quantities: " + str([(x["id"], x.get("target_id")) for x in md["quantities"]]))
    out["p"].append(z[q[0]["key"]])
np.savez(sys.argv[2], f=out["f"], p=np.array(out["p"])); print("ANSWER " + json.dumps(man["excitation_port_ids"]))
"""


def card_free(limit_mb=900, minutes=60):
    """A whole speaker needs nearly all of the 8 GB. Wait, without touching it, while another program holds a part of the card."""
    end, told = time.time() + 60 * minutes, False
    while time.time() < end:
        mb = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
        if mb < limit_mb:
            return True
        if not told:
            print(f"waiting: another program holds {mb} MB of the card", flush=True)
            told = True
        time.sleep(5)
    return False


def used():
    return sum(float(p.read_text()) for p in BASE.glob("*/*/seconds.txt"))


def solve(names):
    from hornlab_search.search.gpulock import gpu_lock
    from hornlab_search.system.boundarylab import link, speaker
    installed = link._read(link.folder(RUNS) / "install.json")
    with gpu_lock("r3 box air", RUNS, "refuse"):
        for name in names:
            if used() > CAP_S:
                print("Three hours of card time are used. Stopping.")
                return
            d = OUT / name
            if (d / "fields.npz").is_file():
                print(name, "already solved")
                continue
            sp = speaker.find(ROOT, name)
            about = speaker.project(ROOT, RUNS, name, damping=ARMS[ARM], out=d / "speaker.blab.json", installed=installed)
            with np.load(sp.case_dir / "fields.npz") as z:
                a, dirs = np.radians(z["angles_deg"]), z["balloon_dirs"]
            points = np.vstack([np.c_[np.sin(a), 0 * a, np.cos(a)], np.c_[0 * a, np.sin(a), np.cos(a)], dirs]) * float(sp.case["distance_m"])
            (d / "request.json").write_text(json.dumps({"schema_version": 1, "frequencies_hz": [float(f) for f in sp.freqs], "include_project_observations": False,
                                                        "probes": [{"id": "hornfab", "points_m": points.tolist()}]}), encoding="utf-8")
            if not card_free():
                print(name, "not solved: the card stayed busy", flush=True)
                continue
            t0 = time.time()
            done = subprocess.run([installed["command"][0], "-m", "blab.cli", "project", "solve", about["project"], "--request", str(d / "request.json"), "--backend",
                                   "beat_cuda", "--output", str(d / "run"), "--events", "ndjson"], cwd=installed["cwd"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            (d / "solve.log").write_text(done.stdout[-20000:] + "\n--- stderr\n" + done.stderr[-8000:], encoding="utf-8")
            (d / "seconds.txt").write_text(f"{time.time() - t0:.1f}")
            if done.returncode:
                print(name, "FAILED", (done.stderr or done.stdout).strip()[-300:], flush=True)
                continue
            got = subprocess.run([installed["command"][0], "-c", SPLIT, str(d / "run"), str(d / "raw.npz")], cwd=installed["cwd"], capture_output=True, text=True)
            line = next((x for x in got.stdout.splitlines() if x.startswith("ANSWER ")), None)
            if line is None:
                raise SystemExit(got.stderr[-500:] or got.stdout[-500:])
            _case(sp, d, json.loads(line[7:]))
            print(f"{name}: {len(sp.freqs)} frequencies in {float((d / 'seconds.txt').read_text()):.0f} s, {used() / 60:.0f} minutes used", flush=True)


def _case(sp, d, ports):
    """HornFab's own case folder with the two sound fields from Boundary Lab: the horn per 1 m/s2, the woofer per volt."""
    with np.load(sp.case_dir / "fields.npz", allow_pickle=False) as z:
        kept = {k: z[k] for k in z.files}
    with np.load(d / "raw.npz") as z:
        order = np.argsort(z["f"])
        f, p = z["f"][order], np.conj(z["p"][order])
    assert np.allclose(f, kept["freqs_hz"], rtol=1e-5)
    horn = next(i for i, x in enumerate(ports) if x.startswith("hornfabhorn"))
    n, tags, new = kept["angles_deg"].size, [int(t) for t in kept["channel_tags"]], (p[:, horn] / (-2j * np.pi * f[:, None]), p[:, 1 - horn])
    for tag, q in zip((2, 3), new):
        i = tags.index(tag)
        kept["pressure"][:, i, 0], kept["pressure"][:, i, 1], kept["balloon_pressure"][:, i] = q[:, :n], q[:, n:2 * n], q[:, 2 * n:]
    (d / "case").mkdir(exist_ok=True)
    np.savez_compressed(d / "case" / "fields.npz", **kept)
    (d / "case" / "case.json").write_text((sp.case_dir / "case.json").read_text(encoding="utf-8"), encoding="utf-8")
    np.savez_compressed(d / "fields.npz", f=f, done=True)


def _job(a):
    """One speaker, one sound field, one crossover frequency: as solved in December, then solved again with the same slopes."""
    name, case, stand, target, b, again = a
    import final220 as F
    from speaker_loop_score import load
    sh, sw, _pol = b["slopes"].split("/")
    try:
        c = load(case, stand)
        p = F.solve_g(c, float(target), (sh, sw, b["pol"]), 10., 3) if again else dict(fh=b["fh"], fw=b["fw"], sh=sh, sw=sw, pol=b["pol"], fref=float(target),
                                                                                       delay=b["delay"], gain=b["gain"])
        return a[:2] + (again,), F.row(c, p) | dict(fx_target=float(target), slopes=b["slopes"])
    except Exception as e:  # noqa: BLE001 - counted as December's loop counted it
        return a[:2] + (again,), dict(error=repr(e)[:200], fx_target=float(target))


def score():
    import speaker_loop as SL
    evals = {e["id"]: e for e in map(json.loads, open(RUNS / "wrap_speakers_2026-12-17" / "evals.ndjson", encoding="utf-8")) if e.get("J")}
    names = sorted(p.parent.name for p in OUT.glob("*/fields.npz"))
    jobs = [(n, case, evals[n]["standalone"], t, b, again) for n in names for case in (evals[n]["case"], str(OUT / n / "case")) for again in (False, True)
            for t, b in evals[n]["best"].items()]
    rows = {}
    with ProcessPoolExecutor(8) as ex:
        for key, r in ex.map(_job, jobs):
            rows.setdefault(key, []).append(r)
    out = []
    for n in names:
        line = {"name": n, "stored": evals[n]["J"], "woofer": evals[n]["woofer"]}
        for case, air in ((evals[n]["case"], "off"), (str(OUT / n / "case"), "on")):
            for again in (False, True):
                got = SL.total(evals[n], rows[(n, case, again)])
                raw = {r["fx_target"]: r for r in rows[(n, case, again)] if "error" not in r}
                # December counts 5 where a rule is broken. The raw loss still tells one speaker from another there.
                # A crossover that was never solved, or can't be, still counts 5 (wrap042 has two of the three).
                uncapped = sum(w * (raw[t]["L_mean"] if t in raw else 5.0) for w, t in ((.4, 850.), (.4, 900.), (.2, 1000.))) + got["pen"]
                line[f"{air}_{'again' if again else 'as_solved'}"] = {k: got[k] for k in ("J", "L833", "L882", "L980")} | {"raw": uncapped, "rows": [
                    {k: r.get(k) for k in ("fx_target", "fx", "L_mean", "loss_w", "sym_tol", "delay", "gain", "error")} for r in rows[(n, case, again)]]}
        out.append(line)
    (OUT / "scores.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    order = lambda k: {r["name"]: i + 1 for i, r in enumerate(sorted(out, key=lambda r: r[k]["raw"]))}  # noqa: E731
    cols = ("off_as_solved", "off_again", "on_as_solved", "on_again")
    ranks = {k: order(k) for k in cols}
    from scipy.stats import spearmanr
    print("December's score, then the same without its cap of 5, then the place by the second\nspeaker  stored | " + " | ".join(f"{k:>17s}" for k in cols))
    for r in sorted(out, key=lambda r: r["stored"]):
        print(f"{r['name']:8s} {r['stored']:5.2f}  | " + " | ".join(f"{r[k]['J']:5.2f} {r[k]['raw']:5.2f} (#{ranks[k][r['name']]:2d})" for k in cols))
    for k in cols[1:]:
        print(f"order against 'off_as_solved': {k} rank correlation {spearmanr([r['off_as_solved']['raw'] for r in out], [r[k]['raw'] for r in out])[0]:.2f}")
    print(f"card time {used() / 60:.0f} minutes")


if __name__ == "__main__":
    score() if sys.argv[1] == "score" else solve(sys.argv[3:])
