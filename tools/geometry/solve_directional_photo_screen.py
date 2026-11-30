r"""Screen the three photo-throat cases against the unchanged E6 mesh (shared runner, fresh output).

The E6 control is NOT re-solved here: its matched response is runs/directional_sculpt_relief_screen_2026-11-28/E6_replay.
    .venv\Scripts\python.exe -B -m tools.geometry.solve_directional_photo_screen V_channel --check
"""

from .solve_directional_vneck_screen import CONTROL, MESH_HASHES, RUNS, main


VARIANTS = RUNS / "directional_sculpt_photo_throat_2026-11-28"
OUTPUT = RUNS / "directional_sculpt_photo_throat_screen_2026-11-28_r1"
ADMITTED = {
    CONTROL: MESH_HASHES[CONTROL],
    "V_channel": "2ddf6c85341d205a3978db33aead4ff1303d2256afc58fb632fe373274540a46",
    "V_channel_H_round": "cf997ef9618bc173ac2f0491a2127deeced2316ee58aaa9611634677f4dab84e",
    "V_channel_H_long": "6220ab85c460a3b4f142c9caab9db53ff4adf91c079f4ef3568e46ce49219b98",
}


if __name__ == "__main__":
    raise SystemExit(main(variant_root=VARIANTS, output=OUTPUT, mesh_hashes=ADMITTED))
