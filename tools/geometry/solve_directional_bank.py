r"""One generic, hash-pinned GPU entry point for directional-sculpt banks (no Python edits needed per case).

Thin router over the shared runner ``solve_directional_vneck_screen.main`` (Home-700 v11 brief, screen solve
``ca3243f60c10``: 18 frequencies 250-8000 Hz, 16x32 balloon at 10 m, yz+xz, BEAT CUDA, traced; GPU lock policy
``refuse``; one case per process). The expected FULL mesh SHA256 is an explicit argument, so the pin lives in the
queue file that the owner/orchestrator reviews, not in code.

Modes
  screen        a case of a throat bank built by directional_sculpt_throat_bank.py (8 kHz mesh, EPW 6, throat 0.5)
                -> v11 J + terms + response + traces. Admission = the shared admission of the bank's CONTROL.
  ladder        a refined mesh of a ladder built by directional_convergence_meshes.py --case ...
                -> same 18-frequency screen recipe (mesh-convergence check). Admission requires the ladder's EPW 6
                rung to be byte-identical to the screen mesh.
  ladder-sweep  same ladder mesh, report-only 4-12 kHz sweep (solve 14daeb1450c9; 23 frequencies; no J).
                Use an EPW10 / throat-0.75 rung (body/mouth edge 4.29 mm >= 12 kHz EPW 6 sizing).

Control
  ``--control-dir DIR`` / ``--control-sha SHA`` name the bank's control case and its FULL mesh SHA256 (default: the lane
  control E6_replay, runs/directional_sculpt_v3_2026-11-28_r2/E6_replay). The control's own case.json supplies r0, the
  source cap and the achieved resolution; the control is never re-solved.
  ``--baseline`` is the ONE allowed way to solve a parent's own baseline: it requires ``--case`` = the control id and
  writes to runs/<bank>_baseline/.

    .venv\Scripts\python.exe -B -m tools.geometry.solve_directional_bank screen --bank runs/<bank> --case ID --expect-sha <64 hex> --check
    .venv\Scripts\python.exe -B -m tools.geometry.solve_directional_bank screen --bank runs/<bank> --case ID --expect-sha <64 hex>
    .venv\Scripts\python.exe -B -m tools.geometry.solve_directional_bank ladder-sweep --bank runs/<ladder> --case ID__epw10_ts0.75 --expect-sha <64 hex>
    .venv\Scripts\python.exe -B -m tools.geometry.solve_directional_bank screen --bank runs/<parents> --case RX10c --expect-sha <64 hex> --control-dir runs/.../RX10c --control-sha <64 hex> --baseline

Exit codes: 0 ok (or --check passed), 3 GPU busy (lock held; nothing written), other = refused/failed.
Default output: runs/<bank name>_screen | _ladder_screen | _hf_sweep | _baseline  (override with --out; new per case).
"""
import argparse
import re
import sys
from pathlib import Path

from tools.geometry import solve_directional_convergence as ladder
from tools.geometry import solve_directional_vneck_screen as runner

SUFFIX = {"screen": "_screen", "ladder": "_ladder_screen", "ladder-sweep": "_hf_sweep"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=tuple(SUFFIX))
    ap.add_argument("--bank", required=True, type=Path)
    ap.add_argument("--case", required=True)
    ap.add_argument("--expect-sha", required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--control-dir", type=Path, default=runner.CONTROL_DIR)
    ap.add_argument("--control-sha", default=runner.MESH_HASHES[runner.CONTROL])
    ap.add_argument("--baseline", action="store_true",
                    help="solve the CONTROL's own baseline (the only allowed way); writes runs/<bank>_baseline")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{64}", a.expect_sha):
        raise SystemExit("--expect-sha must be the FULL 64-hex mesh SHA256 from the case's case.json")
    if not re.fullmatch(r"[0-9a-f]{64}", a.control_sha):
        raise SystemExit("--control-sha must be the FULL 64-hex mesh SHA256 from the control's case.json")
    control_dir = a.control_dir if a.control_dir.is_absolute() else runner.ROOT / a.control_dir
    control = control_dir.name
    if a.baseline:
        if a.mode != "screen":
            raise SystemExit("--baseline is screen-only: a parent baseline is a screen solve")
        if a.case != control:
            raise SystemExit(f"--baseline solves the parent's OWN baseline: --case must be {control!r}")
    elif a.case == control:
        raise SystemExit(f"never re-solve the control {control}: reuse its saved baseline "
                         f"(or pass --baseline to solve this parent's own baseline)")
    bank = a.bank if a.bank.is_absolute() else runner.ROOT / a.bank
    if not (bank / a.case / "case.json").exists():
        raise SystemExit(f"no {bank / a.case / 'case.json'}")
    out = a.out or runner.RUNS / f"{bank.name}{'_baseline' if a.baseline else SUFFIX[a.mode]}"
    out = out if out.is_absolute() else runner.ROOT / out
    hashes = {control: a.control_sha, a.case: a.expect_sha}
    sys.argv = [sys.argv[0], a.case] + (["--check"] if a.check else [])
    ctl = {} if (control == runner.CONTROL and control_dir == runner.CONTROL_DIR) else {
        "control": control, "control_dir": control_dir, "control_sha": a.control_sha}
    if a.mode == "screen":
        return runner.main(variant_root=bank, output=out, mesh_hashes=hashes, **ctl)
    runner.admission = ladder.admission
    if a.mode == "ladder":
        return runner.main(variant_root=bank, output=out, mesh_hashes=hashes)
    return runner.main(variant_root=bank, output=out, mesh_hashes=hashes, freqs_hz=ladder.HF_FREQS, score=False)


if __name__ == "__main__":
    raise SystemExit(main())
