# HornFab consolidated integration handoff â€” 2026-12-10

> **Replaced, do not follow.** By the close-out package. Status checked 2026-12-26: [register](README.md).

**Status:** successor handoff and task ledger. This replaces the progress tables in the 2026-12-09
successor handoff and the build-lane handback; their per-package detail remains provenance. No new
roadmap: every item below maps to an existing work package (Opus W0-W10, WP7a, WP12, build-lane
A-H, Explorer WP1-WP7, C, R-SOLVER). Read `AGENTS.md` first, then this file, then only the source
named for the item you own.

**Roles.** Central integrator: the owner of the Integrated Opus Rev2 dossier (architecture
reconciliation, dependency resolution, contradiction adjudication). Release integrator: accountable
for P0 parity, validation infrastructure and integration gates. The parent orchestrator retains
git/merge authority; no merge without explicit owner approval. The three 2026-12-09 findings that
drive this ledger: (1) generator reproducibility is foundational (replay, Bayesian training,
mechanism attribution, Design Intelligence, fabrication); (2) TuRBO is promising but not universally
qualified (6/6 at a limited 20+60 budget, unproven at 500-1,500); (3) scientific validity precedes
optimization sophistication (W1 measurements, frequency support, provenance and WP7a before
experimental solvers or further objective proliferation).

## 0. Live state at this handoff

| Thing | Verified state |
|---|---|
| Canonical checkout | `23ccca8b` on `hornfab-all-2026-11-18`; dirty. Staged: `grid.py` revert (8+/43âˆ’) and the 2026-12-02 test-failure handoff move to `docs/archive/2026-12/`. Unstaged: capability gate, v8/corridor fixes, docs. |
| GPU / queue | `runs\.gpu.lock` held by pid 39896, night `home_extension_2026-12-09`, job `cma_roll` (24 rows at check). CPU lane free. |
| Explorer | `db71fc1a`, PR #86, CI + Docs **success**, worktree clean. |
| Build lane | `815d47c5`, PR #87, CI + Docs **success**, worktree has 124 intentional untracked STEP files. |
| Cleanup | `ea59bb29`, PR #88, CI + Docs **success**, worktree clean. |
| Main-session PRs | #85 (`hornfab-all`) CI **failure** (corridor caption); #89 (`task/08`) CI **failure** (same caption). The fix is in the canonical working tree, uncommitted. |

Treat the branch heads above as the verified work commits. Any later commit is docs/handoff text
until re-verified with `git log` and `git status`.

## 1. Contradictions resolved (record these; do not improvise a third rule)

1. **Measurement-kernel ownership.** The scoring review's copy-paste assignments put the kernel in
   `explorer/home_measurement.py`; the owner's 2026-12-10 directive puts the shared kernel under
   `metrics/`. **Resolution: W1 owns `metrics/home_measurement.py`; Explorer, optimizer and DI
   consume it.** The Explorer-local path is superseded.
2. **Two Home profiles.** Canonical reseed brief (band 900, constancy 1/0.165) is the production
   profile; Explorer draft (band 900, constancy 2/0.0625) is a named experimental comparison. They
   are distinct identities. Never substitute one for the other or rank J across them.
3. **D-numbering collision.** `TEST_INFRA_OWNER_DECISIONS_2026-12-09` uses D1-D8 (interpreter, BOM,
   v8, pins, cancellation, grid memory, native category, hermeticity). The owner's 2026-12-09
   adjudication uses D1-D4 (interpreter, regression enforcement, provenance, integration). Below
   they are **TEST-D1..D8** and **ADR-D1..D4**.
4. **Grid memory optimization.** The RFC says the blockwise minimum is exact; the owner's P0 says
   the digest transition is unproven. **Resolution: report-only is a hypothesis to prove, not a
   release fact.** The staged revert is a candidate remediation, not proof of release readiness.
5. **Campaign import integrity.** `grid.py` mtime is 23:43:38 ET; `cma_roll` started 23:17:48 ET, so
   it imported the pre-revert (`e339â€¦`) module; `apex`/`beak` will import the reverted (`3c0eâ€¦`)
   module. Staged/unstaged changes are already visible to new processes; a delayed commit does not
   isolate execution. Record the implementation digest per run; do not edit mid-campaign.
