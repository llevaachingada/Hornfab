# 03 — System and build readiness: is any of this a speaker?

Window 2026-11-14T00:00Z → **2026-12-14T13:26:02Z**; HEAD `080be154149b8df7e2dfcd45978aff7a1ed75d7f`.
CPU read-only: no solve, mesh, stage, BL service or dispatch. Evidence detail:
`data/system_findings.md` (lane output, A–E gates), `data/installed_cases.csv` (64 solved cases),
`data/candidate_ledger.csv` (24 rows, this audit). Tags as in `02`.

## 1. Answer in one paragraph

**No.** The best horn of the month is a real acoustic advance (§`02`), but the installed evidence
does not rank it as the best *speaker*, nothing installed passes the crossover-band directivity
gate (SYS-18), and no finalist exists as a printable solid or a product cabinet. The honest status
is **level A for the horn, level B (proxy) for one installed pairing, level C/D/E refused**. The
blocker on a prototype is not a missing acoustic solve: it is the missing STEP/STL for the
shortlisted mesh plus a cabinet/BOM that has never been drawn.

## 2. Installed-case accounting: what exists and what was actually scored

| set | n | status | score artifact |
|---|---:|---|---|
| `case.json` under `system_runs/` | 67 | 64 solved, 3 built (no `fields.npz`) | — |
| S2 v2 stored readouts (12-12 freeze) | 50 | EPW6 22 + EPW8 27 + 1 repeat | `speaker/cases_v2/*.json` |
| 12-14 new 12-inch cases | 8 | solved 06:46–07:38Z, **scored in CHECKIN addendum** | table only, **not persisted** |
| late 10-inch cases (12-12 01:49–02:19) | 5 | 3 FAIL + 2 SCREEN_ONLY | **none** — first scored by this audit |
| refused | 1 | `bc883f25e3f6__12in`: standalone 2.0 m vs installed 10.0 m | — |

VERIFIED: `CHECKIN_2026-12-14_0730.md:76-95` supersedes its own 07:30 “solved but not scored”
line and the handoff’s “8 unscored” (stale by 15 min, before the cutoff). All 13 recent/young cases
were re-scored offline by `speaker_score.score_case` during this audit and reproduce every
published value to 4 dp in 1.5–2.2 s/case (`data/system_findings.md` (a),(b)).

**The 8-case installed table (xo 800 Hz LR2, woofer −1, delay 0.52–0.60 ms), lower is better:**

| rank | design | origin | L_spk | standalone F | standalone F rank |
|---:|---|---|---:|---:|---:|
| 1 | `6fb3054c3a3f` | HL-3 `c326f5` | **2.8090** | 0.7525 | 8 |
| 2 | `5fe365795748` | HL-3 | 2.8821 | n/m | — |
| 3 | `ad0f100fd1c8` | HL-1 `f95f7c` | 2.9861 | 0.6079 | 3 |
| 4 | `0e53d881a4a2` | HL-1 | 2.9864 | 0.5997 | 2 |
| 5 | `2ce83d8cfd0d` | HL-1 | 2.9929 | 0.6078 | 4 |
| 6 | **`e914a2d42736` (acoustic winner)** | HL-1 | **3.0317** | **0.5896** | **1** |
| 7 | `29c776e4f4f4` | HL-3 | 3.0384 | n/m | — |
| 8 | `d3c79e648fd3` | HL-3 | 3.0783 | n/m | — |

VERIFIED (`CHECKIN_2026-12-14_0730.md:81-90`; L_spk replayed by this audit; `6fb`'s F 0.7525
from `data/system_findings.md` (a)). The spread is only 0.269 L_spk, against a proxy whose own
header forbids promotion on the score alone. **The acoustic winner ranks 6/8 as a speaker and the
worst-F case ranks 1/8.** Stored EPW8 Spearman F vs L_spk = **+0.02** (p 0.93;
`S2_readout_v2.md:94-101`). A standalone horn objective cannot be used to pick a system.

**The late 10-inch cases change the ranking, and nobody noticed.** The five 10-inch cases solved
after the S2 01:49Z freeze had never been scored in a stored artifact. Replayed:

