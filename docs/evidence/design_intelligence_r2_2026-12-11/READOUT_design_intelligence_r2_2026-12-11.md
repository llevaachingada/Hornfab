# Design Intelligence r2 read-out (2026-12-11)

Read-only analysis of the completed r2 cohort. No solver, GPU, queue, config, brief or
night-YAML edit was made. New artifacts are under `runs/explorer/di_r2_2026-12-11/`.

## 1. Identity and scope

- Explorer snapshot generation: `20261211T140811Z-95790024b1`
  (`runs/explorer/snapshot-20261211T140811Z-95790024b1.json.gz`,
  `content_identity 95790024b1925b9905fb27c61a70b8ef4cbb98dc9eeac142a79405e7382f5fd9`,
  70,057 observations, 1,212 proposals). `runs/explorer/CURRENT` holds this token.
- DI companion index: `runs/explorer/di/20261211T140811Z-95790024b1`
  (`manifest_digest 0b143ac0e54ff2056e02ad668aa989c3e972d85db890c1a3bc2ec09248dd9e9f`).
  Scope was exactly the four r2 runs: 655 raw occurrences, 640 representative/work rows,
  640 descriptors, one cohort `04050540f2f7|500093b8cb6508f2` (FREEFORM, 10 m, normal source).
- All four runs: objective version 11, brief content hash `d5f27c726b67...`, source-fidelity
  `ac90822ba834cf5c`, mesh/fidelity screen `33915b7b4afc/n24` and verify `1b27c4015176/n29`
  (readout), distance 10 m, source normal, mount none.
- Fitness is **not** shared: `20261211T003653Z-screen-b5551e`, `...015220Z-screen-0b19f9` and
  `...022459Z-screen-c0ec91` have `search.fitness: home_w1_v1`; `...011003Z-screen-24eb2d`
  is a v11-J control (`search.fitness` absent, `config_name n420_d5f6_v11`). F, J and W1 are
  separate columns and are never ranked against each other here.
- DI `improve --goal historical` uses each run's own stored targets (`historical_exact`).
  The three goal digests differ: d18619 `aa85d85a...`, c0c68 `30b1e0c1...`,
  f9e06 `97a837ba...`. `goal.di` tolerances are null; DI does **not** price
  `cov_profile`, `di_roughness` or `flat_cv`. No weights were added.

## 2. Commands and exit status (all run from the checkout root)

```powershell
.venv\Scripts\python.exe -m hornlab_search.explorer live --status     # exit 0; rev 554, no sealed generation
.venv\Scripts\python.exe -m hornlab_search.explorer live --seal        # exit 1; LiveIndexBusy (live.lock held by the system8 indexer)
.venv\Scripts\python.exe -m hornlab_search.explorer build            # exit 0; generation 20261211T140811Z-95790024b1, 198.96 s
.venv\Scripts\python.exe -m hornlab_search.design_intelligence build-index --gen 20261211T140811Z-95790024b1 \
  --runs "runs/20261211T003653Z-screen-b5551e,runs/20261211T011003Z-screen-24eb2d,runs/20261211T015220Z-screen-0b19f9,runs/20261211T022459Z-screen-c0ec91" \
  --workers 4                                                        # exit 0; 640 descriptors, manifest above
.venv\Scripts\python.exe -m hornlab_search.design_intelligence improve --gen ... --key <key> --goal historical --doses   # exit 0 for all three targets
.venv\Scripts\python.exe -m hornlab_search.design_intelligence history --gen ... --key <key>                              # exit 0; empty lineage for all three
.venv\Scripts\python.exe -m hornlab_search.design_intelligence plan --gen ... --key <key> --inv <inv> --goal historical     # exit 0 for four knob plans
.venv\Scripts\python.exe -m hornlab_search.design_intelligence plan --gen ... --key <f9e06 key> --inv INV-adc0e749e8f9d42c  # exit 2; typed refusal
.venv\Scripts\python.exe -m hornlab_search.design_intelligence census --gen ...                                            # exit 0; L5=0, L6=0
.venv\Scripts\hornlab-search.exe pin-plan --run <each r2 run>                          # exit 1 for all four; no cma_covariance
.venv\Scripts\hornlab-search.exe narrow --run <each r2 run> --out <artifact under runs/explorer>  # exit 0; 0 bound changes
.venv\Scripts\hornlab-search.exe report runs/20261211T022459Z-screen-c0ec91 --out <artifact>      # exit 0; v1-v4 weight warnings
```

