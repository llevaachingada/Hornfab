"""WP2 reconciliation probe: what a standalone compiled brief changes vs its parent v11 brief.

Read-only. Writes the compiled brief to a temp path, loads it through the real
``config.load_brief``, and prints every field that differs from
``examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml``.

Run:
  .venv/Scripts/python.exe -B docs/evidence/woofer_matched_directivity_2026-12-02/wp2_brief_diff.py
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import yaml

from hornlab_search.config import load_brief
from hornlab_search.explorer import target_profile as TP

PARENT = Path("examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml")


def main() -> int:
    parent = load_brief(PARENT)
    freqs = [800.0, 900.0, 1000.0, 1100.0, 1200.0, 1500.0, 1800.0, 2000.0]
    ref_h = TP.analytic_piston_reference("h", 347.0, freqs)
    ref_v = TP.analytic_piston_reference("v", 347.0, freqs)
    prof = TP.compile_target_profile(
        references={"h": ref_h, "v": ref_v},
        plateaus_deg={"h": 80.0, "v": 50.0},
        transitions_hz={"h": (1200.0, 1800.0), "v": (1200.0, 1800.0)},
        supported_hz={"h": (1200.0, 2000.0), "v": (1200.0, 2000.0)},
        source_pin={"head": "238f8b9d"})
    brief = TP.profile_to_brief(
        prof, name="woofer_target_probe", driver=dict(parent["driver"]),
        envelope=dict(parent["envelope"]), objective_version=11,
        objective_cd=dict(parent["objective"]["cd"]),
        ripple_region=parent["objective"].get("ripple_region"),
        tolerances=parent["objective"].get("tolerances"),
        weights=dict(parent["weights"]))
    out = Path(tempfile.gettempdir()) / "wp2_woofer_target_probe.yaml"
    out.write_text(yaml.safe_dump(brief, sort_keys=False), encoding="utf-8")
    resolved = load_brief(out)
    print(f"compiled brief loads: objective version {resolved['objective'].get('version')}")
    pt, rt = parent["target"], resolved["target"]
    for k in sorted(set(pt) | set(rt)):
        if k == "coverage_profile":
            print(f"  target.coverage_profile mode: {pt[k].get('mode')} -> {rt[k].get('mode')}")
            continue
        if pt.get(k) != rt.get(k):
            print(f"  target.{k}: parent={pt.get(k)!r} child={rt.get(k)!r}")
    po, ro = parent["objective"], resolved["objective"]
    for k in sorted(set(po) | set(ro)):
        if k == "cd":
            continue
        if po.get(k) != ro.get(k):
            print(f"  objective.{k}: parent={po.get(k)!r} child={ro.get(k)!r}")
    print("weights equal:", parent["weights"] == resolved["weights"])
    print("envelope equal:", parent["envelope"] == resolved["envelope"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
