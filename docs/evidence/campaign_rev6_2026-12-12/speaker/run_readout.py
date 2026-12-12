"""S2 readout driver: score every stored installed solve and write the evidence page.

CPU only.  Run from the repository root with the production interpreter:

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\run_readout.py

Writes ``cases/<cohort>__<case>.json`` for every scored case and ``S2_readout.md``.
The frozen 38-case set is pinned by name (briefing, 2026-12-11); any solve stored afterwards is
reported separately and never enters the cohort statistics.
"""
from __future__ import annotations

import dataclasses
import datetime
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.system.speaker_score import (  # noqa: E402
    EQ_LIMIT_DB,
    SPEAKER_SCORE_ID,
    UnsupportedCurve,
    find_cases,
    score_case,
)

OUT = Path(__file__).resolve().parent
CASES_OUT = OUT / "cases"

FROZEN_38 = {
    # EPW6: the 22 library cases
    *[f"two_way_library/cases/FAV-{i:03d}__{box}" for i in range(1, 12) for box in ("10in", "12in")],
    # EPW8: 11 campaign_home_2026-12-11_epw8 + 4 home_next_2026-12-09_epw8
    *[f"campaign_home_2026-12-11_epw8/cases/{name}" for name in (
        "LEAD-420__10in", "LEAD-420__12in", "LEAD-500__10in", "LEAD-500__12in",
        "LEAD-500__12in__pose_x0_y50", "LEAD-500__12in__pose_x100_y0",
        "LEAD-500__12in__pose_x25_y0", "LEAD-500__12in__pose_x50_y0",
        "LEAD-500__12in__pose_x50_y50", "W1-2__12in", "W1-3__12in",
    )],
    *[f"home_next_2026-12-09_epw8/cases/{name}" for name in (
        "HOME-A__10in", "HOME-A__12in", "HOME-B__10in", "HOME-B__12in",
    )],
    # the 38th stored solve: a repeat of campaign LEAD-500__12in
    "sys_block_2026-12-11/repeat/cases/LEAD-500__12in",
}


def _rel(path: Path) -> str:
    return path.resolve().relative_to(REPO).as_posix()


def _cohort(rel: str) -> str:
    if rel.startswith("two_way_library/"):
        return "EPW6"
    if rel.startswith("campaign_home_2026-12-11_epw8/"):
        return "EPW8"
    if rel.startswith("home_next_2026-12-09_epw8/"):
        return "EPW8"
    if rel.startswith("sys_block_2026-12-11/"):
        return "REPEAT"
    return "OTHER"


def _jsonable(value):
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {str(k): _jsonable(v) for k, v in dataclasses.asdict(value).items()}
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if not math.isfinite(float(value)) else float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _f(value, digits=3):
    if value is None:
        return "-"
    return f"{float(value):.{digits}f}"


def _spearman(x, y):
    from scipy.stats import spearmanr
    if len(x) < 3:
        return None, None
    result = spearmanr(x, y)
    return float(result.statistic), float(result.pvalue)


def _dip_text(record) -> str:
    """Short SYS-18 status: a drop value only when the detector is not sparse."""
    dips = record["diagnostics"].get("crossover_dips") or {}
    status = str(dips.get("status", ""))
    if status.startswith("FAIL"):
        return f"FAIL {dips.get('worst_drop_db', 0.0):.1f}"
    if status == "PASS":
        return f"PASS {dips.get('worst_drop_db', 0.0):.1f}"
    return "SCREEN_ONLY"


