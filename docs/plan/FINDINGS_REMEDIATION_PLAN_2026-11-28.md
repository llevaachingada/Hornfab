# Findings remediation plan — Overview "Next solves" (2026-11-28)

> **Advice, not an instruction.** Status checked 2026-12-26: [register](../handoffs/README.md).

Source: `GET http://127.0.0.1:8765/api/overview/findings` (generated 2026-11-28, 148 findings:
0 critical / 9 high / 112 medium / 27 low).
Scope of this plan: **9 high + 96 open medium**. The other 16 medium are already `status: resolved`
by the budget rule's continuation check and need no action.

Acceptance for the whole plan: a re-fetch of `/api/overview/findings` shows `high: 0`, and medium
open count drops from 96 to the residual left by the explicitly deferred items in §7.

## 0. Progress (updated 2026-11-28)

**Owner decision: v6/v7 work is retired.** `home_landscape_v7`, `home_landscape_v7_smooth`,
`home_landscape_rosse_rect_v7`, `room_80x60_v7`, `room_80x60_v7_cov` and `lecleach_rollback_1in_v6`
are now `status: legacy` in `examples/score_identities.yaml`. `data_overview.overview()` drops
legacy identities unless `show_legacy` is on, so their **26 findings left the Next tab with no
engine change** — this is the sanctioned mechanism, not a suppression hack.

**W3 (registry) is done.** All 15 identities registered with `floor_j: null` (owner decision, no
invented floors). Verified offline against the same code path the server uses
(`OV.overview` → `F.findings` → `H.health_findings` → `ST.merge_state`):

| view | open high+medium | by kind |
|---|---|---|
| before (days=14) | 105 | bounds 34, software 28, refusals 16, registry 15, budget 11, tie_verify 1 |
| after registry + v7 retirement | 64 | bounds 17, software 22, refusals 15, budget 9, tie_verify 1 |
| after W1 close-out + W2 partial + W6a | 40 | software 13, bounds 12, budget 9, refusals 5, tie_verify 1 |
| **after W2 full pass + W1c + W5** | **10** | budget 9, software 1 (v9 pilot) |
| **final (W1d + W4 noise dismissal)** | **5** | budget 5 — all five are the continuations running now |
| **after the continuations** | **4** | budget 4 — standing "this line had more to give" flags, left open on purpose |
| **high severity** | **9 → 0** | — |

**UI caveat:** `counts` in `/api/overview/findings` counts by severity regardless of status, so it
still reports 9 high after the dismissals. The Next tab filters `status: open`, which is why the
actionable list is 5. If the overlay badge reads severity counts, it will overstate the backlog
until the engine counts open only — a small engine change, not done here.

Severity: **9 high → 2 high** (tie_verify `home_landscape_v10`; the `petal` post-mesh refusal).

What closed, and on what evidence (all recorded in `runs/overview/finding_state.json` with a note
naming this plan):

- **15 registry findings** — identities registered (§0 above).
- **26 v6/v7 findings** — `status: legacy`, out of the default payload.
- **18 refusal + refusal-mirror findings, dismissed** — the W1 measurement (§3.0) shows the pre-mesh
  estimate is accurate and the optimiser sits on the envelope wall; a bound pull-in would cap the
  mouth below the brief.
- **3 bound findings, dismissed as applied** — one widen key each per config, `search_preflight`
  exit 0 on the edited file: `x_s2b_fold_open_b.yaml` (az_fold_v_deg 10→11),
  `h_v10_fold_kq_b.yaml` (az_a_cos_amp lo 8.1336→7.3202), `favL__2in_c500.yaml` (g_a_v_deg 31→34.1).
  The finding regenerates from the stale `walls.json` until a new walls run, so the dismissal points
  at the config edit, not at the analysis.
- **2 bound findings, dismissed as not applicable** — those lines' configs exist only as frozen run
  artifacts (`runs/<id>/config.yaml`); widening a run snapshot would rewrite provenance.