6. **Beak cohort.** `iwar_beak_pm5` has 300 compatible rows, but the largest group (200, parent
   `d6fb8c3aâ€¦`) is not allowlisted and the strict cohort is **zero-encodable**. The 100 accepted
   `3ce85câ€¦` rows meet the minimum, but the selector takes the larger group. Do not force a
   cohort or lower the 100 threshold; this is an owner/parity decision.
7. **Enclosure geometry.** Orthogonal rectangular cabinet only; optional rounded/chamfered exterior
   edges. No raked, slanted or parallelogram proposals. WP12 already supports only `plan_type 1`
   (rounded rectangle) and refuses other plan tokens. Aperture-to-baffle blending, cabinet-edge
   rounding and freestanding axial rollback are three distinct mechanisms and identities.
8. **Optimizer claims.** The reported 20-evaluation Sobol start + 60-evaluation comparison (TuRBO
   6/6, ~20% lower J on FAV008, ~14% on Crowe-X) is **reported, not independently verified here**.
   It does not establish superiority at 500-1,500 evaluations. Verify from
   `tools/analysis/optimizer_benchmark.py report` and the original artifacts before adopting.
9. **Fixed-pose system simulations.** The 22 installed cases (ideal aligned LR4, unit-normalised
   fields, port omitted) are **controls**, not optimized products or product rankings.
10. **V12.** Research profile only. V11 and historical native scores remain production. No V12
    default, no new weight, no premature archive backfill.

## 2. Work ledger

Classes: **RB** release-blocking, **CP** critical path, **PR** parallel research, **D** deferred.

### P0 â€” release integrity (release integrator)

| ID | Item | Verified status / evidence | Acceptance gate | Class |
|---|---|---|---|---|
| **W0-PARITY** | `rows_bb_v1` digest transition `3c0e0079â€¦` â†’ `e339ec0aâ€¦` | HEAD `23ccca8b` carries `e339â€¦`; allowlist accepts only `344c386eâ€¦`/`3ce85c42â€¦`, both checked against `3c0eâ€¦`; 2026-11-29 parity: 195 designs (181+14) all byte-identical under `3c0eâ€¦`; working tree staged revert restores `3c0eâ€¦` | Either restore `3c0eâ€¦` for release, or retain `e339â€¦` only after `tools/geometry/rows_bb_replay_parity.py --write-allowlist` proves every saved design identical at the current checkout with native execution authorized and queue idle. No manual allowlist edit | **RB** |
| **W0-NESTED** | Nested `beak_v1` parents and legacy `d6fbâ€¦` group | 32 `reseed_fav009_beak` parents `3c0eâ€¦`; 200 `iwar_beak_pm5` parents `d6fb8c3aâ€¦` (never allowlisted); 690 parents `3ce85câ€¦`; parity tool currently rebuilds top-level `rows_bb_v1` only | Extend parity coverage to wrapper-level `beak_v1` parents; prove or refute `3c0eâ€¦`/`d6fbâ€¦` reconstruction; keep typed refusals | **RB** |
| **W0-CAMPAIGN** | Execution provenance of the active extension night | `cma_roll` pre-revert, `apex`/`beak` post-revert; first arms `dimple`/`xwaist` exited 75 because of **bound pinning** (`g_dt5_crest_growth` low, `g_dt5_recovery_frac` low), 30/30 valid each; reseed exit 75 was also bound-pinned, not a solver failure | Record HEAD + working-tree digest + generator digest at each job start; reconcile mixed-digest cohorts; no runtime edit mid-campaign | **RB** |
| **W0-VALIDATION** | ADR-D1..D4 / TEST-D1..D8 | ADR-D2 gate verified: no-ribs bayes lane with `HORNLAB_REQUIRE_CAPABILITIES=1` â†’ 5 failed, 13 passed; production venv with ribs â†’ passes. ADR-D3: `test_objective_v8.py` passes; `test_studies_package_metric_real.py` 12 passed in BoTorch lane; production-venv 11 failures are `capability_missing`. Corridor caption fix passes | One fully provisioned lane must run all mandatory offline tests; native category separately authorized; exact passed/failed/skipped/collected vs baseline; cancellation routing independently exercised; no skip in a mandatory lane | **RB** |
| **W0-RELEASE** | PR reconciliation and release | Explorer/build/cleanup green; #85/#89 red on the corridor caption; annex fixes uncommitted; no merge | Fix caption on the affected branches, reconcile #85-#89 after quiescence, rerun CI, merge order Explorer â†’ build â†’ cleanup only with owner approval | **RB** |