No `improve`, `plan`, `pin-plan` or `narrow` object was launched. Every plan is
`status: draft_unapproved`, `approval.required: owner`, `launch: never_from_this_object`.
The seal attempt was refused by the live indexer lock; the snapshot path was used instead.

## 3. Diagnosis (stored bins, historical targets)

`improve` reports `checks_run 9/12` for all three; the R-DI check is skipped because the
historical goal has no DI target, and R-SIZE is skipped because no size utilization was
recorded. `geometry_capability` is `ok` from the companion-index descriptor; `authority`
is `computed` with 11 knobs and `needed: false`.

| Target | Observed finding | Incomplete / data-collection | Not observed |
|---|---|---|---|
| d18619 | `COV_H_NARROW` 1200-1550 Hz (74.34/74.76/74.64 deg; lower bound 75) | 8000 Hz H narrow (69.52); 1763 Hz V wide (55.86) | detached H/V lobe, load deficit, Re-z ripple |
| c0c68 | `COV_H_NARROW` 1370-1550 Hz (72.98/73.71); `COV_H_NARROW` 5500-8000 Hz (74.11/74.13/74.67/71.54) | 900 Hz H wide (85.73) | V plane (all bins pass), detached H/V lobe, load deficit, Re-z ripple |
| f9e06 | `COV_V_WIDE` 3311-4260 Hz (55.32/55.34/55.19; upper bound 55) | 900 Hz H wide (87.47); 8000 Hz H narrow (69.29); 1763 Hz V wide (58.18) | detached H/V lobe, load deficit, Re-z ripple |

The observed d18619 H miss is only 0.24-0.66 deg. The observed c0c68 misses are 1.3-2.0 deg
at 1370-1550 Hz, 0.3-3.5 deg at 5500-8000 Hz. The f9e06 V excess is only 0.19-0.34 deg.
The 8 kHz H pinch of d18619 (69.5 deg) is the largest single excursion but is typed
`incomplete` (isolated bin, needs adjacent frequencies), not an observed violation.

## 4. Investigations, mechanisms and doses

The only registered-knob investigations produced are for the observed H-narrow findings:

| Target | Knob | Operator doses (parent -> arms) | Mechanism | Precedent (P3) |
|---|---|---|---|---|
| d18619 | `g_height_mm` | `-7.797/+7.797` (322.714 -> 314.917/330.511 mm) | `MECH_MOUTH_APERTURE` | 10 P3: 2 away, 8 inconclusive, 0 toward |
| d18619 | `g_k` | `-0.1082/+0.2374` (3.2083 -> 3.1001/3.4457) | `MECH_THROAT_ENTRY` | 10 P3: 2 away, 8 inconclusive, 0 toward |
| c0c68 | `g_height_mm` | `-7.395/+7.395` (314.304 -> 306.909/321.699 mm) | `MECH_MOUTH_APERTURE` | 10 P3: 2 away, 3 inconclusive, 5 toward |
| c0c68 | `g_k` | `-0.2374/+0.2374` (3.4523 -> 3.2149/3.6897) | `MECH_THROAT_ENTRY` | 10 P3: 2 away, 3 inconclusive, 5 toward |

Doses are the tool's measured "target 3 mm RMS wall displacement from the Jacobian" doses,
clipped to `[0.02, min(feasible, 0.25)]` unit steps (authority rms: d18619 g_height
30.778 mm/unit, g_k 8.167; c0c68 32.453 and 8.267). `g_width_mm` is at the 420 mm upper
bound (d18619 419.913; c0c68 419.247) and has no dose; its investigation is not plan-actionable.
Plan budgets are 3 solves and 1.42-1.44 GPU-min, approval owner.

Mechanism applicability is `unknown` for every finding; the plans cite KH-001/KH-028 as
qualifying/contradicting evidence. The observed H-narrow finding lists mouth aperture,
throat entry, termination, wall angle and "unknown" as competing mechanisms, so the
chosen knob is one candidate, not an identified cause.

c0c68's observed 5500-8000 Hz H-narrow and f9e06's observed 3311-4260 Hz V-wide receive
`verify_first` investigations, not knob plans:
- c0c68 `INV-6eed6520bb433005` (F-30606c72b1fdd441): "screen-fidelity solve with an
  observed finding in the top third of the band"; no geometry change until a verify repeat.