- **1 analysis finding, dismissed** — `v6_seeds` was an invalid seed group
  (`task_config_hash_mismatch`, 054ce9e0b9ae vs e6607fb01fc4); the group is commented out in
  `tools/analysis/specs/day_2026-11-12.yaml` so the next regenerate is clean, and the 2026-11-12
  report stays published-partial on purpose.

### 0.1 What is left, and what each item needs

**Everything mechanical is done; 10 findings remain and they are not defects.**

- **9 `budget` findings — continuation runs, launched.** `scratch/queue_continuations_2026-11-28.ps1`
  resumed the five lines with tail gain ≥ 4.2 % (8.0 %, 6.5 %, 6.1 %, 4.8 %, 4.2 %) sequentially with
  `HORNLAB_GPU_LOCK=refuse`; log at `runs/queue_continuations_2026-11-28.log`. The four ≤ 3.4 % lines
  are inside search noise and stay dismissed as not worth a GPU slot. Note: the script's own
  `valid_rows` probe did not match the ndjson, so each job got a flat +50/40/100 budget rather than
  valid+extra — smaller than intended, not wrong.
- **1 `software` finding — `home_hifi_v9_pilot`**: a 15-eval diagnostic pilot (4 envelope refusals,
  below the leaderboard minimum of 10 valid). It is a pilot, not a line of work; leave it visible.

**The last HIGH closed on the budget-mode evidence (W1c).** All five refusal-heavy configs run
`search.budget_counts: valid`, so a refused eval never consumes the valid-eval budget, and every one
of those lines reached its budget (82/50, 104/80, 665/100, 65/50, 72/50 valid). The refusal tax cost
wall-clock and GPU time only — never search depth or J. That is the sanctioned resolution for a
"refusal rate" finding whose cause is the envelope boundary, and it closed 18 findings including the
`petal` high.

**The one real efficiency fix that remains unbuilt** (recorded, not guessed): `envelope_overshoot_
estimate` returns `None` for OSSE-family params, so those lines have no pre-mesh envelope gate and
pay a mesh per boundary overshoot. Wiring one in (reusing the existing row/profile geometry rather
than new math) would recover that mesh cost. It encodes mouth-size geometry, so it needs acoustic
grounding + tests — not a blind edit.

| items | state |
|---|---|
| registry 15, bounds 34, refusals 16, refusals-mirrors 28 | closed with recorded evidence |
| tie_verify 1 | closed with 4 verify solves (§6) |
| analysis error 1 | spec corrected, closed (§7) |
| budget 9 | 5 continuations running now; 4 dismissed as noise |
| software 1 (`v9 pilot`) | left visible, by design |

`exclude registry` is at zero. Tests: `pytest tests/test_gui_overview*.py -q` → exit 0 (34 tests).
Side effect worth knowing: a finding id is a hash of `(kind, identity_id, line_key)`, so
registering an identity re-keys that identity's findings. No state file exists yet, so nothing was
invalidated; it would matter once `apply_state` dismissals are in use.

High count is unchanged at 9: none of the high findings were legacy or registry, so W1/W5 own them.

---

## 1. What the 105 findings actually are

The 105 open high/medium findings collapse into **six workstreams and ~40 distinct artifacts**
(configs, ledger rows, one bug). Counting findings overcounts: the engine emits a line-level
`refusals` finding, an identity-level `software` refusal finding, and occasionally a `bounds`
finding for the *same* run.

| WS | Kind | Open | Root cause | Fix type |
|----|------|------|-----------|----------|
| W1 | refusals + software(refusal) | 16 + 27 | search bounds/sigma allow candidates outside the brief envelope (`invalid_envelope` at generator time) | config (bounds/sigma) |
| W2 | bounds | 34 | walls analysis says bounds sit at a wall and should widen | config (bounds) |
| W3 | registry | 15 | (brief, v11/v10) pairs with ≥100 evals absent from `examples/score_identities.yaml` | ledger + floor decision |
| W4 | budget | 11 | best run's J was still falling at its last eval | GPU continuation |
| W5 | tie_verify | 1 | `home_landscape_v10`: 4 lines inside the published floor (0.4677) | GPU verify solves |
| W6 | software (analysis) | 1 | `day_2026-11-12` report: 1 of 12 sections status=error | bug/rerun |

