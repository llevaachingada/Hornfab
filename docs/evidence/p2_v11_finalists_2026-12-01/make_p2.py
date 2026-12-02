r"""P2 (owner-authorized 2026-12-01): converged-mesh + 4-16 kHz checks for the V11 screen leaders q10, v04, v03.

Writes configs and the GPU night file; solves nothing. Predeclaration: docs/evidence/p2_v11_finalists_2026-12-01/README.md.

Arm A (8 kHz mesh convergence, SAME score identity as the native run): source config with ONLY mesh.epw changed
(rear_res_factor stays 1.5) -> EPW10 / EPW12 against the stored native EPW8 solve. Exactly the night-5 W7.1 recipe
(runs/rosse_v2_meshcheck_2026-11-30), frozen criteria in runs/dt_A4_calib_2026-11-30/README.md.

Arm B (4-16 kHz, EXTENDED-BAND DIAGNOSTIC, not a score identity, J not comparable): precedent
examples/typologies/cd_backbone_xband_2026-11-28/*_xband.yaml. Source config with target.band_hi_hz 16000 (top-level and
inline brief), inline brief renamed `<brief>__xband16k_diag`, and solve.freq_grid {4000, 16000, 12/oct} (25 points);
mesh f_max follows (16 kHz) through production `mode_freqs`. Two EPW arms per design for an HF convergence pair.
Geometry, source, observation, backend and mesher are unchanged.

    .venv\Scripts\python.exe -B docs/evidence/p2_v11_finalists_2026-12-01/make_p2.py
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "runs" / "p2_v11_finalists_2026-12-01"
SRC = "examples/typologies/directivity_rosse_v2_2026-11-30"
EXC_B = ("owner-approved 2026-11-30: compact home hi-fi brief B (400x340x250), size5 soft cost kept, hard ceiling "
         "1.10x instead of 1.30x")
EXC_S5 = "owner-approved 2026-11-30: home hi-fi size5 brief 600x480x480, soft cost kept, hard ceiling 1.10x instead of 1.30x"
CASES = {  # label: (source config, native hash, native run, size exception)
    "q10": (f"{SRC}/fav010_mrnp01_ofat/fav010_p01_q10.yaml", "884b10da3d16", "runs/20261201T024748Z-screen-89897f", EXC_S5),
    "v04": (f"{SRC}/home400B_w08/rd2c_B_v04.yaml", "5c54310f27b4", "runs/20261201T025228Z-screen-b86d37", EXC_B),
    "v03": (f"{SRC}/home400B_w08/rd2c_B_v03.yaml", "4e895c84c00b", "runs/20261201T025145Z-screen-7b62a0", EXC_B),
}
#: (case, arm id, epw, hf?) in queue order: cheap compact first, the largest q10 meshes last.
JOBS = [("v04", "e12", 12.0, False), ("v03", "e12", 12.0, False), ("q10", "e10", 10.0, False),
        ("q10", "e12", 12.0, False),
        ("v04", "hf16_e6", 6.0, True), ("v04", "hf16_e8", 8.0, True),
        ("v03", "hf16_e6", 6.0, True), ("v03", "hf16_e8", 8.0, True),
        ("q10", "hf16_e5", 5.0, True), ("q10", "hf16_e6", 6.0, True)]
HF_GRID = {"lo_hz": 4000.0, "hi_hz": 16000.0, "points_per_octave": 12}


def make(case: str, arm: str, epw: float, hf: bool, rear: float = 1.5) -> Path:
    src, h, run, _ = CASES[case]
    c = yaml.safe_load((ROOT / src).read_text(encoding="utf-8"))
    c = copy.deepcopy(c)
    c["mesh"]["epw"] = float(epw)
    assert float(c["mesh"].get("rear_res_factor", 1.0)) == 1.5, f"{case}: native rear factor is not 1.5"
    c["mesh"]["rear_res_factor"] = float(rear)
    c["name"] = f"p2_{case}__{arm}"
    if hf:
        c["target"]["band_hi_hz"] = HF_GRID["hi_hz"]
        if isinstance(c.get("brief"), dict):
            c["brief"]["target"]["band_hi_hz"] = HF_GRID["hi_hz"]
            c["brief"]["name"] = f"{c['brief']['name']}__xband16k_diag"
        c.setdefault("solve", {})["freq_grid"] = dict(HF_GRID)
        c["description"] = (f"EXTENDED-BAND DIAGNOSTIC 2026-12-01 (P2, not a score identity; J NOT comparable): {src} "
                            f"(native {h}, {run}) with target.band_hi_hz 16000 and solve.freq_grid 4-16 kHz 12/oct; "
                            f"mesh EPW {epw:g}, rear 1.5, f_max 16 kHz. Report-only HF metrics.")
    else:
        c["description"] = (f"P2 mesh convergence 2026-12-01 (same score identity as native): {src} (native {h} EPW8, "
                            f"{run}) at EPW {epw:g}, rear {rear:g}. Criteria: runs/dt_A4_calib_2026-11-30/README.md.")
    out = BASE / "configs" / f"p2_{case}__{arm}.yaml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8", newline="\n")
    return out


def main() -> None:
    jobs, manifest = [], {}
    for case, arm, epw, hf in JOBS:
        p = make(case, arm, epw, hf)
        rel = p.relative_to(ROOT).as_posix()
        manifest[f"p2_{case}__{arm}"] = {"config": rel, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                                         "native_hash": CASES[case][1], "native_run": CASES[case][2],
                                         "epw": epw, "hf": hf}
        jobs.append({"id": f"p2_{case}__{arm}", "kind": "command", "timeout_s": 5400, "watchdog": False,
                     "argv": [".venv/Scripts/hornlab-search.exe", "run", "--config", rel, "--mode", "screen",
                              "--runs-dir", f"{BASE.relative_to(ROOT).as_posix()}/runs",
                              "--cache-dir", f"{BASE.relative_to(ROOT).as_posix()}/cache",
                              "--dataset-dir", f"{BASE.relative_to(ROOT).as_posix()}/dataset",
                              "--size-policy-exception", CASES[case][3]]})
    night = {"night": "p2_v11_finalists_2026-12-01", "lane": "gpu", "jobs": jobs}
    nf = ROOT / "runs" / "nights" / "p2_v11_finalists_2026-12-01.yaml"
    if nf.exists():
        raise SystemExit(f"{nf} exists (night files are LIVE); not overwriting")
    head = ("# P2 (owner-authorized 2026-12-01): EPW10/12 mesh convergence (q10, v04, v03) + 4-16 kHz extended-band "
            "diagnostics (two EPW arms each). Private runs/cache/dataset. Predeclared: "
            "docs/evidence/p2_v11_finalists_2026-12-01/README.md\n")
    nf.write_text(head + yaml.safe_dump(night, sort_keys=False), encoding="utf-8", newline="\n")
    (BASE / "manifest.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8", newline="\n")
    print(f"{len(jobs)} jobs -> {nf.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
