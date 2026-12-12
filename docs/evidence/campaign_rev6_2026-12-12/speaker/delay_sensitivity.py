"""Widened-delay sensitivity, kappa sensitivity and field-derived nominal (S2, DIAGNOSTIC).

This is **not** the contract score.  The contract (`score_case` defaults, §3.2 nominal 0.0 and
the +-0.25 ms residual) and `S2_readout.md` are untouched.  This script re-scores the frozen
cohort with `delay_offsets_ms` = -1.5..+1.5 in 0.05 ms steps (fc 5 x slope 3 unchanged), then:

* reports the cohort aggregates old (zero grid) vs new (wide grid);
* recomputes kappa on the 15 EPW8 calibration cases (report only; the frozen KAPPA and its
  digest in `search/speaker_fitness.py` are not touched);
* computes each driver's own on-axis group delay at the selected fc from the stored complex
  fields and compares the nominal with the measured optimum.

Per-case results are cached under `delay_sensitivity_cases/` and keyed by the score module
sha256, so an interrupted run resumes and a changed score invalidates the cache.

Run from the repository root:

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\delay_sensitivity.py
"""
from __future__ import annotations

import dataclasses
import datetime
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
if str(OUT) not in sys.path:
    sys.path.insert(0, str(OUT))
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.meh import dsp as meh_dsp  # noqa: E402
from hornlab_search.search import speaker_fitness as sf  # noqa: E402
from hornlab_search.system import speaker_score as ss  # noqa: E402
from run_readout import FROZEN_38  # noqa: E402

WIDE_OFFSETS = tuple(round(-1.5 + 0.05 * index, 10) for index in range(61))
assert len(WIDE_OFFSETS) == 61 and WIDE_OFFSETS[0] == -1.5 and WIDE_OFFSETS[-1] == 1.5
CACHE_DIR = OUT / "delay_sensitivity_cases"
POST_FREEZE = (
    "campaign_home_2026-12-11_epw8/cases/0523bad3409d__12in",
    "campaign_home_2026-12-11_epw8/cases/4086770a3c43__12in",
    "campaign_home_2026-12-11_epw8/cases/5f97d52b0b2d__12in",
    "campaign_home_2026-12-11_epw8/cases/7b8c0a55d1f3__12in",
    "campaign_home_2026-12-11_epw8/cases/8cebebf89fe7__12in",
)
NOMINAL_CASES = (
    "two_way_library/cases/FAV-009__10in",
    "two_way_library/cases/FAV-001__12in",
    "two_way_library/cases/FAV-010__12in",
    "home_next_2026-12-09_epw8/cases/HOME-B__10in",
    "campaign_home_2026-12-11_epw8/cases/LEAD-420__12in",
    "campaign_home_2026-12-11_epw8/cases/7b8c0a55d1f3__12in",
)
HEADING = "## Widened-delay sensitivity (diagnostic)"


def _module_sha() -> str:
    return hashlib.sha256(Path(ss.__file__).read_bytes()).hexdigest()[:16]


GRID_SIGNATURE = {
    "n_offsets": len(WIDE_OFFSETS),
    "first_ms": WIDE_OFFSETS[0],
    "last_ms": WIDE_OFFSETS[-1],
    "step_ms": 0.05,
    "score_id": ss.SPEAKER_SCORE_ID,
    "module_sha": _module_sha(),
}


def _jsonable(value):
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {str(k): _jsonable(v) for k, v in dataclasses.asdict(value).items()}
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if not math.isfinite(float(value)) else float(value)
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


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