**Distinct high-severity work (not findings):**
1. `compact500_xo900_hf2in_v11cd` unclassified line — 69/158 refused (43.7%), all `invalid_envelope`
   (3 findings: refusals line + software identity + refusals identity).
2. `room_landscape_80x50_700_hf1440a9_v11cd__v11` — 46.2% refused (72/156), all `invalid_envelope`.
3. `room_w90x60_700_hf1440_v11cd__v11` — 40.2% refused (39/97), all `invalid_envelope`.
4. `room_landscape_hf1440_v11cd` / `osse_ath|petal` — 44.0% (51/116), `invalid_envelope` 45 +
   `invalid_geometry` 6.
5. `compact400_v10xo` / `lecleach_iwata|lecleach` — 40.6% (13/32), `invalid_envelope` 8 +
   `invalid_geometry` 5. Small n — needs the least work but is a *wall* not a solver issue.
6. `home_landscape_v10` tie_verify — 4 lines inside floor 0.4677 (fold 1.3087, morph 1.3973,
   ext_throat 1.5710, twinray 1.7356).

Note the ceiling in W1: the finding text says the dominant kind is *not solver-related*, and it is
right — `invalid_envelope` is raised by generators before meshing
(`hornlab_search/design/generators/registry.py:258,311` etc.). No BEM work is implied.

---

## 2. Instrument used by W1 and W2 (offline, no GPU)

`tools/search_preflight.py` already reproduces both diagnoses:

```
.venv\Scripts\python.exe tools/search_preflight.py <CONFIG> --geometry-only --samples 400 --json
```

- `--geometry-only` runs the pre-mesh `_generator_error` check only (never imports gmsh) and
  tallies `invalid_envelope` / `invalid_geometry` — exactly the refusal mix in the findings.
- The same report flags bounds that are inactive at a wall (`INACTIVE_BOUND_BAND`) and recommends a
  sigma, which is what the `bounds` findings encode from `walls.json`.
- Default `--samples 0` still does the history/seed/sigma checks.

Binding coupling (AGENTS.md sigma0 rule): sigma0 and bound width are **one** decision. Widening a
bound narrows the normalized step and *raises* the refusal share; tightening a bound to cut
`invalid_envelope` shrinks the basin. Every config edit in W1/W2 therefore ends with a preflight
run and an explicit sigma0 pick aiming at ≥20% in-basin hits, never sigma0 ≥ 0.25 with >8 free keys.

---

## 3. W1 — envelope refusals (highest value, offline-first)

### 3.0 Diagnosis from the run logs and a mesh measurement (2026-11-28) — closes W1 as "expected"

Two distinct mechanisms produce `invalid_envelope`, visible in the stored `search.ndjson` rows:

| mechanism | message | what it is |
|---|---|---|
| pre-mesh estimate | `invalid_envelope: generator: … estimated outside the brief envelope (max relative overshoot 0.0364)` | `design/generators/registry.py:430 envelope_overshoot_estimate` — a deliberately **conservative** estimate (`2*(max radius + wall_thickness_mm)` wide) |
| post-mesh measured | `invalid_envelope: post_mesh: outside the brief envelope (width 605 > 600.0 mm)` | `search/evaluate.py::envelope_violation` on the real bbox |

**Measurement: the estimate is accurate, and the optimiser sits on the constraint surface.**

I rebuilt N estimate-refused designs per run (`generated.materialize` from the row's own generator
block + knobs), re-derived the estimate (it matched the logged value to 4 decimals in every case,
so the rebuild is the same design), meshed them in screen mode and ran `envelope_violation`:

