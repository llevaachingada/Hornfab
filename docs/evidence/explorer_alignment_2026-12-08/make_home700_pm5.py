"""Proposed (NOT registered) brief: owner's +-5 deg constant corridor (2026-11-25) with the 700 Hz home crossover."""
import yaml
from common import *
src = ROOT / "examples/briefs/home_xo900_2026-11-20/room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml"
b = yaml.safe_load(src.read_text(encoding="utf-8"))
b["name"] = "PROPOSED_room_landscape_80x50_700_pm5const_size5"
b["description"] = "Audit-only: " + src.name + " with f0/H anchor/CD band moved from 900 to 700 Hz. Nothing else changed."
t = b["target"]; t["f0_hz"] = 700.0
if t.get("f0_v_hz"): t["f0_v_hz"] = 700.0
t["coverage_profile"]["h"][0]["hz"] = 700
b["objective"]["cd"]["band_hz"] = [700.0, 8000.0]
(HERE / "proposed_home700_pm5.yaml").write_text(yaml.safe_dump(b, sort_keys=False), encoding="utf-8")