### P1 â€” acoustic intelligence and scoring (acoustic intelligence)

| ID | Item | Status / evidence | Gate | Class |
|---|---|---|---|---|
| **W1** | Shared measurement kernel `metrics/home_measurement.py` | Not implemented; scoring review A defines signed crossing admission, log weights, H/V support, plane stats | Golden tests; achieved mean angle separate from RMS wobble; log-frequency integration; independent H/V bands; no path/comment identity | **CP** |
| **W2** | Rank transform / typed key `search/fitness_transform.py` | Not implemented; scoring review D5 | Worst-plane wobble first, symmetric combined second; admission separate from search penalty; no V12 default | **CP** |
| **W3** | Score ledger + Explorer live-index migration | Not implemented; live index exists (WP2) | Immutable release manifest, atomic chunk commits, pinned reads, rollback, native J preserved, no cross-profile fallback | **CP** |
| **W4** | Pilot waterfall + G1/G2 | Blocked on W1/W3 and owner replay authorization | â‰¥20 matched designs per goal/profile; 90% holdout inside frozen margin; no real backfill | **CP** |
| **W5** | V12-A research profile | Not implemented | No `versions.py` entry; calibration G0-G6; report-only | **PR** |
| **W6** | Explorer/DI views | Not implemented | Consume W1/W3; never show prediction as solved; no duplicate scoring | **CP** |

### P1 â€” installed system (system specialist)

| ID | Item | Status / evidence | Gate | Class |
|---|---|---|---|---|
| **WP7a** | Geometry-first placement | Design complete; oracle self-test 7 fixtures/12 mutations; no production integration; 22 fixed-pose cases are controls | Real-mesh clearance/phase regressions; support/collision; signed depth + minimum spacing; oracle/mutation tests in CI; no DSP hiding geometry | **CP** |
| **WP12/M6** | Cabinet-integrated mounting and aperture transition | Existing `brief.mounting` (depth, margins, `edge_mm`, rounded rectangle only); no aperture-blend parameter | Add aperture-to-baffle radius as its own parameter; keep `edge_mm` distinct; standalone rectangular HF module first; orthogonal cabinet only | **CP** |
| **W10** | Shared horn+woofer enclosure/prototype | Deferred | After WP7a/WP12; physical validation; no fixed-pose promotion | **D** |

### P2 â€” optimizer (optimizer specialist)

| ID | Item | Status / evidence | Gate | Class |
|---|---|---|---|---|
| **W8 / TuRBO** | Matched benchmark and local refinement | Reported 6/6 TuRBO, 20%/14% J; **not verified from artifacts here**; math audit says 4 matched replicates were running; GP calibration median good, two converged searches z RMS 4.9/22; screen/verify J gap 0.13-0.49 vs mesh â‰¤0.025 | Recover original artifacts; matched wall-clock and verified quality; no autonomous switching; separate fidelity discrepancy from observation noise; test 500-1,500-eval regime | **PR** |
| **C** | Bayesian admission / closed-surface provider | Registration/identity fixed (`815d47c5`, CI green); package/dry-run still blocked by `_load_pool`; `beak_v1` census zero-encodable (200 `d6fbâ€¦` largest group) | Do not weaken gate; census must support the pilot; provider parity and dry-run before package; 100-solve minimum unchanged | **CP** |
| **W2/W8 switching** | CMA-ES / TuRBO / CMA-ME roles | CMA-ES workhorse; TuRBO local refinement candidate; CMA-ME steady-horn discovery | Convergence/covariance/uncertainty/overhead validated before any autonomous switch | **PR** |

