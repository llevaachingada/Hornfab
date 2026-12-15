"""Baseline vs optimised crossover on real stored installed fields, plus a stored posed assembly."""
import json
from pathlib import Path

from hornlab_search.system import alignment_study as al
from hornlab_search.system import installed_session as S
from hornlab_search.system import speaker_score as ss

CAMPAIGN = Path("system_runs/campaign_home_2026-12-11_epw8/cases")
CASES = {
    "7432 nominal (control)": CAMPAIGN / "7432736f593c__12in",
    "LEAD-500 nominal": CAMPAIGN / "LEAD-500__12in",
    "LEAD-500 pose x=+50": CAMPAIGN / "LEAD-500__12in__pose_x50_y0",
}

docs = {}
for name, case in CASES.items():
    if not case.is_dir():
        print("%-24s MISSING %s" % (name, case))
        continue
    try:
        doc = al.compare_modes(case)
    except Exception as exc:  # noqa: BLE001
        print("%-24s REFUSED %s: %s" % (name, type(exc).__name__, str(exc)[:160]))
        continue
    docs[name] = doc
    rec = json.loads((case / "case.json").read_text(encoding="utf-8"))
    ph = doc["phase_check"]
    print("%-24s freqs=%s pose=%s half=%s" % (name, rec.get("frequencies"),
                                              rec.get("pose_offset_mm"), rec.get("half")))
    print("   phase err (exp-i w t) %7.3f deg   (exp+i w t) %7.3f deg  -> %s"
          % (ph["err_deg_exp_minus_iwt"], ph["err_deg_exp_plus_iwt"],
             "exp(-iwt)" if ph["err_deg_exp_minus_iwt"] < ph["err_deg_exp_plus_iwt"] else "exp(+iwt)"))
    print("   admissible %d of %d grid rows" % (doc["n_admissible"], doc["n_grid"]))
    for mode in ("fixed_at_900", "fixed", "constrained", "free"):
        row = doc.get(mode)
        if not row:
            continue
        print("   %-12s fc=%-6g %-4s delay=%+6.3f ms gain=%+4.1f dB  l_spk=%.4f  "
              "seated_cancel=%+6.2f dB  on_axis_ripple=%.2f dB"
              % (mode, row["fc_hz"], row["slope"], row["woofer_delay_ms"],
                 row.get("horn_gain_db", 0.0), row["l_spk"],
                 row["cancellation_floor_db"]["seated"], row["on_axis_ripple_db"]))
    print()

# Same contract, two stored placements of one horn: does the pose actually change the answer?
if "LEAD-500 nominal" in docs and "LEAD-500 pose x=+50" in docs:
    cmp = S.compare_alignment(CAMPAIGN / "LEAD-500__12in", CAMPAIGN / "LEAD-500__12in__pose_x50_y0")
    print("== same horn, lateral +50 mm: delta ==")
    for key, d in cmp["delta"].items():
        print("   %-12s l_spk %+.4f  seated_cancel %+.2f dB  ripple %+.2f dB  (fc %g %s, delay %+.3f)"
              % (key, d["l_spk"], d["seated_cancellation_db"], d["on_axis_ripple_db"],
                 d["fc_hz"], d["slope"], d["woofer_delay_ms"]))
    print()

Path("scratch/installed_session_2026-12-14").mkdir(parents=True, exist_ok=True)
S.save_session({"kind": S.SESSION_SCHEMA, "claim": S.CLAIM,
                "alignment": {k: {kk: v[kk] for kk in ("case", "phase_check", "n_admissible",
                                                       "fixed_at_900", "fixed", "constrained", "free")}
                              for k, v in docs.items()}},
               "scratch/installed_session_2026-12-14/alignment.json")
print("saved scratch/installed_session_2026-12-14/alignment.json")