| case | L_spk (audit replay) | Δ vs 12-inch sibling (12−10) | verdict |
|---|---:|---:|---|
| `a6b3a35c9367__10in` | **2.6378** | +0.101 | SCREEN_ONLY |
| `ffef21b39989__10in` | 2.6594 | +0.071 | SCREEN_ONLY |
| `7b8c0a55d1f3__10in` | 2.8395 | +0.084 | FAIL |
| `05fe12484ab9__10in` | 2.8623 | +0.109 | FAIL |
| `0523bad3409d__10in` | 3.0582 | +0.107 | FAIL |

VERIFIED this audit. Consequences: (i) **the best EPW8 installed case is `a6b3` 10-inch 2.6378,
not `6fb` 2.8090** — the CHECKIN’s “best installed speaker so far” is a 12-inch-only statement;
(ii) every 10-inch case beats its 12-inch sibling by 0.07–0.11, replicating the stored S2 10-inch
advantage (EPW6 median +0.110, 12-in better 1/11; EPW8 +0.131, 0/4; `S2_readout_v2.md:45-46`);
(iii) the 8 recent 12-inch cases were the *wrong cone proxy* to solve if the goal was the best
system. That is a concrete, avoidable GPU cost.

## 3. What the installed evidence can and cannot say

- VERIFIED (can): complex pressure at 51 frequencies 39.7–4031.7 Hz, 73 cuts, 2048-direction
  balloon, per-driver impedance; tagged horn/woofer/port fields; phase-preserving crossover sum;
  each driver normalised by its own on-axis magnitude at fc; 5 fc × 3 slopes searched.
- REFUSED (cannot): absolute SPL, in-room response, vented-box LF alignment, distortion, headroom,
  compression, port velocity, real cone/surround/motor, phase centre. The drive is unit
  acceleration on the cone surface only; there is no box air or compression driver model
  (`speaker_solve.py:34-42`; `speaker_score.py:107-117`). `L_spk` is an equalised 300–8000 Hz
  Olive-style adaptation, not a measured speaker.
- REFUSED: mesh/frequency convergence. Refined meshes moved nulls by up to ~16 dB; only 1000 Hz is
  converged in the recorded ladder (`system_evidence_2026-11-19/README.md:171-190`).
- REFUSED: SYS-18 pass. **All 8 recent cases FAIL** the vertical/oblique null at `v_p40`
  (22.5–26.3 dB worst); the on-axis ripple is 1.95–2.13 dB. The 5 late 10-inch: 3 FAIL,
  **2 SCREEN_ONLY** (detector cannot show or exclude a null — never a pass; `PLAN.md:32-33`).
  **No installed case in the 64-case census passes SYS-18.** The acoustic win did not move this
  gate, and 22–26 dB is not a margin that a small geometry tweak will close.
- VERIFIED: the >4 kHz top octave is a splice of the standalone horn solve with one constant
  level offset, not installed field (seam 0.35–0.49 dB; `speaker_score.py:83-105`). Treat the top
  octave as a known limitation in any comparison.

## 4. Woofer and cabinet: what a product would actually use

- VERIFIED catalog: 19 drivers under `examples/systems/driver_ts/`, all with `source:` URLs; 13
  ten-inch class, 6 twelve-inch. Only 4 have a stored box/XO screen (`10PR300, 10PR320, 12PR300,
  12PR320`). Every YAML lacks structured Qes/Qts and cone depth/surround/mounting-depth data;
  `10NMBA520` is refused (275 mm bolt circle vs 260 mm OD).
- VERIFIED the BEM only contains the cone surface at an Sd-equivalent diameter:
  12in = 12PR300 Sd 533 cm² → 260.51 mm; 10in = 10PR320 Sd 347 cm² → 210.19 mm
  (`speaker_solve.py:87-92`). A different driver with a different Sd needs a **new cabinet mesh and
  a new installed solve** — this is why the ten-inch cases needed new solves, and it is correct.
- VERIFIED library box 420×620×420 mm, 18 mm wall, net 85.689 L, port 28.274 cm² × 220 mm
  (204 mm neck). INFERRED **Fb ≈ 19.6–21.1 Hz** for that volume; the often-quoted 27.99 Hz belongs
  to the **42.169 L** BL default box (`BASSBOX_MODEL_AUDIT_2026-11-21.md:33-40,145`).
- INFERRED mismatch: maker-recommended boxes for the shortlisted pros are 15–40 L at 55–85 Hz.
  The 85.7 L / ~20 Hz library box is 2–6× larger and far lower tuned. **A product cabinet must be
  driver-specific**, and changing Vb/Fb changes every installed result.