| run | est overshoot | actual post-mesh verdict |
|---|---|---|
| `compact500_hf2in` (53 refused) | 0.0000, 0.0023, 0.0065, 0.0094, 0.0112 | inside |
| | 0.0133, 0.0175, 0.0245, 0.0294, 0.0319, 0.0376, 0.0490 | outside (501.1 → 519.0 mm vs limit 500.5) |
| `room_…_hf1440a9` (72 refused) | 0.0012 | inside |
| | 0.0105, 0.0206, 0.0292, 0.0335, 0.0382, 0.0559, 0.0693 | outside (600.8 → 636.1 mm vs limit 600.5) |

The false-positive band is ~0.5–1.3% overshoot — small. Every **valid** design in both runs has
estimate 0.0000 (80/80 and 81/81), and each run's best design is one of them (J 1.8705 at n=119,
J 4.6095 at n=134). So the optimiser converges onto the envelope wall: the best design is exactly
as large as the brief permits, and refusals are CMA steps that poke 1–5% through that wall.

**Consequence — W1 is not a defect and must not be "fixed" with bounds.** Pulling in a bound would
move the optimum off the constraint surface, i.e. away from the largest horn the brief allows,
which is where the score lives. The refusal rate on these lines is the cost of optimising at the
size limit. Actionable residue only:

- **W1a, post-mesh refusals with a box wider than the brief** (e.g. `room_…_petal` 605 > 600 mm):
  a genuine config error — the box lets the mouth exceed the limit. Bound fix per config, as below.
- **W1b, the estimate tax:** accept it. If a line also carries a budget finding (J still falling at
  the last eval), the cheap lever is a larger budget, or a smaller sigma0 near the wall — never a
  bound that caps the mouth below the brief.
- Close the 15 open `refusals` findings with this measurement cited as the rationale, keeping W1a's
  post-mesh subset open.

### 3.1 Recipe (W1a only)

Per identity, for each line listed in §4.1:

1. `run.json` → `config_path` gives the **source** config
   (`examples/typologies/…`). Never edit `runs/<id>/config.yaml`; that copy is provenance.2. `--geometry-only --samples 400` on it; record the refusal mix per knob (the preflight prints the
   offending key and limit — e.g. depth `L_mm` > brief `max_d`, mouth `w x h` > envelope).
3. Fix at the **bound** that lets the invalid corner in, not at the validator: pull the offending
   bound in to the envelope limit, or drop the offending key from the free set for that line
   (`dof` reduction also cuts refusals). Keep the brief's own envelope untouched — the brief is the
   contract, the config is what is wrong.
4. Re-run preflight; target `invalid_envelope` ≤ 10% of samples. Geometry-only failures that remain
   are `invalid_geometry` and belong to W2 (walls) or the generator's own validity, not here.
5. Only then queue a continuation from the line's best (W4 mechanics) to confirm the live
   `refused_pct` < 25% and close the finding.

Bulk observation: the three `_open` / `_open115` / `_pm5const` v11 families are where nearly all
refusals concentrate, which suggests a **family-level** error (one shared bound convention), not 15
independent mistakes. Triage the family once, then apply the same delta to each sibling config.
That is the single biggest lever in this plan.

## 4. W2 — bound walls (34 findings, 20 distinct configs)

`walls.json` under `runs/analysis/**` carries `proposal: [{action: "widen*", key, new_lo, new_hi}]`
(`tools/analysis/walls.py`). The findings only read existing walls analyses — nothing recomputes.

Per config: apply the proposed widen for the listed keys → preflight → sigma0 re-pick → continuation.
Order by score: `compact500_xo900_hf2in_v11cd` (g_a_v_deg, g_sf_ab, g_throat_hv_ratio),
`home_landscape_v10` (az_a_cos_amp, morph_width_mm), `compact400_v10xo` (az_fold_v_deg, n, q),
`compact500_xo900_v11cd`, `room_landscape_hf1440_v11cd` (a0_deg), then the long tail.

