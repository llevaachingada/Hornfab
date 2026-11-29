# Directional-sculpt program plan: multi-parent mechanism study, then controlled optimization

**Status: implementation plan, 2026-11-29. Governs the directional-sculpt / RX lane.**

| | |
|---|---|
| Governing brief | [07_OWNER_PROGRAM_BRIEF_2026-11-29.md](../research/typologies/rx_freestanding_2026-11-28/07_OWNER_PROGRAM_BRIEF_2026-11-29.md) (owner, verbatim) |
| Operating procedure | [06_ORCHESTRATOR_RUNBOOK.md](../research/typologies/rx_freestanding_2026-11-28/06_ORCHESTRATOR_RUNBOOK.md) and skill `hornlab-directional-sculpt` |
| Background | [knowledge card](../knowledge/typologies/directional_sculpt_rx.md) |

**Decision (2026-11-29): one lane, not two.**
- The owner brief is the umbrella. The wave loop built on 2026-11-29 is its execution engine.
- Wave 1 on E6 is the **Campaign A pilot on parent P1**.
- A separate lane would duplicate the builder, runner, gates and controls, and would split the ledger.
- Only the native BLD-landscape *parent development* (Phase 1) is CPU work that can run in parallel with GPU waves, for example in a side session.

---

## 0. What already exists (reuse; do not rebuild)

| Brief asks for | Already in the repo | Gap (ticket id) |
|---|---|---|
| Per-azimuth R-OSSE laws, superellipse aperture, independent return, driver-entry adaptation | v2 kernel `_directional_sculpt_v2.py`, built from YAML by `tools/geometry/directional_sculpt_v2.py bank`. `angular_law`: anchors at 0/22.5/45/67.5/90°, superellipse, `pinch {amp,pow,axis}`, mirrored `lobes`. `size_to` W×H. `return: {native: true}` = BLD rollback; otherwise the rounded return (ρ, end°, blend). v3: entry-repaired `R4_entry`/`R5_entry`. | — |
| Native BLD recipe, verified | R2 (25.4 mm, native rollback; 0.0775 mm RMS vs CAD for z ≤ 50 mm); R3 (scaled to 36 mm); R4/R5 (driver-matched, H/V orientation); R4_entry/R5_entry. **All are square, 369 × 369 × 157 mm** (bank `runs/directional_sculpt_v2_2026-11-28`, `runs/directional_sculpt_v3_2026-11-28_r2`). | **T1** landscape BLD parents |
| Overlay sculpt operator on a parent's dense rows | `tools/geometry/directional_sculpt_throat_bank.py`: terms `v_channel`, `h_waist`, `h_soften`, `h_tail`, `h_extension`, `diagonal`. Reproduces the legacy photo bank and E6 bit-for-bit. | **T2** any v2/v3 parent (today E6 only); **T3** circumferential width, V/fourfold and rotated terms; **T4** area-matched option |
| Hash-pinned matched screens, ladder, 4–12 kHz sweep | `solve_directional_bank.py`, `directional_wave_queue.py`, `directional_convergence_meshes.py` | **T5** per-parent control and admission (today the admission is pinned to the E6 family: r0 18, E6 source cap) |
| Gates, neck-mode probe, reports | `directional_wave_gate.py` (predeclared S1, G1–G5), `directional_axis_probe.py`, `directional_report`, cohort, convergence, sweep compare, field planes | **T6** gates relative to each parent's own baseline sweep |
| Optimizer | `directional_wave_next.py` (coordinate pattern search, optimizer-lite). Production CMA/BO exists for **dispatched** families only. | **T7** space-filling wave generator; **T8** production dispatch (owner-gated digest decision) |
| Ledger | Per-wave `gate.json`, `case.json` (`terms`, `variant_sha256`, `neck`) | **T9** machine-readable ledger plus plots |
| 16 kHz | Half-model meshes are possible (`--span half`); the DOF cap is 8900 in the CUDA budget guard | **T10** 16 kHz tier (owner: DOF cap) |

Seeds that are production families (FAV-001 Crowe-X OS-SE CD, FAV-008/010 `sculpted_rosse_meridians_v1`) are **dispatched**. They can use the existing optimizer with their own knobs, but not the overlay operator; see Phase 2.

---

## 1. Phase 0 — finish the E6 pilot (running now)

- Wave 1 (8 variants: H-only attribution, waist z 24/44, diagonal ±1, clean extension, waist radius 11.0/11.4) was screened: all ΔJ −0.40 to −0.74 → all `PROMOTE_TO_LADDER`.
- The L3 sweep night `ds_throat_wave1_sweep_2026-11-29` is running. Gate 2 decides.
- Then follow runbook §3H–I.
- Exit criterion: the wave-1 gate 2 is recorded in the card's wave log and the ledger (T9).