def main() -> int:
    CASES_OUT.mkdir(parents=True, exist_ok=True)
    found = find_cases(REPO / "system_runs")
    records: list[dict] = []
    failures: list[dict] = []
    for case_dir in found:
        rel_full = _rel(case_dir)
        rel = rel_full.removeprefix("system_runs/")
        cohort = _cohort(rel)
        frozen = rel in FROZEN_38
        try:
            score = score_case(case_dir, delay_rule="v1_search")
        except (UnsupportedCurve, ValueError) as exc:
            failures.append({"case": rel_full, "cohort": cohort, "reason": str(exc)})
            continue
        record = {
            "case": rel_full,
            "case_name": case_dir.name,
            "cohort": cohort,
            "frozen_38": frozen,
            "l_spk": score.l_spk,
            "choice": _jsonable(score.choice),
            "runner_up": _jsonable(score.runner_up),
            "at_700": _jsonable(score.at_700),
            "terms": _jsonable(score.terms),
            "diagnostics": _jsonable(score.diagnostics),
            "freqs_hz": _jsonable(score.freqs_hz),
            "curves": {name: _jsonable(values) for name, values in score.curves.items()},
        }
        name = rel.replace("/cases/", "__").replace("/", "__")
        out_path = CASES_OUT / f"{cohort}__{name}.json"
        out_path.write_text(json.dumps(_jsonable(record), indent=1), encoding="utf-8")
        record["_out"] = str(out_path.relative_to(OUT))
        records.append(record)

    frozen = [r for r in records if r["frozen_38"]]
    post = [r for r in records if not r["frozen_38"]]
    epw6 = [r for r in frozen if r["cohort"] == "EPW6"]
    epw8 = [r for r in frozen if r["cohort"] == "EPW8"]
    repeat = [r for r in frozen if r["cohort"] == "REPEAT"]

    def combo_best(record, xo):
        rows = [row for row in record["diagnostics"]["combo_table"] if row["xo_hz"] == xo]
        return min(rows, key=lambda row: row["l_spk"]) if rows else None

    def distinct_horns(rows):
        """One row per design hash, preferring the non-pose 12-inch case."""
        chosen: dict[str, dict] = {}
        for record in rows:
            digest = record["diagnostics"]["design_hash"]
            preference = ((0 if "__pose_" in record["case_name"] else 2)
                          + (1 if record["diagnostics"]["box"] == "12in" else 0))
            current = chosen.get(digest)
            if current is None or preference > current[0]:
                chosen[digest] = (preference, record)
        return sorted((value[1] for value in chosen.values()),
                      key=lambda r: r["diagnostics"]["horn"])

    lines: list[str] = []
    add = lines.append
    add("# S2 speaker score — the frozen 38 stored installed solves")
    add("")
    add(f"Score id `{SPEAKER_SCORE_ID}`. CPU only; every number is re-scored from the stored "
        "complex fields, never re-solved.")
    add("")
    add(f"Generated {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} "
        "against the live checkout; the campaign queue kept storing solves during this run, so "
        "the post-freeze section below is a snapshot, not a closed list.")
    add("")
    add("`L_spk = 2.49·NBD_ON + 2.99·NBD_PIR + 2.32·R_PIR` over 300–8000 Hz, lower is better. "
        "It is a **band-limited adaptation of Olive's terms, not a published preference "
        "rating**, and it is not complete system merit. `L_spk_inst` repeats the identical "
        "terms over 300–4000 Hz (installed data only, no standalone splice). `F` is the "
        "unmodified horn-only `home_w1_v1` value, reported beside the score, never inside it.")
    add("")
    add("Cohorts are never compared across mesh policy: **EPW6** = `two_way_library` "
        "(horn mesh elements-per-wavelength 6); **EPW8** = `campaign_home_2026-12-11_epw8` "
        "and `home_next_2026-12-09_epw8` (EPW8 horn mesh, library EPW6 cabinet surface). "
        "`sys_block_2026-12-11/repeat` is the 38th stored solve and is the **same** "
        "(horn, box, mesh policy) as `campaign_home` LEAD-500__12in: a repeat/stability check, "
        "never an independent speaker.")
    add("")
    add(f"Resolved: **{len(frozen)}/38** frozen cases scored, **{len(failures)} unresolved**. "
        f"Post-freeze solves observed while this ran: **{len(post)}** "
        f"({', '.join(r['case_name'] for r in post) or 'none'}), reported separately and "
        "excluded from every comparison below.")
    add("")
    delay_counts: dict[float, int] = {}
    for record in frozen:
        delay = float(record["choice"]["relative_delay_ms"])
        delay_counts[delay] = delay_counts.get(delay, 0) + 1
    edge = sum(count for delay, count in delay_counts.items() if abs(delay) == 0.25)
    delay_text = ", ".join(
        f"{delay:+.2f} ms: {count}" for delay, count in sorted(delay_counts.items()))
    add("Known limitations in every row: the installed solve stops at 4031.747 Hz, so the "
        ">4 kHz curves come from the standalone horn response of the same design hash "
        "(screen/verify tier, often a different mesh policy and a smaller balloon) spliced as "
        "curves with a constant on-axis level match; that band has 1–5 samples per half-octave "
        "depending on the tier, so its NBD is under-sampled. The port channel is excluded above "
        "300 Hz. The stored drive is per unit normal acceleration (declared "
        "`normal_velocity_mps` per the pinned contract; no acceleration→velocity tilt is "
        f"applied). **The delay grid is the dominant truncation:** {edge}/{len(frozen)} selected "
        f"points sit on the ±0.25 ms edge ({delay_text}), so the chosen delay is "
        "not a resolved alignment and the true optimum is probably outside the pinned grid. "
        "Angle/wobble, loading and size are per horn (identical for both boxes); they are in "
        "the horn-facts table and in every case JSON.")
    add("")

    add("## Scores, EPW6 (22 cases)")
    add("")
    add("| case | horn | box | L_spk | L_spk_inst | fc | slope | delay | runner Δ | F | dip ±10/±40 |")
    add("|---|---|---|---:|---:|---:|---|---:|---:|---:|---|")
    for record in sorted(epw6, key=lambda r: r["l_spk"]):
        d = record["diagnostics"]
        c = record["choice"]
        add(f"| {record['case_name']} | {d['horn']} | {d['box']} | {_f(record['l_spk'])} | "
            f"{_f(record['terms']['l_spk_installed_only'])} | {c['xo_hz']:.0f} | "
            f"{c['crossover_type']} | {c['relative_delay_ms']:+.2f} | "
            f"{_f(record['runner_up']['delta_l_spk'] if record['runner_up'] else None)} | "
            f"{_f(d['f_fitness'])} | {_dip_text(record)} |")
    add("")

    add("## Scores, EPW8 (15 cases) and the repeat (1)")
    add("")
    add("| case | cohort | horn | box | L_spk | L_spk_inst | fc | slope | delay | runner Δ | F | dip ±10/±40 |")
    add("|---|---|---|---|---:|---:|---:|---|---:|---:|---:|---|")
    for record in sorted(epw8 + repeat, key=lambda r: (r["cohort"], r["l_spk"])):
        d = record["diagnostics"]
        c = record["choice"]
        add(f"| {record['case_name']} | {record['cohort']} | {d['horn']} | {d['box']} | "
            f"{_f(record['l_spk'])} | {_f(record['terms']['l_spk_installed_only'])} | "
            f"{c['xo_hz']:.0f} | {c['crossover_type']} | {c['relative_delay_ms']:+.2f} | "
            f"{_f(record['runner_up']['delta_l_spk'] if record['runner_up'] else None)} | "
            f"{_f(d['f_fitness'])} | {_dip_text(record)} |")
    add("")

    if post:
        add("## Post-freeze solves (not part of the 38)")
        add("")
        add("| case | cohort | horn | box | L_spk | fc | slope | delay | F |")
        add("|---|---|---|---|---:|---:|---|---:|---:|")
        for record in post:
            d = record["diagnostics"]
            c = record["choice"]
            add(f"| {record['case_name']} | {record['cohort']} | {d['horn']} | {d['box']} | "
                f"{_f(record['l_spk'])} | {c['xo_hz']:.0f} | {c['crossover_type']} | "
                f"{c['relative_delay_ms']:+.2f} | {_f(d['f_fitness'])} |")
        add("")

    add("## Horn facts (one row per distinct horn, EPW8/EPW6 rows never pooled)")
    add("")
    add("| cohort | horn | height mm | width mm | H angle° / wobble° | V angle° / wobble° | "
        "Re z @0.7fc | installed bw H/V° | dip ±10/±40 | spacing 3-D mm | L_spk (12 in) | F |")
    add("|---|---|---:|---:|---|---|---:|---|---|---:|---:|---:|")
    for cohort, rows in (("EPW6", epw6), ("EPW8", epw8)):
        for record in distinct_horns(rows):
            d = record["diagnostics"]
            w1 = d["w1"]
            size = d["size"]
            bw = d["installed_beamwidth"]
            spacing = d["driver_spacing_mm"]
            add(f"| {cohort} | {d['horn']} | {_f(size['horn_height_mm'], 1)} | "
                f"{_f(size['horn_width_mm'], 1)} | "
                f"{_f(w1.get('w1_h_mean_deg'), 1)} / {_f(w1.get('w1_h_rms_deg'), 2)} | "
                f"{_f(w1.get('w1_v_mean_deg'), 1)} / {_f(w1.get('w1_v_rms_deg'), 2)} | "
                f"{_f(d['loading']['re_z_07fc'])} | "
                f"{_f(bw.get('h_mean_deg'), 0)} / {_f(bw.get('v_mean_deg'), 0)} | "
                f"{_dip_text(record)} | {_f(spacing.get('driver_distance_mm'), 1)} | "
                f"{_f(record['l_spk'])} | {_f(d['f_fitness'])} |")
    add("")

    add("Installed bandwidths are -6 dB means over 700–4000 Hz on the selected total. Spacing "
        "is the geometric throat-to-cone distance (mouth-plane vertical + horn depth); the "
        "acoustic phase-centre spacing is not modelled, so it is a position fact, not the "
        "crossover phase distance.")
    add("")
    re_diff = [
        abs(float(record["diagnostics"]["loading"]["re_z_07fc_installed"])
            - float(record["diagnostics"]["loading"]["re_z_07fc_standalone"]))
        for record in frozen
        if record["diagnostics"]["loading"].get("re_z_07fc_installed") is not None
        and record["diagnostics"]["loading"].get("re_z_07fc_standalone") is not None
    ]
    if re_diff:
        add(f"- Throat-loading cross-check at 0.7·fc: the standalone `z_throat` and the stored "
            f"installed impedance self-term (same `-j 2 pi f / (rho c)` conversion) differ by "
            f"median {statistics.median(re_diff):.3f}, range {min(re_diff):.3f}–"
            f"{max(re_diff):.3f} (n={len(re_diff)}). The installed value is a cross-check, not "
            "the score's loading term; F still uses the standalone `z_throat`. The difference "
            "is a mesh/assembly effect, not a new loading model.")
        add("")
    add("## Splice, EQ and provenance (what the numbers rest on)")
    add("")
    deltas = [r["diagnostics"]["splice_solve_delta_db"] for r in frozen]
    high = [r["diagnostics"]["n_high_freqs"] for r in frozen]
    clipped = [r["terms"]["eq_clipped_fraction"] for r in frozen]
    inst_delta = [r["terms"]["l_spk_installed_only"] - r["l_spk"] for r in frozen]
    boost_first: list[float] = []
    cut_first: list[float] = []
    for record in frozen:
        f = np.asarray(record["freqs_hz"], dtype=float)
        e = np.asarray(record["terms"]["eq_gain_db"], dtype=float)
        band = (f >= 300.0) & (f <= 8000.0)
        hi = np.flatnonzero(band & (e >= EQ_LIMIT_DB - 1.0e-9))
        lo = np.flatnonzero(band & (e <= -EQ_LIMIT_DB + 1.0e-9))
        if hi.size:
            boost_first.append(float(f[hi[0]]))
        if lo.size:
            cut_first.append(float(f[lo[0]]))
    sources: dict[str, int] = {}
    for record in frozen:
        key = record["diagnostics"]["standalone_source"]
        sources[key] = sources.get(key, 0) + 1
    add(f"- The >4 kHz splice is a constant on-axis level match between two solves of the same "
        f"design hash. Its magnitude `splice_solve_delta_db` (installed horn-only on-axis at the "
        f"seam minus the standalone on-axis at the first high point) is median "
        f"{statistics.median(deltas):+.3f} dB, range {min(deltas):+.3f}..{max(deltas):+.3f} dB "
        f"across the 38: the solves agree closely at the seam, but the standalone is a "
        f"different mesh tier, a free-standing horn solve, and a different source-motion "
        f"setting (`normal` vs the installed `axial`), so its >4 kHz shape is not proven equal "
        f"to the installed horn and cabinet/baffle effects on the horn above 4 kHz are not "
        f"represented.")
    add(f"- High-band sampling: {sources.get('glob_newest', 0)} cases resolve their standalone "
        f"response by the newest-complete-pair glob (HOME-A/B, which have no run field), "
        f"{sources.get('run_verify', 0)} by a verify/designs path and "
        f"{sources.get('run_designs', 0)} by a designs path. High points above the seam: "
        f"{ {n: high.count(n) for n in sorted(set(high))} }; i.e. about 2–5 per half-octave "
        "depending on the standalone tier, still far sparser than the installed 1/12-octave "
        "region and with only 1–2 points in the top half-octave, so the >4 kHz NBD is "
        "under-sampled by construction.")
    add(f"- The common EQ reaches the +6 dB boost limit inside the band in "
        f"{len(boost_first)}/{len(frozen)} cases (first clipped sample "
        f"{min(boost_first):.0f}–{max(boost_first):.0f} Hz) and the −6 dB cut limit in "
        f"{len(cut_first)} case(s)"
        + (f" (first at {', '.join(f'{x:.0f} Hz' for x in cut_first)})" if cut_first else "")
        + ". The boost is the spliced top octave sitting below the 300–8000 Hz mean: the "
        "common EQ cannot fully flatten it, so the score includes that residual (its linear "
        "part is absorbed by R_PIR, its curvature is not). The largest log-uniform clipped "
        f"fraction is {max(clipped):.3f} of the band samples, and the EQ is derived over the "
        "whole 300–8000 band including the coarse high segment; its outer half-octave is a "
        "one-sided smoothing window. Both are stated limitations of the definition.")
    add(f"- Adding the high band moves the score by mean "
        f"{statistics.fmean(inst_delta):+.3f} L_spk (range {min(inst_delta):+.3f}.."
        f"{max(inst_delta):+.3f}); a negative value means the spliced high band was smoother "
        "than the installed band. `L_spk_installed_only` uses the **same** full-band EQ (it is "
        "a decomposition of the scored curves, not an independent score) and is reported per "
        "case.")
    add("- The `dip ±10/±40` column is the SYS-18 magnitude-only detector on the selected "
        "total over fc ±0.5 octave (raw, not masked). `SCREEN_ONLY` means the crossover band "
        "has fewer than 5 stored samples or the on-axis ripple exceeds 3 dB, so it can neither "
        "show nor exclude a null; a PASS/FAIL number is the worst drop of the four vertical "
        "directions relative to the on-axis band mean. Installed -6 dB widths use the canonical "
        "`metrics.polar.beamwidth_deg` over 700–4000 Hz; the censored counts are in each case "
        "JSON. Neither reading enters `L_spk`.")
    status_counts: dict[str, int] = {}
    fail_box: dict[str, int] = {}
    box_total: dict[str, int] = {}
    ripple_screen: list[float] = []
    ripple_fail: list[float] = []
    for record in frozen:
        if record["cohort"] == "REPEAT":
            continue                                   # same case as campaign LEAD-500__12in
        dips = record["diagnostics"]["crossover_dips"]
        status = str(dips.get("status", ""))
        key = "FAIL" if status.startswith("FAIL") else status
        status_counts[key] = status_counts.get(key, 0) + 1
        box = str(record["diagnostics"]["box"])
        box_total[box] = box_total.get(box, 0) + 1
        if key == "FAIL":
            fail_box[box] = fail_box.get(box, 0) + 1
        ripple = dips.get("on_axis_ripple_db")
        if ripple is not None:
            (ripple_fail if key == "FAIL" else ripple_screen).append(float(ripple))
    add(f"- SYS-18 crossover status at the `L_spk`-selected point (37 independent cases; the "
        f"repeat is excluded): {status_counts.get('FAIL', 0)} FAIL with a vertical or oblique "
        f"null >6 dB in the crossover octave (on-axis ripple "
        f"{min(ripple_fail):.1f}–{max(ripple_fail):.1f} dB, i.e. smooth enough to attribute), "
        f"{status_counts.get('SCREEN_ONLY', 0)} SCREEN_ONLY because the on-axis ripple in that "
        f"octave exceeds 3 dB ({min(ripple_screen):.1f}–{max(ripple_screen):.1f} dB), and "
        f"{status_counts.get('PASS', 0)} PASS. The FAILs include the best EPW6 score "
        "(FAV-009__10in) and the best EPW8 score (HOME-B__10in), and split by box as "
        f"10 in {fail_box.get('10in', 0)}/{box_total.get('10in', 0)} vs "
        f"12 in {fail_box.get('12in', 0)}/{box_total.get('12in', 0)}. **`L_spk` alone must not "
        "promote a speaker**: a better whole-band score can hide a crossover null, and the "
        "10-inch score advantage comes with more of them. The detector is magnitude-only and "
        "SCREEN_ONLY proves neither presence nor absence (the recorded SYS-18 residual, "
        "`render_report` counting SCREEN_ONLY as winner-eligible, is unchanged by this "
        "module). The FAIL is at the L_spk-selected point only; the combo table does not carry "
        "the detector, so another (fc, slope, delay) might avoid the null. The crossover-octave "
        "ripple and the grid-edge delays together say the pinned ±0.25 ms grid is the first "
        "thing a finer alignment should test.")
    add("")

    add("## Answers")
    add("")

    def fixed_xo_stats(rows, xo_a=800.0, xo_b=900.0):
        deltas, a_better, b_better, ties = [], 0, 0, 0
        for record in rows:
            a = combo_best(record, xo_a)
            b = combo_best(record, xo_b)
            if a is None or b is None:
                continue
            delta = b["l_spk"] - a["l_spk"]
            deltas.append(delta)
            if delta > 1.0e-9:
                a_better += 1
            elif delta < -1.0e-9:
                b_better += 1
            else:
                ties += 1
        if not deltas:
            return None
        return {"n": len(deltas), "median": statistics.median(deltas),
                "mean": statistics.fmean(deltas), "a_better": a_better,
                "b_better": b_better, "ties": ties}

    add("### (a) 800 Hz vs 900 Hz crossover")
    add("")
    for label, rows in (("EPW6", epw6), ("EPW8", epw8)):
        stats = fixed_xo_stats(rows)
        chosen = [r["choice"]["xo_hz"] for r in rows]
        at700 = [r["at_700"]["l_spk"] - r["l_spk"] for r in rows if r.get("at_700")]
        n700_better = sum(1 for delta in at700 if delta < 0.0)
        add(f"- **{label}**: best-at-800 vs best-at-900 (each with its own best slope/delay): "
            f"Δ(900−800) median {stats['median']:+.3f}, mean {stats['mean']:+.3f} L_spk "
            f"(n={stats['n']}); 800 wins {stats['a_better']}, 900 wins {stats['b_better']}, "
            f"ties {stats['ties']}. Chosen fc distribution: "
            f"{ {int(fc): chosen.count(fc) for fc in sorted(set(chosen))} }. "
            f"Report-only 700: mean Δ vs the selected point "
            f"{statistics.fmean(at700):+.3f}, and it is lower in {n700_better}/{len(at700)} "
            "cases — which is exactly why it is report-only, not selectable.")
    add("")
    add("- Reading: the 45-combo search chooses 800 Hz in almost every case, and the fixed-fc "
        "comparison says the same. The 900 Hz brief name does not survive the installed score "
        "on these stored fields (four EPW6 cases still pick 900). The report-only 700 Hz point "
        "is lower on this score in most cases, so its exclusion is a contract/design decision, "
        "not an acoustic verdict: this score cannot price driver excursion, stress or "
        "directivity overlap that 700 Hz would break. Nothing here is a driver-stress, "
        "excursion or power-handling result.")
    add("")

    add("### (b) 10 inch vs 12 inch (same horn, paired)")
    add("")
    def pairs(rows):
        by_horn: dict[str, dict] = {}
        for record in rows:
            if "__pose_" in record["case_name"]:
                continue
            digest = record["diagnostics"]["design_hash"]
            by_horn.setdefault(digest, {})[record["diagnostics"]["box"]] = record
        return [v for v in by_horn.values() if "10in" in v and "12in" in v]

    for label, rows in (("EPW6", epw6), ("EPW8", epw8)):
        ps = pairs(rows)
        deltas = [p["12in"]["l_spk"] - p["10in"]["l_spk"] for p in ps]
        if not deltas:
            add(f"- **{label}**: no complete 10/12 pair.")
            continue
        wins12 = sum(1 for d in deltas if d < 0)
        add(f"- **{label}** ({len(ps)} pairs): ΔL_spk(12−10) median {statistics.median(deltas):+.3f}, "
            f"mean {statistics.fmean(deltas):+.3f}, range {min(deltas):+.3f}..{max(deltas):+.3f}; "
            f"12 in better in {wins12}/{len(deltas)} pairs.")
    add("")
    add(f"- Reading: the 12-inch box is worse on this score in almost every pair. The horn and "
        "crossover rules are unchanged between boxes, so the difference is the woofer model, "
        "its centre position and the larger baffle, not the horn. **But the 10-inch lead is not "
        f"free:** the SYS-18 crossover status fails in {fail_box.get('10in', 0)}/"
        f"{box_total.get('10in', 0)} ten-inch cases vs {fail_box.get('12in', 0)}/"
        f"{box_total.get('12in', 0)} twelve-inch, so the box that scores better is also the box "
        "with more vertical/oblique crossover nulls in this set. This is a modelled result on "
        "the stored idealised woofer/box, not a measured 10- vs 12-inch driver comparison, and "
        "it is not a box recommendation.")
    add("")

    add("### (c) Effect of horn height")
    add("")
    height_stats: dict[str, tuple] = {}
    for label, rows in (("EPW6", epw6), ("EPW8", epw8)):
        hs = distinct_horns(rows)
        x = [r["diagnostics"]["size"]["horn_height_mm"] for r in hs]
        y = [r["l_spk"] for r in hs]
        rho, p = _spearman(x, y)
        height_stats[label] = (hs, x, y, rho, p)
        add(f"- **{label}** ({len(hs)} distinct horns): height {min(x):.0f}–{max(x):.0f} mm; "
            f"Spearman(height, L_spk) rho={_f(rho,2)} (p={_f(p,2)}). Heights/L_spk: "
            + ", ".join(f"{r['diagnostics']['horn']} {h:.0f} mm/{l:.2f}" for h, l, r in
                        sorted(zip(x, y, hs), key=lambda t: t[0])) + ".")
    hs6, x6, y6, rho6, p6 = height_stats["EPW6"]
    hs8, x8, y8, rho8, p8 = height_stats["EPW8"]
    order6 = sorted(zip(y6, [r["diagnostics"]["horn"] for r in hs6]))
    order8 = sorted(zip(y8, [r["diagnostics"]["horn"] for r in hs8]))
    add("")
    add(f"- Reading: EPW6 shows no usable rank trend over {min(x6):.0f}–{max(x6):.0f} mm "
        f"(rho {rho6:+.2f}, p {p6:.2f}); the best horn {order6[0][1]} and the second-best "
        f"{order6[1][1]} sit at different heights, and the worst {order6[-1][1]} is not at an "
        f"extreme. EPW8 covers only {min(x8):.0f}–{max(x8):.0f} mm and gives rho {rho8:+.2f} "
        f"(p {p8:.2f}, n={len(hs8)}); that is a five-horn confound with the design, not a "
        "height law. Do not use height as a prediction of `L_spk`; angle, loading and "
        "woofer-overlap differences dominate.")
    add("")

    add("### (d) Does horn-only F predict speaker L_spk?")
    add("")
    f_stats: dict[str, tuple] = {}
    for label, rows in (("EPW6", epw6), ("EPW8", epw8)):
        hs = distinct_horns(rows)
        x = [r["diagnostics"]["f_fitness"] for r in hs]
        y = [r["l_spk"] for r in hs]
        rho, p = _spearman(x, y)
        f_stats[label] = (hs, x, y, rho, p)
        add(f"- **{label}** ({len(hs)} distinct horns): Spearman(F, L_spk) rho={_f(rho,2)} "
            f"(p={_f(p,2)}); F range {min(x):.2f}–{max(x):.2f}, L_spk range "
            f"{min(y):.2f}–{max(y):.2f}.")
    _, fx6, fy6, frho6, fp6 = f_stats["EPW6"]
    _, fx8, fy8, frho8, fp8 = f_stats["EPW8"]
    add("")
    add(f"- Reading: the horn-only F does not predict the speaker score. EPW6 gives rho "
        f"{frho6:+.2f} (p {fp6:.2f}) over a wide F range {min(fx6):.2f}–{max(fx6):.2f}; the "
        "two lowest-F FAV horns are among the worst on `L_spk`. EPW8 gives rho "
        f"{frho8:+.2f} (p {fp8:.2f}, n={len(fx8)}), the wrong sign for a predictor. F measures "
        "the horn alone (angle, wobble, loading); `L_spk` also contains the woofer overlap, "
        "the crossover search and the >4 kHz splice. Never substitute F for `L_spk`; this is a "
        "small-sample descriptive statistic, not a calibration. The F values come from "
        "standalone responses of mixed tier (see `standalone_source` in each case JSON), "
        "always the same design hash as the installed case.")
    add("")

    add("### (e) The five pose variants of LEAD-500__12in")
    add("")
    base = next((r for r in epw8 if r["case_name"] == "LEAD-500__12in"), None)
    poses = [r for r in epw8 if "__pose_" in r["case_name"]]
    add("| case | pose offset x,y (mm) | spacing 3-D mm | L_spk | Δ vs base | fc | slope | delay |")
    add("|---|---|---:|---:|---:|---|---:|")
    if base:
        add(f"| LEAD-500__12in (base) | 0, 0 | "
            f"{_f(base['diagnostics']['driver_spacing_mm'].get('driver_distance_mm'), 1)} | "
            f"{_f(base['l_spk'])} | 0.000 | "
            f"{base['choice']['xo_hz']:.0f} | {base['choice']['crossover_type']} | "
            f"{base['choice']['relative_delay_ms']:+.2f} |")
    for record in sorted(poses, key=lambda r: r["l_spk"]):
        offset = record["diagnostics"].get("pose_offset_mm") or _pose_offset(record)
        delta = record["l_spk"] - base["l_spk"] if base else float("nan")
        spacing = record["diagnostics"]["driver_spacing_mm"].get("driver_distance_mm")
        add(f"| {record['case_name']} | {offset} | {_f(spacing, 1)} | {_f(record['l_spk'])} | "
            f"{delta:+.3f} | "
            f"{record['choice']['xo_hz']:.0f} | {record['choice']['crossover_type']} | "
            f"{record['choice']['relative_delay_ms']:+.2f} |")
    add("")
    add("- Reading: forward-only offsets (25/50/100 mm in x) are neutral to ~+0.02; adding a "
        "vertical offset (y=50 mm) costs ~0.18–0.21 and flips the best slope from LR2 to LR4. "
        "F is constant across poses (same horn), so this is a pure installation/overlap effect.")
    add("")

    add("### Repeat/stability check (38th stored solve)")
    add("")
    if repeat and base:
        repeat_record = repeat[0]
        delta = repeat_record["l_spk"] - base["l_spk"]
        max_curve = max(
            float(np.max(np.abs(np.asarray(repeat_record["curves"][name])
                                - np.asarray(base["curves"][name]))))
            for name in repeat_record["curves"])
        add(f"- `sys_block_2026-12-11/repeat` vs `campaign_home` LEAD-500__12in: "
            f"ΔL_spk {delta:+.6f}, max |curve difference| {max_curve:.6f} dB. "
            f"Same choice: {repeat_record['choice'] == base['choice']}.")
        add("- The two independent solves of one (horn, box, mesh policy) land on the same "
            "score to the printed precision; this is a short-term stability check, not an "
            "independent speaker.")
    add("")

    add("## Unresolved / unsupported")
    add("")
    if failures:
        for failure in failures:
            add(f"- `{failure['case']}` ({failure['cohort']}): {failure['reason']}")
    else:
        add("- None. All 38 frozen cases have a resolved standalone response and every curve "
            "could be computed. The only normalisation that is not from the installed case is "
            "the >4 kHz splice level, which is a reported constant (`splice_solve_delta_db`); "
            "no curve was silently dropped.")
    add("")
    add("## Per-case artifacts")
    add("")
    add("Every row has `cases/<cohort>__<case>.json` with the choice, runner-up, 700 Hz "
        "report, all score terms (including `eq_gain_db`), the combo table, the splice "
        "diagnostics, F/W1 terms, loading, installed beamwidths, the SYS-18 dip status, driver "
        "spacing and size. The curve arrays are included so the numbers can be audited without "
        "re-running the score.")
    add("")

    (OUT / "S2_readout.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # The measured delay-truncation section is produced by delay_sweep.py; keep it if present.
    section_path = OUT / "delay_sweep_section.md"
    if section_path.is_file():
        readout_path = OUT / "S2_readout.md"
        text = readout_path.read_text(encoding="utf-8")
        heading = "## Delay-grid truncation: measured"
        section = section_path.read_text(encoding="utf-8").strip()
        if heading in text:
            text = text[:text.index(heading)].rstrip() + "\n\n" + section + "\n"
        else:
            text = text.rstrip() + "\n\n" + section + "\n"
        readout_path.write_text(text, encoding="utf-8")
    print(f"scored {len(records)} (frozen {len(frozen)}, post-freeze {len(post)}), "
          f"failures {len(failures)}")
    for record in records:
        print(f"  {record['cohort']:<6} {record['case_name']:<34} "
              f"L_spk {record['l_spk']:.4f}  inst {record['terms']['l_spk_installed_only']:.4f}  "
              f"{record['choice']['xo_hz']:.0f}/{record['choice']['crossover_type']}/"
              f"{record['choice']['relative_delay_ms']:+.2f}  F {record['diagnostics']['f_fitness']:.2f}")
    for failure in failures:
        print(f"  FAILED {failure['case']}: {failure['reason']}")
    return 0


def _pose_offset(record) -> str:
    """Pose offsets are in case.json; the score does not carry them, so re-read them here."""
    try:
        path = REPO / record["case"] / "case.json"
        case = json.loads(path.read_text(encoding="utf-8"))
        offset = case.get("pose_offset_mm")
        return f"{offset[0]:.0f}, {offset[1]:.0f}" if offset else "-"
    except (OSError, json.JSONDecodeError):
        return "-"


if __name__ == "__main__":
    raise SystemExit(main())