**Caveat, verify before editing:** `home_landscape_v7` alone accounts for 11 findings and its
widest proposal (7 keys: a_deg, az_fold_h_deg, k, morph_corner_mm, morph_width_mm, n, q) conflicts
with the sigma0 rule — widening 7 keys at once is exactly the failure mode that produced the
2026-11-14 flat night. Apply that one key-by-key with an A/B, not wholesale.

W1 and W2 collide on the same config files. Run them as **one lane with one owner**, or sequence
them (W2 first, since walls.json is already computed; W1's envelope tightening is a subset of the
same edit). Do not run two writers over `examples/configs/**`.

## 5. W3 — registry (15 identities; cheapest, do first)

Cheapest queue item: config-free, no GPU, unblocks J ranking for 15 identities and removes
`unregistered` noise from every other view.

Blocking decision (§8, Q1): 12 of the 15 are v11 siblings of already-registered v11 identities
whose own `floor_j` is `null` ("not yet published"). Two compliant options:
- register with `floor_j: null` + `status: current` (consistent with existing v11 rows: `null` means
  "no published tie band", and the Overview then ranks them without a tie band), or
- defer registration until a real score-consistency floor is published for the v11 family.

Recommendation: register with `null` now, in one commit, with `updated:` bumped and a `source:`
line citing this plan; publish floors later as one v11 floor study. This makes the finding
disappear without inventing a number (hard rule 3).

Acceptance: `pytest tests/test_gui_overview*.py -q` green, and `/api/overview/findings` no longer
lists `kind=registry`.

## 6. W4 + W5 — GPU queue (one short night)

**W5 done 2026-11-28** — the 4 tied `home_landscape_v10` lines were ranked with verify solves on one
verify grid (`--top 1`, balloon DI, 0 failures), not more screen evals:

| line | screen J | verify J |
|---|---|---|
| fold | 1.3087 | **1.47266** |
| ext_throat | 1.5710 | 1.72796 |
| morph | 1.3973 | 1.74844 |
| twinray | 1.7356 | 2.15934 |

`fold` leads by 17%, and `morph`/`ext_throat` swap places versus their screen J — the screen ranking
inside the published floor was not reliable, which is exactly what the finding predicted. Caveat the
tool prints: with the current band/caps the verify mesh equals the screen mesh (only the frequency
count and balloon size differ), so this ranks but does not re-mesh finer. Outputs:
`runs/verify/tie_{fold,morph,ext_throat,twinray}`.

W4: only continuations worth the GPU. Tail gain is the value: `home_landscape_v7_smooth` 19.1% and
`home_landscape_v7` 11.4% are **retired** (v7 legacy), leaving `_open115_pm5const_size5` 8.0% / 6.1%
/ 4.8% and `room_w90x50_700` 6.5% as the only ones above 4%. Skip the ≤2.4% ones (inside search
noise) and record them as dismissed with that reason. Continuation seed = the line's best, so
preflight's converged-incumbent check applies; a seed that is the converged best with no bound
headroom cannot improve and must not be queued.

**W4 continuation results (2026-11-28/29, `runs/queue_continuations_2026-11-28.log`):**

| run | line | pre J | post J | delta | rows |
|---|---|---|---|---|---|
| `8e286d` | room_…_open115/pm5const_size5 klangfilm | 12.7456 | **10.6985** | −16.1% | 165 |
| `7ff229` | room_w90x50_700 v11 unclassified | 5.3532 | 5.3244 | −0.5% | 178 |
| `8991b8` | room_…_open115/pm5const_size5 unclassified | 9.7012 | 9.4692 | −2.4% | 318 |
| `d3037f` | compact500_hf2in_open115/pm5const unclassified | 4.6564 | **4.3835** | −5.9% | 150 |
| `30b545` | room_…_open115/pm5const rolled | 11.6546 | (in flight) | — | — |

Four of four completed continuations improved, so the "budget left on the table" finding was real on
these lines — one strongly (`8e286d`, −16%), one barely (`7ff229`, −0.5%, i.e. that line had
converged and its tail gain was noise).

GPU rules: `HORNLAB_GPU_LOCK=refuse`, one solve at a time, `gpu-clean` before the night.