## 2. Phase 1 — build the parent set (CPU; tickets T1, T2, T5, T6)

### P-set (the brief §2; picked from existing evidence)

| Id | Parent | Why | Source |
|---|---|---|---|
| P1 | **E6_replay** (RX34 size, photo-like, rounded return) | Strongest recent body, fully baselined | `runs/directional_sculpt_v3_2026-11-28_r2/E6_replay` |
| P2a / P2b | **BLD-landscape**, native rollback / independent return | The brief §1: the actual BLD recipe developed into a landscape body | built in T1 from R4_entry |
| P3 | **Sculpted R-OSSE favorite**: FAV-010 `sculpted_sweep_r3` (29362ea758c4) or FAV-008 `sculpted_beak_r4` (6a04b927cdaa, owner note: smaller, bow the sides, add ATH-style V folds) | The older successful sculpted family | `examples/typologies/cd_explore_2026-11-25/` |
| P4 | **Compact CD favorite**: FAV-001 Crowe-X OS-SE CD (80×50, 700 Hz, HF1440, v11) | Same brief family and a compact CD body | `examples/typologies/cd_v11_completion_2026-11-20/cd11c__crowe_x_osse_cd.yaml` |
| P5 | **Slow-flare**: RX10c (k 5, q 2), 416 × 293 × 208 | Geometrically distinct | v2 bank |
| P6 | **Compact RX28-size**: RX28_E6 (333 × 230 × 154) | Size dependence (the brief §2, Campaign D) | v2 bank |

**Caution:** favorite J values come from their own runs and briefs (for example FAV-008 J 2.27). **Never compare J across briefs.** Every parent gets a fresh baseline under the one lane brief (Home-700 v11, `room_landscape_80x50_700_hf1440_v11cd.yaml`) before anything is compared.

### T1 — BLD-landscape parents (no new generator; v2 `bank` YAML only)

Start from the R4_entry case spec. Keep its BLD laws (a0 = 8 − 35 sin⁴p signed throat angle, with the V constricted in R5 orientation and the H in R4), the 36 mm driver-matched entry (2°) and the BLD k/q/r/m/b.

Progressive steps; each is one bank case with `control:` set to the previous step:

| Step | Change | Purpose |
|---|---|---|
| L0 | R4_entry unchanged (square 369 × 369, native rollback) | Anchor; must reproduce the saved mesh SHA |
| L1 | `size_to` 416 × 290 (RX34 aperture) by superellipse a/b only; BLD a0 law and return untouched | Landscape proportion only |
| L2 | L1 + `front_plane` 204 (RX34 depth) | Depth |
| L3 | L2 with the independent rounded return (E6: ρ30, end 200°, blend 12), `size_to.sizing_return` | P2b; termination contrast vs L2 = P2a |
| L4 | L3 + body anchors toward 80 × 50 (a anchors [30, 28.5, 26, 22, 20] as in the RX bank defaults) while keeping the BLD a0 throat law | Coverage development |

- **Authority check (the brief: "do native parameters already provide the authority?"):** run the v2 `deviation`/`authority` descriptors on each step vs the previous step, and the realized waist (min r/r0, waist z, orthogonal opening).
- If L1–L4 cannot reach 416 × 290 with min r/r0 ≈ 0.36–0.6 and monotone area, report **which** parameter is missing.
- Do **not** stretch the STL and do **not** re-section the CAD.

### T2 — overlay operator on any v2/v3 parent

- The builder already reads `parent: {bank, case, reference}`. Generalize `load_parent` so `preview.build(case)` works for v2-bank cases. The v2 and v3 bank YAMLs share the case schema; if not, add a v2 path.
- Assert that the rebuilt parent grid equals the saved `rows.npz` (this check already exists).
- Test: an all-null variant reproduces each parent's mesh SHA, as was done for E6.

### T5 / T6 — per-parent control and gates

- Add `--control-dir`/`--control-sha` to `solve_directional_bank.py`, and parameterize `solve_directional_vneck_screen.admission` by control: r0 and source cap come from the control's `case.json` instead of the E6 constants.
- The gate gets `--parent-screen` and `--parent-sweep` (defaults stay E6).
- The S1 and G1–G5 thresholds stay **exactly** as predeclared. They are relative to each parent's own baseline.

### Parent baselines (GPU, allowed in the lane)

For every P: screen + L3 ladder + 4–12 kHz sweep + axis probe + directional report. That is ≈ 6 parents × (1 + 2) min of GPU, plus probes.

- **Exit criterion:** a baseline table with J and terms, the gate-2 metrics in absolute terms, neck nodes and loading (`rez_min_from_fx`, `load`).
- Owner checkpoint: show the P-set views (same scale) and the baseline table before Phase 3.

## 3. Phase 2 — mechanism vocabulary (CPU; tickets T3, T4)