def _stored_map() -> dict[str, dict]:
    out = {}
    for path in sorted((OUT / "cases").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        out[str(record["case"])] = record
    return out


def _cache_path(rel: str) -> Path:
    return CACHE_DIR / (rel.replace("/", "__") + ".json")


def _collect(rel: str) -> dict:
    cache = _cache_path(rel)
    if cache.is_file():
        try:
            payload = json.loads(cache.read_text(encoding="utf-8"))
            if payload.get("grid_signature") == GRID_SIGNATURE:
                return payload
        except (OSError, json.JSONDecodeError):
            pass
    case_dir = REPO / "system_runs" / rel
    score = ss.score_case(case_dir, report_700=False, delay_rule="v1_search",
                          delay_offsets_ms=WIDE_OFFSETS)
    payload = {
        "case": "system_runs/" + rel,
        "case_name": case_dir.name,
        "cohort": _cohort(rel),
        "frozen_38": rel in FROZEN_38,
        "grid_signature": GRID_SIGNATURE,
        "l_spk": float(score.l_spk),
        "choice": _jsonable(score.choice),
        "runner_up": _jsonable(score.runner_up),
        "terms": {"l_spk_installed_only": float(score.terms["l_spk_installed_only"])},
        "diagnostics": {
            "f_fitness": float(score.diagnostics["f_fitness"]),
            "crossover_dips": _jsonable(score.diagnostics["crossover_dips"]),
            "combo_table": _jsonable(score.diagnostics["combo_table"]),
            "design_hash": score.diagnostics.get("design_hash"),
            "horn": score.diagnostics.get("horn"),
            "box": score.diagnostics.get("box"),
        },
    }
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(_jsonable(payload), indent=1), encoding="utf-8")
    return payload


def _iqr(values) -> float:
    data = np.asarray(values, dtype=float)
    return float(np.percentile(data, 75) - np.percentile(data, 25))


def _spearman(x, y):
    from scipy.stats import spearmanr
    result = spearmanr(x, y)
    return float(result.statistic), float(result.pvalue)


def _distinct(rows: list[dict]) -> list[dict]:
    chosen: dict[str, tuple[int, dict]] = {}
    for row in rows:
        if row["cohort"] == "REPEAT":
            continue
        digest = row["new"]["diagnostics"]["design_hash"]
        preference = ((0 if "__pose_" in row["case_name"] else 2)
                      + (1 if row["new"]["diagnostics"]["box"] == "12in" else 0))
        current = chosen.get(digest)
        if current is None or preference > current[0]:
            chosen[digest] = (preference, row)
    return sorted((value[1] for value in chosen.values()),
                  key=lambda row: str(row["new"]["diagnostics"]["horn"]))


def _best_at(combo_table: list[dict], xo_hz: float) -> dict | None:
    rows = [row for row in combo_table if float(row["xo_hz"]) == float(xo_hz)]
    return min(rows, key=lambda row: row["l_spk"]) if rows else None


def _fmt(value, digits=3):
    if value is None:
        return "-"
    return f"{float(value):.{digits}f}"


def _dip_status(record: dict) -> str:
    status = str(record["diagnostics"]["crossover_dips"].get("status", ""))
    if status.startswith("FAIL"):
        return "FAIL"
    return status