### P2 â€” geometry and enclosure (geometry specialist)

| ID | Item | Status / evidence | Gate | Class |
|---|---|---|---|---|
| **Build WP-A** | Freestanding solids, rims, backs, printable geometry | A done 12/12; inner-surface deviation 0.011-0.028 mm; STEP B-reps untracked | Extend rear shells/thickened rims; neutral-control parity; native/mesh checks when authorized; keep large artifacts out of git | **PR** |
| **W9/Astra/HF16K** | Extended throat, waist, relief, rollover | AudioHorn follow-on HELD; pilot 5 screen jobs + conditional CMA not dispatched; V5gd real neck/return; X-waist `4ce8ce0fb997` J18.0855 is a mechanism control | Verify Home A/B first; neutral/waist/return controls; 8-12 kHz and 16 kHz under proper mesh/source; no broadband claim from 8 kHz screen | **PR** |
| **AudioHorn** | Continuous throat/return | Held; geometry-only 20 combos; ~150 mm pilot seed; parent return changes extents | Mesh preflight; dense 4-16 kHz verification; no new generator digest change without parity; do not claim manufacturer reproduction | **PR** |

### P2 â€” conditional solver research (research specialist)

| ID | Item | Status / evidence | Gate | Class |
|---|---|---|---|---|
| **R-SOLVER R0** | Existing timing/capability recovery | Read-only; not started | Evidence packet: profiles, timings, failure classes, pins, cost per valid solve | **PR** |
| **R-SOLVER R1** | Upstream FEM/BEM/BL compatibility | Read-only; not started | Capability table, missing seams, source/license; no custom solver/Green's function; no install | **PR** |
| **R-SOLVER R2** | 12-24 case matched pilot | Deferred, needs authorization | Same geometry/source/mount/phasor/grid; mesh/modal convergence; held-out | **D** |
| **R-SOLVER R3** | Reduced-fidelity proposal use | Deferred | â‰¥0.8 held-out Spearman, â‰¥90% top-quintile recall, â‰¥2Ã— wall-clock at equal verified quality; random audit promotion | **D** |

### Data, cleanup, install (build lane / cleanup)

| ID | Item | Status / evidence | Gate | Class |
|---|---|---|---|---|
| **F** | Data safety and backup verification | Not started; November 28 cloud backup incomplete verification; four staging archives copied with originals retained per report | Verify copied content/manifests/recoverability; rehearsal â‰¤500 MB with checksums; nothing deleted/moved/uploaded until proven | **RB** |
| **H 3-7** | Front door, archive, scratch move-first, skills | H step 2 only; inventory 1,152 rows, 8,901 tracked, 0 uncovered, 4 move-first fixtures | No destructive cleanup before F; all moves in inventory; no dangling links; no-context README test | **CP** |
| **E** | Install workflow | Workflow exists; never run on GitHub; API/CLI cannot dispatch a non-default-branch workflow | Valid GitHub trigger; record run URL/outcome; failures owned | **CP** |

### Explorer / DI (Explorer owner)

| ID | Item | Status / evidence | Gate | Class |
|---|---|---|---|---|
| **WP3** | Per-goal scoring in live index | Authorized offline implementation/synthetic fixtures/bounded pilot only; no full backfill/publication | Resolve brief identity, frequency support, size rebasing, historical preservation first; 1e-9 parity on 500 rows; 18/22 ledger rows | **CP** |
| **WP4** | Groups/ties/cards | Not started | No two top-20 cards share a group; ties stated | **PR** |
| **WP5** | Measured tie margin | Not started; GPU gated | â‰¥20 matched pairs per goal; freeze margin before viewing winners | **D** |
| **WP6** | Two-way intake | Not started; coordinate WP7a | Atomic case.json; acceleration conversion; separate table; hand-checked case | **PR** |
| **W3/W6** | Score ledger/DI views | See W3/W6 above | Preserve pinned generations and DI evidence dependencies | **CP** |