New overlay terms. Each is C2 and compact, with its realized-effect descriptor computed by the builder.

| Term | Brief §3 mechanism | Definition sketch | Realized descriptor |
|---|---|---|---|
| `h_waist.angular_width_deg` | Circumferential roundedness / angular width | Replace the fixed `1 − S(ψ/45°)` H weight with `1 − S(ψ/w)` | circumferential curvature at the waist; half-width angle of ≥ 50 % of the depth |
| `v_waist` (mirror of `h_waist`) | Twofold V constriction | Same law on the V side | min r_V/r0 |
| `fourfold {amp_mm, rot_deg, width_deg, z on/peak/end}` | Fourfold ridges, rotated 0/22.5/45° | `amp · Σ_k g(ψ − (rot + 90k))` · bump(z) | a4 of r(ψ) at the waist |
| `extent {class: throat\|mid\|body\|mouth}` | Ridge extent | Maps to the bump end at 0.15 / 0.5 / 0.8 / 0.95 of the core depth | **measured** authority: last z where \|Δr\| ≥ 0.25 mm, divided by depth |
| `area_match: true` | Section area | Per z, rescale the non-sculpted azimuths so A(z) equals the parent's A(z) (v1 had this) | max \|A/A_parent − 1\| |

- Normalize every descriptor by r0 and core depth (the brief §7).
- **Owner decision D-1 (DECIDED 2026-11-29 00:30 EST: "Yes, study-only arms").**
  - V-side constriction (`v_waist`, and V-inward fourfold lobes) is allowed **only as a labelled mechanism-study arm**: variant id prefix `STUDY_`, `note:` starting "study-only (D-1)".
  - Such arms are excluded from the RX candidate ranking. `directional_wave_next.py` must skip `STUDY_` ids as incumbents; implement this with T3.
  - They never go into an owner review packet as an RX surface.
  - The `v_channel` outward-only guard stays unchanged. `v_waist` is a separate term with its own guard (positive radius, monotone area unless `area_match`).

Tests: each new term is zero when off (a parent-SHA test); compactness; the area-match invariant; and a descriptor accuracy check against hand-computed rows.

## 4. Phase 3 — campaigns A–D as waves (GPU; the wave loop per parent)

Each campaign is a set of waves per parent. Use the same budget per parent and mechanism: **≤ 12 screens + ≤ 6 sweeps per wave, ≤ 3 waves per campaign per parent** before review.

| Campaign | Locked | Free (one-at-a-time first, then the pairs the ledger flags) | Design |
|---|---|---|---|
| A throat | body, envelope, source, return | `h_waist.radius_mm` (as r/r0), `waist_z_mm` (as z/d), `curvature_per_mm`, `angular_width_deg` | ±1 step from the parent (`directional_wave_next` coordinates), then a 3-level space-filling set (T7, ≤ 12) |
| B ridge | best A waist | `extent.class`, `h_extension.amp_mm`, angular width, recovery length | all four extent classes at fixed depth |
| C topology | depth ~ matched by min r/r0, area-matched pair | twofold H vs (D-1) V vs fourfold at rot 0/22.5/45; ± `diagonal` | natural and `area_match` versions of each |
| D body | best A+B recipe in **normalized** units | the parent itself (P1–P6), plus v2 `size_to` / `front_plane` / k-q for P2/P5 | same recipe across parents |

### Ordering

1. A on P1 (done in pilot form) and P2b.
2. A on P5 and P6.
3. B on the best two.
4. C.
5. D.

Review after every campaign with the owner packet (runbook §7).

### Numerical uncertainty

- Every CANDIDATE needs the runbook §5 ladder L2 check.
- Every campaign includes **one numerical replicate** (`--allow-replicate`) and one paired ± arm, to measure noise.

## 5. Phase 4 — Campaign E: joint refinement (owner-gated)

### Path 1, optimizer-lite (allowed)

- `directional_wave_next.py`, with the coordinates restricted to the parameters the ledger marks as influential (|effect| > 3× noise).
- Multiple seeds = several parents' incumbents.

### Path 2, production CMA-ES/BO (STOP AND ASK; needs T8)

1. Register a versioned generator (`directional-sculpt-throat-v1`, knobs `g_dst_*` = the ledger-selected coordinates, normalized). Use `hornlab-generator-family`.
2. Owner decides the `rows_bb_v1` digest strategy (transitive digest vs replay migration).
3. Owner decides the HF screen identity ([HF_SCREEN_10K_PROPOSAL](HF_SCREEN_10K_PROPOSAL_2026-11-28.md)).
   - Without it the production J rewards the 8.5 kHz mode trap, which is exactly what the wave-1 photo case showed.