def _nominal_case(rel: str, chosen_fc: float, chosen_slope: str) -> dict:
    case_dir = REPO / "system_runs" / rel
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    with np.load(case_dir / "fields.npz") as z:
        freqs = np.asarray(z["freqs_hz"], dtype=float)
        angles = np.asarray(z["angles_deg"], dtype=float)
        tags = [int(tag) for tag in np.asarray(z["channel_tags"]).ravel()]
        pressure = np.asarray(z["pressure"])
    i0 = int(np.argmin(np.abs(angles)))
    p_horn = pressure[:, tags.index(ss.HORN_TAG), 0, i0].astype(np.complex128)
    p_woofer = pressure[:, tags.index(ss.WOOFER_TAG), 0, i0].astype(np.complex128)

    def group_delay_ms(p: np.ndarray, fraction: float = 1.0 / 3.0) -> float:
        lo, hi = chosen_fc * 2.0 ** (-fraction / 2.0), chosen_fc * 2.0 ** (fraction / 2.0)
        mask = (freqs >= lo) & (freqs <= hi)
        if np.count_nonzero(mask) < 4:
            order_idx = np.argsort(np.abs(freqs - chosen_fc))[:5]
            mask = np.zeros(freqs.shape, dtype=bool)
            mask[order_idx] = True
        ff = freqs[mask]
        phase = np.unwrap(np.angle(p[mask]))
        slope = float(np.polyfit(2.0 * np.pi * ff, phase, 1)[0])
        return -slope * 1000.0                     # exp(+j*omega*t): phase = -omega*tau

    tau_horn = group_delay_ms(p_horn)
    tau_woofer = group_delay_ms(p_woofer)
    nominal = tau_horn - tau_woofer
    nominals = []
    for fraction in (1.0 / 6.0, 1.0 / 3.0, 2.0 / 3.0):
        nominals.append(group_delay_ms(p_horn, fraction) - group_delay_ms(p_woofer, fraction))
    nearest = int(np.argmin(np.abs(freqs - chosen_fc)))
    phase_diff = float(np.angle(p_horn[nearest] / p_woofer[nearest]))
    phase_delay = phase_diff / (2.0 * np.pi * float(freqs[nearest])) * 1000.0

    # The filters' own group-delay difference at fc, same exp(+j omega t) convention.
    fine = np.linspace(chosen_fc * 0.85, chosen_fc * 1.15, 201)
    order = ss.dsp.LR_ORDERS[chosen_slope]
    gd = {}
    for kind in ("lp", "hp"):
        phase = np.unwrap(np.angle(meh_dsp.lr(fine, chosen_fc, order, kind)))
        gd[kind] = -float(np.polyfit(2.0 * np.pi * fine, phase, 1)[0]) * 1000.0
    translation = case.get("horn_translation_m") or [0.0, 0.0, 0.0]
    return {
        "case": rel,
        "case_name": case_dir.name,
        "fc_hz": float(chosen_fc),
        "crossover_type": str(chosen_slope),
        "tau_horn_ms": float(tau_horn),
        "tau_woofer_ms": float(tau_woofer),
        "nominal_ms": float(nominal),
        "nominal_opposite_ms": float(-nominal),
        "nominal_by_window_ms": [float(value) for value in nominals],
        "gd_window_spread_ms": float(max(nominals) - min(nominals)),
        "phase_delay_ms": float(phase_delay),
        "phase_at_hz": float(freqs[nearest]),
        "filter_gd_hp_ms": float(gd["hp"]),
        "filter_gd_lp_ms": float(gd["lp"]),
        "filter_gd_diff_ms": float(gd["hp"] - gd["lp"]),
        "horn_depth_ms": float(-float(translation[2]) / 343.0 * 1000.0),
    }