- f9e06 `INV-adc0e749e8f9d42c` (F-9eca58f7711b6c89): same; `plan` refuses with
  `bad_value: this investigation type carries no operator; there is no geometry change to plan`
  (exit 2). There is no V-plane knob operator in the r2 catalog for this finding.

`history` returned `came_from: null`, `descendants: []`, `experiments: []`,
`same_geometry: []` for all three targets. This is a **scope** result: the DI index only
contains the four r2 runs, so cross-run seed/verify lineage is not represented. It is not
evidence that no lineage exists.

## 5. Explorer feature comparison (main-lobe, stored bins)

H corridor 900-8000 Hz, V corridor 1600-8000 Hz, 75-85 x 45-55 deg, `width_basis=main_lobe`,
10 m normal source. `corridor_worst` is the largest single-bin deviation; `W1` is the
stored home measurement (RMS about the horn's own angle). They are different metrics.

| Design | Run | W1 screen / verify | J screen / verify | H mean+-rms | V mean+-rms | H worst / frac | V worst / frac | Load deficit / min Re z | W x H x D mm |
|---|---|---|---|---|---|---|---|---|---|
| `d18619ed243c` | c0ec91 | 2.359 / 2.376 | 2.6172 / 2.0777 | 76.6+-2.30 | 52.6+-2.36 | 5.48 / 0.78 | 0.86 / 0.92 | 0.00 / 0.75 | 419.9 x 322.7 x 266.7 |
| `c0c68e441525` | 24eb2d | 2.598 / 2.508 | 2.4843 / 1.8416 | 76.4+-2.60 | 50.2+-2.59 | 3.46 / 0.61 | 0.00 / 1.00 | 0.00 / 0.88 | 419.2 x 314.3 x 278.3 |
| `f9e06f122c15` | 0b19f9 | 2.858 / 2.773 | 3.2323 / 2.4219 | 77.7+-2.86 | 54.2+-2.75 | 5.71 / 0.89 | 3.18 / 0.69 | 0.00 / 0.69 | 400.0 x 324.2 x 255.3 |
| `3bcf0489098c` | b5551e | 3.500 / - | 2.8514 / - | 80.4+-2.87 | 50.6+-3.50 | 0.74 / 0.89 | 2.09 / 0.92 | 0.00 / 0.73 | 416.8 x 321.7 x 266.6 |
| `d161d374244b` | 24eb2d | 3.142 / - | 2.8951 / - | 81.2+-3.14 | 51.4+-2.28 | 1.07 / 0.83 | 0.07 / 0.92 | 0.00 / 0.73 | 419.2 x 335.0 x 274.6 |
| `6d7363df342c` | 24eb2d | 2.788 / 2.736 | 2.4370 / 1.8522 | 76.6+-2.32 | 52.0+-2.79 | 2.57 / 0.67 | 1.62 / 0.92 | 0.00 / 0.79 | 419.8 x 317.8 x 263.2 |

Reading the table:
- d18619 has the best W1/RMS, but one H bin at 8 kHz (69.5 deg) produces the largest
  single-bin H deviation. It is not the best "no bin outside the corridor" design.
- c0c68 has the best native J, a perfect V corridor, and the best H corridor among the
  W1-leading designs, but its H is narrow at both 1370-1550 and 5500-8000 Hz.
- f9e06 has the best 748a F (0.9209) but not the best 748a J (571b328c6c2a is 2.0754
  vs 2.4219); it also has the weakest V corridor (3.18 deg worst, 0.69 demonstrated).
- `3bcf0489098c` and `97d2d9426a3b` are the rank #0 and #1 H-corridor neighbors in the
  size-matched screen pool (H worst 0.74 and 0.85); `d161d374244b` is close behind
  (H 1.07, V 0.07). Their W1 is 3.500, 3.559 and 3.142 respectively, i.e. more wobble
  than d18619. They are trade-off seeds, not winners.
- Loading is not the problem at these three targets: load deficit 0, min Re z 0.69-0.88,
  and the DI `LOAD_DEFICIT` finding is `not_observed`. Outside-peak values are about -6.0 dB.
- In the H-corridor query over the size-matched screen pool (1002 ranked designs), the
  targets d18619/c0c68/f9e06 fall outside the top 80 because their worst H bins are
  5.48/3.46/5.71 deg; the top three are `3bcf0489098c` 0.74, `97d2d9426a3b` 0.85 and
  `d161d374244b` 1.07. That is a max-bin ordering, not a W1 ordering.

The `explorer query` sort by `home_fit_deg` is **not** the W1 metric: `query.py:204` uses
the legacy `bw_h/bw_v` arrays, whereas W1 uses `home_measurement`. The top `home_fit_deg`
rows of the full fleet were older ~450 mm turbo horns whose main-lobe corridor worst is
~46 deg; do not cite that sort as a W1 ranking. The main-lobe corridor queries above are
the explicit Explorer check.

## 6. Verify anchors and the inline-verify gap

The three named anchors are standalone verify runs, present in the snapshot:

| Run | Design | Config | Stored objective (eval 0) |
|---|---|---|---|
| `20261210T071704Z-verify-cde65f` | `d22f9a6d46cd` | `next_a` | 1.8885 |
| `20261210T071840Z-verify-b1292e` | `292200a5570a` | `next_b` | 2.6863 |
| `20261210T072022Z-verify-dd7591` | `a6ea1d432463` | `integrated_roll_verify` | 4.6678 |

None of these hashes appears in the r2 readout or the r2 Explorer generation. They are
older standalone verify anchors, not r2 anchors.

The r2 verify observations are **inline** siblings:
`runs/20261211T022459Z-screen-c0ec91/verify/designs/d18619ed243c` (mesh `1b27c4015176`,
29 frequencies) and equivalents in the other r2 runs. The readout contains 15 such verify
observations and the target values d18619 2.376/2.0777, c0c68 2.508/1.8416, f9e06
2.773/2.4219. They are **not** in the live index or the snapshot: `archive.discover_tiers`
requires `run.json` plus `designs/`, and the inline `verify/` folder has no `run.json`.
The live index has only the screen rows for these runs. This is why DI says
`FIDELITY_SCREEN_ONLY` and why its verify-first advice for c0c68/f9e06 is stale relative
to the readout, where the verify repeats already exist.

## 7. Built-in tool gaps hit

1. `pin-plan` fails on all four r2 runs: `run.json has no cma_covariance (re-run search
   after the covariance dump landed)`, exit 1. No pin recommendation is available.
2. `narrow` exits 0 but is a no-op on all four runs: `0 bound change(s)`; top decile
   n=17-18, no knob at a wall. The YAML changes only the seed (`912211->912212`, etc.)
   and the name suffix. It is not a usable narrowing recommendation.
3. `report` (HTML) warns `unknown objective weight 'cov_profile' ignored
   (known: ['cov','di','dislope','flat','load','rip'])`, and the same for
   `di_roughness` and `flat_cv`, repeatedly per design. The brief weights are
   `cov_profile 1.0`, `flat 0.5`, `flat_cv 0.5`, `load 1.0`, `rip 0.5`,
   `di_roughness 0.0`, `dislope 0.0`. The report's scalar parser is v1-v4; its
   objective-weight view drops two nonzero v11 terms (`cov_profile`, `flat_cv`).
   The stored v11 J in `run.json`/`status.json` is unaffected, but the report's
   explained breakdown must not be used to justify v11 J.
4. Explorer snapshot vs live generation: the live index is at revision 554 with
   `sealed_generation: null`; sealing was refused because the system8 indexer owns
   `runs/explorer/live.lock`. The snapshot generation used here is the fallback. The
   live index has the r2 screen rows but **not** the inline verify rows; the snapshot
   has the same omission. Standalone verify runs are visible; inline verify is not.
5. DI `history` is empty for all three because the index is scoped to the four r2 runs;
   cross-run lineage is outside the index, not absent from the archive.
6. DI census is `L0 655 -> L1 640 -> L2 640 -> L3 1 cohort -> L4 4517 P3 candidates ->
   L5 0 -> L6 0`. Every P3 candidate is excluded by a `brief_sha` compatibility
   mismatch; P1/P2 are 0 (P1 unresolved/no explicit control; P2 50,880 rejected).
   There are no controlled cross-run pairs and no forward-model/operator pass. The
   census threshold is not met (4 runs vs 10), so the deterministic case-based advisor
   remains the sanctioned result. P3 is association, not causality.
7. `plan.held_constant` pins source, mounting, mesh policy, grid, brief, objective version,
   distance and solver_sha, but **not** `search.fitness`. The c0c68 parent is a v11-J run
   while d18619/f9e06 are `home_w1_v1`; any preflight must state and pin the parent's
   fitness explicitly.
8. DI is still labelled PROPOSED in the governing ADR; these commands are advisory
   analysis, not delivered selection authority. No new objective, weight or gate was added.

## 8. What is grounded, what is hypothesis

Grounded (measured/read-out, not a new score):
- The W1/J screen and verify values above, the stored main-lobe corridors, loading,
  size, diagnosis statuses, census counts, command exits and typed refusals.
- d18619 is the best verified W1; c0c68 is the best native-J control; f9e06 is the best
  748a F (0.9209) but not the best 748a J: `571b328c6c2a` has the lower 748a verify J
  (2.0754 vs 2.4219). Those are separate columns and separate cohorts.
- The observed violations are small except the c0c68 8 kHz / 1370 Hz H-narrow and the
  incomplete d18619 8 kHz bin.

Hypothesis (tool-labelled, not causal):
- Every knob dose and plan. All are `draft_unapproved`, owner-approval required, with
  unknown sign/noise floor and only P3 precedents (0 P1/P2). The c0c68 g_height/g_k
  5-toward / 3-inconclusive / 2-away precedent is the strongest clue, not a result.
- No geometry change is justified for f9e06 by this tool: its observed issue is V-wide
  at 3311-4260 Hz and there is no V operator; its plan route is `not_supported`.
- The Explorer `home_fit_deg` sort is not W1 and must not be used to overturn the readout.

## 9. Concrete next candidates worth preflighting (no queue)

1. **c0c68 `g_height_mm` two-arm test** at 306.909 and 321.699 mm (parent 314.304;
   dose +-7.395 mm). Highest precedent signal (5 toward) and targets the observed
   1370-1550 Hz H-narrow. Preflight shape/mesh and pin the parent's v11 fitness.
2. **c0c68 `g_k` two-arm test** at 3.2149 and 3.6897 (parent 3.4523; dose +-0.2374).
   Same precedent; do not combine with g_height in one arm.
3. **d18619 `g_height_mm` two-arm test** at 314.917 and 330.511 mm (parent 322.714;
   dose +-7.797 mm) for the observed 1200-1550 Hz H-narrow. This is the best-W1 design,
   but the observed miss is only 0.24-0.66 deg and the plan's acceptance margin is
   max(2 x noise floor, 1.0 deg) with `noise_floor: null`; the test may be underpowered.
   Do not change g_width: it is at the 420 mm bound and has no dose.
4. **f9e06: no geometry change.** Use the existing inline verify (readout 2.773/2.4219)
   and a verify-fidelity repeat of the 3311-4260 Hz V-wide finding; do not apply the H
   knobs to a V-plane finding. If a new seed is desired for max-bin compliance, preflight
   `3bcf0489098c` (H 0.74 / V 2.09, W1 3.500) or `d161d374244b` (H 1.07 / V 0.07,
   W1 3.142) as a deliberate wobble-for-corridor trade, not as a W1 improvement.

## 10. Artifacts

- `runs/explorer/di_r2_2026-12-11/live_status.json` (rev 554; no sealed generation),
  `di_build.json`, `census_r2.json`
- `improve_d18619ed243c.json`, `improve_c0c68e441525.json`, `improve_f9e06f122c15.json`
- `history_*.json`, `plan_d18619_g_height.json`, `plan_d18619_g_k.json`,
  `plan_c0c68_g_height.json`, `plan_c0c68_g_k.json`, `plan_f9e06_verify_first.err`
- `query_cohort_H_mainlobe.json`, `query_cohort_V_mainlobe.json`,
  `query_homefit_mainlobe_r2.json`, `query_corridor_mainlobe_r2.json`,
  `detail_d18619ed243c.json`, `detail_anchor_cde65f.json`
- `pinplan_*.txt`/`.err` (exit 1), `narrow_*.yaml` (0 changes), `report_c0ec91.log`/`.html`
- Readout: `docs/evidence/campaign_home_2026-12-11/READOUT_campaign_home_2026-12-11_r2.md`

The r2 live night was not touched. No score, threshold, run artifact or historical
receipt was modified.