4. Search configs per `hornlab-search-economy`:
   - seed = converged candidate;
   - σ0 = the wave-next steps;
   - bounds = the ledger's feasible ranges;
   - small tranches (≤ 60 evals), several optimizer seeds, the same budget per mechanism.

### Dispatched seeds (P3, P4)

- They can run production campaigns now, with their own knobs, as a **comparison arm**, if the owner wants.
- Do not port the overlay onto them; that would be a new generator.

## 6. Phase 5 — ledger, plots, synthesis (ticket T9; runs alongside everything)

### Ledger

`docs/evidence/directional_sculpt_ledger/ledger.jsonl`, one row per solved experiment. A writer `tools/analysis/directional_ledger.py append --wave-dir …` reads `case.json`, `result.json` and `gate.json`. Rows are append-only; corrections are new rows with `supersedes`.

```
{ "row_id", "date", "parent": {"id","mesh_sha256","baseline_result"}, "campaign", "wave", "variant_id",
  "variant_sha256", "terms": {...}, "free": [...], "locked": [...],
  "realized": {"min_r_over_r0","waist_z_over_d","aspect_max","area_min_over_source","extent_over_depth",
               "a2_waist","a4_waist","outer_WHD_mm"},
  "identity": {"mesh_sha256","mesh_rung","solve_hash","brief_sha256","lib_shas","tool_sha256"},
  "acoustic": {"J","dJ_vs_parent","terms_delta","gate1","gate2":{...values, gates}, "first_node_hz",
               "di_8_10k","axis_dev_db","rez_min_from_fx","load"},
  "uncertainty": {"ladder_checked": bool, "max_drift": {...}, "replicate_of": null},
  "status": "ok|refused|failed", "refusal": "...", "artifacts": {"response","traces","report","views"} }
```

### Plots

`tools/analysis/directional_ledger.py plots` produces:
- sensitivity per coordinate per parent (normalized x);
- interaction heatmaps for pairs;
- baseline-relative maps (ΔJ and each gate metric);
- a Pareto chart (H gain at 5.3–7.5 kHz vs first neck-node frequency vs 8–10 kHz DI).

### Synthesis

After Phase 3, write the 5-way classification the brief asks for in §7, with ledger row ids as evidence.

## 7. Phase 6 — integration recommendation (owner)

From the ledger, recommend one of:
- native per-azimuth law parameters (v2 laws);
- a transferable overlay operator;
- an area + shape representation (Track B);
- a combination.

The recommendation includes identifiable knob sets, seeds, bounds and constraints. Historical identities and scoring contracts stay untouched.

---

## 8. Ticket list for the next agent (in order; each one is a separate, testable change)

| # | Ticket | Kind | Size | Blocks |
|---|---|---|---|---|
| 1 | ~~Finish Phase 0: wave-1 gate 2, card wave log~~ DONE 01:12 (0 CANDIDATE; V channel carries the node; H_only node-free). Wave README still to write | run + docs | S | — |
| 2 | ~~T9 ledger writer~~ DONE (`tools/analysis/directional_ledger.py build|plots`; photo + wave 1 + E6). Still open: add production CMA rows and relief scoops | code + tests | M | everything after |
| 3 | T5/T6 per-parent control in runner and gates (E6 defaults byte-identical) | code + tests | M | Phase 1 baselines |
| 4 | T2 builder on v2/v3 parents (all-null reproduces each parent SHA) | code + tests | S | P2, P5, P6 waves |
| 5 | T1 BLD-landscape bank L0–L4 (YAML only) + authority report | CPU | M | P2 |
| 6 | Parent baselines P1–P6 (P3/P4 via their production configs: screen under the lane brief, then sweep) | GPU nights | M | Phase 3 |
| 7 | Owner checkpoint: P-set views + baseline table (D-1 already decided: study-only V arms) | ask | — | — |
| 8 | T3/T4 new terms + descriptors | code + tests | M | Campaigns B, C |
| 9 | T7 space-filling wave generator (Sobol/LHS over the selected coordinates, ≤ 12) | code | S | Campaign A breadth |
| 10 | Campaigns A → D (waves) | GPU loop | L | — |
| 11 | T10 16 kHz tier on half models (DOF cap decision) | ask + run | M | final HF claims |
| 12 | ~~T8 dispatch~~ DONE 2026-11-29 (owner: registry + replay allow-list; family `directional_throat_v1`; rows_bb_v1 195/195 replay-identical). CMA campaign A running; metric-BO task registered (runbook §12–§14). HF screen identity still an owner decision | owner | L | — |

- **Ownership:** only the parent integrator commits. Keep the whole lane in its own paths (`tools/geometry/directional_*`, `tools/analysis/directional_*`, `docs/evidence/directional_*`, `examples/typologies/directional_*`, `runs/directional_*`).
- **GPU:** one job at a time, lock `refuse`, detached nights. Never stop other lanes' jobs.
