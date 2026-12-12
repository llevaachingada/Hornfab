"""Derive the 10-candidate ``speaker_v1`` smoke config from Lane B's SPK-12H feeder.

CPU only.  B owns ``examples/typologies/campaign_rev6_2026-12-12/**``, so this writes the derived
config into Lane S's evidence directory with an ABSOLUTE ``brief_file`` (a copy elsewhere would
otherwise break the feeder's relative path).  Nothing in B's file is modified.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\make_smoke_config.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
FEEDER = REPO / "examples" / "typologies" / "campaign_rev6_2026-12-12" / "hl2_child_7b8c.yaml"
OUT = HERE / "spk_smoke_10.yaml"


def main() -> int:
    raw = yaml.safe_load(FEEDER.read_text(encoding="utf-8"))
    brief = (FEEDER.parent / str(raw["brief_file"])).resolve()
    if not brief.is_file():
        print(f"FAILED: brief {brief} does not exist", file=sys.stderr)
        return 1
    raw["name"] = "spk_smoke_10_speaker_v1"
    raw["brief_file"] = str(brief)
    raw["description"] = (
        "SMOKE ONLY (Lane S, S3 done-when): SPK-12H bounds from hl2_child_7b8c with "
        "search.fitness=speaker_v1 and budget 10. Not a campaign result; never pooled with "
        "home_w1_v1 rows.")
    search = dict(raw.get("search") or {})
    search["fitness"] = "speaker_v1"
    search["budget"] = 10
    raw["search"] = search
    OUT.write_text(yaml.safe_dump(raw, sort_keys=False, width=100), encoding="utf-8")
    print(f"wrote {OUT}")
    print(f"brief_file = {brief}")
    print(f"fitness    = {search['fitness']}   budget = {search['budget']}")
    print(f"size_policy= {raw.get('size_policy')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
