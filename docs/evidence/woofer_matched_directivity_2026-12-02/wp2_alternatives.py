"""WP2 target-compilation matrix (CPU only): three onset windows and three V plateaus.

Compiles a woofer-derived target for both drivers, patches the parent v11 brief with it, validates
the patched brief through the real loader, and records that the objective/weights/grid are unchanged.
No solve, no snapshot read, no scoring of any horn.

Run from the repo root:
  .venv/Scripts/python.exe -B docs/evidence/woofer_matched_directivity_2026-12-02/wp2_alternatives.py
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

import yaml

from hornlab_search.config import load_brief
from hornlab_search.explorer import target_profile as TP

PARENT = Path("examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml")
Sd = {"10PR320": 347.0, "12PR300": 533.0}
FREQS = [500.0, 630.0, 800.0, 1000.0, 1200.0, 1500.0, 1800.0, 2200.0, 2600.0, 3000.0, 4000.0]
WINDOWS = ((1200.0, 1800.0), (1500.0, 2100.0), (1800.0, 2400.0))
V_PLATEAUS = (50.0, 65.0, 70.0)


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def main() -> int:
    parent = load_brief(PARENT)
    out = {"schema": "wp2-alternatives-v1", "parent": str(PARENT),
           "parent_sha256": hashlib.sha256(PARENT.read_bytes()).hexdigest(),
           "supported_hz": [600.0, 4000.0], "results": []}
    tmp = Path(tempfile.mkdtemp(prefix="wp2alt-"))
    for driver, sd in Sd.items():
        for onset, plateau_hz in WINDOWS:
            for v_plateau in V_PLATEAUS:
                rec = {"driver": driver, "onset_hz": onset, "plateau_hz": plateau_hz,
                       "h_plateau_deg": 80.0, "v_plateau_deg": v_plateau}
                try:
                    prof = TP.compile_target_profile(
                        references={"h": TP.analytic_piston_reference("h", sd, FREQS),
                                    "v": TP.analytic_piston_reference("v", sd, FREQS)},
                        plateaus_deg={"h": 80.0, "v": v_plateau},
                        transitions_hz={"h": (onset, plateau_hz),
                                        "v": (onset, plateau_hz)},
                        supported_hz={"h": (600.0, 4000.0), "v": (600.0, 4000.0)},
                        width_basis="legacy",
                        case_fidelity={"h": "ANALYTIC_PISTON", "v": "ANALYTIC_PISTON"},
                        source_pin={"repo_head": "238f8b9d"},
                        unknowns=["Sd-equivalent piston; no moving-profile geometry"])
                    patched = TP.patch_brief(parent, prof, name=f"alt_{driver}_{int(onset)}_v{int(v_plateau)}")
                    diff = TP.brief_diff(parent, patched)
                    path = tmp / f"{driver}_{int(onset)}_v{int(v_plateau)}.yaml"
                    resolved = TP.write_brief(path, patched)
                    rec.update({
                        "status": "accepted",
                        "profile_sha256": _sha(prof),
                        "changed_target": diff["changed_target"],
                        "size5_added": diff["size5_added"],
                        "objective_unchanged": resolved["objective"] == parent["objective"],
                        "weights_unchanged": resolved["weights"] == parent["weights"],
                        "grid_unchanged": resolved.get("grid") == parent.get("grid"),
                        "effective_f0_hz": resolved["target"].get("f0_hz"),
                        "h_anchors": resolved["target"]["coverage_profile"]["h"],
                        "v_anchors": resolved["target"]["coverage_profile"]["v"],
                    })
                except TP.TargetProfileError as exc:
                    rec.update({"status": "refused", "reason": str(exc)})
                out["results"].append(rec)
    dest = Path(__file__).with_name("wp2_alternatives.json")
    dest.write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    ok = sum(1 for r in out["results"] if r["status"] == "accepted")
    print(f"{ok}/{len(out['results'])} accepted; wrote {dest}")
    for r in out["results"]:
        if r["status"] == "accepted":
            print(f"  {r['driver']:8} onset {r['onset_hz']:.0f} -> {r['plateau_hz']:.0f} Hz "
                  f"V {r['v_plateau_deg']:.0f} deg  obj_ok={r['objective_unchanged']} "
                  f"size5={r['size5_added']} changed={r['changed_target']}")
        else:
            print(f"  {r['driver']:8} onset {r['onset_hz']:.0f} V {r['v_plateau_deg']:.0f} "
                  f"REFUSED {r['reason'][:100]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
