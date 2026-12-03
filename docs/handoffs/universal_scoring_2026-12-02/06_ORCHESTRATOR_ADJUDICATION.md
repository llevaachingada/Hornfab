# Orchestrator adjudication and revised implementation specification
2026-12-02 | audited HEAD `238f8b9d`, branch `hornfab-all-2026-11-18` | supersedes `05_SENIOR_AUDIT_AND_REVISED_PLAN.md` where it conflicts; `00`–`04` remain evidence.

Read-only phase. No production edit, no solver/GPU/mesh, no archive rebuild, no git mutation. Every number below was produced in this session; commands are in §11. Lane reports are `scratch/2026-12-02_universal_scoring/{A_acoustic,B_archive,C_decision}.md` (gitignored working evidence, not committed documents).

---

## 1. Verdict

The Explorer, the archive, the replay engine and the acoustic metric library are all further along than either `02` or `05` assumes. **The missing capability is not a measurement layer and not an objective version. It is (a) canonical-score coverage of more than two families, and (b) exposure of the physical descriptors the repository already computes.** Both are CPU-only and small.

Three findings decide the plan, and none of them is in the senior audit:

1. **The canonical yardstick covers 2 of 6 families and 12.7% of the archive.** 8,318 of 65,405 occurrences (8,239 distinct physical responses) carry `canonical.j_acoustic`; all of them are FREEFORM or OSSE. R-OSSE (1,936), ICW (1,927), DIRECTIONAL_SCULPT (15) and ath_reference (15) have **zero** canonical scores. The owner's stated mission — compare the best previously solved horns across families — is therefore not a research problem, it is a coverage problem.
2. **The blocker is cohort split plus a deliberate ledger filter, not physics.** The archive holds two observation-distance cohorts (10 m: 22,898 occurrences; 2 m: 26,323). R-OSSE and ICW exist *only* at 2 m. Separately, `tools/analysis/v11_evidence_ledger.py:636` keeps only rows whose **native** objective version is ≥ 11, which is why the delivered ledger is two-family. A replay computes v11 correctly for every family (§4), so the filter is an identity choice, not a capability limit.
3. **The fold defect is real as code and absent as archive damage.** Across 100 sampled duplicate groups the stored `p_h`/`p_balloon` were bit-identical in 148/148 member comparisons and `Re(z_throat)` identical in 288/288, with no loading-onset disagreement. The 7,541 folds in this archive are copies of the same solve. It must still be fixed — not because today's folds are wrong, but because a folded row is *structurally blind* (§3, N3).

Consequently the next milestone is a **canonical replay ledger over both distance cohorts plus a small Explorer correctness and descriptor-exposure pass**, not an archive migration and not a new objective.

---

## 2. What changed against the senior audit

