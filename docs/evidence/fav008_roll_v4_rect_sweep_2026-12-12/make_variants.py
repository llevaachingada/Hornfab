"""Create the six seed-only fav008_roll_v4 rect-sweep variants from the neutral seed.

Every variant changes exactly one construction control (two for wrap220), pins every bound at
its seed value, and keeps the current 80x60 / 900 Hz / 500 mm brief.  Construction plumbing only.
"""
from copy import deepcopy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "examples/typologies/rolled_family_2026-12-12"
NEUTRAL = FOLDER / "fav008_roll_v4_neutral.yaml"

VARIANTS = {
    "rho_h30": ({"g_rho_h_mm": 30.0},
                "H return radius 30 mm (neutral 50). Construction-only probe of the H lip roll."),
    "rho_h70": ({"g_rho_h_mm": 70.0},
                "H return radius 70 mm (neutral 50). Construction-only probe of the H lip roll."),
    "rect6": ({"g_rect_exponent": 6.0},
              "Superellipse exponent 6.0 (neutral 4.5). Construction-only rectangularity probe."),
    "wrap220": ({"g_wrap_h_deg": 220.0, "g_wrap_v_deg": 220.0},
                "H and V terminal roll angle 220 deg (neutral 200/200). Construction-only wrap probe."),
    "hangle70": ({"g_h_angle_deg": 70.0},
                 "H wall angle 70 deg (neutral 60). Construction-only H flare probe."),
    "mouth330": ({"g_mouth_h_mm": 330.0},
                 "Mouth height 330 mm (neutral 390). Construction-only height probe."),
}


def main():
    base = yaml.safe_load(NEUTRAL.read_text(encoding="utf-8"))
    for tag, (changes, description) in VARIANTS.items():
        cfg = deepcopy(base)
        cfg["name"] = f"fav008_roll_v4_{tag}"
        cfg["description"] = (f"Neutral fav008_roll_v4 seed with {description} All bounds pinned; "
                              "epw 6; construction plumbing only, no acoustic claim.")
        for knob, value in changes.items():
            cfg["seed_params"][knob] = value
            cfg["bounds"][knob] = {"lo": value, "hi": value, "search": False}
        out = FOLDER / f"fav008_roll_v4_{tag}.yaml"
        out.write_text(yaml.safe_dump(cfg, sort_keys=False, default_flow_style=False), encoding="utf-8")
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