- INFERRED fit: all 19 frames fit the 420 mm box; 12-inch frames leave 34 mm/side. Vertical is
  tight: at driver_y 179 mm a 261 mm 10-inch frame has **0.5 mm** to the box top (PURIFI 269 mm is
  3.5 mm over). The 355.6 mm limit is the **horn shell**, not the cabinet, so a 12-inch Compact is
  an owner decision, not a stored refusal.
- Shortlists (INFERRED T/S/fit/evidence selection, **not** acoustic rankings; every row has a
  stored `source:`):
  - **Home (5):** FaitalPRO 10PR320 (installed proxy, best documented EPW8 after audit replay,
    0.5 mm vertical caveat); FaitalPRO 12PR300 (installed 12-inch proxy, 12.4 mm margin, Fb
    caveat); FaitalPRO 12PR320 (best low-tune Vas match, catalog only); 18S 10NW650 (30 L/55 Hz,
    catalog only); B&C 12NDL88 (40 L/65 Hz, 700 W, catalog only).
  - **Compact (5, conditional on a 4.0°-passing compact horn that does not exist yet):** FaitalPRO
    10PR320 (existing 345 mm `10in_narrow` mesh, **no solve**); 18S 10NW650; 18S 10NW750 (25 L/60,
    copper rings, lower sensitivity); FaitalPRO 10PR330; B&C 10NW76 (needs XO >900 Hz or a sub).
  - Refused/held: `10NMBA520` (bolt circle conflict); `12PE32` (2.8 mm short stroke); bass-first
    low-sensitivity options (10RS430, PURIFI PTT10, Satori WO24P-8) need a different power/EQ design.
- VERIFIED woofer-match status: the 2026-12-02 matched-directivity study is indeterminate on
  E_slope, the WP3 cabinet experiment was pre-registered but **not authorized**, WP4/BO was told
  not to start. There is no validated woofer-match ranking beyond the S2 proxy.

## 5. First-prototype gate: the blocker is CAD, not acoustics

| gate | status | first blocker | cost |
|---|---|---|---|
| horn STL/STEP | **FAIL** for `e914`, `0bd4`, `11f1` | no solid exists; export route (`export_solid.py`) drafted, measured 29.7–301 s/horn on the 11 favourites, never run on a finalist | INFERRED ≤1 day per horn incl. validation |
| cabinet | **FAIL / NOT TESTED** | no product drawing; Home horn 465.8×311.3×286.2 mm is **45.8 mm wider than the 420 mm research box** | unknown |
| BOM / driver | **FAIL** | no compression driver or woofer selected; flange is 118 mm OD with **no bolt holes** when no driver is named | owner selection |
| print bed / material | **UNKNOWN** | no printer/material stored; 465.8 mm mouth requires sectioning (GEOMETRY_PACKAGES assumes 350³, recommends 330) | unknown |
| assembly / service | **FAIL** | sections are butt-glued, no dowels/keys/bolt holes; returned lip has no flat mouth face; no cabinet service access | unknown |
| measurement plan | **PARTIAL** | `MEASUREMENT_PLAN.md` phases 0–7, 1 m bench, 300 Hz–10 kHz report band, **no acceptance thresholds**; assumes mic/interface/DSP/angle jig | bench days not stored |
| installed acoustic case | **B (proxy)** | e914 has one 12-inch proxy (L_spk 3.0317, SYS-18 FAIL 22.5 dB); compact finalists have **none** | new 10-inch solve if authorized |

VERIFIED: the shortest reversible action is **export and validate the solid for `e914`, then
measure the printed/free-standing horn against its stored `response.npz` before committing a full
cabinet print**. That is a CAD+bench task, not a GPU task.

## 6. Contradictions and stale claims found

1. `CHECKIN:92-93` “best installed speaker so far (`6fb`, 2.8090)” — false on the stored data:
   `a6b3` 10in 2.6378, `ffef` 10in 2.6594, HOME-A 10in 2.723, `ffef` 12in 2.730, `a6b3` 12in
   2.739 are all better. It is at best the best of the 8 new 12-inch cases.
2. `printable_horns_2026-12-08/README.md:137-138` and `BUILD_NOTE_521ba24f0c73.md:5` claim the
   HOME500 STEP is committed; **no `.step` file exists on disk and none is tracked**. Only STL and
   sections are present.
3. `home_next_2026-12-09_epw8` records `elements_per_wavelength=6.0` although its horn mesh is
   EPW8 (`S2_readout_v2.md:13`). Use `horn_epw` for identity, never the stale scalar.