| Audit | Audit severity | Adjudicated severity | Evidence class | Measured impact in the live archive |
|---|---|---|---|---|
| S01 fold on a 4-curve proxy digest | P0 reproduced | **P1 capability, P3 archive impact** | reproduced here | 0/288 Re(z), 0/148 complex-pressure differences; 34 groups already flagged `physical_id_conflict` |
| S02 dedup before occurrence filters | P0 | **P2** | confirmed in code, quantified | 0 lost canonical overlays; **83** cross-method folds (cma 29, strict 30, cma_me 5, study:unknown 19 groups disappear from their own method's view); 3 physical solves lost under an OSSE+search_cma query |
| S03 launchpad copies the parent brief | P0 | **P1 (absent capability, not a bug)** | confirmed | `server.py:867` allow-list has no preference field at all |
| S04 snapshot identity | P1 | **P1, upgraded** | confirmed by lane B with six measured escapes | phase-only change **undetected**; same size+mtime swap **undetected**; changed feature implementation **undetected**; tampered `.curves.npz` **undetected** while corridor `frac` moved 0.0 → 0.1667. Generation pin is safe for replay; source proof is not |
| S05 loading semantics in query | P1 | **P1 strict only** | confirmed; effect measured | legacy vs corrected onset agree 200/200 on real grids with a support-derived gap bound |
| S06 comparability not gated | P1 | **P1** | confirmed | 26,323 occurrences at 2 m and 22,898 at 10 m can currently be ranked together with a warning only |
| S07 corridor censoring/support | P1 | **P2** | confirmed; policy is documented | `wfrac_band` is a declared lower bound; the real issue is that 29.8% of responses cannot be evaluated at all on 700–6000 Hz |
| S08 Explorer is poorer than V11 | P1 | **P1, and larger than stated** | confirmed + extended | v9/v10/v11 already own DI roughness and the CD matrix; the snapshot already stores `re_z`, `di` and `fdi` per frequency. This is exposure, not research |
| S09 Bayesian eligibility | P1 | P2 | confirmed | unchanged |
| S10 dataset-only records | P1 | P2 | **superseded** | the measurable gap is canonical coverage (5.9×), not dataset shards |
| S11 v8 absent, v10 corrects v9 | P1 | **confirmed** | code-read | `versions.py:29`; `scalar_v10.py:17,73`; `scalar_v11.py:189-191,255-256` |
| S12 storage/engine | P2 | P2 | unchanged | snapshot build is warm-cached; do not redesign |

**Correction to my own earlier message in this session:** I claimed S04 was overstated because `content_identity` appeared to bind feature vectors. It does not. `build.py:227-237` stores only a feature *summary* (`status`, `conv_key`, `loading_onset_hz`, `distance_m`, `source_motion`), and `build.py:400-402` hashes that summary. The audit's S04 stands.

---

## 3. Verified findings, with the evidence that decides them

### N1 — Canonical coverage is two families (new, P0 for the mission)

`canonical.j_acoustic` present, by family, in generation `20261202T041828Z-9eea76d0b9`:

| family | occurrences | with canonical J | physical responses | of which canonical |
|---|---:|---:|---:|---:|
| FREEFORM | 36,457 | 5,905 | 28,034 | 5,857 |
| OSSE | 25,051 | 2,413 | 18,628 | 2,382 |
| R-OSSE | 1,936 | **0** | 1,180 | 0 |
| ICW | 1,927 | **0** | 965 | 0 |
| DIRECTIONAL_SCULPT | 15 | **0** | 11 | 0 |
| ath_reference | 15 | **0** | 1 | 0 |

`SORT_KEYS["canonical_j"]` reads `ledger.canonical.j_acoustic` only when `status == "exact_complete"` (`query.py:150-151,591`), so the default ranking silently ranks 8,318 rows out of 65,405 and cannot rank R-OSSE or ICW at all.

Cause, in order of importance:

1. `tools/analysis/v11_evidence_ledger.py:636` filters to `native.objective_version >= 11`. Runs natively scored under v7/v9/v10 are dropped before replay, even though replay can score them.
2. `reference_phys` is a single 10 m reference derived from the canonical brief (`meta.json: reference_physical_setup.distance_m = 10.0`); rows at 2 m are marked `incompatible / not_replayed` with reason "physical setup differs from canonical" (`v11_evidence_ledger.py:360-366`). R-OSSE and ICW are 2 m only.
3. `discover()` walks run **configs**, so a tier without `config.yaml` is invisible.

### N2 — The cohort split is the real physics constraint (new, P0 for the mission)

Family × observation distance, all 65,405 occurrences:

| family | 2.0 m | 10.0 m | no distance |
|---|---:|---:|---:|
| FREEFORM | 16,228 | 11,882 | 8,346 |
| OSSE | 7,935 | 11,005 | 6,111 |
| R-OSSE | 1,180 | 0 | 756 |
| ICW | 965 | 0 | 962 |
| DIRECTIONAL_SCULPT | 0 | 11 | 4 |
| ath_reference | 15 | 0 | 0 |

These are not mergeable. DI, beamwidth and detached-lobe level are finite-radius pressures (`features.py:18`); a 2 m DI is not a 10 m DI. So "one canonical yardstick over the whole archive" is scientifically wrong, and the audit's single canonical brief would have produced exactly that error if extended naively.

**Correction (lane A, verified by the parent).** The table above reads a folded occurrence's absent features as "no distance", which understates both cohorts. Resolving every row through its `dup_of` chain gives **2 m = 31,957, 10 m = 24,805, unknown = 8,642** (raw buckets were 26,323 / 22,898 / 16,183). The 5,634 extra 2 m and 1,907 extra 10 m rows are genuine folds, not unknowns. Pilot "cohort_candidates" figures are deduped counts and are unaffected.

The correct object is **one canonical brief per declared physical cohort**: `(brief sha, objective version, distance, source setup, balloon grid)`. Within either cohort, four families are directly comparable at 2 m and three at 10 m. That is the product win.

### N3 — `dedup=false` is structurally unusable (new, P1)

`build.py:184-196` skips feature derivation for every `dup_of` row. All 7,541 folded occurrences therefore land on a grid with valid `bw_h/bw_v/di` but **NaN** `fdi/re_z/ml_*/cut_out/lobe_out/islands`. Verified directly: grid `c8a4a88c6b185a7b` holds 4 folded rows with `bw_h` 92 finite values and `fdi`/`re_z` 0 finite.

Consequence: the "permissive browse" fallback the audit says must stay useful shows width and DI while silently hiding loading, censoring and lobe evidence for 11.5% of the archive, and any loading filter marks those rows `unknown`. This — not the theoretical digest mismatch — is the operational reason to fix the fold path.

### N4 — Folds are genuine, and the digest is a perfect proxy here (new, P3)

Sampled with `random.seed(20261202)` over the 5,122 clean all-readable groups (identical 4-curve digest, no `physical_id_conflict`):

- 200 groups / 288 member comparisons: `max|ΔRe(z_throat)| = 0` in every comparison; bounded contact-onset disagreement 0.
- 100 groups / 148 member comparisons: `max|Δp_h| = max|Δp_balloon| = 0.0`, bit-identical.

So the defect is a capability failure with no current archive consequence. Do not migrate or rehash the archive for it. Fix the ordering because N3 makes folded rows useless, and label the fold as *verified by stored response equality* only where that was actually checked.

### N5 — The bounded onset implementation is unusable with the parameters `05` implies (new, P1)

Lane B measured legacy vs `sustained_onset_bounded` disagreement in 92/92 sampled members, all `unresolved_gap`, and diagnosed the cause: every sampled screen grid has a largest consecutive gap of **0.314–0.364 octave**, so a fixed `max_gap_octaves = 0.25` can never be satisfied. Re-running the same 200 heads with `max_gap_octaves = 1.0` gives **0 disagreements** (193 `valid`, 6 `not_reached`, 1 `censored_low` on both implementations).

Adjudication: B's 92/92 headline is an artefact of an unsatisfiable constant, not a semantic difference. The actionable finding is the opposite of "adopt and expect change": **the corrected onset must derive its gap bound from the stored grid** (for example `1.5 × median(Δlog2 f)`), or it will report `unresolved_gap` for essentially the whole archive. Record the chosen rule in the profile so it is auditable. With a derived bound, wiring the corrected implementation is a robustness fix with measured zero ranking change on this archive.

### N6 — Two DI definitions coexist and the query uses the wrong one for J mapping (new, P1)

- Stored `metrics.di_db`: `metrics/di.py:11-43` `di_from_balloon` with **equal weight** over directions and a single on-axis cut sample; dead pattern → `0.0`.
- Explorer `fdi`: `metrics/acoustic_v2.py:93-109` `balloon_di` with sinθ quadrature and the θ=0 pole row; dead → `NaN`.
- `query.py:813` builds `di_band_mean`/`di_band_slope` from **`fdi`**.
- v11 builds `cd_di_std` and every DI-based term from **stored `di_db`** (`scalar_v9.py:413`, `metrics/cd.py`).

Both arrays are already in the snapshot (`.curves.npz` carries `di` and `fdi` per frequency), so the Explorer can expose the stored-DI variant with no rebuild. Until it does, **no DI value in the Explorer is the quantity v11 prices**, and every "DI mean/slope" profile→objective mapping is approximate for a reason that is invisible to the user.

### N7 — Two width definitions, and the default happens to be the right one (new, P2, trap)

- Stored `bw_h/v_deg`: outermost −6 dB crossing pair, no-crossing → `180.0` sentinel, no censor flag (`metrics/polar.py:69-121`).
- Explorer `ml_h/v`: innermost crossings walking out from 0°, grid edge on failure, explicit `ml_*_cens` (`acoustic_v2.py:21-63`).
- v11 coverage reads `metrics.bw_h_deg` (`scalar_v9.py:413,570-571`).
- Explorer `width_basis` default is `legacy` = stored `bw_*`, i.e. **it matches v11**; `main_lobe` is the physically better but non-comparable view (`query.py:350`).

Therefore `width_basis` is a **profile identity field**, not a display toggle. A `main_lobe` profile must refuse translation to any registered objective. Geometry from this audit: same cut 18.062° (innermost) vs 94.109° (outermost) on a detached-lobe case.

### N8 — Most "missing" descriptors already exist (new, P1, reduces R2)

| requested descriptor | already implemented | where | needs |
|---|---|---|---|
| detrended DI roughness | `_di_roughness` = `std(DI − (a+b·log10 f))`, population std, ≥2 pts | `objective/scalar_v9.py:525-548` | stored `di` per freq — **in snapshot** |
| DI spread (M4) | `di_std_log_db`, log-f weighted, ≥3 pts | `metrics/cd.py:110-139` | stored `di` — **in snapshot** |
| supported loading onset | `sustained_onset_bounded`: must reach `hi`, octave dwell, max-gap rule, rejects end-of-band-only pass | `metrics/loading.py:630-700` | `re_z` — **in snapshot** |
| loading deficit | `integrated_deficit`: trapezoid of `max(0, r_min−r)` in ln f, NaNs never bridged, `coverage_fraction` separate | `metrics/loading.py:748-824` | `re_z` — **in snapshot** |
| off-axis spectral consistency | `fixed_angle_residual_db` (band_mean / trend), consumed by `offaxis_smooth` | `metrics/spectral.py:194`, `metrics/cd.py:594-617` | H/V cuts — **npz at build** |
| H/V polar correlation (M5) | `nacc_mean` | `metrics/cd.py:177-211` | H/V cuts — **npz at build** |
| listening-window distortion (M2) | `listening_window_metrics` / `_lw_from_cuts` | `metrics/cd.py:318-477` | balloon or cuts — **npz at build** |

Only two of the seven need a snapshot rebuild to expose; four need nothing but a query column. This is the single largest simplification available against `05`'s R2.

### N9 — Real band-coverage limitation (new, P1)

A 700–6000 Hz corridor request is evaluable on **34,535** of 49,222 physical responses; **14,687 (29.8%)** return `unknown` because the stored grid cannot cover the requested band (`band_support`, `query.py:412-449`). Family bands differ historically (500–5500, 500–8000, 250–8000, 4000–16000). So "compare across families" must either declare a band every cohort satisfies or report coverage per family. A profile that silently widens the band does not measure more horns.

### N10 — Documentation defect (new, P3)

`docs/knowledge/metrics.yaml:63-66` declares `symbol: offaxis_smooth_db` in `metrics/cd.py`. No such function exists; the implementation is `metrics/spectral.py:194 fixed_angle_residual_db`, imported at `cd.py:595`. Retrieval misses it. One-line fix.

### N11 — The published curves file is the ranked data and nothing verifies it (new, P1)

`content_identity` does not include any digest of `snapshot-*.curves.npz`, and `Snapshot.__init__` loads it without verification. Lane B demonstrated the consequence: changing `bw_h` in the curves file from 75.0 to 300.0 left `content_identity` unchanged while the corridor `frac` moved from 0.0 to 0.1667. Every ranked number in the Explorer comes from that file.

This is the single cheapest integrity win available: store `curves_sha256` in the snapshot JSON and verify it on load. Five lines, no schema change to the rows, and a tampered or truncated cache becomes a typed refusal instead of a silent re-ranking.

### Confirmed unchanged from `05`

S03 (launch carries no preference; `server.py:867` allow-list = `range_frac, sigma0, budget, bounds, apply_size_policy, goal, policy`), S09 (same-family eligibility only), S11 (v8 absent; v10 requires `ripple_region`; v11 requires `cd`).

**ASF formula as implemented** (`query.py:568-577`), verified: `d_i = s_i(f_i−r_i)/τ_i` (or `|f_i−r_i|/τ_i` for target mode), `R = max_i(w_i d_i) + ρ·Σ_i(w_i d_i)`, ρ default 0.01, ≤6 positive-weight criteria, ties by key. Per-row R is candidate-set independent; only rank numbers, Pareto flags and best-per-method pointers depend on the eligible set. Lane C's probe confirmed monotonicity and invariance, and found a real gap: **no test covers ρ-invariance, the 7-criterion cap, or irrelevant-candidate stability.**

---

## 4. Canonical replay: proven, and what makes it valid

Executed read-only on one response per family with
`replay.replay_run_dir(run_dir, design_hash, brief=load_brief_context("examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml"))`:

```
R-OSSE              0.364s status=exact_complete j=27.080072824059513
ICW                 0.071s status=exact_complete j=20.075983042501363
FREEFORM            0.074s status=exact_complete j=17.64193202433554
OSSE                0.073s status=exact_complete j= 7.425574694061856
DIRECTIONAL_SCULPT  0.037s status=exact_complete j= 8.120054141232515
ath_reference       0.041s status=exact_complete j=13.203761694957016
```

And the property that makes it a *common* yardstick rather than a mixture:

```
metric_source: 'regenerated'   stored_metrics_used: None   objective_version: 11
```

Every replay recomputes the metric set from the stored response with the current implementation, so historical metric-code drift does not enter the canonical column. That is exactly the "canonical common yardstick" identity `05` §4 asks for, and it already exists.

Cost anchor from the delivered ledger: 514 configs × 3 briefs = 10,883 rows in **1,804 s** with 4 workers. One brief over 48,819 responses is therefore ≈ 45 min at 4 workers.

Validity conditions, non-negotiable:

1. One brief sha + one objective version per canonical column.
2. One declared physical cohort per column (distance, source, balloon, angle count). Two cohorts, two columns; never merged.
3. Native version retained as provenance (`native.objective_version`, `compat_status="replayed_other_native"`), never as a ranking gate.
4. Canonical J is a **yardstick**, not a verdict: a horn built for another brief may legitimately score 20+ on the Home700 target. Rank differences are meaningful only within the declared brief.
5. Historical `native_j`, `score_id` and every stored artifact unchanged.

---

## 5. Brief and objective-version consolidation

136 brief YAMLs in 23 directories. Of the 1,486 run tiers, **1,214 resolve to 94 of those files**; **272 tiers record no brief at all** (early configs carry an inline target/weights block), and 24 tiers record a `config.brief_file` that is not the brief actually used after a CLI or embedded override (lane-measured; my independent 400-tier spot check found 0 recorded refs pointing at an absent file and 83/400 = 21% tiers with no recorded brief, consistent with 272/1,486). The 94 resolved files collapse to **75 distinct scoring semantics** (`objective.version + target + weights`), with **0 byte-identical alias groups** and 19 parameter-only variants. Three files are used under two objective versions (`organic_rollback_1in`, `hifi_90x60_1in`, `samonrip`) — a genuine cross-version ranking hazard.

Recommendation: **no consolidation, no renaming, no deletion.** Brief identity is already content-addressed (`meta.json` records a sha256 per brief) and score identity already separates objective block + weights + brief. The problem is not too many briefs; it is that only three are wired as comparison columns, and that 18% of tiers have no brief identity at all.

For the 272 anonymous tiers the correct fix is a **derived identity label, not a new brief file**: compute a `brief_identity` digest over the resolved inline `(objective.version, target, weights)` at build time and display it. That gives provenance and comparability without authoring 272 configs or a parallel registry. Fixing the 24 stale refs is a one-line precedence correction (the effective embedded name should win, with the recorded ref kept as provenance).

Classify, do not merge:

- **Declared comparison briefs** (canonical per cohort): the Home700 V11 CD brief at 10 m, plus one declared 2 m canonical brief to be nominated by the owner. Everything else is a design brief.
- **Design briefs** (the other ~134): provenance for their runs. Keep.
- **Aliases / parameter-only variants**: acceptable to group in a *report* by resolved `(band, coverage mode, distance, objective version, weights sha)` for readability; never by filename.

Objective versions: keep the existing `(1,2,3,4,5,6,7,9,10,11)` dispatch untouched. v9 must not be "repaired" — v10 is the correction and v11 the successor. Note that `hornlab_search/objective/scalar_v8.py` exists on disk while v8 is absent from `SUPPORTED_OBJECTIVE_VERSIONS` (`versions.py:29`), so v8 is unregistered experimental code by construction, not a lost version. No new version is proposed by any verified gap in this audit.

One genuine asymmetry to record rather than fix: **v9+ has no DI-level term** (v9 `V9_WEIGHTED_KEYS = cov_profile, rip, flat, load, dislope, di_roughness, flat_cv`; v6 has `di_rise` instead of `di`). A user preference "I want more DI" therefore has no v9/v10/v11 target. It maps only to v1–v5/v7. That is a scoring decision for the owner, not a defect.

---

## 6. Acoustic metric matrix (adjudicated)

Every row is reusable as-is or exposable from stored data. "Query" = available today from the snapshot; "build" = needs the npz once.

| descriptor | equation | source of truth | today | verdict | mapping to a registered objective |
|---|---|---|---|---|---|
| **detrended DI roughness** | population `std(DI − (a+b·log10 f))` over finite in-band samples, ≥2 else 0.0 | `scalar_v9.py:525-548` | not exposed | **reuse + expose from stored `di`** | **exact** to v9/v10/v11 `di_roughness` (same formula, same tolerance) when the stored `di` column is used |
| DI spread (M4) | `sqrt(Σw(DI−mean_w)²/Σw)`, log-f weights, ≥3 else nan | `cd.py:110-139` | not exposed | **reuse + expose** | **exact** to v11 `cd.di_std` |
| **off-axis spectral consistency** | `y_k = S(f_k,a) − S(f_k,a_ref)`; `rms(y − mean y)` or `rms(y − polyfit₂(log2 f))`; refuse if `n−params<2` | `spectral.py:194`, `cd.py:594-617` | not exposed | **reuse at build** | **exact** to v11 `offaxis_smooth` (worst declared angle) |
| **frequency-dependent coverage** | Explorer `e=max(max(lo−w,0),w−hi)`, `mean_dev=Σw·e·det/Σw·det`, `wfrac_band=Σw·ok/log2(hi/lo)`; v9 `cov_narrow_ratio·(lo−w)²/100` | `query.py:457-502`; `scalar_v9.py:437-460` | query | **reuse both, never equate** | **approximate**: same target, different aggregation, no censoring/support in v9 |
| **supported loading onset** | must pass at `hi`; run size ≥2; octave span ≥ dwell; every log-gap ≤ max_gap; `censored_low` when `i==0` | `loading.py:630-700` | legacy bin-dwell in query (`query.py:769-778`) | **reuse; retire legacy for comparison** | **unsupported as a target** — no registered term prices onset. Refuse |
| **loading deficit** | `I=Σ½(d_i+d_{i+1})·ln(f_{i+1}/f_i)`, `d=max(0,r_min−r)`; `coverage=covered/requested`; NaNs never bridged | `loading.py:748-824` | not exposed | **reuse + expose from `re_z`** | **NOT exact — approximate proxy at best, and not monotone.** The registered v7/v9–v11 raw load is `max(0, log2(lfp20·lfp_crossover_ratio/fx)) + max(0, loaded_re_z − min Re z over [fx, min(band_hi, f11)])` (`scalar_v7.py:334-371`), a crossing-plus-window-worst penalty, not a mean deficit. A measured fixture reverses rank between the two (parent-derived: P raw 0.05 / deficit 0.170 versus Q raw 0.27 / deficit 0.0), so no monotone proxy exists either. v1–v3, v6 and v8 use yet other definitions. Map as **unsupported target** and keep the descriptor separate. |
| **comparability gating** | declared predicate over `z_throat_convention, source_motion, scope, balloon_layout, distance, angle_convention`; `conv_key` already computes it | `features.py:30-31,88`; warn-only `query.py:894-921`; opt-in `conv=` `query.py:756-759` | warn only | **extend: strict by default for `rank=pref` and any export** | n/a (gate, not objective) |
| **missing / censored** | typed statuses + `coverage_fraction`, `n_indeterminate`, `endpoint_missing`, `edge_gap_oct`, `max_internal_gap_oct` | `loading.py` dataclasses; `query.py:412-449` | present but two vocabularies | **extend: one vocabulary** | n/a |

Explicit non-goals, to prevent scope creep: no perceptual weighting, no Olive coefficients, no universal CD target, no loading threshold presented as perceptual truth, no absolute-level cross-response comparison, no far-field extrapolation. The archive is uniform-velocity-cap BEM with no enclosure and no viscothermal throat loss; every number is a simulation of that model, not a measurement of a cabinet.

---

## 7. Revised R0–R7

| package | scope | exit gate |
|---|---|---|
| **R0** | Baseline and ownership recheck. Done in this session: HEAD/branch, live generation, dirty-file ownership, no GPU lock, no Julia host, 1216/8192 MiB used, no lane lock. | closed |
| **R1** | **Canonical cohort replay.** Two declared cohorts. Extend `tools/analysis/v11_evidence_ledger.py` with `--reference-distance-m` and `--include-native-below 11`; write to a **new** ledger directory; never overwrite `v11_common_2026-11-30`. **Dependency:** no v11 brief targets the 2 m cohort — every v11 brief in the inventory is 350–8000 Hz at 10 m, while the 2 m cohort is dominated by v1/v3/v4 coverage-only briefs (`axi_90x90_1in` 86 tiers, `organic_rollback_1in` 35, `b3a_pa_90x90_400_square_v4` 29). A 2 m v11 CD brief must be authored from existing keys and owner-approved before the 2 m column exists. | a new ledger with ≥95% of readable responses per cohort at `exact_complete`, `metric_source=regenerated`, `worker_errors=0`; existing ledger byte-unchanged |
| **R2** | **Explorer fold and identity correctness.** Derive features before folding (or for links too); filter before grouping; curves digest into `content_identity`; label folds as verified only when compared; `dedup=false` must not show NaN-only rows as evidence. | synthetic fixtures for all five fold cases; `dedup=false` rows carry either real features or an explicit `folded` status; `content_identity` changes when the curves npz changes |
| **R3** | **Descriptor exposure.** Stored-DI mean/slope/roughness, loading deficit, loading support, corrected onset statuses — all from existing snapshot arrays. `width_basis` recorded in every result and refused in translation when `main_lobe`. | analytic fixtures from §6; two divergent profiles select different horns on the live snapshot; no rebuild needed |
| **R4** | **Profile and mapping gate.** Immutable resolved profile (band, cohort, criteria, tolerances, width basis, evidence policy) + a per-criterion `exact/approximate/unsupported` map to a registered brief. No new YAML keys, no new objective. | a profile that names an unsupported criterion refuses with the criterion named; a supported profile emits a draft whose diff is listed field by field |
| **R5** | **Dataset-only and coverage census.** Read-only join of archive records to dataset shards; report missing/conflicting with counts. Adapter only if material. | counts published; no store change |
| **R6** | **Ranking validation.** Native J only within contract; canonical replay within cohort; ASF; non-compensatory gates; Pareto. Report top-k overlap, rank correlation, excluded/unknown, loss contributions. | casebook with numbers, including the unknown share per family |
| **R7** | Optional solve request, only if R6 shows an evidence gap. Owner approval before any BEM. | deferred |

Dependencies: R1 and R3 are independent and parallelisable. R2 is parallel to both (different files). R4 depends on R3's criteria existing. R6 depends on R1 + R3.

---

## 8. First patch package for approval (P1)

Scope: prove the complete profile → selection → mapping-draft workflow, fix the two correctness defects that would otherwise invalidate the demonstration, and lift canonical coverage. CPU-only, no BEM, no history rewrite. Six file-level changes, in order.

**P1.1 — cohort replay tool** `tools/analysis/v11_evidence_ledger.py`
- ~~add `--reference-distance-m` (default: current behaviour, 10.0) used by `reference_phys`~~ — **superseded by 07 H01**: a distance flag alone is rejected because `reference_phys` derives from the modal setup of natively-named runs and asserts the driver pin; an explicit validated cohort spec is required instead.
- add `--include-native-below-version N` (default: current behaviour) so non-v11-native runs are replayed and recorded as `compat_status="replayed_other_native"` instead of dropped at line 636;
- keep `native.objective_version` in every row.
- Run twice into `runs/ledgers/canonical_10m_2026-12-xx/` and `runs/ledgers/canonical_2m_2026-12-xx/`.
- Test: `tests/test_v11_evidence_ledger.py` (or nearest existing) — a fixture run whose native version is 9 is kept, replayed, and marked; a 2 m run is `incompatible` under the 10 m cohort and `compatible` under the 2 m cohort.

**P1.2 — Explorer fold and integrity correctness** `hornlab_search/explorer/build.py`, `query.py`
- derive features for every response-bearing occurrence before folding (≈ +7.5k npz reads, ~15% more feature work; the warm-build time of ~147 s is `05`'s figure, not re-measured here);
- keep the 4-curve digest as a *fast reject*, and when a candidate group's features exist, require the response-derived vectors to match before folding; mismatch → `physical_id_conflict` (already flagged, now actually checked);
- add a cached `response_sha256` per occurrence (computed on a cache miss) to `_curve_digest` and to the identity tuple, closing the phase-only and same-stat-swap escapes;
- store `curves_sha256` in the snapshot JSON and verify it in `Snapshot.__init__` — without this a tampered curves file re-ranks the archive silently (N11);
- add `feature_logic_sha256` (hash of `features.py`) to identity so an implementation change cannot reuse the old generation id;
- mark folded rows with an explicit `folded` feature status instead of leaving vectors NaN.
- Tests: `tests/test_explorer.py` — five synthetic fold cases (curves-equal/Re(z)-different, phase-different, balloon-different, unreadable member, method-mix overlay) each asserting no fold or an explicit conflict; plus a curves-file tamper test asserting `load_snapshot` refuses, and a same-size+mtime restore test asserting the content is re-read.

**P1.3 — filter before group** `hornlab_search/explorer/query.py`
- move grouping after cohort/tier/method/evidence filters; the representative is chosen among *eligible* occurrences; occurrence metadata stays on the row.
- Test: a group whose head is excluded by `method=` still yields the group under the other method, with the representative changed.

**P1.4 — comparability default** `hornlab_search/explorer/query.py`
- `rank=pref` and manifest export default to strict `conv_key` cohorting; `rank=sort` browse keeps warnings; a single `strict=` override with an explicit label.
- Test: mixed 2 m/10 m preferences return zero ranked rows with a reason, not a warning-only ranking.

**P1.5 — descriptor exposure** `hornlab_search/explorer/query.py`
- add `di_stored_mean_db`, `di_stored_slope_db_per_dec`, `di_roughness_db` (from the stored `di` array via the v9 formula), `load_deficit`, `load_support_frac` (from `re_z` via `integrated_deficit`), and expose the corrected onset status vocabulary. Purely query-time;
- derive the onset gap bound from the stored grid (`1.5 × median Δlog2 f`) instead of a fixed constant, and record it in the result. With a fixed 0.25 octave bound the corrected implementation reports `unresolved_gap` on 92/92 sampled members because screen grids step 0.314–0.364 octave (N5); with a derived bound it agrees with legacy 200/200;
- Tests: the four analytic fixtures in §6 (linear-DI roughness 0.0; M4 = 2.1213203436 dB; deficit 0.6236 / coverage 1.0 and 0.2079 / 0.3333; onset `not_reached` for `[F,F,F,T]`), plus a grid-derived-gap case asserting `unresolved_gap` is not returned for a 0.33-octave grid.

**P1.6 — mapping gate** `hornlab_search/explorer/launchpad.py` + `gui/static/explorer.js`
- `build_draft` returns `mapping: [{criterion, target_key, status: exact|approximate|unsupported, note}]` for the active profile; any `unsupported` refuses the draft with the criterion named. No brief rewriting, no silent copy.
- Test: a loading-onset-target profile refuses; a size+band profile returns `exact`/`approximate` rows and a byte-identical brief sha.

**P1 acceptance gates**

1. Existing suite green: `pytest -m "not slow and not gpu and not crosscheck and not native"` at HEAD plus P1.
2. New ledger: ≥95% `exact_complete`, `metric_source=regenerated`, `worker_errors=0`, and `runs/ledgers/v11_common_2026-11-30` byte-identical.
3. Live-snapshot demonstration: two divergent profiles select different top horns; every ranked row's `pref_terms` reconciles to its printed R; the excluded/unknown counts are reported.
4. Historical invariance: no change to any `native_j`, `score_id`, run artifact or brief.
5. Refusal: at least one profile criterion that has no registered term produces a typed refusal and writes no file.

Estimated effort: P1.1+P1.2 are the long poles (≈1 h of CPU replay and a ~170 s warm rebuild); P1.3–P1.6 are small, test-led edits.

---

## 9. GUI and optimizer integration requirements

- Show **provenance per row**: cohort (`distance`, `source_motion`, `scope`), brief sha, objective version, `metric_source`, and whether the score is native or canonical. No mixed-cohort ranking without an explicit label.
- Show **two DI numbers only if both exist**, labelled: "archived DI (equal-weight)" and "Explorer DI (area-weighted)". Do not present one as the other.
- Show **width basis** next to every coverage number; `main_lobe` must be visibly marked non-comparable.
- The launchpad must display the **three modes** and the per-criterion mapping status. "Refine this horn" keeps the parent brief; "optimize my preferences" either maps with a field diff or refuses. Never silently copy the parent brief after a preference edit.
- Optimizer: reuse CMA (`goal=refine`), CMA-ME (`goal=explore`) and the existing BoTorch study drafts unchanged. Seed admission, job ownership and GPU-busy refusal stay where they are. Do **not** auto-launch, do not truncate QD elites, do not mix size scores on resume.
- Loading-onset-as-target and detached-lobe-level are **not** searchable today; surface them as "not searchable yet" rather than approximating.

---

## 10. Owner decisions required

1. **Author and approve a 2 m canonical V11 brief.** No existing v11 brief targets the 2 m cohort; every one is 350–8000 Hz at 10 m, while the 2 m cohort is dominated by v1/v3/v4 coverage-only briefs at 700–5500 Hz with 12.7 mm/5° or 25.4 mm/1.2° drivers. Without a nominated 2 m brief, R-OSSE (1,180 responses) and ICW (965) remain uncomparable. The brief must be assembled from existing keys and carry the required `ripple_region` and `cd` blocks; it is a comparison policy, so it needs owner sign-off, not BEM.
2. **Accept two canonical cohorts** rather than one merged yardstick. Merging them would rank different physical measurements as if equal.
3. **Accept derived canonical scores as a new column**, clearly labelled, with native J untouched. No re-scoring of historical runs.
4. **DI-level preference in v9+**: confirm that v9/v10/v11 are intentionally DI-level-blind (only slope and roughness), or authorise a future objective term. Not fixable by mapping.
5. **Loading-onset as a search target**: confirm it stays out of scope (no registered term) or authorise a future objective proposal after R6.
6. **`h_lo/h_hi` semantics**: confirm the corridor bounds are *total coverage* in degrees (0–360), as `bw_*_deg` is, and approve a GUI label clarification. A half-angle reading silently narrows the request.

---

## 11. Commands and provenance

```
git -C C:/Users/hunte/Hrns/hornlab-search rev-parse --short HEAD      -> 238f8b9d
git -C ... branch --show-current                                      -> hornfab-all-2026-11-18
.venv/Scripts/python.exe -m hornlab_search.explorer status            -> gen 20261202T041828Z-9eea76d0b9,
    65405 occurrences, 1486 tiers, dedup {5403,7541,281,1966}, features {cached 49222, n/a 16183}
nvidia-smi --query-gpu=memory.used,memory.total                       -> 1216 MiB / 8188 MiB; no .gpu.lock, no julia
scratch/2026-12-02_universal_scoring/parent_family_distance.py        -> family x distance census (§3 N2)
scratch/2026-12-02_universal_scoring/parent_replay_probe.py           -> six-family exact_complete (§4)
scratch/2026-12-02_universal_scoring/parent_replay_metric_source.py   -> metric_source=regenerated (§4)
inline probes (read-only, live snapshot): canonical-J by family; group counts; 200-group Re(z)/onset
    comparison; 100-group p_h/p_balloon comparison; folded-row NaN arrays; corridor evaluability
.venv/Scripts/python.exe -m hornlab_search.explorer query ...          -> 34535 evaluable / 14687 unknown at 700-6000 Hz
```

Lane reports: `A_acoustic.md` (276 lines), `B_archive.md` (300 lines), `C_decision.md` (284 lines). All three were read in full and their load-bearing claims re-checked here: the fold mechanism and its prevalence (§3 N4), the six-family replay (§4), the ASF formula, the `di`/`fdi` split, the v11 width source, and the `server.py:867` allow-list were verified directly. Lane B's brief inventory was spot-checked over 400 tiers (0 absent brief paths, 21% of tiers with no recorded brief). Lane B's "92/92 legacy-vs-bounded disagreement" was **not** accepted: it is an artefact of an unsatisfiable fixed gap bound and was re-measured to 0/200 with a support-derived bound (§3 N5).

## 12. Not verified

No full test-suite run in this phase, no fleet-wide tree census under both cohorts, no independent full-text read of the standards or the Princeton papers (access levels are stated per source in `A_acoustic.md`), no browser walkthrough, no active-campaign check beyond the idle GPU/lock observation, and no owner confirmation of the six decisions in §10. Lane B's 75-distinct-semantics count and its 24-stale-reference figure were not independently recomputed; the 272 anonymous tiers were corroborated at 21% on a 400-tier sample, and the tampered-curves escape is code-confirmed (no digest exists) rather than re-measured here.

Routing note: no `docs/INDEX.md` line was added because that file is currently modified by another lane. The integration lane should add one REFERENCE line for this package when it commits. No git mutation was performed here.
