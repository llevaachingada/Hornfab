---
id: KH-016
short_title: Raising g_bb_h widens H at 8 kHz on the rolled body and is paid for in throat loading
status: supported_with_scope
kind: empirical_result
statement: >
  On one fixed rolled body with one embedded brief, one frozen objective identity (v11) and one mesh family
  (epw 6, plus an epw-9 re-check), raising the CD-backbone blend `g_bb_h` from 0 to 1.0 at
  `g_bb_throat_frac` 0.15 is associated with a monotone widening of H at 8 kHz (54.8 to 77.9 deg) and with a
  monotone loss of throat loading AT THE 896.28 Hz GRID BIN (Re(z) 1.6331 to 0.6103); the band minimum of
  Re(z) over the scored band (the field `min_re_z_from_900`, which scans f >= 880 Hz) is NOT monotone near the
  control - it rises 0.9909 to 0.9997 at `g_bb_h` 0.35 and only then falls to 0.6103 at 1.0. The predeclared
  six-rule passing interval is `g_bb_h` 0.45-0.50, and lengthening the near-throat flare to
  `g_bb_throat_frac` 0.25 recovers the loading at `g_bb_h` 0.65 (band minimum 0.9928) so that all six
  predeclared rules pass with H 68.5 deg at 8 kHz.
scope:
  families: [rolled_family_rect_bb_v1]
  body: "rolled anchor fa5b207bca6d only (one body; the parent kind is rolled_family_rect_cd_v1)"
  sources: [assumed_ideal_piston_source_36mm_2A]
  mounting: [free_standing, quarter_model]
  band_hz: [1000, 8000]
  units: "degrees (full -6 dB widths, total included); dimensionless g_bb_h / g_bb_throat_frac; Re(z) dimensionless"
  mesh: "mesh.epw 6, BEAT CUDA, 29-frequency verify grid, 1024-point balloon DI, di_source = balloon"
  score_identity: "objective v11 (frozen), brief room_landscape_80x50_900_hf1440_v11cd (embedded in each config)"
  conditions:
    - "same control, same parent knobs; only g_bb_h / g_bb_throat_frac / g_bb_rollin_frac changed per job; g_bb_v = 0 everywhere"
    - "pass rules (six of them) written before the solves in docs/evidence/cd_backbone_2026-11-25/PREDECLARED.md; the dose bracket 0.35/0.45/0.65 was added post-hoc but predeclared before those three solves"
    - "simulated linear BEM evidence on an assumed ideal source; NOT a measurement of a physical product"
    - "the loading evidence sits at the 896.28 Hz saved grid bin, i.e. BELOW the 1000 Hz scored-band floor: the field named min_re_z_from_900 is computed as re[f >= 880].min() (analyze.py:129) and there is no 900 Hz bin. Quote it as 'the 896.28 Hz bin' or 'the band minimum over f >= 880 Hz', never as 'at 900 Hz'"
    - "the band minimum of Re(z) rises from the control to g_bb_h 0.35 before falling; only the 896.28 Hz bin value is monotone in g_bb_h"
does_not_apply_when:
  families: [klangfilm_lame_hv_bb_v1, klangfilm_lame_hv_cd, klangfilm_lame_hv_core, rows_bb_v1]
  contexts:
    - using J to choose a dose on this axis
    - quoting a coverage angle as if it were a setting
    - transferring the dose curve to another body or brief without its own control solve
    - describing this as a measured, built or listened-to horn
    - claiming a general law for backbone bodies (the Lame body fails rule 2 at every dose)