4. `MEASUREMENT_PLAN.md`’s “no installed solve for finalists” is stale for Home `e914` only.
5. The 8 recent scores exist only in a markdown table; no `score.json` was persisted and
   `rev6_installed.py` has no score subcommand. Reproducibility currently depends on this audit.

## 7. Evidence levels (handoff §5.58)

| level | status | what exists |
|---|---|---|
| A horn-only research | **VERIFIED** | full standalone responses for `e914`, `0bd4`, `11f1`, the 11 printable favourites, HOME500 |
| B provisional system pairing | **VERIFIED** | 8 recent 12-inch proxies; 50 S2 proxies; 5 late 10-inch audit replays |
| C installed validated within gates | **REFUSED** | no SYS-18 pass in 64 cases; convergence not established; no moving driver profile; no calibration |
| D mechanically buildable prototype | **REFUSED / NOT TESTED** | no finalist CAD/STL/STEP, no product cabinet, no BOM, sections glued, horn overhangs the research box |
| E measured prototype | **REFUSED** | no measured two-way anywhere in the repo |

## 8. Ordered portfolio input (what to verify, print or measure first)

1. **`e914a2d42736` (Home)** — verify-tier solve, then solid export, printed free-standing horn,
   1 m bench. The only design with a 1.79° family, a 466 mm body and 0.88 loading.
2. **`0e53d881a4a2` / `4086770a3c43`** — verify support and bench alternates. `4086` has the
   lowest J_v11 (1.959) and is already verify-tier; `0e53` has the best 10-inch-family installed
   L_spk of the four (2.9864) after `ad0f` (2.9861).
3. **`a6b3a35c9367` 10-inch** — the best EPW8 system proxy (2.6378), but SCREEN_ONLY and a 6.13°
   horn; keep as the system reference, not as a horn candidate.
4. **`31fa70323106` / `d18619ed243c`** — the only Dec designs inside the 420 mm research box
   (419.4 / 419.9 mm). Use if the 466 mm cabinet is unacceptable; they cost 0.5–0.7° of wobble.
5. **No compact** until a 4.0°-passing family exists. `9dbd` is the raw-acoustic leader, `11f1`
   the objective leader; neither is a product.

## 9. Prototype measurement crosswalk and build checklist

| stored artifact | bench check | acceptance |
|---|---|---|
| `response.npz` H/V −6 dB widths | 1 m gated sweep, 300 Hz–10 kHz, 5° steps, same 900–8000 / 1600–8000 bands | mean within corridor, RMS within +0.5° of the stored value (first prototype) |
| `z_throat` Re z | impedance sweep at the horn throat / driver terminals | 700–900, 900–5600 and 800–1100 minima reported separately, not one number |
| installed `fields.npz` L_spk | 10 m (or 2 m far-field) two-way measurement at 0°/±20°/±40° H/V | L_spk not worse than the 12-inch proxy; SYS-18 null checked at the selected XO |
| `di_mean_db`, `di_slope` | polar map, 1/3-octave | DI within ±1 dB of the stored balloon estimate |
| distortion / headroom | **NOT TESTED by any stored artifact** | must be measured; no target is recorded |

Build checklist: **placement** freestanding per the 2026-12-14 amendment (no 2-D overlap refusal;
check 3-D penetration, clearance and cone sweep); **driver** compression driver + woofer selected,
bolt pattern drawn; **box** driver-specific Vb/Fb, 10-inch default, port velocity not modelled;
**DSP** XO and delay/polarity recorded (Home 800 Hz LR2 in the campaign; compact needs ≥1065 Hz);
**print** bed ≥330 mm, sections keyed/dowelled rather than butt-glued, 3 mm wall, service access;
**measurement** mic/interface/angle jig and thresholds fixed before the bench day.

## 10. Bottom line

The month produced **a horn worth building and a system that is not yet worth defending.** The
installed proxy says the acoustic winner is a mid-pack speaker (6/8), the actual best proxy is a
10-inch case that was never scored in a stored artifact, and every case fails the one system gate
that matters for a two-way at 800 Hz. Before more GPU time, the cheap, high-information actions are:
verify-tier `e914`, a **10-inch `e914`** installed case, and a persisted score artifact. Before a
prototype, the blocker is the printable solid and a driver-specific cabinet — neither needs a solve.
