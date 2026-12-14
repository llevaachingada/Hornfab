"""Synthesise the audit candidate ledger from the produced evidence tables.

Inputs (all written by this audit, same folder):
  data/physical_comparison.csv   F/J/W1/loading for the recent named designs
  data/cohort_designs.csv       measured dims + W1 for verify-replayed designs
  data/installed_cases.csv      installed-case L_spk / SYS-18 blocker text
  data/historical_candidates.md historical replay rows (values transcribed below with refs)
  data/system_findings.md        installed ranking and prototype gates

Output: data/candidate_ledger.csv. One row per design or installed case. Every row carries an
evidence string; no value is invented, blank means NOT MEASURED in the stored artifacts.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def phys():
    rows = list(csv.DictReader((DATA / "physical_comparison.csv").open(encoding="utf-8")))
    return {r["design_hash"]: r for r in rows if r.get("design_hash")}


def dims():
    rows = list(csv.DictReader((DATA / "cohort_designs.csv").open(encoding="utf-8")))
    return {r["design_hash"]: r for r in rows if r.get("design_hash")}


def installed():
    rows = list(csv.DictReader((DATA / "installed_cases.csv").open(encoding="utf-8")))
    out = {}
    for r in rows:
        m = re.search(r"L_spk=([0-9.]+)", r.get("score_fields_present") or "")
        rec = {
            "l_spk": float(m.group(1)) if m else None,
            "sys18": (r.get("blocker") or "")[:90],
            "scored": r.get("scored"),
        }
        out[r["case_id"]] = rec
        tail = (r["case_id"] or "").split("/cases/")[-1]
        out[tail] = rec
    return out


def main():
    P, D, I = phys(), dims(), installed()

    rows = []

    def add(_row=None, **kw):
        rows.append({**(_row or {}), **kw})

    def recent(cid, portfolio, design, run, decision, case=None, extra=None):
        p = P.get(design, {})
        d = D.get(design, {})
        inst = I.get(case or "", {})
        def pick(a, b):
            v = fl(p.get(a))
            return v if v is not None else fl(d.get(b))
        row = {
            "candidate_id": cid,
            "portfolio": portfolio,
            "design_hash": design,
            "origin_run": run,
            "typology": d.get("typology") or p.get("typology") or "",
            "F": pick("F", "recorded_f"),
            "J_v11": fl(p.get("J_v11")),
            "h_mean_deg": pick("w1_h_mean", "h_mean_deg"),
            "h_rms_deg": pick("w1_h_rms", "h_rms_deg"),
            "v_mean_deg": pick("w1_v_mean", "v_mean_deg"),
            "v_rms_deg": pick("w1_v_rms", "v_rms_deg"),
            "worst_deg": pick("w1_worst", "worst_rms_deg"),
            "width_mm": fl(d.get("width_mm")),
            "height_mm": fl(d.get("height_mm")),
            "depth_mm": fl(d.get("depth_mm")),
            "rez_900_5600_min": fl(p.get("rez_min_900_5600")),
            "rez_700_900_min": None if extra is None else extra.get("rez_700_900"),
            "f_load_hz": fl(p.get("f_load_hz")),
            "installed_case": case or "",
            "l_spk": inst.get("l_spk"),
            "sys18": inst.get("sys18", ""),
            "decision": decision,
            "evidence": "",
            "dims_note": "",
        }
        row.update(extra or {})
        row.pop("rez_700_900", None)
        return row

    add(**recent(
        "home_e914", "Home", "e914a2d42736", "20261211T144842Z-screen-f95f7c",
        "LEAD: verify tier, export solid, installed 10-inch case, bench measurement.",
        "e914a2d42736__12in", {"rez_700_900": 0.638}))
    add(**recent(
        "home_0e53", "Home", "0e53d881a4a2", "20261211T144842Z-screen-f95f7c",
        "Alternate; 0.010 F behind e914 and 0.033 deg worse, but 0.045 better installed L_spk.",
        "0e53d881a4a2__12in", None))
    add(**recent(
        "home_ad0f", "Home", "ad0f100fd1c8", "20261211T144842Z-screen-f95f7c",
        "Alternate; best installed L_spk of the four (2.9861) yet 0.040 deg worse than e914.",
        "ad0f100fd1c8__12in", None))
    add(**recent(
        "home_2ce8", "Home", "2ce83d8cfd0d", "20261211T144842Z-screen-f95f7c",
        "Alternate; lowest J_v11 of the four (2.168); installed 2.9929.",
        "2ce83d8cfd0d__12in", None))
    add(**recent(
        "home_31fa", "Home size-fit", "31fa70323106", "20261211T003653Z-screen-b5551e",
        "Only Dec candidate inside the 420 mm research box (419.4 mm); 2.46 deg, 0.75 Re z. "
        "Measure this before committing a 466 mm cabinet if the 420 mm box is hard."))
    add(**recent(
        "home_d186", "Home size-fit", "d18619ed243c", "20261211T022459Z-screen-c0ec91",
        "Second 420 mm-fit candidate (419.9 mm); lowest J_v11 of the Dec F runs (2.078)."))
    add(**recent(
        "home_4086", "Home verified", "4086770a3c43", "20261211T144842Z-screen-f95f7c/verify",
        "Verify-tier measured (worst 1.891, J 1.959); the lowest-J Dec Home design."))
    add(**recent(
        "home_5f97", "Home prior best", "5f97d52b0b2d", "20261211T144842Z-screen-f95f7c",
        "run.json's stale best (0.6274) at eval 143; superseded by e914 at eval 243."))

    # compact: values from status.json (objective and fit_A1 differ once the size penalty applies)
    for cid, design, run, f, worst, hm, hr, vm, vr, dims_txt, rez, decision, ev in [
        ("compact_9dbd", "9dbd798a252a", "20261212T033943Z-screen-e1d1be", 1.4632381660995193,
         4.189847738654709, 78.7823, 4.1898, 53.8794, 4.1708,
         "347.5 x 346.0 x 252.6 class (product_fit outside by <=0.7% height/depth)",
         0.6492190301133421,
         "Lowest CL1 fit_A1 (1.3950) and lowest screen wobble; objective 1.4632 after size penalty; fails 4.0 and product_fit.",
         "physical_comparison.csv; FINALIST_REVIEW.md:36-39; SHORTLIST_B2"),
        ("compact_11f1", "11f1bdb1a69f", "20261212T033943Z-screen-e1d1be", 1.4512,
         4.275, 78.99, 4.27, 55.07, 4.25,
         "347.9 x 346.3 x 252.3", 0.609219435581664,
         "Named CL1 finalist; V 0.07 outside corridor; fails 4.0 by 0.28 screen / 0.24 verify.",
         "FINALIST_REVIEW.md:36-39; verify cohort F 1.4358"),
        ("compact_0bd4", "0bd4e9795ca3", "20261212T033943Z-screen-e1d1be", 1.4569,
         4.352, 79.66, 4.35, 54.54, 4.17,
         "347.5 x 345.7 x 252.6", 0.6212843062142905,
         "Strictly eligible CL1 but fails 4.0 by 0.35 screen / 0.24 verify; verify F 1.4278.",
         "FINALIST_REVIEW.md:36-39; cohort_designs.csv"),
        ("compact_b867", "b8675f98dee6", "20261212T033943Z-screen-e1d1be", 1.4274206032835421,
         4.213819676552307, 79.5618, 4.2138, 54.7400, 4.0098,
         "348.4 x 343.7 x 252.8", None,
         "Best verify-tier compact by 0.03 deg; not named; still fails 4.0.",
         "historical_candidates.md:compact cross-check; cohort_designs.csv"),
        ("compact_2d33", "2d33ed650a6b", "20261212T060645Z-screen-54599b", 2.5735993725930815,
         4.241142509234549, None, None, None, None,
         "NOT MEASURED (CL3)", None,
         "CL3 fit_A1 1.4102 but objective 2.5736 after size penalty; not the CL3 best (284d 1.6486); 4.24 gate fail.",
         "optimizer_efficacy.json compact_cl3; e1d1be status.json"),
    ]:
        add({
            "candidate_id": cid, "portfolio": "Compact", "design_hash": design,
            "origin_run": run, "typology": "sculpted_rosse_dir_v2p",
            "F": f, "J_v11": None,
            "h_mean_deg": hm, "h_rms_deg": hr, "v_mean_deg": vm, "v_rms_deg": vr,
            "worst_deg": worst, "width_mm": None, "height_mm": None, "depth_mm": None,
            "rez_900_5600_min": rez,
            "rez_700_900_min": (0.372 if design == "11f1bdb1a69f" else None),
            "f_load_hz": 1065.04, "installed_case": "", "l_spk": None, "sys18": "",
            "decision": decision, "evidence": ev, "dims_note": dims_txt,
        })

    hist = [
        ("hist_570c", "570c5fce85a0", "20261116T145634Z-screen-e4c778", None,
         79.2529, 4.0219, 54.1246, 2.6130, 4.021942588655862,
         "NOT MEASURED; generator knobs 560.97 x 410.78", 0.5206347310934291, 0.329,
         1178.35, "Best pool design before 12-09; recorded objective was J_v7 5.0107 (not F); 2.23 deg behind and ~95 mm wider; superseded.",
         "historical_candidates.md; physical_comparison.csv"),
        ("hist_4b1c", "4b1ce3e8b146", "20261116T093400Z-screen-56681d", None,
         79.2510, 4.0253, 54.1213, 2.6115, 4.0252874811861545,
         "same geometry class as 570c", 0.5206378431195886, 0.329, 1178.35,
         "Duplicate of 570c under a second run/hash; not a second horn.",
         "historical_candidates.md; physical_comparison.csv"),
        ("hist_34c1", "34c1edbce8ec", "20261201T002755Z-screen-4fbb0f", None,
         78.31, 3.29, 49.90, 2.05, 3.288,
         "566.9 x 436.4 x 416.4", 0.544, 0.544, None,
         "Best earlier eligible screen-only design (3.288) but 1.50 deg behind and 101 mm wider than Home.",
         "historical_candidates.md rx mrnp01; J_v11 3.9070"),
        ("hist_0998", "099892745abd", "20261203T023110Z-screen-a1df06/verify", None,
         79.68, 3.69, 57.49, 3.46, 3.69,
         "500.0 x 390.0 x 283.9", 1.122, 0.623, None,
         "H in corridor, V 2.49 outside; the J gain is a constancy trade, not corridor fit.",
         "historical_candidates.md FAV008 Roll V2; J_v11 3.9683 verify"),
        ("hist_ade4", "ade407ab4ebf", "20261126T023830Z-screen-8991b8", None,
         72.54, 5.66, 52.77, 4.39, 5.66,
         "449.4 x 318.7 x 215.5", 0.306, 0.306, None,
         "Top EPW6 installed case (L_spk 2.200) but horn 5.66 deg; EPW6/EPW8 not comparable.",
         "system_findings.md(b); S2_readout_v2.md:59,115"),
        ("hist_6552", "6552f5c8c536", "20261125T204717Z-screen-2ad3f6", None,
         67.42, 3.28, 62.43, 2.08, 3.28,
         "569.2 x 516.4 x 277.7", 0.9219288357074752, 0.590, 1065.04,
         "J 1.388 under the old brief but 6.3633 under v11 constancy: score-identity artifact; 2-inch, wrong angle.",
         "historical_candidates.md favL; SCORING_REFERENCE.md:240-268"),
        ("hist_d566", "d5667867185e", "20261121T003823Z-screen-75c147", None,
         63.27, 3.01, 57.25, 1.11, 3.01,
         "491.6 x 442.5 x 258.0", 0.705, 0.705, None,
         "2-inch 60x60 brief; steadiest V in the archive but H 63 deg; not 80x50.",
         "historical_candidates.md FAV-004; J_v11 1.8933"),
    ]
    for (cid, design, run, f, hm, hr, vm, vr, worst, dims_txt, rez, rez7090, fload, decision, ev) in hist:
        add({
            "candidate_id": cid, "portfolio": "Historical", "design_hash": design,
            "origin_run": run, "typology": "", "F": f, "J_v11": {
                "34c1edbce8ec": 3.9070, "099892745abd": 3.9683, "ade407ab4ebf": 9.7012,
                "6552f5c8c536": 1.38824, "d5667867185e": 1.8933}.get(design),
            "h_mean_deg": hm, "h_rms_deg": hr, "v_mean_deg": vm, "v_rms_deg": vr,
            "worst_deg": worst, "width_mm": None, "height_mm": None, "depth_mm": None,
            "rez_900_5600_min": rez, "rez_700_900_min": rez7090, "f_load_hz": fload,
            "installed_case": "", "l_spk": None, "sys18": "",
            "decision": decision, "evidence": ev, "dims_note": dims_txt,
        })

    for cid, case, decision, ev in [
        ("inst_a6b3_10", "campaign_home_2026-12-11_epw8/cases/a6b3a35c9367__10in",
         "Best EPW8 installed L_spk after audit replay (2.6378) but SYS-18 SCREEN_ONLY; the horn is 6.13 deg. "
         "System score does not imply a good horn.", "installed_cases.csv; system_findings.md(a,b)"),
        ("inst_ffef_10", "campaign_home_2026-12-11_epw8/cases/ffef21b39989__10in",
         "Second-best audit replay (2.6594), SCREEN_ONLY; horn 4.69 deg.", "installed_cases.csv"),
        ("inst_6fb_12", "campaign_home_2026-12-11_epw8/cases/6fb3054c3a3f__12in",
         "Best 12-inch of the 8 new cases (2.8090), FAIL SYS-18; not the best installed case overall.",
         "installed_cases.csv; CHECKIN addendum:81-90"),
        ("inst_e914_12", "campaign_home_2026-12-11_epw8/cases/e914a2d42736__12in",
         "The acoustic finalist ranks 6/8 by installed L_spk (3.0317), FAIL 22.5 dB v_p40. "
         "F and L_spk are decoupled (EPW8 Spearman +0.02).", "installed_cases.csv; S2_readout_v2.md:94-101"),
    ]:
        inst = I.get(case, {})
        add({
            "candidate_id": cid, "portfolio": "Installed", "design_hash": case.split("__")[0].split("/")[-1],
            "origin_run": "system_runs/" + case, "typology": "",
            "F": None, "J_v11": None, "h_mean_deg": None, "h_rms_deg": None,
            "v_mean_deg": None, "v_rms_deg": None, "worst_deg": None,
            "width_mm": None, "height_mm": None, "depth_mm": None,
            "rez_900_5600_min": None, "rez_700_900_min": None, "f_load_hz": None,
            "installed_case": case, "l_spk": inst.get("l_spk"), "sys18": inst.get("sys18", ""),
            "decision": decision, "evidence": ev, "dims_note": "",
        })

    cols = list(rows[0].keys())
    with (DATA / "candidate_ledger.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print("candidate rows", len(rows))
    for r in rows:
        print(f"  {r['candidate_id']:16s} {r['portfolio']:11s} F={r['F']} worst={r['worst_deg']} L_spk={r['l_spk']}")


if __name__ == "__main__":
    main()