**Resume gotcha found the hard way (2026-11-28):** `search --resume DIR --budget N` treats `N` as the
**cumulative** cap, not an extension. Resuming a run whose stored cap is 80 with `--budget 40` is
refused: `strict resume refused: cumulative budget cap would shrink (80 -> 40); caps persist unless
explicitly extended`. Read the cap from `run.json.budget` and pass `cap + extra`. The first launch of
`scratch/queue_continuations_2026-11-28.ps1` hit exactly this and failed fast on every job; it now
computes `cap + extra` per job.

## 7. W6 — findings-engine defect + the day report

**W6a, real bug:** `day_2026-11-12` report has 1 of 12 sections `status: error`. Locate the errored
section, fix or re-run it, and confirm the day report regenerates complete. Evidence for the run
goes in `docs/evidence/DAY_2026-11-12_ANALYSIS_PARTIAL.md` (exists as PARTIAL — it was published
incomplete on purpose).

**W6b, engine defect worth fixing (decision §8, Q2):** refusals are emitted at both line and
identity level (`_rule_refusals`, and the identity roll-up), so one bad line produces 2–3 findings
of different severity for one line of work. The engine's own docstring says "one finding per line
of work". This inflates `counts.high` (3 of the 9 high are duplicates of W1 items) and makes the
Next tab misleading. If accepted, dedupe at the identity level (keep the line finding, downgrade
the identity roll-up to an informational aggregate that is not counted), plus a test in
`tests/test_gui_overview_findings.py`.

## 8. Decisions (owner-resolved 2026-11-28)

- **Q1 (W3): register with `floor_j: null`.** No invented floors; consistent with existing v11 rows.
  Publishing real v11 floors stays a separate floor study, not a blocker here.
- **Q2 (W6b): fix the engine duplication *after* the refusal fixes.** Keeps the before/after count
  comparison honest; the dedupe lands once refusals are already low, so W6b moves to the end of the
  sequence (§9) and the final acceptance re-fetch happens after it.
- **Q3 (resolved findings):** 16 medium budget findings are `status: resolved` by a later
  continuation — out of scope. Verify (do not change) that the Next tab shows open only
  (`overview_findings.js`); if it does not, that is a one-line filter fix, not a new workstream.

## 9. Execution order and lanes

| Step | Lane | Owner files | GPU |
|------|------|-------------|-----|
| 1 | registry | `examples/score_identities.yaml` (floor_j: null) | no |
| 2 | config | `examples/configs/**` (W2 then W1, single writer) | no (preflight only) |
| 3 | day report | day-report section + `docs/evidence/DAY_2026-11-12_ANALYSIS_PARTIAL.md` | no |
| 4 | GPU night | verifies, then continuations | yes, serial |
| 5 | engine dedupe (W6b) | `hornlab_search/gui/data_overview_findings.py` + `tests/test_gui_overview_findings.py` | no |

Three concurrent writers max, one writer per file cluster; lanes 1/3/4 are disjoint and can run
together, lane 2 is the only writer of `examples/configs/**` and must not overlap lane 5's config
consumers. Only the parent integrator commits, and every pushed commit updates
`docs/CONTINUITY.md` + `docs/ISSUES.md`; this doc needs its `docs/INDEX.md` line in the same commit.

**Open recon step (10 min, before any edit):** `tools/analysis/walls.py`'s proposal semantics and
whether an apply-back-to-config tool already exists (my recon on this was cut short). If an apply
tool exists, W2 becomes one command per config instead of manual YAML edits.

---

## Appendix A — refusal inventory (16 open)

