"""Render a cohort.json as a ranked weighted-term table."""

from __future__ import annotations

import json
import sys
from pathlib import Path

KEYS = (
    "cov_profile", "rip", "flat", "flat_cv", "load", "dislope", "di_roughness",
    "constancy", "hf_floor", "diag", "distd", "cd_lw", "cd_di_std", "cd_nacc",
    "offaxis_smooth", "size_penalty", "unattributed",
)


def main(path: Path) -> None:
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows.sort(key=lambda r: r["J"])
    header = "design".ljust(30) + "J".rjust(8) + "".join(k[:9].rjust(10) for k in KEYS)
    print(header)
    for r in rows:
        cells = []
        for k in KEYS:
            v = r.get("contrib_" + k)
            cells.append("     .    " if v is None else f"{v:10.3f}")
        print(r["config_name"][:30].ljust(30) + f"{r['J']:8.3f}" + "".join(cells))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