def _write_doc(rows: list[dict], post: list[dict], stored: dict[str, dict]) -> str:
    lines: list[str] = []
    add = lines.append
    add("# Widened-delay sensitivity (DIAGNOSTIC, not the contract score)")
    add("")
    add(f"Generated {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}. "
        "The contract score is unchanged: `score_case` defaults to nominal 0.0 with the "
        "±0.25 ms residual, and `S2_readout.md`'s numbers are untouched. This page re-scores the "
        "frozen cohort with `delay_offsets_ms` = −1.5..+1.5 ms in 0.05 ms steps, fc and slope "
        "unchanged (5 × 3), using the same installed sum, curve, EQ and splice machinery. "
        "Every number here is diagnostic evidence for the nominal/residual decision. The "
        "`sys_block` repeat is scored and listed but excluded from the cohort aggregates (same "
        "speaker as the campaign LEAD-500__12in), as in `S2_readout.md`; the independent counts "
        "below are therefore 37 frozen cases plus 5 post-freeze.")
    add("")

    frozen = [row for row in rows if row["cohort"] != "REPEAT"]
    epw6 = [row for row in frozen if row["cohort"] == "EPW6"]
    epw8 = [row for row in frozen if row["cohort"] == "EPW8"]

    # (a) interior vs edge.
    def edge_count(group):
        return sum(1 for row in group
                   if abs(float(row["new"]["choice"]["relative_delay_ms"])) >= 1.5 - 1.0e-9)
    inside = sum(1 for row in frozen
                 if abs(float(row["new"]["choice"]["relative_delay_ms"])) <= 0.25 + 1.0e-9)
    add("## Verdicts")
    add("")
    add(f"- **(a) interior vs edge** — {edge_count(frozen)}/{len(frozen)} widened-grid selected "
        f"points sit on the ±1.5 ms sweep edge and **{len(frozen) - edge_count(frozen)}/"
        f"{len(frozen)} are interior** (EPW6 {edge_count(epw6)}/{len(epw6)} edge, EPW8 "
        f"{edge_count(epw8)}/{len(epw8)} edge). Only {inside}/{len(frozen)} widened optima still "
        "sit inside ±0.25 ms.")
    # (b) distribution.
    delays = [float(row["new"]["choice"]["relative_delay_ms"]) for row in frozen]
    add(f"- **(b) distribution** — min {min(delays):+.2f}, Q1 {np.percentile(delays, 25):+.2f}, "
        f"median {statistics.median(delays):+.2f}, Q3 {np.percentile(delays, 75):+.2f}, max "
        f"{max(delays):+.2f} ms; mean {statistics.fmean(delays):+.2f}. The optima are mostly "
        "positive, as the six-case sweep suggested.")
    bins = [(-1.5, -1.0), (-1.0, -0.5), (-0.5, -0.25), (-0.25, 0.0), (0.0, 0.25),
            (0.25, 0.5), (0.5, 1.0), (1.0, 1.5)]
    add("")
    add("| optimum delay bin (ms) | cases |")
    add("|---|---:|")
    for low, high in bins:
        count = sum(1 for value in delays
                    if (low <= value < high) or (high == 1.5 and value == 1.5))
        add(f"| [{low:+.2f}, {high:+.2f}) | {count} |")
    add("")
    # (c) fixed-fc aggregate old vs new.
    def fixed_stats(group, table_key):
        out = []
        for row in group:
            old_table = (stored.get(row["new"]["case"], {}) or {}).get("diagnostics", {}).get(
                "combo_table", [])
            new_table = row["new"]["diagnostics"]["combo_table"]
            table = new_table if table_key == "new" else old_table
            a, b = _best_at(table, 800.0), _best_at(table, 900.0)
            if a and b:
                out.append(float(b["l_spk"] - a["l_spk"]))
        wins = sum(1 for value in out if value > 1.0e-9)
        return out, wins

    add("")
    add("## Aggregates, old (zero grid) vs new (widened grid)")
    add("")
    add("| cohort | metric | old | new |")
    add("|---|---|---|---|")
    for label, group in (("EPW6", epw6), ("EPW8", epw8)):
        old, old_wins = fixed_stats(group, "old")
        new, new_wins = fixed_stats(group, "new")
        add(f"| {label} | Δ(900−800) median / mean | {statistics.median(old):+.3f} / "
            f"{statistics.fmean(old):+.3f} | {statistics.median(new):+.3f} / "
            f"{statistics.fmean(new):+.3f} |")
        add(f"| {label} | 800 wins / n | {old_wins}/{len(old)} | {new_wins}/{len(new)} |")
        old12, old12_wins = _pair_stats(group, stored, "old")
        new12, new12_wins = _pair_stats(group, stored, "new")
        add(f"| {label} | Δ(12−10) median / mean | {statistics.median(old12):+.3f} / "
            f"{statistics.fmean(old12):+.3f} | {statistics.median(new12):+.3f} / "
            f"{statistics.fmean(new12):+.3f} |")
        add(f"| {label} | 12 in better / n | {old12_wins}/{len(old12)} | {new12_wins}/{len(new12)} |")
    add("")

    # (d) fc changes.
    fc_changes = [row for row in frozen
                  if float(row["new"]["choice"]["xo_hz"]) != float(row["old"]["choice"]["xo_hz"])]
    slope_changes = [row for row in frozen
                     if row["new"]["choice"]["crossover_type"] != row["old"]["choice"]["crossover_type"]]
    add(f"- **(d) fc changes** — {len(fc_changes)}/{len(frozen)} cases change fc "
        f"({len(slope_changes)} change slope). "
        + (", ".join(f"{row['case_name']} {row['old']['choice']['xo_hz']:.0f}→"
                     f"{row['new']['choice']['xo_hz']:.0f}" for row in fc_changes) or "None.")
        + ".")
    add("")

    # (e) Spearman.
    add("### (e) Spearman(F, L_spk) on distinct horns")
    add("")
    add("| cohort | n | old rho (p) | new rho (p) |")
    add("|---|---:|---|---|")
    for label, group in (("EPW6", epw6), ("EPW8", epw8)):
        hs = _distinct(group)
        old = _spearman([row["old"]["diagnostics"]["f_fitness"] for row in hs],
                        [row["old"]["l_spk"] for row in hs])
        new = _spearman([row["new"]["diagnostics"]["f_fitness"] for row in hs],
                        [row["new"]["l_spk"] for row in hs])
        add(f"| {label} | {len(hs)} | {old[0]:+.2f} (p {old[1]:.2f}) | "
            f"{new[0]:+.2f} (p {new[1]:.2f}) |")
    add("")

    # (f) SYS-18.
    statuses_old: dict[str, int] = {}
    statuses_new: dict[str, int] = {}
    status_changes = []
    for row in frozen:
        old_s = _dip_status(row["old"])
        new_s = _dip_status(row["new"])
        statuses_old[old_s] = statuses_old.get(old_s, 0) + 1
        statuses_new[new_s] = statuses_new.get(new_s, 0) + 1
        if old_s != new_s:
            status_changes.append((row["case_name"], old_s, new_s,
                                   row["old"]["diagnostics"]["crossover_dips"].get("worst_drop_db"),
                                   row["new"]["diagnostics"]["crossover_dips"].get("worst_drop_db")))
    add(f"- **(f) SYS-18 at the selected point** — old {statuses_old}, new {statuses_new}. "
        f"Status changes: "
        + (", ".join(f"{name} {old}→{new}" for name, old, new, _, _ in status_changes)
           or "none")
        + ".")
    add("")

    # Pose ordering.
    pose_rows = [row for row in epw8
                 if row["case_name"] == "LEAD-500__12in" or "__pose_" in row["case_name"]]
    if pose_rows:
        base_row = next((row for row in pose_rows if row["case_name"] == "LEAD-500__12in"), None)
        old_order = [row["case_name"] for row in sorted(pose_rows,
                                                        key=lambda r: r["old"]["l_spk"])]
        new_order = [row["case_name"] for row in sorted(pose_rows,
                                                        key=lambda r: r["new"]["l_spk"])]
        add("### Pose-variant ordering (LEAD-500__12in)")
        add("")
        add("| case | old delay | old L_spk | new delay | new L_spk | ΔL vs new base |")
        add("|---|---:|---:|---:|---:|---:|")
        base_new = base_row["new"]["l_spk"] if base_row else float("nan")
        for row in sorted(pose_rows, key=lambda item: item["new"]["l_spk"]):
            add(f"| {row['case_name']} | {row['old']['choice']['relative_delay_ms']:+.2f} | "
                f"{_fmt(row['old']['l_spk'])} | "
                f"{row['new']['choice']['relative_delay_ms']:+.2f} | "
                f"{_fmt(row['new']['l_spk'])} | {row['new']['l_spk'] - base_new:+.3f} |")
        add("")
        add(f"- Old order: {' > '.join(old_order)}. New order: {' > '.join(new_order)}. "
            f"Order changed: {'yes' if old_order != new_order else 'no'}.")
        add("")

    # Per-case table.
    add("## Per-case old vs widened")
    add("")
    add("| case | cohort | old fc/slope/delay | old L_spk | new fc/slope/delay | new L_spk | ΔL | "
        "fc changed | SYS-18 old→new |")
    add("|---|---|---|---:|---|---:|---:|---|---|")
    for row in sorted(rows, key=lambda item: (item["cohort"], item["case_name"])):
        old_c, new_c = row["old"]["choice"], row["new"]["choice"]
        fc_flag = "yes" if float(old_c["xo_hz"]) != float(new_c["xo_hz"]) else "no"
        add(f"| {row['case_name']} | {row['cohort']} | {old_c['xo_hz']:.0f}/{old_c['crossover_type']}/"
            f"{old_c['relative_delay_ms']:+.2f} | {_fmt(row['old']['l_spk'])} | "
            f"{new_c['xo_hz']:.0f}/{new_c['crossover_type']}/{new_c['relative_delay_ms']:+.2f} | "
            f"{_fmt(row['new']['l_spk'])} | {row['new']['l_spk'] - row['old']['l_spk']:+.3f} | "
            f"{fc_flag} | {_dip_status(row['old'])}→{_dip_status(row['new'])} |")
    add("")
    add("Post-freeze solves (excluded from every cohort statistic):")
    add("")
    add("| case | new fc/slope/delay | new L_spk | SYS-18 |")
    add("|---|---|---:|---|")
    for row in sorted(post, key=lambda item: item["case_name"]):
        c = row["new"]["choice"]
        add(f"| {row['case_name']} | {c['xo_hz']:.0f}/{c['crossover_type']}/"
            f"{c['relative_delay_ms']:+.2f} | {_fmt(row['new']['l_spk'])} | "
            f"{_dip_status(row['new'])} |")
    add("")
    return "\n".join(lines)


