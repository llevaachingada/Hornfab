"""Screen the admitted outward-relief cases against the unchanged E6 mesh."""

from .solve_directional_vneck_screen import CONTROL, MESH_HASHES, RUNS, main


VARIANTS = RUNS / "directional_sculpt_relief_2026-11-28"
OUTPUT = RUNS / "directional_sculpt_relief_screen_2026-11-28"
ADMITTED = {
    CONTROL: MESH_HASHES[CONTROL],
    "V_scoop_1p6": "e5ee93133d3dbdd42ce53857203ed267621a5e52a99fa034f31b3655daca5d98",
    "V_scoop_1": "70a3bee938ccb05a1e8aea954eb1d1e5a1b1e72a485eec09eb574ad9ee5bf490",
    "V_scoop_1p6_H_soft": "4abd981dd8e1e806384955b72649a5be2c0cdde832fe61aee7a214a690410765",
}


if __name__ == "__main__":
    raise SystemExit(main(variant_root=VARIANTS, output=OUTPUT, mesh_hashes=ADMITTED))