### 2026-12-10 checkpoint status (supersedes the status cells above)

| Item | Now (verified) | Evidence / commit |
|---|---|---|
| **Release candidate** | Canonical `d804e0b2` reverts the grid memory change; `0d1e30f6` docs; PR #85 CI + Docs **success**. `3c0e…` is current and accepted. | canonical `0d1e30f6` |
| **W0-PARITY** | Parity tool extended to wrapper/nested parents, `--runs-root` and read-only `--inventory`; canonical inventory **1117** designs (195 top-level + 922 `beak_v1`; 871 `3ce85c…`, 14 `344c…`, 32 `3c0e…`, 200 `d6fb…`, 0 ambiguous); 5 tests pass. Native `--write-allowlist` remains gated. | build `779d0832`, evidence `rows_bb_replay_2026-12-10` |
| **W0-NESTED** | Wrapper coverage exists; 200 `d6fb…` remain unproven. The accepted 100-row `iwar_beak_pm5` cohort is **not** encodable: both `3ce85c…` and `d6fb…` groups re-materialise to a different recorded design hash (`b0ef6e6d3ba3`/`24f2c40a1687` → `364907608d2`). Wrapper recipe/version identity fix required; do not force the cohort. | build `54bbd0b6`; Bayes evidence |
| **W1** | `metrics/home_measurement.py` implemented: resolved Home policy, connected first crossings, raw support/gap checks, clipped log-frequency trapezoid mean/RMS/miss, typed statuses, equal-plane worst-RMS order; 72 focused tests (with W2 and the frozen beamwidth helper). Not wired. | build `2b4bfd25` |
| **W2** | `search/fitness_transform.py` implemented: product admission/order and bounded search fitness separate; no objective version/default scale. Same 72 tests. | build `2b4bfd25` |
| **W3** | `explorer/score_evidence.py` implemented: profile/artifact identity, tier selection, per-term support/admission, size correction once, native IDs, release validate/pin/rollback; 19 tests. Not wired; `SUPPORT_POLICY_REVISION` is a placeholder. | Explorer `16eac251`, docs `e413a4da` |
| **WP7a** | Independent oracle vendored with source SHA; `--self-test`, mutation-rejection and support-admission tests pass (4). No production placement or gate wiring. | build `779d0832` |
| **C** | Registration/identity fixed; package/dry-run still blocked by `_load_pool`; census negative as above. Provider pilot not qualified. | build `815d47c5`, `54bbd0b6` |
| **Validation** | ADR-D2 gate verified (5 failed/13 passed in the no-ribs lane); ADR-D3 package tests 12 passed in BoTorch lane; targeted grid/v8/rolled/corridor 75 passed with only `capability_missing` failures. Native and a fully provisioned unified lane remain gated. | canonical `d804e0b2`, `0d1e30f6` |

**Open seams:** W3's support-policy placeholder → W1 `HOME_POLICY_V1`/`measurement_profile_id`; WP7a fixture path vs plan path; connected vs outermost headline width; native nested parity; `d6fb…` wrapper identity; no production/DB/GUI wiring.

### 2026-12-10 post-merge status (supersedes both status tables above)

PRs #85-#88 merged into `main` (`e8869c4f`), #89 closed, main CI green; `d804e0b2` revert is release
content and `3c0e...` is current and accepted. The `home_extension_2026-12-09` night finished
(exit 1; TuRBO arms failed at 0 evals). Owner decisions in section 5 are **decided** in
[`docs/plan/closeout_2026-12-10/01_DECISIONS.md`](../plan/closeout_2026-12-10/01_DECISIONS.md); work
proceeds by its runbook. This ledger keeps its IDs and architecture.

## 3. Recommended sequencing (critical path, not a new roadmap)

**Critical product path:**
1. Generator identity + release integrity (W0-PARITY, W0-NESTED, W0-CAMPAIGN, W0-RELEASE).
2. Measurement kernel (W1) and scoring truth/provenance (W2, W3).
3. WP7a geometry-first placement and real-mesh regression.
4. Qualified optimization (W8, C) plus a verified horn shortlist.
5. Complete loudspeaker (W10) â†’ fabrication â†’ measurement.