def _pair_stats(group, stored, which: str):
    by_hash: dict[str, dict] = {}
    for row in group:
        if "__pose_" in row["case_name"]:
            continue
        digest = row["new"]["diagnostics"]["design_hash"]
        box = row["new"]["diagnostics"]["box"]
        by_hash.setdefault(digest, {})[box] = row
    deltas = []
    for pair in by_hash.values():
        if "10in" not in pair or "12in" not in pair:
            continue
        if which == "new":
            deltas.append(pair["12in"]["new"]["l_spk"] - pair["10in"]["new"]["l_spk"])
        else:
            deltas.append(pair["12in"]["old"]["l_spk"] - pair["10in"]["old"]["l_spk"])
    wins = sum(1 for value in deltas if value < 0.0)
    return deltas, wins


def _kappa_section(rows: list[dict]) -> tuple[list[str], dict]:
    calibration = list(sf.KAPPA_PROVENANCE["calibration_cases"])
    by_name: dict[str, dict] = {}
    for row in rows:
        if row["cohort"] != "EPW8":
            continue
        name = row["case_name"]
        if name in by_name:
            continue
        by_name[name] = row
    missing = [name for name in calibration if name not in by_name]
    old_l = [by_name[name]["old"]["l_spk"] for name in calibration if name in by_name]
    old_f = [by_name[name]["old"]["diagnostics"]["f_fitness"] for name in calibration if name in by_name]
    new_l = [by_name[name]["new"]["l_spk"] for name in calibration if name in by_name]
    new_f = [by_name[name]["new"]["diagnostics"]["f_fitness"] for name in calibration if name in by_name]
    iqr_old_l, iqr_f, iqr_new_l = _iqr(old_l), _iqr(old_f), _iqr(new_l)
    kappa_old = 0.5 * iqr_old_l / iqr_f
    kappa_new = 0.5 * iqr_new_l / iqr_f
    lines: list[str] = []
    add = lines.append
    add("## Kappa sensitivity (report only; frozen KAPPA untouched)")
    add("")
    add(f"- Frozen provenance: `KAPPA` = **{sf.KAPPA:.6f}**, `iqr_l_spk` = "
        f"{sf.KAPPA_PROVENANCE['iqr_l_spk']:.6f}, `iqr_f` = {sf.KAPPA_PROVENANCE['iqr_f']:.6f}; "
        f"`kappa_sha()` = `{sf.kappa_sha()}`; calibration cases found: "
        f"{len(calibration) - len(missing)}/{len(calibration)}"
        + (f" (missing {missing})" if missing else "") + ".")
    add(f"- Recomputed old: IQR(L) = {iqr_old_l:.6f}, IQR(F) = {iqr_f:.6f}, kappa = "
        f"{kappa_old:.6f} (matches the frozen value: "
        f"{abs(kappa_old - sf.KAPPA) < 1.0e-9}).")
    add(f"- Widened grid: IQR(L) = **{iqr_new_l:.6f}**, IQR(F) = {iqr_f:.6f}, "
        f"kappa = **{kappa_new:.6f}**; ratio new/old = **{kappa_new / kappa_old:.4f}**.")
    add("")
    add("| case | old L_spk | new L_spk | ΔL | F |")
    add("|---|---:|---:|---:|---:|")
    for name in calibration:
        if name not in by_name:
            continue
        row = by_name[name]
        add(f"| {name} | {_fmt(row['old']['l_spk'])} | {_fmt(row['new']['l_spk'])} | "
            f"{row['new']['l_spk'] - row['old']['l_spk']:+.3f} | "
            f"{_fmt(row['old']['diagnostics']['f_fitness'])} |")
    add("")
    data = {"calibration": calibration, "missing": missing, "old_l": old_l, "old_f": old_f,
            "new_l": new_l, "new_f": new_f, "iqr_old_l": iqr_old_l, "iqr_f": iqr_f,
            "iqr_new_l": iqr_new_l, "kappa_old": kappa_old, "kappa_new": kappa_new,
            "kappa_sha": sf.kappa_sha()}
    return lines, data