evidence:
  - relation: supports
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/rolled/runs/control/H/28 = 54.8 deg and #/rolled/runs/rolled_bb_h050/H/28 = 65.7 and #/rolled/runs/rolled_bb_h100/H/28 = 77.9 (8000 Hz is index 28 of the saved verify grid)"
    note: "H widening at 8 kHz, epw 6, same control"
  - relation: contradicts
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/rolled/runs/rolled_bb_h065/min_re_z_from_900 = 0.8638 and #/rolled/runs/rolled_bb_h100/min_re_z_from_900 = 0.6103 (control 0.9909)"
    note: "the widening is not free: rule 5 (min Re(z) not worse than control - 0.1) fails at 0.65 and 1.0 when the throat fraction is 0.15"
  - relation: supports
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/rolled/runs/rolled_bb_h065_th025/min_re_z_from_900 = 0.9928, #/rolled/checks/rolled_bb_h065_th025 (all six rules true), H at 8000 Hz 68.5"
    note: "the near-throat flare, not bb_h itself, sets the loading edge"
  - relation: qualifies
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/rolled/runs/rolled_bb_h065/J = 4.6755 (lowest of the batch) vs #/rolled/runs/rolled_bb_h100/J = 5.5594"
    note: "J is non-monotone on this axis: it falls to 0.65 and rises again at 1.0, while the predeclared verdicts fail at both"
  - relation: qualifies
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/mesh_gate (control epw6 -> epw9), #/rolled/runs/rolled_bb_h050_epw9 (H 66.0, min Re(z) 0.9974), #/rolled/runs/rolled_bb_h065_th025_epw9 (H 68.4, min Re(z) 0.9924)"
    note: "one refinement step at the same surface grid, not a convergence study; predeclared mesh gate = pass"
  - relation: qualifies
    ref: docs/evidence/cd_backbone_2026-11-25/README.md
    locator: "Pass-rule check table; dose bracket; batch 4-5; batch 6 Lame"
    note: "reported H/V widths, raw v11 terms and the Lame failure come from here; it is the authors' own reading of results.json"
  - relation: supports
    ref: docs/evidence/cd_backbone_2026-11-25/PREDECLARED.md
    locator: "pass rule 1-6; addenda 01:25Z, 01:40Z, 15:39Z"
    note: "the rules and the boundary criterion were written before the solves that they judge"
  - relation: qualifies
    ref: docs/evidence/cd_backbone_2026-11-25/analyze.py
    locator: "line 129: float(re[f >= 880].min())"
    note: "the field named min_re_z_from_900 scans f >= 880 Hz; the lowest such saved bin is 896.28 Hz, so the label and the computation disagree"
  - relation: contradicts
    ref: docs/evidence/cd_backbone_2026-11-25/results.json
    locator: "#/lame/runs/lame_bb_h100_m040 (H 2037/2335/2678/3070 = 54.9/50.9/46.8/54.8 while H at 8000 = 69.8; min Re(z) 0.4872), #/lame/runs/control (min Re(z) 0.7166, and rule 2 already fails: H 61.5-69.5 across 2037-4037)"
    note: "the same lever on the Lame body fails rule 2 at every dose and never recovers the 0.617 loading floor; this claim therefore does not transfer as a general law"
  - relation: supports
    ref: docs/knowledge/claims/KH-004_bb_h_blend_not_coverage.md
    locator: "the blend amplitude is a geometry mix, not a coverage target"
    note: "KH-004 keeps the geometry statement; this claim records the measured consequence"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/_cd_backbone_v1.py, symbol: "lambda(psi) / BB_KNOB_KEYS / MAX_BODY_SUM"}
  - {path: hornlab_search/design/generators/cd_backbone_family.py, symbol: KIND}
supersedes: []
---

# KH-016: on the rolled body, more `bb_h` does widen H at 8 kHz — and costs throat loading

**This is simulated BEM evidence, not a measurement of a physical product.** Every number below comes from
one predeclared fixed-candidate experiment (`docs/evidence/cd_backbone_2026-11-25/`): BEAT CUDA, freestanding
quarter model, 36 mm / 2 A **assumed** source, 29-frequency verify grid, 1024-point balloon `DI`, `mesh.epw` 6
(plus the predeclared epw-9 re-check), brief `room_landscape_80x50_900_hf1440_v11cd` embedded, objective v11
frozen. Nothing was built, measured or listened to.

## Scope (read this before reusing any number)

- **One body**: the rolled anchor `fa5b207bca6d` (a `rolled_family_rect_cd_v1` design solved through
  `rolled_family_rect_bb_v1`). The parent kind name in `scope.families` is the backbone adapter; the body is
  this one design.
- **One brief, one objective identity, one mesh family**: no J is compared across versions, briefs or meshes.
- **One axis**: `g_bb_h` (with `g_bb_v` = 0, so the V-plane row is bit-identical by construction). V changes
  seen are indirect.
- The widening is a **consequence of a geometry change**, measured. It is not a setting, and it does not turn
  `bb_h` into `coverage_h_deg` (KH-004 stands).

## What was measured (H at 8000 Hz, and the loading minimum)

`rolled.runs`, frequency index 28 = 8000.0 Hz. Widths are full −6 dB widths, total included degrees, no
interpolation between saved bins.

| Job (`g_bb_h`, throat, roll-in) | J | H at 8 kHz | min Re(z) from >= 880 Hz | Predeclared verdict |
|---|---:|---:|---:|---|
| control (`bb_h` 0) | 8.1209 | 54.8 | 0.9909 | control |
| 0.35, 0.15, 0.30 | 6.4735 | 60.1 | 0.9997 | fail rule 1 (60.1 < 62) |
| 0.45, 0.15, 0.30 | 5.7429 | 64.1 | 0.9981 | **PASS (all six)** |
| 0.50, 0.15, 0.30 | 5.4070 | 65.7 | 0.9972 | **PASS (all six)** |
| 0.65, 0.15, 0.30 | 4.6755 | 70.9 | **0.8638** | fail rule 5 |
| 1.00, 0.15, 0.30 | 5.5594 | 77.9 | **0.6103** | fail rules 2 and 5 |
| 0.65, **0.25**, 0.30 | 4.6787 | 68.5 | **0.9928** | **PASS (all six)** |
| 0.50, 0.25, 0.30 | 5.2719 | 65.4 | 0.9952 | PASS (all six) |
| 0.65, 0.30, 0.30 | 5.0058 | 66.9 | 0.9832 | PASS (all six) |
| 0.80, 0.30, 0.30 | 4.8746 | 69.0 | 0.9771 | fail rule 2 (87.2 deg at 4037 Hz) |