**Parallel research, not release dependencies:** multimodal acoustics/R-SOLVER R0-R1, coupled
FEM-BEM compatibility, adaptive optimizer selection, advanced Design Intelligence. R-SOLVER R2/R3
remain deferred until R0/R1 evidence and separate authorization.

## 4. Release gates (definition of done)

1. **P0 parity:** top-level 195 and nested 32 `3c0eâ€¦` + 200 `d6fbâ€¦` parents either replay-proven or
   explicitly refused with a retained identity; allowlist written only by the parity tool; no
   manual whitelist.
2. **Campaign provenance:** every run records HEAD, working-tree state and generator digest; mixed
   implementations are not silently pooled.
3. **Validation:** fully provisioned lane (CI or owner-provisioned) runs the complete offline suite;
   exact counts vs baseline; native category separately authorized and run; mandatory lanes fail on
   missing capabilities; cancellation routing exercised.
4. **Acoustic:** W1/W2/W3 semantic contract frozen; WP3 parity and ledger checks pass; no V12
   production default; no cross-profile J.
5. **System:** WP7a real-mesh/oracle/mutation gates and WP12 aperture-blend parity; fixed-pose
   controls not promoted.
6. **Data:** F backup/recoverability verified before any destructive cleanup.
7. **Git:** PRs #86/#87/#88 green; #85/#89 caption fixed and reconciled after quiescence; merge order
   Explorer â†’ build â†’ cleanup; owner approval; no main merge before all gates.

## 5. Owner decisions required

1. **TEST-D1:** keep the two complementary interpreters or provision one (add `ribs==0.12.0` to the
   bayes env, or build `.venv-validate` from `.[bayes,qd,dev]`). No install by an agent.
2. **P0 remediation:** commit the revert for release and hold the optimization, or authorize the
   native parity run + allowlist. Do not do both blindly.
3. **Census/C:** reconstruct the 200 `d6fbâ€¦` rows or authorize an explicitly selected accepted
   cohort; do not force the 100-row group.
4. **WP7a:** placement policy identity, keep-out sizes, forward mouth projection, support/mass
   source.
5. **W1/W3:** schema/measurement contract and score-ledger migration approval.
6. **W4/V12:** authorize real archive pilot; V12 remains research.
7. **F/cleanup:** authorize deletion/relocation only after backup verification.
8. **E:** dispatch the install workflow through a valid trigger.

## 6. Safe next actions (no new permissions inferred)

- **Read-only now:** W0 inventory/parity evidence, R-SOLVER R0/R1, census, queue/status checks.
- **Worktree CPU only:** W1/W2 golden fixtures, W3 schema fixtures, parity-tool wrapper coverage,
  WP7a oracle/mutation review, WP12 aperture-blend design. Use existing worktrees; no new ones.
- **After campaign quiescence:** native parity, full offline/native baseline, caption fix + PR
  reconciliation, install workflow, dependency decision.
- **Not without explicit owner authorization:** production scoring change, GPU dispatch, archive
  backfill, destructive cleanup, main merge, new solver/backend, installs.

## 7. Source index

- Successor handoff: `docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md` (Explorer branch).
- Build lane: `docs/handoffs/PARALLEL_BUILD_LANE_HANDBACK.md` (build branch); Bayes evidence
  `docs/evidence/bayes_admission_2026-12-09/README.md`.
- Opus plan/dossier: `docs/handoffs/acoustic_intelligence_2026-12-09/`.
- Scoring review: `docs/evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md`.
- Math audit: `docs/evidence/math_audit_2026-12-08/README.md`.
- AudioHorn follow-on: `docs/evidence/audiohorn_followon_2026-12-09/README.md`.
- Home next: `docs/evidence/home_next_2026-12-09/SNAPSHOT.md`.
- Test infra: `docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`.
- RFC: `docs/architecture_rfc_waveguide_opt.md` and
  `HORNFAB_WAVEGUIDE_RFC_INTEGRATION_2026-12-09.md` (addendum outside the checkout).

