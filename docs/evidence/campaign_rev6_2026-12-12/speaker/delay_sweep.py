"""Delay-grid truncation measurement (S2 follow-up to Rev 6.2 §3.2 item 5).

CPU only.  For six stored cases at the crossover/slope each `score_case` selected, this runs
`delay_sweep` over -2.0..+2.0 ms in 0.05 ms steps and reports the interior minimum, the
selected +-0.25 ms edge and the truncation penalty.  It then runs the joint fc x slope x delay
sweep on one representative case.

Run from the repository root:

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\delay_sweep.py

Writes `delay_sweep.json`, `delay_sweep_section.md`, and appends/replaces the
"Delay-grid truncation: measured" section at the end of `S2_readout.md`.  It never rewrites the
existing readout numbers.
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.system.speaker_score import (  # noqa: E402
    CROSSOVER_TYPES,
    XO_FREQS_HZ,
    delay_sweep,
    score_case,
)

OUT = Path(__file__).resolve().parent
HEADING = "## Delay-grid truncation: measured"
#: 0.05 ms steps over -2.0..+2.0 ms (81 points; the selected +-0.25 ms values are on-grid).
DELAYS_MS = [round(-2.0 + 0.05 * index, 10) for index in range(81)]

CASES = (
    # name, cohort, case path relative to the repository root
    ("FAV-009__10in", "EPW6", "system_runs/two_way_library/cases/FAV-009__10in"),
    ("FAV-001__12in", "EPW6", "system_runs/two_way_library/cases/FAV-001__12in"),
    ("FAV-010__12in", "EPW6", "system_runs/two_way_library/cases/FAV-010__12in"),
    ("HOME-B__10in", "EPW8", "system_runs/home_next_2026-12-09_epw8/cases/HOME-B__10in"),
    ("LEAD-420__12in", "EPW8", "system_runs/campaign_home_2026-12-11_epw8/cases/LEAD-420__12in"),
    ("7b8c0a55d1f3__12in", "EPW8 post-freeze",
     "system_runs/campaign_home_2026-12-11_epw8/cases/7b8c0a55d1f3__12in"),
)
JOINT_CASE = ("FAV-001__12in", "system_runs/two_way_library/cases/FAV-001__12in")


def _min_row(rows):
    return min(rows, key=lambda row: (row["l_spk"], abs(row["delay_ms"])))


def _fmt(value, digits=3):
    return "n/a" if value is None else f"{float(value):.{digits}f}"


def _measure(name: str, cohort: str, rel: str) -> dict | None:
    case_dir = REPO / rel
    if not case_dir.is_dir():
        print(f"{name}: missing in the live tree; listed as unmeasured")
        return {"case": rel, "cohort": cohort, "status": "missing_case_dir"}
    score = score_case(case_dir, report_700=False)
    fc = float(score.choice.xo_hz)
    ctype = str(score.choice.crossover_type)
    sweep = delay_sweep(case_dir, fc_hz=fc, crossover_type=ctype, delays_ms=DELAYS_MS)
    rows = sweep["rows"]
    selected_delay = float(score.choice.relative_delay_ms)
    selected_row = min(rows, key=lambda row: abs(row["delay_ms"] - selected_delay))
    interior_min = _min_row(rows[1:-1])
    global_min = _min_row(rows)
    pinned = [row for row in rows
              if abs(abs(row["delay_ms"]) - 0.25) <= 1.0e-9 or abs(row["delay_ms"]) <= 1.0e-9]
    pinned_best = _min_row(pinned)
    result = {
        "case": rel,
        "cohort": cohort,
        "status": "measured",
        "fc_hz": fc,
        "crossover_type": ctype,
        "polarity_woofer": float(score.choice.polarity_woofer),
        "selected_delay_ms": selected_delay,
        "selected_l_spk": float(score.l_spk),
        "runner_up_delta_l_spk": (
            float(score.runner_up["delta_l_spk"]) if score.runner_up else None),
        "sweep_l_spk_at_selected": float(selected_row["l_spk"]),
        "selected_matches_sweep": bool(abs(selected_row["l_spk"] - float(score.l_spk)) <= 1.0e-12),
        "interior_min_delay_ms": float(interior_min["delay_ms"]),
        "interior_min_l_spk": float(interior_min["l_spk"]),
        "truncation_penalty": float(score.l_spk - interior_min["l_spk"]),
        "penalty_exceeds_runner_up": bool(
            score.runner_up is not None
            and float(score.l_spk - interior_min["l_spk"]) > float(score.runner_up["delta_l_spk"])),
        "global_min_delay_ms": float(global_min["delay_ms"]),
        "global_min_l_spk": float(global_min["l_spk"]),
        "global_min_at_sweep_edge": bool(global_min is rows[0] or global_min is rows[-1]),
        "pinned_best_delay_ms": float(pinned_best["delay_ms"]),
        "pinned_best_l_spk": float(pinned_best["l_spk"]),
        "pinned_penalty_vs_wide": float(pinned_best["l_spk"] - interior_min["l_spk"]),
        "sweep": {"range_ms": [DELAYS_MS[0], DELAYS_MS[-1]], "step_ms": 0.05,
                  "normalisation": sweep["normalisation"], "rows": rows},
    }
    print(f"{name:<22} {fc:>5.0f} {ctype:<3} selected {selected_delay:+.2f} "
          f"L {score.l_spk:.4f} | interior {interior_min['delay_ms']:+.2f} "
          f"L {interior_min['l_spk']:.4f} | penalty {result['truncation_penalty']:+.4f} "
          f"| wide min {global_min['delay_ms']:+.2f} L {global_min['l_spk']:.4f}")
    return result


def _joint() -> dict:
    name, rel = JOINT_CASE
    case_dir = REPO / rel
    cells: dict[str, dict] = {}
    for fc in XO_FREQS_HZ:
        for ctype in CROSSOVER_TYPES:
            sweep = delay_sweep(case_dir, fc_hz=fc, crossover_type=ctype, delays_ms=DELAYS_MS)
            minimum = _min_row(sweep["rows"])
            cells[f"{fc:g}/{ctype}"] = {
                "fc_hz": float(fc), "crossover_type": ctype,
                "min_l_spk": float(minimum["l_spk"]),
                "min_delay_ms": float(minimum["delay_ms"]),
            }
    global_cell = min(cells.values(), key=lambda cell: cell["min_l_spk"])
    per_fc = {float(fc): min(
        (cell for cell in cells.values() if cell["fc_hz"] == float(fc)),
        key=lambda cell: cell["min_l_spk"]) for fc in XO_FREQS_HZ}
    return {"case": rel, "name": name, "cells": cells, "global": global_cell,
            "per_fc": {f"{fc:g}": cell for fc, cell in per_fc.items()},
            "fc_800_survives": bool(abs(global_cell["fc_hz"] - 800.0) <= 1.0e-9)}


def _section(cases: list[dict], joint: dict) -> str:
    lines: list[str] = []
    add = lines.append
    add(HEADING)
    add("")
    add(f"Measured {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} "
        "with `system.speaker_score.delay_sweep`: at the fc/slope each `score_case` selected, "
        "the installed sum, curves, common EQ and `L_spk` are recomputed for delay "
        "−2.0..+2.0 ms in 0.05 ms steps. The only changed input is "
        "`DspPoint.relative_delay_ms`; no solver is called. The plan's “extra delay within "
        "±0.25 ms” defines no nominal, so the existing scores use nominal 0.0.")
    add("")
    add("| case | cohort | fc | slope | selected delay | L_spk @ selected | interior min delay | "
        "L_spk @ min | truncation penalty | min at sweep edge? |")
    add("|---|---|---:|---|---:|---:|---:|---:|---:|---|")
    for case in cases:
        if case.get("status") != "measured":
            add(f"| {Path(case['case']).name} | {case['cohort']} | — | — | — | — | — | — | "
                "unmeasured (missing case dir) | — |")
            continue
        add(f"| {Path(case['case']).name} | {case['cohort']} | {case['fc_hz']:.0f} | "
            f"{case['crossover_type']} | {case['selected_delay_ms']:+.2f} | "
            f"{_fmt(case['selected_l_spk'])} | {case['interior_min_delay_ms']:+.2f} | "
            f"{_fmt(case['interior_min_l_spk'])} | {case['truncation_penalty']:+.3f} | "
            f"{'yes' if case['global_min_at_sweep_edge'] else 'no'} |")
    penalties = [case["truncation_penalty"] for case in cases if case.get("status") == "measured"]
    outside = [case for case in cases if case.get("status") == "measured"
               and abs(case["interior_min_delay_ms"]) > 0.25]
    add("")
    if penalties:
        not_pinned = sum(
            1 for case in cases
            if case.get("status") == "measured"
            and abs(float(case["interior_min_delay_ms"])) not in (0.0, 0.25))
        add(f"- Truncation penalty range **{min(penalties):+.3f}..{max(penalties):+.3f} L_spk** "
            f"across the measured cases; the interior minimum lies outside the pinned ±0.25 ms "
            f"window in **{len(outside)}/{len(penalties)}**, and in "
            f"**{not_pinned}/{len(penalties)}** it is not even one of the three pinned samples. "
            "HOME-B's minimum is exactly +0.25 ms (penalty 0 at this resolution), so even that "
            "case cannot prove the optimum is not just beyond the edge. The 0.05 ms sweep also "
            "shows the 0.25 ms step is coarse: FAV-009's minimum is +0.15 ms, between pinned "
            "samples. The cost is therefore both range and step.")
        changed = [case for case in cases if case.get("penalty_exceeds_runner_up")]
        add(f"- **The penalty exceeds the runner-up delta in {len(changed)}/{len(penalties)} "
            "measured cases** ("
            + ", ".join(
                f"{Path(case['case']).name} {case['truncation_penalty']:+.3f} vs "
                f"{case['runner_up_delta_l_spk']:+.3f}"
                for case in changed)
            + "), so the truncation can change the selected fc/slope/delay, not only the "
            "score. In those cases the current readout choice is not the best available point.")
    add("")
    add(f"### Joint fc × slope × delay on {joint['name']}")
    add("")
    add("Minimum `L_spk` over the full delay range for every fc × slope (cell = L_spk @ delay):")
    add("")
    add("| fc Hz | LR2 | LR4 | LR8 |")
    add("|---:|---|---|---|")
    for fc in XO_FREQS_HZ:
        cells = [joint["cells"][f"{fc:g}/{ctype}"] for ctype in CROSSOVER_TYPES]
        add(f"| {fc:.0f} | " + " | ".join(
            f"{_fmt(cell['min_l_spk'])} @ {cell['min_delay_ms']:+.2f}" for cell in cells) + " |")
    add("")
    global_cell = joint["global"]
    best_800 = joint["per_fc"]["800"]
    best_900 = joint["per_fc"]["900"]
    add(f"- Global wide-delay minimum: **{_fmt(global_cell['min_l_spk'])} at "
        f"{global_cell['fc_hz']:.0f} Hz / {global_cell['crossover_type']} / "
        f"{global_cell['min_delay_ms']:+.2f} ms**. 800 Hz still wins when delay is free: "
        f"**{'YES' if joint['fc_800_survives'] else 'NO'}** — 800 Hz best "
        f"{_fmt(best_800['min_l_spk'])} @ {best_800['min_delay_ms']:+.2f}, 900 Hz best "
        f"{_fmt(best_900['min_l_spk'])} @ {best_900['min_delay_ms']:+.2f}, a "
        f"{best_900['min_l_spk'] - best_800['min_l_spk']:+.3f} gap. That is much smaller than "
        "the +0.136 median fixed-grid gap in (a): the fc choice survives on this case, but the "
        "margin depends on the delay grid, so do not treat (a) as delay-independent.")
    add("")
    add("### Recommendation")
    add("")
    add("- §3.2 item 5 is a contract gap: “extra delay within ±0.25 ms” has no defined nominal. "
        "Nominal 0.0 is a choice, not a measurement. The measured optima are +0.15, +0.25, "
        "+0.85, +0.90, +0.90 and +1.35 ms: four of six sit at a positive delay well outside "
        "±0.25 ms, consistent with a positive nominal horn delay (the horn path is shorter), "
        "not with a zero-centred residual.")
    add("- **State the nominal** from the geometric throat-to-cone path difference already in "
        "each case JSON (the acoustic phase centre is not measured, so it is a stated "
        "assumption), and search a measured residual around it. **Widen the residual to at "
        "least ±0.5 ms and step ≤0.05 ms**; until the nominal is agreed, widen the whole grid "
        "to at least ±1.5 ms (the observed optimum reaches +1.35 ms) with a ≤0.05 ms step. Do "
        "not keep the three-point ±0.25 ms grid: 0.25 ms is ~81° at 900 Hz and cannot resolve "
        "an alignment.")
    add("- Re-score all 38 frozen cases with the adopted nominal/step before freezing κ or "
        "accepting S3. The existing numbers are valid **for nominal 0.0 and the 0.25 ms step "
        "only**; they are not evidence that the selected delay is the physical optimum.")
    add("")
    add("**What is unaffected by this finding:** the curve, EQ and loss definitions; driver "
        "normalisation; the >4 kHz splice method; the SYS-18 detector; and every existing "
        "default score (re-scored byte-identically by "
        "`test_stored_case_json_reproduces_at_default`).")
    add("")
    add("**What would move if a nominal or a wider/finer grid is adopted:** the selected delay "
        "for every case whose minimum is not on the current grid; the selected fc/slope where "
        "the truncation penalty exceeds the runner-up gap; the corresponding `L_spk`, "
        "runner-up deltas and SYS-18 status at the selected point; and the (a)/(b)/(e) "
        "aggregates in this readout to the extent their selected points move. Re-score rather "
        "than patching individual numbers.")
    add("")
    return "\n".join(lines)


def _append_to_readout(section: str) -> None:
    readout = OUT / "S2_readout.md"
    text = readout.read_text(encoding="utf-8")
    if HEADING in text:
        text = text[:text.index(HEADING)].rstrip() + "\n\n"
    else:
        text = text.rstrip() + "\n\n"
    readout.write_text(text + section.rstrip() + "\n", encoding="utf-8")


def main() -> int:
    measured = [_measure(*case) for case in CASES]
    joint = _joint()
    payload = {
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "delay_step_ms": 0.05,
        "delay_range_ms": [DELAYS_MS[0], DELAYS_MS[-1]],
        "cases": {Path(case["case"]).name: case for case in measured},
        "joint": {"case": joint["case"], "name": joint["name"], "cells": joint["cells"],
                  "global": joint["global"], "per_fc": joint["per_fc"],
                  "fc_800_survives": joint["fc_800_survives"]},
    }
    (OUT / "delay_sweep.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
    section = _section(measured, joint)
    (OUT / "delay_sweep_section.md").write_text(section + "\n", encoding="utf-8")
    _append_to_readout(section)
    print(f"wrote {OUT / 'delay_sweep.json'}, delay_sweep_section.md and appended the section")
    print(f"800 Hz survives free delay: {joint['fc_800_survives']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
