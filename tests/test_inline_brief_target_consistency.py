"""Configs that embed an inline ``brief:`` are loaded as an already-MERGED brief: config.load takes target/weights from
the config's top-level blocks, not from ``brief.target``. A writer that swaps only ``brief:`` silently keeps the old
target (2026-11-30 bug: home400B configs scored against the parent 80x50 target). Guard the configs written since."""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
CHECKED = [
    "examples/typologies/directivity_rosse_v2_2026-11-30/home400B_xfer_fixed",
    "examples/typologies/directivity_rosse_v2_2026-11-30/fav010_mrn",
    "examples/typologies/directivity_rosse_v2_2026-11-30/fav010_mrn_p",
    "examples/typologies/directivity_rosse_v2_2026-11-30/fav010_mrn_f",
]
# Recorded, superseded: these ran with the parent target (rescored on CPU under the true brief; see doc 13 sec 10).
KNOWN_MISMATCH = {"home400B", "home400B/sobol", "home400B_xfer"}


def _cfgs():
    for d in CHECKED:
        yield from sorted((ROOT / d).glob("*.yaml"))


@pytest.mark.parametrize("path", list(_cfgs()), ids=lambda p: p.name)
def test_inline_brief_target_matches_top_level(path):
    c = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(c.get("brief"), dict):
        pytest.skip("no inline brief")
    for key in ("target", "weights"):
        assert c[key] == c["brief"][key], f"{path.name}: top-level {key} differs from the inline brief's"


def test_writer_copies_target_with_brief(tmp_path):
    from tools.geometry import rosse_dir_v2_config as W
    parent = ROOT / "examples/typologies/directional_throat_2026-11-30_parents/dt_parent_fav010_home700.yaml"
    brief = ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x60_700_hf1440_v11cd_home400B_2026-11-30.yaml"
    W.main([str(parent), "--parent-id", "FAV-010", "--name", "t", "--seed", "1", "--out", str(tmp_path), "--brief", str(brief),
            "--bound", "g_width_mm=280:600", "--bound", "g_height_mm=230:480",
            "--set", "g_width_mm=400", "--set", "g_height_mm=330", "--set", "g_apex_radius=0.5", "--set", "g_angle_v_deg=25"])
    c = yaml.safe_load((tmp_path / "t.yaml").read_text())
    b = yaml.safe_load(brief.read_text())
    assert c["target"] == b["target"] and c["weights"] == b["weights"]
