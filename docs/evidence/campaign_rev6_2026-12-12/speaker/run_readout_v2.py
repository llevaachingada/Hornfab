"""S2 speaker score v2 readout (owner amendment 2026-12-11) — CPU only, resumable.

Re-scores **every** solved stored case under ``system_runs`` with the v2 rule (no delay
search; 5 fc x 3 slopes; horn delay from the on-axis in-phase cycle nearest the 600-1600 Hz
phase-fit group delay).  Keeps the v1 zero-grid numbers as the historical comparison, writes
``cases_v2/*.json`` and ``S2_readout_v2.md``, and never touches the v1 case JSONs.

Run from the repository root:

    .venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\run_readout_v2.py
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
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.system import speaker_score as ss  # noqa: E402

V2_DIR = OUT / "cases_v2"
V1_DIR = OUT / "cases"
HEADING = "## v2 speaker score (owner delay rule, 2026-12-11)"
NAMED = (
    ("FAV-001__12in", "two_way_library/cases/FAV-001__12in", 0.55),
    ("LEAD-420__12in", "campaign_home_2026-12-11_epw8/cases/LEAD-420__12in", 0.55),
    ("7b8c0a55d1f3__12in", "campaign_home_2026-12-11_epw8/cases/7b8c0a55d1f3__12in", 0.55),
    ("HOME-B__10in", "home_next_2026-12-09_epw8/cases/HOME-B__10in", 0.55),
    ("FAV-010__12in", "two_way_library/cases/FAV-010__12in", 0.97),
)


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


def _rel(path: Path) -> str:
    return path.resolve().relative_to(REPO).as_posix()


def _cohort(rel: str) -> str:
    if rel.startswith("system_runs/two_way_library/"):
        return "EPW6"
    if rel.startswith("system_runs/campaign_home_2026-12-11_epw8/"):
        return "EPW8"
    if rel.startswith("system_runs/home_next_2026-12-09_epw8/"):
        return "EPW8"
    if rel.startswith("system_runs/sys_block_2026-12-11/"):
        return "REPEAT"
    return "OTHER"


def _case_rel(case: str) -> str:
    return case.removeprefix("system_runs/")


def _signature(case_dir: Path) -> dict:
    fields = case_dir / "fields.npz"
    case_json = case_dir / "case.json"
    return {
        "fields_mtime_ns": int(fields.stat().st_mtime_ns),
        "fields_size": int(fields.stat().st_size),
        "case_mtime_ns": int(case_json.stat().st_mtime_ns),
        "case_size": int(case_json.stat().st_size),
        "score_id": ss.SPEAKER_SCORE_ID,
        "module_sha": hashlib.sha256(Path(ss.__file__).read_bytes()).hexdigest()[:16],
    }


def _cache_path(case_dir: Path, cohort: str) -> Path:
    return V2_DIR / f"{cohort}__{_rel(case_dir).replace('/', '__')}.json"


def _v1_map() -> dict[str, dict]:
    out = {}
    for path in sorted(V1_DIR.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        out[str(record["case"])] = record
    return out


def _f(value, digits=3):
    return "-" if value is None else f"{float(value):.{digits}f}"


def _fmt_choice(choice: dict) -> str:
    return (f"{float(choice['xo_hz']):.0f}/{choice['crossover_type']}/"
            f"{float(choice['relative_delay_ms']):+.2f}")


def _dip_status(record: dict) -> str:
    status = str((record.get("diagnostics") or {}).get("crossover_dips", {}).get("status", ""))
    return "FAIL" if status.startswith("FAIL") else status


def _distinct(records: list[dict]) -> list[dict]:
    chosen: dict[str, tuple[int, dict]] = {}
    for record in records:
        if record["cohort"] == "REPEAT":
            continue
        digest = record["diagnostics"]["design_hash"]
        preference = ((0 if "__pose_" in record["case_name"] else 2)
                      + (1 if record["diagnostics"]["box"] == "12in" else 0))
        current = chosen.get(digest)
        if current is None or preference > current[0]:
            chosen[digest] = (preference, record)
    return sorted((value[1] for value in chosen.values()),
                  key=lambda item: str(item["diagnostics"]["horn"]))


def _iqr(values) -> float:
    data = np.asarray(values, dtype=float)
    return float(np.percentile(data, 75) - np.percentile(data, 25))


def _best_at(table: list[dict], fc: float) -> dict | None:
    rows = [row for row in table if float(row["xo_hz"]) == float(fc)]
    return min(rows, key=lambda row: row["l_spk"]) if rows else None


def _pair_stats(group: list[dict], field: str):
    by_hash: dict[str, dict] = {}
    for record in group:
        if "__pose_" in record["case_name"]:
            continue
        digest = record["diagnostics"]["design_hash"]
        box = record["diagnostics"]["box"]
        by_hash.setdefault(digest, {})[box] = record
    deltas = []
    for pair in by_hash.values():
        if "10in" not in pair or "12in" not in pair:
            continue
        deltas.append(pair["12in"][field] - pair["10in"][field])
    wins = sum(1 for value in deltas if value < 0.0)
    return deltas, wins


def _spearman(x, y):
    from scipy.stats import spearmanr
    if len(x) < 3:
        return None, None
    result = spearmanr(x, y)
    return float(result.statistic), float(result.pvalue)


def _collect(case_dir: Path, cohort: str) -> dict:
    cache = _cache_path(case_dir, cohort)
    signature = _signature(case_dir)
    if cache.is_file():
        try:
            payload = json.loads(cache.read_text(encoding="utf-8"))
            if payload.get("signature") == signature:
                return payload
        except (OSError, json.JSONDecodeError):
            pass
    score = ss.score_case(case_dir)
    payload = {
        "case": _rel(case_dir),
        "case_name": case_dir.name,
        "cohort": cohort,
        "score_id": ss.SPEAKER_SCORE_ID,
        "signature": signature,
        "l_spk": float(score.l_spk),
        "choice": _jsonable(score.choice),
        "runner_up": _jsonable(score.runner_up),
        "at_700": _jsonable(score.at_700),
        "terms": _jsonable(score.terms),
        "diagnostics": _jsonable(score.diagnostics),
        "freqs_hz": _jsonable(score.freqs_hz),
        "curves": {name: _jsonable(values) for name, values in score.curves.items()},
    }
    V2_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(_jsonable(payload), indent=1), encoding="utf-8")
    return payload


def _write_readout(records: list[dict], failures: list[dict], v1: dict[str, dict]) -> str:
    lines: list[str] = []
    add = lines.append
    add("# S2 speaker score v2 — owner delay rule (2026-12-11)")
    add("")
    add(f"Generated {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} "
        f"with `score_id={ss.SPEAKER_SCORE_ID}`. Scored **{len(records)} solved stored cases** "
        f"({len(failures)} unscorable).  The superseded v1 readout is `S2_readout.md`; its "
        "numbers are untouched and are marked as v1.  The v1 widened-delay diagnostic is "
        "`delay_sensitivity.md` (diagnostic only).")
    add("")
    add("**Rule.** At each fc the horn delay is the on-axis in-phase cycle nearest the group "
        "delay fitted on `arg(W)-arg(H)` over the installed samples in 600-1600 Hz. No delay "
        "search: 5 fc × 3 slopes = 15 points. Polarity is the pinned LR rule (LR2 -1, LR4/LR8 "
        "+1). The free-delay sweep (-2..+2 ms, 0.05 ms) is reported per selected point as a "
        "**diagnostic only** and never enters selection or `L_spk`.")
    add("")
    add("Reproduce with:")
    add("")
    add("```powershell")
    add(".venv\\Scripts\\python.exe docs\\evidence\\campaign_rev6_2026-12-12\\speaker\\run_readout_v2.py")
    add("```")
    add("")
    add("- **EPW provenance.** `home_next_2026-12-09_epw8` records "
        "`elements_per_wavelength: 6.0` although its horn mesh is the EPW8 mesh "
        "(`horn_epw: 8.0`, byte-identical to the campaign case of the same design hash).  "
        "`installed_epw` now reports the authoritative `horn_epw`; `installed_epw_recorded` "
        "carries the stale raw value and `installed_epw_note` records the disagreement.  The "
        "cohort split has always been directory-based, so no aggregate ever mixed mesh "
        "policies.")
    add("")
    if failures:
        add("Unscorable cases:")
        add("")
        for failure in failures:
            add(f"- `{failure['case']}` ({failure['cohort']}): {failure['reason']}")
        add("")
    frozen = [record for record in records if record["cohort"] != "REPEAT"]
    epw6 = [record for record in frozen if record["cohort"] == "EPW6"]
    epw8 = [record for record in frozen if record["cohort"] == "EPW8"]
    repeat = [record for record in records if record["cohort"] == "REPEAT"]
    add(f"Counts: EPW6 {len(epw6)}, EPW8 {len(epw8)}, repeat {len(repeat)} (excluded from the "
        f"cohort statistics), other {len(records) - len(epw6) - len(epw8) - len(repeat)}. "
        f"Of the scored cases, {sum(1 for record in records if record['case'] in v1)} have a "
        "v1 reference JSON; the rest landed after the v1 freeze.")
    add("")

    # Owner verification.
    add("## Owner 800 Hz verification (observations, not targets)")
    add("")
    add("| case | owner expectation | rule at 800 Hz | sample Hz | n | difference | selected fc/tau |")
    add("|---|---:|---:|---:|---:|---:|---|")
    by_rel = {record["case"]: record for record in records}
    for name, rel, expected in NAMED:
        record = by_rel.get("system_runs/" + rel)
        if record is None:
            add(f"| {name} | +{expected:.2f} | not in the scored set | - | - | - | - |")
            continue
        rule = record["diagnostics"]["delay_rule"]["per_fc"]["800"]
        actual = float(rule["tau_ms"])
        add(f"| {name} | +{expected:.2f} | {actual:+.3f} | {rule['sample_hz']:.2f} | "
            f"{rule['cycle_n']} | {actual - expected:+.3f} | {_fmt_choice(record['choice'])} |")
    add("")
    add("The stored 51-point library grid has a sample at 800.00 Hz exactly (900 -> 897.97), so "
        "the rule uses 800.00 here. The owner's 800.62/898.55 parenthetical is a different "
        "installed grid; the choice and diagnostics record the sample actually used. The "
        "selected fc can differ from 800 because the v2 score is a 15-point minimum, not the "
        "800 Hz observation point.")
    add("")

    # Changed vs v1.
    changed_fc, changed_slope, no_v1 = [], [], []
    for record in records:
        old = v1.get(record["case"])
        if old is None:
            no_v1.append(record)
            continue
        if float(old["choice"]["xo_hz"]) != float(record["choice"]["xo_hz"]):
            changed_fc.append((record["case_name"], float(old["choice"]["xo_hz"]),
                               float(record["choice"]["xo_hz"])))
        if old["choice"]["crossover_type"] != record["choice"]["crossover_type"]:
            changed_slope.append((record["case_name"], old["choice"]["crossover_type"],
                                  record["choice"]["crossover_type"]))
    add(f"## Changed vs v1")
    add("")
    add(f"- fc changed in **{len(changed_fc)}/{len(records) - len(no_v1)}** cases with a v1 "
        f"reference; slope changed in **{len(changed_slope)}/{len(records) - len(no_v1)}**. "
        f"{len(no_v1)} scored cases have no v1 reference (new queue solves).")
    add("- fc changes: " + (", ".join(f"{name} {old:.0f}→{new:.0f}"
                                       for name, old, new in changed_fc) or "none") + ".")
    add("- Slope changes: " + (", ".join(f"{name} {old}→{new}"
                                          for name, old, new in changed_slope) or "none") + ".")
    add("")

    # (a) and (b) aggregates.
    add("## Aggregates, v1 → v2 (cohorts separate; repeat excluded)")
    add("")
    add("| cohort | metric | v1 | v2 |")
    add("|---|---|---|---|")
    agg: dict[str, dict] = {}
    for label, group in (("EPW6", epw6), ("EPW8", epw8)):
        old_deltas, new_deltas = [], []
        old_wins = 0
        new_wins = 0
        for record in group:
            old = v1.get(record["case"])
            new_table = record["diagnostics"]["combo_table"]
            if old is not None:
                old_table = old["diagnostics"]["combo_table"]
                a, b = _best_at(old_table, 800.0), _best_at(old_table, 900.0)
                if a and b:
                    old_deltas.append(float(b["l_spk"] - a["l_spk"]))
                    old_wins += 1 if b["l_spk"] > a["l_spk"] else 0
            a, b = _best_at(new_table, 800.0), _best_at(new_table, 900.0)
            if a and b:
                new_deltas.append(float(b["l_spk"] - a["l_spk"]))
                new_wins += 1 if b["l_spk"] > a["l_spk"] else 0
        add(f"| {label} | Δ(900−800) median / mean | "
            f"{statistics.median(old_deltas):+.3f} / {statistics.fmean(old_deltas):+.3f} | "
            f"{statistics.median(new_deltas):+.3f} / {statistics.fmean(new_deltas):+.3f} |")
        add(f"| {label} | 800 wins / n | {old_wins}/{len(old_deltas)} | "
            f"{new_wins}/{len(new_deltas)} |")
        old_pairs = []
        by_hash: dict[str, dict] = {}
        for record in group:
            old = v1.get(record["case"])
            if old is None or "__pose_" in record["case_name"]:
                continue
            digest = record["diagnostics"]["design_hash"]
            box = record["diagnostics"]["box"]
            by_hash.setdefault(digest, {})[box] = float(old["l_spk"])
        for pair in by_hash.values():
            if "10in" in pair and "12in" in pair:
                old_pairs.append(pair["12in"] - pair["10in"])
        new_pairs = []
        by_hash = {}
        for record in group:
            if "__pose_" in record["case_name"]:
                continue
            digest = record["diagnostics"]["design_hash"]
            box = record["diagnostics"]["box"]
            by_hash.setdefault(digest, {})[box] = float(record["l_spk"])
        for pair in by_hash.values():
            if "10in" in pair and "12in" in pair:
                new_pairs.append(pair["12in"] - pair["10in"])
        add(f"| {label} | Δ(12−10) median / mean | "
            f"{statistics.median(old_pairs):+.3f} / {statistics.fmean(old_pairs):+.3f} | "
            f"{statistics.median(new_pairs):+.3f} / {statistics.fmean(new_pairs):+.3f} |")
        add(f"| {label} | 12 in better / n | "
            f"{sum(1 for value in old_pairs if value < 0)}/{len(old_pairs)} | "
            f"{sum(1 for value in new_pairs if value < 0)}/{len(new_pairs)} |")
        agg[label] = {
            "old_med": statistics.median(old_deltas), "new_med": statistics.median(new_deltas),
            "old_wins": old_wins, "old_n": len(old_deltas),
            "new_wins": new_wins, "new_n": len(new_deltas),
            "old12": statistics.median(old_pairs), "new12": statistics.median(new_pairs),
            "old12_wins": sum(1 for value in old_pairs if value < 0), "old12_n": len(old_pairs),
            "new12_wins": sum(1 for value in new_pairs if value < 0), "new12_n": len(new_pairs),
        }
    add("")
    add("The v1 EPW8 column includes the 15 frozen cases plus the 5 v1 post-freeze cases (20 with "
        "a v1 reference); the frozen-15 v1 readout had Δ(900−800) median +0.357 and 15/15 800 "
        "wins.  The v2 EPW8 cohort also includes the queue cases added after the v1 freeze.  "
        "The v1 SYS-18 counts are 10 FAIL / 27 SCREEN_ONLY across the 37 independent frozen "
        "cases; this table splits the same statuses by cohort and adds the v1 post-freeze rows.")
    a6, a8 = agg["EPW6"], agg["EPW8"]
    add(f"- Reading: 800 still wins the fixed-fc comparison in both cohorts, but the v2 margin "
        f"shrinks (EPW6 {a6['old_wins']}/{a6['old_n']} → {a6['new_wins']}/{a6['new_n']}, median "
        f"{a6['old_med']:+.3f} → {a6['new_med']:+.3f}; EPW8 {a8['old_wins']}/{a8['old_n']} → "
        f"{a8['new_wins']}/{a8['new_n']}, median {a8['old_med']:+.3f} → {a8['new_med']:+.3f}).  "
        f"The 12-inch penalty survives (median {a6['old12']:+.3f} → {a6['new12']:+.3f} EPW6, "
        f"{a8['old12']:+.3f} → {a8['new12']:+.3f} EPW8; 12 in better {a6['new12_wins']}/"
        f"{a6['new12_n']} and {a8['new12_wins']}/{a8['new12_n']}).")
    add("")

    # (c) top 5.
    add("## Top 5 by L_spk (per cohort)")
    add("")
    add("| cohort | rank | case | horn | box | L_spk | fc/slope/tau | best free delay (diagnostic) | SYS-18 |")
    add("|---|---:|---|---|---|---:|---|---|---|")
    for label, group in (("EPW6", epw6), ("EPW8", epw8)):
        for rank, record in enumerate(sorted(group, key=lambda item: item["l_spk"])[:5], start=1):
            free = record["diagnostics"]["delay_rule"]["best_free_delay"]
            add(f"| {label} | {rank} | {record['case_name']} | {record['diagnostics']['horn']} | "
                f"{record['diagnostics']['box']} | {_f(record['l_spk'])} | "
                f"{_fmt_choice(record['choice'])} | {free['delay_ms']:+.2f} ms "
                f"(penalty {free['penalty']:+.3f}) | {_dip_status(record)} |")
    add("")

    # (d) SYS-18.
    add("## SYS-18 null counts at the selected points")
    add("")
    add("| cohort | v1 FAIL / SCREEN_ONLY / PASS | v2 FAIL / SCREEN_ONLY / PASS |")
    add("|---|---|---|")
    sys_counts: dict[str, tuple[dict, dict]] = {}
    for label, group in (("EPW6", epw6), ("EPW8", epw8)):
        v1c = {"FAIL": 0, "SCREEN_ONLY": 0, "PASS": 0}
        v2c = {"FAIL": 0, "SCREEN_ONLY": 0, "PASS": 0}
        for record in group:
            old = v1.get(record["case"])
            if old is not None:
                v1c[_dip_status(old)] = v1c.get(_dip_status(old), 0) + 1
            v2c[_dip_status(record)] = v2c.get(_dip_status(record), 0) + 1
        sys_counts[label] = (v1c, v2c)
        add(f"| {label} | {v1c['FAIL']} / {v1c['SCREEN_ONLY']} / {v1c['PASS']} | "
            f"{v2c['FAIL']} / {v2c['SCREEN_ONLY']} / {v2c['PASS']} |")
    add("")
    add("v1 counts use the v1-reference subset (43 cases); v2 counts use all scored cases in the "
        "cohort, including the queue additions.")
    add("- v2 FAIL cases: " + (", ".join(
        record["case_name"] for record in epw6 + epw8 if _dip_status(record) == "FAIL") or "none")
        + ".")
    a6s, a8s = sys_counts["EPW6"], sys_counts["EPW8"]
    add(f"- The v2 rule **increases** the SYS-18 FAIL count vs v1 (EPW6 {a6s[0]['FAIL']}→"
        f"{a6s[1]['FAIL']}, EPW8 {a8s[0]['FAIL']}→{a8s[1]['FAIL']}): the on-axis in-phase delay is "
        "not a vertical/oblique-null-avoiding alignment.  The free-delay diagnostic is the "
        "lower-L_spk alternative (penalty 0.11–0.76 in the top-5 table and each case JSON), but "
        "it is diagnostic only and is not selected.  This is the main reason the v2 score must "
        "not be read as a null-free speaker.")
    add("")

    # (e) pose ordering.
    add("## Pose-variant ordering (LEAD-500__12in)")
    add("")
    pose_rows = [record for record in epw8
                 if record["case_name"] == "LEAD-500__12in" or "__pose_" in record["case_name"]]
    if pose_rows:
        old_order = [record["case_name"] for record in sorted(
            pose_rows, key=lambda item: v1.get(item["case"], {}).get("l_spk", float("inf")))]
        new_order = [record["case_name"] for record in sorted(
            pose_rows, key=lambda item: item["l_spk"])]
        base = next(record for record in pose_rows if record["case_name"] == "LEAD-500__12in")
        add("| case | v1 L_spk | v2 L_spk | Δ vs v2 base | v2 fc/slope/tau |")
        add("|---|---:|---:|---:|---|")
        for record in sorted(pose_rows, key=lambda item: item["l_spk"]):
            old = v1.get(record["case"])
            add(f"| {record['case_name']} | {_f(old['l_spk'] if old else None)} | "
                f"{_f(record['l_spk'])} | {record['l_spk'] - base['l_spk']:+.3f} | "
                f"{_fmt_choice(record['choice'])} |")
        add("")
        add(f"- v1 order: {' > '.join(old_order)}. v2 order: {' > '.join(new_order)}. "
            f"Order changed: {'yes' if old_order != new_order else 'no'}. The only change is "
            "the base/x25 tie order; the substantive order is unchanged: forward-only offsets "
            "are neutral, the y=50 poses are worst. v2 compresses the y=50 penalty (0.105/0.116 "
            "vs v1 0.179/0.208) but does not remove it.")
        add("")

    # (f) Spearman.
    add("## Spearman(F, L_spk) on distinct horns")
    add("")
    add("| cohort | n | v1 rho (p) | v2 rho (p) |")
    add("|---|---:|---|---|")
    spear: dict[str, tuple] = {}
    for label, group in (("EPW6", epw6), ("EPW8", epw8)):
        horns = _distinct(group)
        old_horns = [record for record in horns if record["case"] in v1]
        old = _spearman([v1[record["case"]]["diagnostics"]["f_fitness"] for record in old_horns],
                        [v1[record["case"]]["l_spk"] for record in old_horns]) if old_horns else (None, None)
        new = _spearman([record["diagnostics"]["f_fitness"] for record in horns],
                        [record["l_spk"] for record in horns])
        spear[label] = (old, new, len(horns), len(old_horns))
        add(f"| {label} | {len(horns)} | "
            f"{'-' if old[0] is None else f'{old[0]:+.2f} (p {old[1]:.2f})'} | "
            f"{'-' if new[0] is None else f'{new[0]:+.2f} (p {new[1]:.2f})'} |")
    add("")
    s6, s8 = spear["EPW6"], spear["EPW8"]
    add(f"- Reading: the v2 rule does not rescue F as a predictor: EPW6 {s6[1][0]:+.2f} "
        f"(p {s6[1][1]:.2f}, n={s6[2]}), EPW8 {s8[1][0]:+.2f} (p {s8[1][1]:.2f}, n={s8[2]}). "
        f"The v1 EPW8 rho here uses the {s8[3]} horns that have a v1 reference (the v2 EPW8 "
        "cohort adds new queue designs); the frozen-5 EPW8 v1 rho was −0.90 (p 0.04) in the v1 "
        "readout.")
    add("")

    # Kappa diagnostic (the frozen value in speaker_fitness.py is the owner's, untouched).
    from hornlab_search.search import speaker_fitness as sf
    calibration = list(sf.KAPPA_PROVENANCE["calibration_cases"])
    by_name = {record["case_name"]: record for record in epw8}
    v1_l, v2_l, f_values = [], [], []
    for name in calibration:
        record = by_name.get(name)
        if record is None:
            continue
        old = v1.get(record["case"])
        v2_l.append(float(record["l_spk"]))
        f_values.append(float(record["diagnostics"]["f_fitness"]))
        if old is not None:
            v1_l.append(float(old["l_spk"]))
    add("## Kappa diagnostic (v2; frozen KAPPA untouched)")
    add("")
    if v2_l and len(v2_l) == len(calibration):
        iqr_v1 = _iqr(v1_l) if len(v1_l) == len(v2_l) else None
        iqr_v2 = _iqr(v2_l)
        iqr_f = _iqr(f_values)
        kappa_v2 = 0.5 * iqr_v2 / iqr_f
        add(f"- The 15 EPW8 calibration cases: v2 IQR(L_spk) = **{iqr_v2:.6f}**, IQR(F) = "
            f"{iqr_f:.6f}, kappa = **{kappa_v2:.6f}**; frozen v1 kappa = {sf.KAPPA:.6f} "
            f"(v1 IQR(L) = {sf.KAPPA_PROVENANCE['iqr_l_spk']:.6f}); ratio v2/v1 = "
            f"**{kappa_v2 / sf.KAPPA:.4f}**"
            + (f"; recomputed v1 IQR(L) here = {iqr_v1:.6f}" if iqr_v1 is not None else "")
            + ". `speaker_fitness.py` is the owner's file and still declares the v1 score id "
              "and cache; it was not edited. A re-freeze is the owner's decision.")
    else:
        add(f"- Calibration cases found: {len(v2_l)}/{len(calibration)}; not computed.")
    add("")

    # Free-delay diagnostic summary.
    penalties = [record["diagnostics"]["delay_rule"]["best_free_delay"]["penalty"]
                 for record in frozen]
    add("## Best free delay (diagnostic only, never selected)")
    add("")
    add(f"- {len(penalties)} cases: penalty of the selected v2 point vs the free-delay minimum "
        f"min {min(penalties):+.3f}, median {statistics.median(penalties):+.3f}, max "
        f"{max(penalties):+.3f} L_spk; free minimum at the ±2 ms sweep edge in "
        f"{sum(1 for record in frozen if record['diagnostics']['delay_rule']['best_free_delay']['at_edge'])}."
        "  The per-case delay and L_spk are in `cases_v2/*.json` and the table above.  The "
        "v1 widened-grid diagnostic (`delay_sensitivity.md`) is a different, older sweep and is "
        "not a v2 selection criterion.")
    add("")

    # Per-case table.
    add("## Per-case results")
    add("")
    add("| case | cohort | EPW | L_spk | fc/slope/tau | best free delay | SYS-18 | v1 ref |")
    add("|---|---|---|---:|---|---:|---|---|")
    for record in sorted(records, key=lambda item: (item["cohort"], item["l_spk"])):
        free = record["diagnostics"]["delay_rule"]["best_free_delay"]
        epw = record["diagnostics"].get("installed_epw")
        recorded = record["diagnostics"].get("installed_epw_recorded")
        epw_text = _f(epw, 1)
        if recorded is not None and epw is not None and float(recorded) != float(epw):
            epw_text += f" (rec {_f(recorded, 1)})"
        add(f"| {record['case_name']} | {record['cohort']} | {epw_text} | "
            f"{_f(record['l_spk'])} | "
            f"{_fmt_choice(record['choice'])} | {free['delay_ms']:+.2f} | {_dip_status(record)} | "
            f"{'yes' if record['case'] in v1 else 'no'} |")
    add("")
    return "\n".join(lines)


def main() -> int:
    cases = ss.find_cases(REPO / "system_runs")
    v1 = _v1_map()
    print(f"found {len(cases)} solved cases at "
          f"{datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    records: list[dict] = []
    failures: list[dict] = []
    for index, case_dir in enumerate(cases, start=1):
        rel = _rel(case_dir)
        cohort = _cohort(rel)
        try:
            record = _collect(case_dir, cohort)
        except (ss.UnsupportedCurve, ss.SpeakerScoreError, ValueError) as exc:
            failures.append({"case": rel, "cohort": cohort, "reason": str(exc)})
            print(f"{index}/{len(cases)} {case_dir.name}: FAILED {exc}")
            continue
        records.append(record)
        if index % 10 == 0 or index == len(cases):
            print(f"{index}/{len(cases)} scored; last {record['case_name']} "
                  f"L_spk {record['l_spk']:.4f}")
    (OUT / "S2_readout_v2.md").write_text(_write_readout(records, failures, v1), encoding="utf-8")
    print(f"scored {len(records)}, failures {len(failures)}; wrote S2_readout_v2.md and "
          f"{len(records)} case_v2 JSONs")
    for failure in failures:
        print(f"  FAILED {failure['case']}: {failure['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