def _nominal_section(rows_by_rel: dict[str, dict]) -> tuple[list[str], list[dict]]:
    lines: list[str] = []
    add = lines.append
    add("## Measurable nominal from the drivers' own on-axis phase")
    add("")
    add("Group delay is `-d(phase)/d(omega)` (declared `exp(+j*omega*t)` convention) on each "
        "driver's stored on-axis pressure, fitted over ±1/3 octave around the selected fc. "
        "`nominal = tau_horn - tau_woofer`. `phase delay @fc` is the delay that aligns the two "
        "channels at fc from their phase offset (`angle(horn/woofer) / (2*pi*fc)`). `GD window "
        "spread` is max-min of the group-delay difference over ±1/6, ±1/3 and ±2/3 octave fits, "
        "a stability check. `filter GD diff` is the selected LR high-pass minus low-pass group "
        "delay at fc; `horn depth/c` is the geometric throat-to-mouth delay.")
    add("")
    add("| case | fc | slope | τh (1/3) | τw (1/3) | GD nominal | phase delay @fc | optimum | "
        "GD−opt | phase−opt | GD window spread | filter GD diff | horn depth/c |")
    add("|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    data = []
    for rel in NOMINAL_CASES:
        row = rows_by_rel.get(rel)
        if row is None:
            add(f"| {Path(rel).name} | - | - | - | - | - | - | - | - | - | - | - | - |")
            continue
        choice = row["new"]["choice"]
        rec = _nominal_case(rel, float(choice["xo_hz"]), str(choice["crossover_type"]))
        optimum = float(choice["relative_delay_ms"])
        rec["optimum_ms"] = optimum
        rec["difference_ms"] = rec["nominal_ms"] - optimum
        rec["abs_difference_ms"] = abs(rec["difference_ms"])
        rec["phase_difference_ms"] = rec["phase_delay_ms"] - optimum
        data.append(rec)
        add(f"| {rec['case_name']} | {rec['fc_hz']:.0f} | {rec['crossover_type']} | "
            f"{rec['tau_horn_ms']:+.3f} | {rec['tau_woofer_ms']:+.3f} | "
            f"{rec['nominal_ms']:+.3f} | {rec['phase_delay_ms']:+.3f} | {optimum:+.2f} | "
            f"{rec['difference_ms']:+.3f} | {rec['phase_difference_ms']:+.3f} | "
            f"{rec['gd_window_spread_ms']:.3f} | {rec['filter_gd_diff_ms']:+.3f} | "
            f"{rec['horn_depth_ms']:.3f} |")
    add("")
    if data:
        gd_diffs = [rec["abs_difference_ms"] for rec in data]
        phase_diffs = [abs(rec["phase_difference_ms"]) for rec in data]
        spreads = [rec["gd_window_spread_ms"] for rec in data]
        phase_positive = sum(1 for rec in data if rec["phase_delay_ms"] > 0.0)
        add(f"- **GD nominal**: mean |GD−optimum| = **{statistics.fmean(gd_diffs):.3f} ms** "
            f"(median {statistics.median(gd_diffs):.3f}, max {max(gd_diffs):.3f}); the "
            f"±1/6..±2/3 window spread is {min(spreads):.3f}–{max(spreads):.3f} ms. The raw "
            "group-delay difference is not a stable single nominal at fc.")
        add(f"- **phase delay @fc**: mean |phase−optimum| = **{statistics.fmean(phase_diffs):.3f} "
            f"ms** (median {statistics.median(phase_diffs):.3f}, max {max(phase_diffs):.3f}); "
            f"positive in {phase_positive}/{len(data)} cases. It is better behaved than the raw "
            "group delay but under/over-predicts the broadband optimum case by case.")
        add("- **Verdict**: the field-derived group-delay difference is **not defensible as the "
            "nominal** — the individual channel phases are not locally linear at fc and the "
            "fitted difference changes materially with the fit window. The fc phase offset is "
            "the more stable field quantity (sign mostly positive, consistent with a real "
            "positive horn-side nominal), but it still misses the measured broadband optimum by "
            f"up to {max(phase_diffs):.2f} ms. A needs an explicit phase reference and a phase "
            "fit over the crossover band, or should take the nominal from the geometry (horn "
            "depth/c and driver spacing); do not use a raw single-frequency group delay.")
        add("")
    return lines, data


def main() -> int:
    stored = _stored_map()
    rows: list[dict] = []
    post: list[dict] = []
    todo = [(rel, True) for rel in sorted(FROZEN_38)] + [(rel, False) for rel in POST_FREEZE]
    for index, (rel, frozen) in enumerate(todo, start=1):
        started = datetime.datetime.now()
        payload = _collect(rel)
        elapsed = (datetime.datetime.now() - started).total_seconds()
        old = stored.get("system_runs/" + rel)
        if old is None:
            print(f"{index}/{len(todo)} {rel}: no stored zero-grid JSON; skipped")
            continue
        row = {
            "case": payload["case"],
            "case_name": payload["case_name"],
            "cohort": payload["cohort"],
            "old": {
                "l_spk": float(old["l_spk"]),
                "choice": old["choice"],
                "diagnostics": {
                    "f_fitness": float(old["diagnostics"]["f_fitness"]),
                    "crossover_dips": old["diagnostics"]["crossover_dips"],
                },
            },
            "new": payload,
        }
        assert row["new"]["l_spk"] <= row["old"]["l_spk"] + 1.0e-12, (
            "widened grid did not include the zero-grid point", rel)
        (rows if frozen else post).append(row)
        print(f"{index}/{len(todo)} {payload['case_name']:<34} {payload['cohort']:<6} "
              f"old {row['old']['l_spk']:.4f} -> new {payload['l_spk']:.4f} "
              f"{payload['choice']['xo_hz']:.0f}/{payload['choice']['crossover_type']}/"
              f"{payload['choice']['relative_delay_ms']:+.2f} ({elapsed:.1f}s)")
    doc = _write_doc(rows, post, stored)
    kappa_lines, kappa_data = _kappa_section(rows)
    nominal_lines, nominal_data = _nominal_section({row["new"]["case"].removeprefix("system_runs/"): row
                                                    for row in rows + post})
    doc = doc + "\n" + "\n".join(kappa_lines) + "\n" + "\n".join(nominal_lines) + "\n"
    (OUT / "delay_sensitivity.md").write_text(doc, encoding="utf-8")
    (OUT / "delay_sensitivity.json").write_text(json.dumps(_jsonable({
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "grid_signature": GRID_SIGNATURE,
        "cases": [{"case": row["case"], "cohort": row["cohort"], "old": row["old"],
                   "new": {"l_spk": row["new"]["l_spk"], "choice": row["new"]["choice"],
                           "diagnostics": {k: row["new"]["diagnostics"][k] for k in
                                           ("f_fitness", "crossover_dips", "design_hash",
                                            "horn", "box")}}} for row in rows],
        "post_freeze": [{"case": row["case"], "new_l_spk": row["new"]["l_spk"],
                         "choice": row["new"]["choice"]} for row in post],
        "kappa": kappa_data,
        "nominal": nominal_data,
    }), indent=1), encoding="utf-8")
    print("wrote delay_sensitivity.md / delay_sensitivity.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
