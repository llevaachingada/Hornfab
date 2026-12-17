"""Why the 28-point grid misjudges three horns (protocol §3 S.3, "find the cause").

CPU only.  For each named case it scores the stored field twice - on the full 51-sample grid and on
the 28 search samples - and prints the choice and every loss term, so the shift is attributed to a
term (NBD_ON / NBD_PIR / R_PIR / EQ) or to an fc/slope change, instead of guessed.

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\grid_cause.py
"""
from __future__ import annotations

import contextvars
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from hornlab_search.system import speaker_score as ss  # noqa: E402
from hornlab_search.system.speaker_solve import installed_frequencies  # noqa: E402

CASES_DIR = HERE / "cases_v2"
NAMES = ["05fe12484ab9__12in", "9398657f75fe__12in", "e3225da2241d__12in", "7b8c0a55d1f3__12in"]

_ORIG = ss._load_case
_ACTIVE: contextvars.ContextVar = contextvars.ContextVar("active", default=None)


def _patched(case_dir):
    case, data, third = _ORIG(case_dir)
    idx = _ACTIVE.get()
    if idx is None:
        return case, data, third
    idx = np.asarray(idx, int)
    sub = dict(data)
    n = len(data["freqs_hz"])
    sub["freqs_hz"] = np.asarray(data["freqs_hz"])[idx]
    for key in ("pressure", "balloon_pressure", "impedance"):
        arr = np.asarray(data[key])
        if arr.shape[0] == n:
            sub[key] = arr[idx]
    return case, sub, third


ss._load_case = _patched


def score(case_dir: Path, idx) -> dict:
    token = _ACTIVE.set(None if idx is None else tuple(int(i) for i in idx))
    try:
        s = ss.score_case(case_dir)
    finally:
        _ACTIVE.reset(token)
    t = dict(s.terms)
    return {"l_spk": float(s.l_spk), "fc": float(s.choice.xo_hz),
            "slope": str(s.choice.crossover_type), "delay_ms": float(s.choice.relative_delay_ms),
            "nbd_on": float(t.get("nbd_on", float("nan"))),
            "nbd_pir": float(t.get("nbd_pir", float("nan"))),
            "r_pir": float(t.get("r_pir", float("nan"))),
            "eq_max_abs_db": float(t.get("eq_max_abs_db", float("nan"))),
            "l_inst": float(t.get("l_spk_installed_only", float("nan"))),
            "freqs": int(len(s.freqs_hz))}


def main() -> int:
    rows = {}
    for path in sorted(CASES_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        diag = data.get("diagnostics") or {}
        name = str(diag.get("case_name"))
        if name not in NAMES:
            continue
        case_dir = Path(str(diag.get("case_dir")))
        freqs = np.load(case_dir / "fields.npz")["freqs_hz"]
        want = np.asarray(installed_frequencies(), float)
        base = sorted({0} | {int(np.argmin(np.abs(freqs - f))) for f in want})
        token = _ACTIVE.set(None)
        try:
            s_full = ss.score_case(case_dir)
        finally:
            _ACTIVE.reset(token)
        full_row = {"l_spk": float(s_full.l_spk), "fc": float(s_full.choice.xo_hz),
                    "slope": str(s_full.choice.crossover_type),
                    "delay_ms": float(s_full.choice.relative_delay_ms),
                    "nbd_on": float(dict(s_full.terms).get("nbd_on", np.nan)),
                    "nbd_pir": float(dict(s_full.terms).get("nbd_pir", np.nan)),
                    "r_pir": float(dict(s_full.terms).get("r_pir", np.nan)),
                    "eq_max_abs_db": float(dict(s_full.terms).get("eq_max_abs_db", np.nan)),
                    "l_inst": float(dict(s_full.terms).get("l_spk_installed_only", np.nan)),
                    "freqs": int(len(s_full.freqs_hz))}
        base_row = score(case_dir, base)
        rows[name] = {"full": full_row, "base": base_row,
                      "base_hz": [round(float(freqs[i]), 3) for i in base]}
        d = {k: base_row[k] - full_row[k] for k in ("l_spk", "nbd_on", "nbd_pir", "r_pir",
                                                    "eq_max_abs_db", "l_inst")}
        print(f"{name}")
        print(f"  full {full_row['freqs']:2d} samples: L {full_row['l_spk']:.4f}  fc {full_row['fc']:.0f} "
              f"{full_row['slope']}  nbd_on {full_row['nbd_on']:.4f} nbd_pir {full_row['nbd_pir']:.4f} "
              f"r_pir {full_row['r_pir']:.4f} eq {full_row['eq_max_abs_db']:.2f}")
        print(f"  base {base_row['freqs']:2d} samples: L {base_row['l_spk']:.4f}  fc {base_row['fc']:.0f} "
              f"{base_row['slope']}  nbd_on {base_row['nbd_on']:.4f} nbd_pir {base_row['nbd_pir']:.4f} "
              f"r_pir {base_row['r_pir']:.4f} eq {base_row['eq_max_abs_db']:.2f}")
        print("  delta: " + "  ".join(f"{k} {v:+.4f}" for k, v in d.items()))
    (HERE / "grid_cause.json").write_text(json.dumps(rows, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {HERE / 'grid_cause.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