Three facts an agent must not compress into "`bb_h` widens coverage":

1. **H widening is monotone in the dose at 8 kHz** across the solved doses at throat 0.15
   (54.8 → 60.1 → 64.1 → 65.7 → 70.9 → 77.9 deg), and the predeclared rule 1 floor is 62 deg.
2. **The widening is not free.** At throat 0.15, rule 5 (min Re(z) not worse than the control by more than
   0.1) fails at 0.65 and 1.0. The **predeclared boundary criterion — the largest `g_bb_h` satisfying all six
   rules — puts the passing interval at 0.45-0.50.**
3. **The loading edge is set by the near-throat flare, not by `bb_h`.** Lengthening
   `g_bb_throat_frac` 0.15 → 0.25 at `g_bb_h` 0.65 lifts min Re(z) 0.8638 → 0.9928 while H at 8 kHz stays
   68.5 deg, and all six rules pass. (The saved check block rounds the same value to 0.993; the unrounded
   field is `results.json#/rolled/runs/rolled_bb_h065_th025/min_re_z_from_900`.)

### `min_re_z_from_900` is a label, not a frequency — record it as such

The field is named `min_re_z_from_900`, and
`docs/evidence/cd_backbone_2026-11-25/analyze.py:129` computes it as `float(re[f >= 880].min())`. The saved
verify grid has **no 900 Hz bin**: near there it has 896.28 Hz and then 1027.68 Hz. So:

- the scan starts at 880 Hz, not 900 Hz;
- the realised minimum of the failing doses is exactly the **896.28 Hz** bin (0.8638 at `bb_h` 0.65,
  0.6103 at 1.0);
- for the passing doses the realised minimum sits at a higher bin (5000.0 Hz for 0.35-0.50 at throat 0.15;
  2677.73 Hz for the throat-0.25 variants).

Never write "at 900 Hz". Say "min Re(z) over the saved bins at or above 880 Hz" and, when naming the bin,
name 896.28 Hz.

## J is non-monotone on this axis and must not pick the dose

J falls 8.1209 → 6.4735 → 5.7429 → 5.4070 → **4.6755** and then rises again to 5.5594 at `bb_h` 1.0. The
lowest-J candidate of the whole batch fails a predeclared rule, and the second-lowest (`bb_h` 0.65 at throat
0.15, J 4.6755) fails loading too. Keeper selection in this experiment was by the predeclared ranking (highest
minimum 6-8 kHz H, then 2-4 kHz spread, then loading margin), explicitly **not** J. See M1 findings
`3c624f7396c2208b` and `960c75bf36ecd0d9` in `EVIDENCE_BRIDGE.yaml`.

## Mesh: one refinement step, not a convergence study

`mesh.epw` 6 → 9 on the same generated surface grid (3632 → 6749 DOF for the 0.50 dose; 3652 → 6787 for the
keeper): the predeclared mesh gate passes — every HF delta keeps its sign and size, the control moves
≤ 0.25 deg, `bb_h` 0.50 gives H 66.0 deg and min Re(z) 0.9974 at epw 9, the keeper 68.4 deg and 0.9924. The
epw-9 re-check of `bb_h` 0.65 at throat 0.15 was deliberately **dropped**: Re(z) at 896 Hz was identical to
two decimals at epw 6 and 9 for the control and for 0.50, so the failure was treated as a flare effect, not a
mesh effect (PREDECLARED.md addendum 15:39Z). That is a justified skip, not a missing check — but it is also
not proof that loading is mesh-independent at every dose.

## Limitation that stops this becoming a general law

The same lever does **not** transfer to the Klangfilm-Lame body. Its control already fails predeclared rule 2
(H 61.5-69.5 deg across 2037-4037 Hz, with 64.2 at 2335 and 61.5 at 2678 below the 65 deg floor), `bb_h` 1.0
reaches 69.8 deg at 8 kHz but collapses to 46.8-54.9 deg at 2037-3070 Hz, and after a longer throat
transition and shorter roll-in the loading only reaches 0.5536-0.6081 against the 0.617 floor. **No Lamé
candidate passes any dose**, so the Lamé failure is a body limit (mouth/roll-on budget, depth), not a
dose-tuning problem. Anything read here applies to the rolled body under this brief; another family needs its
own control solve and its own predeclared rules.

## Related evidence outside this claim's scope

A separate predeclared transfer check re-solved the recipe on a **second** rolled body (`20874108fe25`) and it
passed all six rules against its own control (H at 8 kHz 68.3 vs control 54.5; min Re(z) 1.0005) —
`docs/evidence/cd_backbone_2026-11-25/results_transfer.json`, README batch 7. That is **outside the scope
declared above** (a different body, its own control), so this claim's scope line stays at one body; the
transfer is evidence that the recipe is not body-specific on rolled parents, not part of what KH-016 asserts.

Not done here: the conditional CMA search over (`bb_h`, `bb_v`, throat fraction, roll-in) that the evidence
README proposes; any physical prototype; any independent BEM cross-check (bempp) of these runs.
