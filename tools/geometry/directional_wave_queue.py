r"""Write a GPU night file for a directional-sculpt bank stage (reads FULL SHAs itself; never hand-copy hashes).

Stages
  screen        every `meshed` case of a throat bank (directional_sculpt_throat_bank.py) -> solve_directional_bank screen
  ladder-sweep  every `meshed` rung matching --rung (default __epw10_ts0.75) of a ladder
                (directional_convergence_meshes.py) -> solve_directional_bank ladder-sweep (4-12 kHz, report-only)
  ladder        same rungs -> 18-frequency screen recipe (mesh-convergence check)

Control
  --control-dir/--control-sha name the bank's control (default: the lane control E6_replay) and are forwarded to every
  job; they are omitted from the job line when they are the E6 defaults, so old nights stay byte-identical.
  --baseline writes a parent-baseline night: each job passes `--baseline` (the one allowed way to solve a parent's own
  baseline) and output goes to runs/<bank>_baseline/. The control may then appear as a case; a parent whose mesh was
  already solved is still skipped as a duplicate.

Safety built in:
  * skips refused/built-only cases, cases whose output result.json is already status ok, and any case whose mesh
    SHA256 was ALREADY SOLVED anywhere under runs/directional_*/**/result.json with the same solve mode (a duplicate
    solve is only allowed with --allow-replicate, and is then labelled a numerical replicate in the job id);
  * every job: HORNLAB_GPU_LOCK=refuse, memwatch, one case per process, timeout 1800 s;
  * writes runs/nights/<night>.yaml and refuses to overwrite an existing night file (nights are LIVE files).

    .venv\Scripts\python.exe -B -m tools.geometry.directional_wave_queue screen --bank runs/<bank> --night <name>
    .venv\Scripts\python.exe -B -m tools.geometry.directional_wave_queue screen --bank runs/<parents> --night <name> --baseline --control-dir runs/<bank>/<parent>
    then launch (detached, survives the app):
    powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 -Script tools\night_queue\queue.ps1 -ScriptArgs "-Nights <name> -Log runs\nights\queue_<name>.log"
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SUFFIX = {"screen": "_screen", "ladder": "_ladder_screen", "ladder-sweep": "_hf_sweep"}
PY = r".venv\Scripts\python.exe"
E6_CONTROL_DIR = "runs/directional_sculpt_v3_2026-11-28_r2/E6_replay"
E6_CONTROL_SHA = "483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a"


def solved_shas(mode: str) -> dict:
    """mesh sha -> result dir for every ok solve of the same recipe under runs/directional_*."""
    want_sweep = mode == "ladder-sweep"
    out = {}
    for p in (ROOT / "runs").glob("directional_*/*/result.json"):
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if r.get("status") != "ok" or not r.get("input_mesh_sha256"):
            continue
        is_sweep = r.get("tier") == "hf_sweep_report_only"
        if is_sweep == want_sweep:
            out[r["input_mesh_sha256"]] = str(p.parent.relative_to(ROOT))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=tuple(SUFFIX))
    ap.add_argument("--bank", required=True, type=Path)
    ap.add_argument("--night", required=True)
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--rung", default="__epw10_ts0.75")
    ap.add_argument("--allow-replicate", action="store_true")
    ap.add_argument("--control-dir", default=E6_CONTROL_DIR,
                    help="the bank's control case directory (default: the E6_replay lane control)")
    ap.add_argument("--control-sha", default=E6_CONTROL_SHA, help="the control's FULL 64-hex mesh SHA256")
    ap.add_argument("--baseline", action="store_true",
                    help="parent-baseline night: each job passes --baseline; output runs/<bank>_baseline/")
    a = ap.parse_args(argv)
    if a.baseline and a.stage != "screen":
        raise SystemExit("--baseline is screen-only: a parent baseline is a screen solve")
    bank = a.bank if a.bank.is_absolute() else ROOT / a.bank
    night_file = ROOT / "runs" / "nights" / f"{a.night}.yaml"
    if night_file.exists():
        raise SystemExit(f"{night_file} exists: nights are live files; pick a new --night name")
    suffix = "_baseline" if a.baseline else SUFFIX[a.stage]
    out_root = Path("runs") / f"{bank.name}{suffix}"
    control = Path(a.control_dir).name
    extra = [] if (a.control_dir == E6_CONTROL_DIR and a.control_sha == E6_CONTROL_SHA) else [
        "--control-dir", Path(a.control_dir).as_posix(), "--control-sha", a.control_sha]
    done = solved_shas(a.stage)
    man = json.loads((bank / "manifest.json").read_text(encoding="utf-8"))
    jobs, skipped = [], []
    for cid, row in man.items():
        if a.only and cid not in a.only:
            continue
        if a.stage != "screen" and not cid.endswith(a.rung):
            continue
        row = json.loads((bank / cid / "case.json").read_text(encoding="utf-8"))
        if row.get("status") != "meshed":
            skipped.append((cid, f"status {row.get('status')}"))
            continue
        sha = row["mesh_sha256"]
        if a.baseline and row.get("control") != cid:
            skipped.append((cid, f"not a baseline of its own parent (control {row.get('control')!r})"))
            continue
        if (ROOT / out_root / cid / "result.json").exists():
            skipped.append((cid, f"already has {out_root / cid}/result.json"))
            continue
        if sha in done and not a.allow_replicate:
            skipped.append((cid, f"mesh already solved at {done[sha]} (duplicate)"))
            continue
        jid = cid + ("__replicate" if sha in done else "")
        mem = (out_root / "_memwatch" / f"{cid}.json").as_posix()
        if a.baseline:      # a baseline case IS its own control: per-case control dir/sha, no global one
            route = ["--baseline", "--control-dir", (bank / cid).relative_to(ROOT).as_posix(), "--control-sha", sha]
        else:
            route = extra
        argv_ = [PY, "-B", "tools/bench/run_with_memwatch.py", "--out", mem, "--", PY, "-B", "-m",
                 "tools.geometry.solve_directional_bank", a.stage, "--bank", bank.relative_to(ROOT).as_posix(),
                 "--case", cid, "--expect-sha", sha] + route
        jobs.append({"id": jid, "kind": "command", "timeout_s": 1800, "env": {"HORNLAB_GPU_LOCK": "refuse"},
                     "argv": argv_})
    for cid, why in skipped:
        print(f"skip {cid}: {why}")
    if not jobs:
        print("no jobs to queue")
        return 1
    (ROOT / out_root / "_memwatch").mkdir(parents=True, exist_ok=True)
    night_file.parent.mkdir(parents=True, exist_ok=True)
    doc = {"night": a.night, "lane": "gpu", "jobs": jobs}
    base = f"# Generated by tools/geometry/directional_wave_queue.py {a.stage} --bank {bank.relative_to(ROOT).as_posix()}"
    if not extra and not a.baseline:
        header = (f"{base}\n# One solve at a time; GPU lock refuse; full mesh SHA256 pinned per job. "
                  f"Output {out_root.as_posix()}/\n")
    else:
        ctl_note = (f"# Control: per case (a baseline case is its own control). One solve at a time; GPU lock refuse; "
                    f"full mesh SHA256 pinned per job. Output {out_root.as_posix()}/\n" if a.baseline else
                    f"# Control {control} ({a.control_sha[:16]}). One solve at a time; GPU lock refuse; full mesh "
                    f"SHA256 pinned per job. Output {out_root.as_posix()}/\n")
        header = (f"{base}{' --baseline' if a.baseline else ''}"
                  f"{'' if not extra or a.baseline else f' --control-dir {Path(a.control_dir).as_posix()} --control-sha {a.control_sha}'}\n"
                  f"{ctl_note}")
    night_file.write_text(header + yaml.safe_dump(doc, sort_keys=False, width=200), encoding="utf-8")
    print(f"wrote {night_file.relative_to(ROOT)} with {len(jobs)} jobs -> {out_root.as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