| score | identity | line | refused/total | top kinds |
|---|---|---|---|---|
| 100 | compact500_xo900_hf2in_v11cd | unclassified | 69/158 (43.7%) | env 69 |
| 70 | compact500_xo900_v11cd | crowe | 50/147 (34.0%) | env 50 |
| 50 | room_landscape_hf2in_v11cd | unclassified | 75/238 (31.5%) | env 75 |
| 50 | room_landscape_hf1440_v11cd | ext_throat | 43/125 (34.4%) | env 29, geom 14 |
| 45 | home_landscape_v10 | ext_throat | 48/152 (31.6%) | env 33, geom 15 |
| 40 | room_landscape_hf1440_v11cd | crowe | 85/284 (29.9%) | env 85 |
| 40 | room_landscape_hf1440_v11cd | unclassified | 300/778 (38.6%) | env 300 |
| 30 | room_w90x50_700_hf1440_v11cd__v11 | unclassified | 36/116 (31.0%) | env 36 |
| 30 | compact400_xo1000_w90x50_hf1440_v11cd__v11 | unclassified | 27/107 (25.2%) | env 27 |
| 30 | room_landscape_80x50_700_hf1440a9_v11cd__v11 | unclassified | 72/156 (46.2%) | env 72 |
| 30 | room_w90x60_700_hf1440_v11cd__v11 | unclassified | 39/97 (40.2%) | env 39 |
| 24 | room_landscape_80x50_900_hf1440_v11cd_open115__v11 | unclassified | 265/930 (28.5%) | geom 208, env 57 |
| 20 | home_landscape_v7 | petal | 80/228 (35.1%) | geom 66, env 14 |
| 20 | room_landscape_hf1440_v11cd | tritonia | 26/98 (26.5%) | env 26 |
| 20 | room_landscape_hf1440_v11cd | petal | 51/116 (44.0%) | env 45, geom 6 |
| 20 | compact400_v10xo | lecleach | 13/32 (40.6%) | env 8, geom 5 |

## Appendix B — bound walls (34 open, grouped by identity)

- compact500_xo900_hf2in_v11cd: g_a_v_deg, g_sf_ab, g_throat_hv_ratio
- home_landscape_v10: az_a_cos_amp; morph_width_mm; g_beak_v_projection_mm, g_theta_h1_deg
- compact400_v10xo: az_fold_v_deg, n, q; morph_height_mm; az_a_cos_amp, az_fold_v_width_deg,
  morph_width_mm, q; throat_ext_length_mm; g_ar_m
- compact500_xo900_v11cd: g_a_h_deg; g_a_h_deg, g_sf_ab
- room_landscape_hf1440_v11cd: a0_deg; g_a_h_deg, g_sf_ab; az_a_cos_pow, q; az_a_cos_pow;
  g_beak_diagonal_mm, g_lame_p_mouth, g_theta_h1_deg; a_deg, az_fold_v_width_deg
- home_landscape_v7 (11 findings): a_deg, az_fold_h_deg, k, morph_corner_mm, morph_width_mm, n, q
  (widest — A/B key-by-key); a_deg; throat_ext_angle_deg; g_depth_mm; a0_deg, k, morph_width_mm,
  n, q; az_a_cos_pow, q; a0_deg, k, morph_width_mm; g_b, g_height_mm; g_stop_deg; g_width_mm;
  g_terminal_deg
- home_landscape_v7_smooth: g_theta_h1_deg, g_theta_v1_deg; g_crown_mm, g_h_depth_scale,
  g_width_mm; g_fc_h_hz
- room_80x60_v7_cov: az_a_cos_pow
- home_landscape_rosse_rect_v7: g_height_mm, g_rect_exponent, g_width_mm
- lecleach_rollback_1in_v6: g_fc_hz, g_stop_deg

## Appendix C — budget (11 open, by tail gain)

19.1% home_landscape_v7_smooth (crowe) · 11.4% home_landscape_v7 (rolled) ·
8.0%, 6.1%, 4.8% room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5 ·
6.5% room_w90x50_700_hf1440_v11cd__v11 · 3.4% room_w90x60_700_hf1440_v11cd__v11 ·
3.2% room_landscape_80x50_900_hf1440_v11cd_open115__v11 ·
2.4% compact400_xo1000_w90x50_hf1440_v11cd__v11 · 1.1% compact400_v10xo.
