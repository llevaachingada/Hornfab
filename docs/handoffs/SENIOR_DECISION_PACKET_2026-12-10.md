# Senior decision packet - HornFab integration close-out (2026-12-10)

> **Finished, kept as history.** Decided in the close-out package. Status checked 2026-12-26: [register](README.md).

> **Decided 2026-12-10.** The owner asked for these decisions to be made and hardened; they are in
> [`docs/plan/closeout_2026-12-10/`](../plan/closeout_2026-12-10/00_README.md) (D-01..D-20, runbook,
> rulebook, agent briefs). This packet remains the facts record. Errata: the packet commit is
> `58b5a5a5` (rebased), not `dee050b8`; the checklist runs S-01..S-13.

**Purpose.** This is the handoff for independent verification and decision. It contains:
(1) the repository state verified at authoring time, (2) the open decisions with options and a
recommendation each, (3) the external research that grounds them, (4) the items that need senior
review before anything is closed, and (5) a plan skeleton for the remaining work.

**Base.** Canonical checkout `C:/Users/hunte/Hrns/hornlab-search`, branch `main`, head
`e8869c4f`, tracking `origin/main`. The authoring session switched the canonical checkout from the
merged `hornfab-all-2026-11-18` head to `main`; no branch was pushed. It made no code, GPU,
install, cleanup or push change. The only repository changes are this document and its
`docs/INDEX.md` line, committed as `dee050b8` on `docs/senior-decision-packet-2026-12-10`; the
three dirty files named in section 1.6 belong to another lane. The branch is local and not pushed;
review it, then merge or rebase it as part of the docs-truth commit.

**How to use this.** Do not trust the prose. Re-run the commands in section 1 and section 4 and
compare the bytes. The recommendation fields are proposals, not authorization. The ledger
(`docs/handoffs/INTEGRATION_HANDOFF_2026-12-10.md`) is the map of work-package IDs; this packet
supersedes its *status* cells and owner-decision list, not its architecture.

---

## 1. Verified state at authoring (2026-12-10, evening ET)

All commands were run in the canonical checkout on `main` unless a worktree is named.

### 1.1 Git and release line

```text
origin/main = e8869c4f
#85  MERGED  2026-12-10T13:58:36Z  head hornfab-all-2026-11-18
#86  MERGED  2026-12-10T14:03:00Z  head explorer-live-2026-12-08
#87  MERGED  2026-12-10T14:23:44Z  head build-lane-2026-12-08
#88  MERGED  2026-12-10T14:33:18Z  head repo-cleanup-2026-12-08
#89  CLOSED  (task/08-home-reseed-2026-12-08, mergeState UNSTABLE)
```

Open PRs: none. Main CI/Docs on the merge heads and Docs on `e8869c4f`: **success**. The merge
train is complete; the ledger's "no merge without owner approval" and "PRs #85/#89 red" cells are
stale. `hornfab-all-2026-11-18`, `explorer-live-2026-12-08`, `build-lane-2026-12-08` and
`repo-cleanup-2026-12-08` are merged inputs.

### 1.2 Generator identity

```text
implementation_digest() = 3c0e0079b926fcf4cebccc890a2bbf6c4fe4780c92a7a1b69b1b68cbd96e03e3
accepted_digests() contains 3c0e...: True
git diff 118fae69 origin/main -- hornlab_search/design/generators/ : empty
```

The revert is committed (`d804e0b2`), not staged. `rows_bb_v1_replay_allowlist.json` still holds
only the `344c386e...` (14) and `3ce85c42...` (181) design groups, each with
`checked_against_digest: 3c0e0079...`. No allowlist entry was added or edited.

### 1.3 Parity inventory (read-only, run at authoring)

```text
python -B -m tools.geometry.rows_bb_replay_parity --inventory
{"by_kind": {"beak_v1": 953, "rows_bb_v1": 195},
 "by_rows_bb_digest": {"344c...": 14, "3c0e...": 63, "3ce85c...": 871, "d6fb...": 200},
 "designs": 1148, "multi_digest_designs": 0}
```

This differs from the 2026-12-10 build-lane evidence (`docs/evidence/rows_bb_replay_2026-12-10/README.md`:
1117 designs, `beak_v1` 922, `3c0e...` 32). The difference is **new runs**, not a changed digest:
31 new `beak_v1` designs were added by the `fold_study_2026-12-10` lane, all under the current
`3c0e...`. Treat the inventory as a moving snapshot; pin the count and run time before any
allowlist write.

`pytest tests/test_rows_bb_replay_parity.py -q -p no:cacheprovider` -> exit 0 (`.....`; 5 tests).

### 1.4 Campaign and execution provenance

`tools/night_status.py` at authoring: GPU lock free, CPU lane free, no running job. The
`home_extension_2026-12-09` queue finished at 11:59 ET with **exit 1**; the `reseed_home_2026-12-08`
night is 21/0 with exit 75 on bound pinning; all four `turbo_*` arms made **0 evals** with
`crash_traceback` / `error_message` (exit 1), peaks 1250-1676 MiB. The controller-level cause of
the queue's exit 1 is not established here; the per-job records show the turbo failures as the
candidate, not a proven cause.

`run.json.lib_shas.hornlab_search` **does** record the source commit per run. Read-only grouping
of runs started 2026-12-09T20:00 to 2026-12-10T12:00:

| Started (UTC) | Source SHA | Jobs |
|---|---|---|
| 2026-12-09 20:02-23:08 | `a0d75877` | reseed_rosse_dir_a/b, fav010_meridians_a/b, fav004_2in, fav009_beak, fav007_osse, fav010_dir_finish |
| 2026-12-10 03:11-04:18 | `23ccca8b` | home_extension_dimple, xwaist, roll |
| 2026-12-10 05:09-11:05 | `0d1e30f6` | home_extension_apex, beak; verify next_a/b; next_a/b neutral/pinch/long screens |
| 2026-12-10 16:53-16:58 | `118fae69` | fold_beak_hv/d in/out screens (new lane) |

Runs under `d804e0b2`: **0**. The mixed-implementation cohort is therefore real and now
attributable: dimple/xwaist/roll ran under the optimized `23ccca8b` (`e339...`), apex/beak ran
under the reverted `0d1e30f6` (`3c0e...`). A run started from a dirty tree is still not captured;
the source SHA is necessary but not sufficient.

### 1.5 Code landed but not wired

On `main`: `hornlab_search/metrics/home_measurement.py` (W1, 803 lines),
`hornlab_search/search/fitness_transform.py` (W2, 278 lines),
`hornlab_search/explorer/score_evidence.py` (W3, 995 lines), the extended
`tools/geometry/rows_bb_replay_parity.py` (`--runs-root`, `--inventory`, `--write-allowlist`), and
the WP7a oracle under `tests/system/fixtures/placement/`. None of W1/W2/W3 is wired into production
scoring.

### 1.6 Worktrees and working tree

`git worktree list`: canonical `hornlab-search` (now `main`), `hornfab-build-lane`,
`hornfab-cleanup`, `hornfab-explorer`, and `.claude/worktrees/hungry-sinoussi-4bc609`. The first
three are merged lanes; the last is a Claude worktree. The canonical tree carries three dirty
files from another lane:

```text
 M .opencode/oh-my-opencode-slim.json
 M docs/evidence/home_integrated_2026-12-10/gate_receipts.jsonl
?? docs/evidence/home_integrated_2026-12-10/READOUT.md
```

The preset file must stay byte-identical with `Hrns/.opencode/oh-my-opencode-slim.json`; the
project layer is only active when the plugin `doctor` exits 0 (otherwise it silently falls back to
the global preset). That drift is unverified here and belongs to whoever owns the lane.

### 1.7 Install and validation lanes

- `.venv` (3.12.10): `ribs` True, `numba` True, `torch` True, `botorch` False, `gpytorch` False.
- The sanctioned Bayesian environment is **not** in the canonical checkout; it is
  `C:/Users/hunte/Hrns/oc-wt/bo-study/bayes-venv` (torch 2.14.1+cpu, botorch 0.18.1, gpytorch
  1.15.2, no numba/ribs).
- `.github/workflows/install-check.yml` is on `main`, `workflow_dispatch` only, never run
  (`gh run list --workflow install-check.yml`: empty). It installs
  `.[dev,crosscheck,bayes,qd]` into **one** environment on clean Windows/macOS runners and allows
  only the `gpu` and `backend` doctor failures.
- `bayes-venv` / `.venv-validate` do not exist in the canonical checkout.

### 1.8 Data-safety staging

The four Hugging Face staging directories named by the F plan exist:
`.hf_stage_hunter`, `.hf_stage_hunter_20261114`, `.hf_stage_hunter_20261128_solve`,
`.hf_stage_hunter_20261128_text`. No restore rehearsal or checksum manifest was found in this
pass. Nothing was deleted, moved or uploaded.

### 1.9 Not verified here

- Byte-identical native rebuild under `main` for the 195 top-level and 922/953 wrapper designs.
  Digest equality is not artifact equality (see D-02).
- The root cause of the `beak_v1` design-hash re-materialisation (`b0ef6e6d3ba3` /
  `24f2c40a1687` -> `364907608d2`).
- The WP7a clearance counterexample, phase-seed sign defect and CI native-test coverage.
- Whether `install-check.yml` passes on either runner.
- Any numeric J comparison across the mixed campaign cohorts.

---

## 2. What changed since the 2026-12-10 handoff

| Handoff statement | Verified now | Consequence |
|---|---|---|
| "Staged revert, candidate remediation" | `d804e0b2` committed; digest `3c0e...` on `main` | The remediation is release content, not a proposal |
| "No merge without owner approval" / "#85/#89 red" | #85-#88 merged, #89 closed, main CI green | Release line is merged; only post-merge gates remain |
| "PR #86 docs-only" | #86 is a draft Explorer feature PR; only its top commit was docs | Do not describe #86 as docs-only in any record |
| "Only mutation is `9c5835a9`" | Also `d804e0b2`, `0d1e30f6`, `118fae69`, and the four merges | Scope statements must name their pass and branch |
| "1117 designs, 32 `3c0e...`" | 1148 designs, 63 `3c0e...` | The library is moving; pin a snapshot |
| "apex/beak will import the reverted module" | They did (`0d1e30f6`, 0 runs under `d804e0b2`) | Mixed cohort is attributable at commit granularity |
| "Explorer ledger in worktree" | This packet and the canonical ledger are in `main` | Worktree provenance remains, but routing points at the canonical checkout |

---

## 3. Decision register

Each decision has: the question, the verified facts, options, a recommendation, external
grounding, the limits of that grounding, and what the senior reviewer must check. IDs are local to
this packet.

### D-01 - Retire the merged worktrees, or freeze them?

**Facts.** Four worktrees exist; three are merged lanes. The build-lane worktree contains untracked
STEP files (the handback records 124 intentional untracked STEP files). The canonical checkout is
now `main`. The F plan forbids deleting or moving anything before backup verification.

**Options.** (A) Remove the merged worktrees now. (B) Freeze them read-only as provenance until F
is verified. (C) Keep working in them.

**Recommendation: B.** No new worktrees; canonical `main` is the only working tree. Remove a
worktree only after F proves its untracked content is copied or intentionally disposable. This
honours both the one-checkout rule and the no-deletion-before-backup rule without losing the
provenance that the handoff needs. The ledger and this packet must live in the canonical checkout,
not a lane.

**External grounding.** None needed; this is a repository-governance decision. The applicable
rules are `AGENTS.md` ("One consolidated checkout", owner amendment 2026-11-12) and the F gate in
the ledger.

**Senior check.** Inventory each worktree for unique untracked files (`git status --porcelain`,
`git clean -nd`); cross-check with F; do not remove `oc-wt/bo-study` until D-04 is settled.

### D-02 - Keep the generator revert, or re-apply the memory optimization?

**Facts.** The optimization changed a report-only function in `grid.py`, moved the `rows_bb_v1`
implementation digest `3c0e0079...` -> `e339ec0a...`, and orphaned 32 saved designs. The revert
(`d804e0b2`) restored `3c0e...`; the digest is current and accepted. The 195 top-level designs
(181 `3ce85c...` + 14 `344c...`) have 2026-11-29 byte-identical parity evidence checked against
`3c0e...`. The 200 `d6fb...` wrapper parents remain unproven. The optimization is not required by
any acoustic objective.

**Options.** (A) Permanent revert; re-apply only in a new family version if the memory cost ever
matters. (B) Re-apply the optimization and write an allowlist through
`rows_bb_replay_parity.py --write-allowlist` after a full native parity run. (C) Keep the
optimization without an allowlist (rejected: saved designs refuse).

**Recommendation: A.** Keep `3c0e...` as the release identity. A performance-only change must not
mutate a recipe identity that existing designs depend on; if the memory optimization is needed,
ship it as a versioned generator/kernel with its own identity and new parity evidence. The
read-only inventory should be re-run at a quiescent snapshot; native parity remains the proof for
the wrapper population, not for re-applying this change.

**External grounding.** Reproducible-builds definition: a build is reproducible only if the same
source, build environment and instructions yield bit-for-bit identical artifacts, verified by
bit-by-bit comparison [E1]; Lamb & Zacchiroli make the source-and-environment set part of the
identity and use independent rebuilds as the trust mechanism [E2]. A source-hash equality is an
identity claim, not an artifact-equality claim.

**Limits.** The literature does not decide this repository's family-version policy; it only
supports the "do not change identity for a non-acoustic optimization" rule and the requirement for
bit-for-bit rebuild evidence.

**Senior check.** Re-run the read-only inventory and record the count/time; confirm
`git diff a0d75877 main -- hornlab_search/design/generators/grid.py` is empty; confirm the current
digest; approve or reject the permanent revert. Do not write an allowlist without an idle queue
and native authorization.

### D-03 - What happens to the `beak_v1` / `iwar_beak_pm5` cohort?

**Facts.** The strict cohort is zero-encodable. The 100 accepted rows (`3ce85c...`) and the 200
`d6fb...` rows both re-materialise to a different recorded design hash
(`b0ef6e6d3ba3` / `24f2c40a1687` -> `364907608d2`) in the Bayes evidence. The wrapper's own digest
is never allowlisted; the parity tool now covers nested parents. `beak_v1` carries the parent
recipe verbatim, and the parent type names are part of its digest (KH-032). The library has since
grown to 953 `beak_v1` designs, so the census must be re-run.

**Options.** (A) Diagnose and repair the wrapper design-hash identity (parent recipe replay plus
design-hash function), then re-run the census. (B) Declare the `d6fb...` group a typed refusal and
decline to use the `iwar_beak_pm5` cohort; choose another family or a fresh 100-solve cohort for
C. (C) Force the 100 accepted rows (rejected: they do not re-materialise).

**Recommendation: A as a bounded read-only investigation, with B as the fallback.** Reproduce the
two re-materialisations from the saved recipes, compare the design-hash inputs under `3ce85c...`
and `d6fb...`, and determine whether the fix is a faithful replay of the parent recipe or an
identity change. If either answer requires changing the design-hash definition, stop and record a
typed refusal; do not select a cohort because it is available.

**External grounding.** Cawley & Talbot: selection bias in performance evaluation when the
selection and evaluation sets are not separated; over-fitting at the model-selection level
inflates reported performance [E3]. The missing-data distinction (MCAR/MAR/MNAR) is the standard
frame for deciding whether the 200 rows can be treated as ignorably missing; a digest that never
reconstructs is closer to MNAR than MCAR [E4, metadata only]. The safe default is refusal, not
subgroup selection.

**Limits.** The literature does not tell us why this wrapper fails; that is a local identity
question. The 100-row group is not a valid fallback if it also fails to re-materialise.

**Senior check.** Re-run the Bayes census; reproduce both re-materialisations; inspect the
design-hash function and the parent recipe; confirm the parity tool reports 0 ambiguous designs
and that no wrapper digest is allowlisted.

### D-04 - One validation environment, or two complementary lanes?

**Facts.** `.venv` has `ribs`/`numba`/`torch` but no BoTorch/GPyTorch. The sanctioned bayes
environment lives in `oc-wt/bo-study/bayes-venv`, not in the canonical checkout. The 2026-12-09
owner adjudication names the two-lane matrix and says provisioning `[qd]` into the Bayesian
runtime requires recorded dependency/rollback evidence; a pip dry run is not numerical-equivalence
evidence. The 2026-12-08 build-lane analysis argues the union of pins has no conflict and that one
environment is correct, and ships a clean-machine `install-check.yml` that installs
`.[dev,crosscheck,bayes,qd]` into one environment. That workflow has never run. The older
build-lane decision cannot override the newer owner adjudication.

**Options.** (A) Keep two lanes. (B) Provision one fully capable lane (clean-machine proof plus a
local equivalent). (C) Create a third environment (prohibited by the adjudication).

**Recommendation: A until the install-check workflow passes, then B only with the owner's
approval.** Dispatch the existing workflow first; it is the cheapest evidence that one environment
resolves and that `doctor`'s `bayes-engine`/`qd` checks pass together. If it passes, the owner can
retire the split with recorded evidence; if it fails, the split is justified by fact rather than
convenience. Do not add `ribs` to `bayes-venv` by hand and do not create `.venv-validate`.

**External grounding.** Hermetic/reproducible environments make the environment part of the
identity and require recorded dependency versions [E1, E2]. ACM-style artifact evaluation asks for
a single reproducible environment and a documented validation procedure; it does not require one
interpreter when a capability genuinely conflicts, but it does require the conflict to be
demonstrated, not asserted [E5, metadata only].

**Limits.** No external standard decides this repository's two-lane exception. The deciding
evidence is the clean-machine run plus the recorded dependency/rollback evidence the owner asked
for.

**Senior check.** Dispatch `install-check.yml` from `main`; record the run URL and the exact
package versions; run the full offline suite in whichever lane is proposed, with
`HORNLAB_REQUIRE_CAPABILITIES=1`; name the interpreter and checkout in the report.

### D-05 - Freeze and wire W1/W3, or hold the research profile?

**Facts.** W1 is a pure-numpy research kernel; it does not change production scoring. `HOME_POLICY_V1`
is H 900-8000 Hz, V 1600-8000 Hz, H 75-85 deg, V 45-55 deg, 6 dB drop, at least 3 bins, maximum
0.5-octave raw gap; it reports a connected first-crossing width, log-frequency trapezoid mean,
RMS wobble and a separate angle miss; the order is worst plane first, then equal-plane RMS. W3
builds a profile digest over the resolved brief, objective, weights, target, envelope,
measurement/support policy strings and scorer module SHA-256s, and refuses to mix tiers; it defines
`SUPPORT_POLICY_REVISION = "explorer-support-v1"` and
`MEASUREMENT_POLICY_REVISION = "explorer-home-measurement-v1"` as independent strings. Nothing
derives the W3 measurement policy from W1's `measurement_profile_id(HOME_POLICY_V1)`, and nothing
enforces that the two revisions move together. W1/W2/W3 are not wired.

**Options.** (A) Freeze the current strings and wire as-is. (B) Derive the measurement policy id
from `HOME_POLICY_V1`, version the support policy from its own policy payload, and add a test that
a policy change moves the profile digest while comments/paths do not. (C) Hold all wiring.

**Recommendation: B, then wire behind an explicit feature gate.** The acoustic definitions are
defensible: the beamwidth is the included angle between the two -6 dB crossing points relative to
the on-axis reference (AES-5id), measured at 1/12-octave presentation or finer and stated with its
angular/frequency resolution; the kernel's "first connected crossing each side" is a declared
choice, not a universal standard. The V band starts at 1600 Hz because the owner's goal permits
vertical widening below 1600 Hz; that is a goal decision, not a measurement standard. The W3
measurement-policy field must carry the W1 `measurement_profile_id` (passed explicitly by the
caller or imported), not an independent literal, or the score ledger cannot prove which
measurement definition produced a number.

**External grounding.** AES-5id-1997 (r2003): beamwidth is the angle between the two axes on
either side of the reference axis within which the level has decreased 6 dB relative to the
reference axis; measurement frequency resolution 36th octave or finer; presentation 1/12 octave or
coarser; beamwidth charts smoothed at 1 octave and 5 deg; the angular and bandwidth resolution and
the frequency range must be stated with the data [E6, full public copy read]. JBL Technical Note
Vol.1 No.17 shows the industry ambiguity: a beamwidth can be defined as the largest included angle
over which the axial response does not vary by more than 6 dB (total envelope), which gives a
different number from the -6 dB-from-axis definition on the same polar [E7, full public copy read].
CTA-2034-B and IEC 60268-21 are held at metadata level only; no compliance claim is possible
[E8, E9].

**Correction to the record.** AES-4id-2001 is "characterization and measurement of surface
scattering uniformity", not loudspeaker polar directivity. The authoring research brief initially
named it alongside the polar standards; it is not one. The correct polar references are
AES56-2008 and AES-5id-1997. Do not repeat the AES-4id attribution.

**Limits.** The standards are paywalled and no normative text is held; the AES-5id copy is a
public reprint. The choice between "first connected crossing" and "largest 6 dB envelope" is a
scientific contract decision that changes scores; it must be made explicitly and recorded, not
inferred from the code.

**Senior check.** Read `HOME_POLICY_V1`, `measurement_profile_id`, W3's `build_profile` and the
focused tests; confirm the V 1600 rationale with the owner; decide the beamwidth definition; add a
digest-movement test; confirm no production objective default changes without an owner-approved
version bump.

### D-06 - WP7a placement: integrate after repair, or keep research-only?

**Facts.** The oracle self-test passes (7 fixtures, 12 mutations rejected) but is not production
coverage. The WP7a plan records, with a repro, that the "exact" triangle-box check measures only
the three triangle edges against the box and misses a box vertex/edge that pierces a triangle
face; on the real dedea434 horn it reports 3.000 mm where sampled truth is <= 2.725-3.156 mm, and
7 of 9 dossier "feasible" points violate 3 mm under sampling. It also records that `_support`
accepts a horn floating above the top with no contact or COM check, that the phase-alignment seed
has the opposite sign to the `DspPoint` convention and a 2.8% scale error, that `geometry_id`
misses woofer/driver/clearance, and that every real-mesh test is skipped in CI (stale worktree
path / gitignored `system_runs/`).

**Options.** (A) Integrate as-is (rejected). (B) Fix F1-F4 (exact solid clearance, keep-outs,
support/COM, excursion), include driver/woofer/clearance in `geometry_id`, make the real-mesh
fixtures hermetic and run them in a native lane (CI or owner-provisioned), then integrate.
(C) Keep research-only.

**Recommendation: B, with the owner supplying the policy inputs.** The exact-clearance defect is a
correctness bug, not a tuning issue; no placement result can be promoted until it is fixed and
independently reproduced. Keep-out sizes, support model, mass source and allowed forward mouth
projection are owner policy parameters (the plan already says so); do not invent them in code.

**External grounding.** Allison, "The Influence of Room Boundaries on Loudspeaker Power Output",
JAES 22(5), 1974: boundary proximity changes the radiation load and power output, and the floor
bounce is a real, geometry-dependent phenomenon [E10, full public copy read]. Vanderkooy's work on
radiation and diffraction from loudspeaker enclosures establishes that cabinet edges and finite
baffles are part of the radiated field, not a cosmetic detail [E11, citation only]. The project's
own mounting correction (KH-039: an unbaffled shell is not an infinite baffle) is the local
counterpart.

**Limits.** No external source supplies a universal 3 mm clearance or a support policy. Those are
product decisions. The literature does support treating clearance and support as separate,
testable axes rather than one heuristic "feasible" flag.

**Senior check.** Reproduce the clearance counterexample and the sampled distances; verify the
phase-seed sign against `system/contracts.py` and `crossover_study.py`; confirm the native tests run
in a lane with data and are not skipped; verify `geometry_id` includes driver/woofer/clearance.

### D-07 - WP12 aperture-to-baffle transition: new parameter or reuse `edge_mm`?

**Facts.** The brief's mounting block is `type`, `depth_mm`, `margins_mm`, `edge_mm`, `plan`;
`plan_type 1` (rounded rectangle) is the only accepted plan. `edge_mm` defaults to 18 mm (the
mesher's `HornEnclosure.edge_mm`). There is no aperture-blend parameter. The ledger keeps
aperture-to-baffle blending, cabinet-edge rounding and freestanding axial rollback as three
distinct mechanisms.

**Options.** (A) Add `aperture_blend_mm` (or an equivalent radius) as its own mounting key with
its own identity. (B) Reuse `edge_mm` (rejected: it changes cabinet-edge rounding, not the mouth
transition). (C) Defer.

**Recommendation: A, standalone rectangular HF module first, orthogonal cabinet only.** No raked,
slanted or parallelogram plan. Keep the existing `edge_mm` semantics. Require a mesh/native
regression and a designed study before any acoustic claim; the parameter's acoustic benefit is not
established by geometry alone.

**External grounding.** Geddes, "Acoustic Waveguide Theory", JAES 37(7/8):554-569, 1989, is the
primary waveguide treatment; Keele, "What's So Sacred About Exponential Horns?", AES Convention 51,
Preprint 1038, 1975, establishes the constant-directivity horn lineage and the difficulty of
holding directivity with frequency [E12, E13, citations]. Vanderkooy's enclosure-diffraction work
supports treating the mouth/baffle transition as a radiating boundary, not a paint detail [E11].

**Limits.** These sources establish the mechanisms, not a universal blend radius. Without a
measured or high-fidelity BEM study, WP12 can claim only a geometric variant, not an acoustic
improvement.

**Senior check.** Confirm `01_CONTRACTS.md` permits a new mounting key (frozen contract); if not,
require an owner amendment and a versioned brief schema; verify `plan_type 1` refusal for other
plans; require the aperture parameter to be distinct in identity and in tests.

### D-08 - W4 archive pilot and V12

**Facts.** W4 is blocked on W1/W3 and owner replay authorization; its gate is at least 20 matched
designs per goal/profile, 90% holdout inside a frozen margin, no real backfill. V12 has no
`versions.py` entry; V11 is the production version. The 22 fixed-pose system cases are controls,
not products.

**Options.** (A) Authorize a CPU-only W4 pilot after D-05. (B) Defer W4. (C) Add V12 now (rejected:
research only).

**Recommendation: A after D-05, with the margin frozen before viewing winners; V12 stays
research-only.** No archive backfill, no production default, no cross-profile J.

**External grounding.** Cawley & Talbot on selection bias and over-fitting in model selection
[E3]; Sacks et al., "Design and Analysis of Computer Experiments", Statistical Science 4(4),
1989, for the matched-design/held-out logic [E14, citation]. The operational rule is separation of
selection and evaluation and a pre-declared margin.

**Limits.** The literature does not set the 20-design or 90% thresholds; those are project gates.

**Senior check.** Confirm `versions.py` has no V12; verify the pilot's holdout split and frozen
margin; confirm no production scoring path is touched.

### D-09 - F: verify backups now, delete later

**Facts.** Four staging directories exist (the two 20261128 solve/text folders are the November 28
staging). The solve library sits on a drive with about 3% free per the plan. No checksum manifest or
restore rehearsal was found. Nothing has been deleted, moved or uploaded.

**Options.** (A) Read-only inventory + checksums + a <=500 MB restore rehearsal now; owner decides
deletion later. (B) Delete the staging folders now (rejected). (C) Defer.

**Recommendation: A.** Use `tools/hf_sync.py` if it covers incremental copy/checksum; otherwise a
small read-only script, not a new sync framework. Produce one page: what is at risk, one command,
what it needs. No deletion until the rehearsal matches.

**External grounding.** NIST SP 800-34 Rev.1 contingency-planning guidance treats tested restore,
not backup existence, as the control objective [E15, citation]. OAIS (ISO 14721) fixity and
representation information support checksum/manifest verification [E16, citation]. The 3-2-1 rule
is a common practice, not a standard; state it as such.

**Limits.** No external source can authorize deletion. The owner owns that decision.

**Senior check.** Verify the four directories, sizes, checksums and the restore sample; confirm
nothing was deleted or uploaded; record the exact command and result.

### D-10 - E: dispatch the clean-machine install check

**Facts.** `install-check.yml` is on `main` and is `workflow_dispatch` only; it has never run.
GitHub documents that `workflow_dispatch` only receives events when the workflow file is on the
default branch [E17]. The workflow installs one environment and allows only `gpu`/`backend` doctor
failures. The README one-liner is `.[dev,crosscheck,bayes,qd]`.

**Options.** (A) Owner dispatches it from `main` and records the URL. (B) Continue with local
static evidence only (rejected: it does not prove a clean install). (C) Add an install workflow to
a non-default branch (rejected: cannot dispatch).

**Recommendation: A.** This is also the cleanest evidence for D-04. Record the run URL, outcome,
package versions and any allowed doctor failures. Fix failures; do not weaken the workflow.

**External grounding.** GitHub Actions documentation: workflow_dispatch only receives events when
the workflow file is on the default branch [E17]. Supply-chain provenance frameworks (SLSA,
in-toto) are optional for this internal check; the minimum is a recorded run URL and log.

**Limits.** A clean-machine install check does not prove GPU/Julia/BEM solving; the workflow
already documents that limitation. It is not numerical-equivalence evidence.

**Senior check.** Dispatch; record; compare the installed versions with the owner's lanes; do not
claim solver coverage.

### D-11 - Campaign provenance: what must be recorded per run?

**Facts.** `run.json` records `lib_shas.hornlab_search`, the pinned package SHAs, `toolchain`,
`config_sha`, `config`, `created/started/finished` and the best row. It does **not** record whether
the working tree was dirty or the generator `implementation_digest()` explicitly. The mixed cohort
is attributable at commit granularity (section 1.4), but a run from a dirty tree would not be.
The `01_CONTRACTS.md` is frozen, so adding fields to the run schema is a contract change.

**Options.** (A) Use `lib_shas.hornlab_search` as the provenance key and record the dirty state +
generator digest in a sibling `provenance.json` written at run start. (B) Change the frozen run
schema. (C) Do nothing.

**Recommendation: A.** Keep the frozen run schema; write a small sidecar at job start with HEAD,
`git status --porcelain` hash, `implementation_digest()` and the resolved brief/config digest.
Mark the `23ccca8b` (optimized) and `0d1e30f6` (reverted) cohorts as non-poolable in the analysis.
This closes the campaign-provenance gate without a contract fight.

**External grounding.** Reproducible-builds definition (source + environment + instructions;
bit-for-bit artifacts) [E1, E2]; W3C PROV-O for the provenance vocabulary (entity/activity/agent)
[E18, citation]. The point is that the environment and working-tree state are part of the
execution identity, not metadata garnish.

**Limits.** A sidecar does not prove the artifact; it makes the claim auditable.

**Senior check.** Confirm the frozen contract language; inspect a run's `run.json`; decide sidecar
vs schema; verify the cohort grouping.

### D-12 - Close the documentation truth gap

**Facts.** The ledger's status cells say "staged revert", "no merge" and "PRs red"; `ACTIVE_STATE.md`
still describes the 2026-12-09 night as running. The merge train is complete and main is green.
The ledger now lives in the canonical checkout; the lane worktrees are merged inputs.

**Options.** (A) One docs commit after senior verification: ledger status cells, ACTIVE_STATE,
CONTINUITY and ISSUES. (B) Leave the stale text (rejected: routing reads it).

**Recommendation: A, docs-only, no code.** Include the merge SHAs/timestamps, the digest state,
the campaign result, the inventory snapshot, and the decision outcomes from this packet. Follow
the push rule: CONTINUITY + ISSUES in the same commit.

**External grounding.** None; this is repository hygiene.

**Senior check.** Verify every status cell against `git log`, `gh pr view`, `night_status.py` and
the digest command before the commit.

---

## 4. Senior review checklist (do these before closing)

S-01. Re-run the inventory at a quiescent snapshot and record the count/time; explain the 1117 ->
1148 drift (the `fold_study_2026-12-10` lane). Do not treat 1117 as fixed.

S-02. Re-run `implementation_digest()` and `accepted_digests()` on `main`; confirm `3c0e...`.
Then run the native parity rebuild (idle queue, native authorization) or record it as not run.
Do not write the allowlist in this pass.

S-03. Reproduce the `beak_v1` re-materialisation (`b0ef...`/`24f2...` -> `364907...`). Diagnose the
design-hash inputs; decide repair vs typed refusal.

S-04. Reproduce the WP7a clearance counterexample (triangle pierced by a box edge reports PASS)
and the phase-seed sign defect. Confirm the native tests are not skipped in CI.

S-05. Run the full offline suite on `main` in the chosen lane with `HORNLAB_REQUIRE_CAPABILITIES=1`;
record exact passed/failed/skipped/collected and the JUnit path. Run the native category separately
with authorization. Do not compare to a baseline without naming interpreter and checkout.

S-06. Dispatch `install-check.yml`; record the run URL, versions and doctor lines. Use the result
for D-04.

S-07. Read W1 `HOME_POLICY_V1`, `measurement_profile_id`, W3 `build_profile` and the focused tests;
decide the beamwidth definition and the V 1600 rationale; require the measurement policy id to be
derived, not a free string.

S-08. Verify F: the four staging directories, checksums, a <=500 MB restore rehearsal, and the
one-page owner summary. No deletion before the rehearsal matches.

S-09. Verify E: the install-check run and the `workflow_dispatch` default-branch rule.

S-10. Decide D-11: sidecar vs frozen-schema change for per-run dirty/generator provenance.

S-11. Reconcile the ledger, ACTIVE_STATE, CONTINUITY and ISSUES with the verified post-merge
state; keep the lane worktrees as provenance until F.

S-12. Confirm no GPU solve, install, destructive cleanup, archive backfill or main merge happened
in this pass. The only authoring-session changes are this document and its INDEX line.

S-13. Verify the OpenCode preset mirror (`hornlab-search/.opencode/oh-my-opencode-slim.json` vs
`Hrns/.opencode/oh-my-opencode-slim.json`) and run the plugin `doctor`; a rejected project layer
silently falls back to the global preset.

---

## 5. Plan skeleton for the remaining work (harden this, do not treat as authorization)

**Phase 0 - Record truth (docs only).**
- Update the ledger status cells and owner-decision list to the verified state.
- Refresh ACTIVE_STATE to the post-merge, post-campaign state.
- Freeze the merged worktrees as provenance; no new worktrees.
- Gate: S-11; push rule satisfied.

**Phase 1 - P0 parity and provenance (read-only first).**
- Pin an inventory snapshot; re-run `--inventory`.
- Diagnose the `beak_v1` identity; repair or refuse.
- Write the per-run provenance sidecar design; group the mixed cohort.
- Gate: S-01/S-02/S-03/S-10; no allowlist without native parity.

**Phase 2 - Validation.**
- Dispatch install-check; choose the lane; run the full offline suite and the native category.
- Exercise cancellation routing.
- Gate: S-05/S-06; exact counts vs baseline; no skip in a mandatory lane.

**Phase 3 - Acoustic contract and wiring.**
- Freeze W1/W2/W3 identities; derive the measurement policy id; add digest-movement tests.
- Wire behind a feature gate; WP3 parity (500 rows, 1e-9) and the 18/22 ledger rows.
- Gate: S-07; owner-approved contract freeze.

**Phase 4 - Placement and enclosure.**
- Fix WP7a F1-F4, identity, native fixtures; integrate after the regressions pass.
- Add WP12 `aperture_blend_mm` as a distinct parameter; orthogonal cabinet only.
- Gate: S-04; owner policy inputs (keep-outs, support, mass, forward projection).

**Phase 5 - Optimizer.**
- C: unblock `_load_pool`, provider dry-run, census that supports the pilot.
- W8/TuRBO: recover artifacts; matched wall-clock/quality; 500-1500 regime; no autonomous switch.
- Gate: D-03 resolved; no pilot on a non-reconstructable cohort.

**Phase 6 - Data and install.**
- F: checksums + restore rehearsal; owner deletion decision.
- E: install-check result; fix failures.
- Gate: S-08/S-09.

**Phase 7 - System/product.**
- W4 pilot after Phase 3; W10 enclosure/prototype after WP7a/WP12; V12 research only.
- Gate: D-08; no fixed-pose promotion, no V12 production default.

---

## 6. External sources (access level and what each supports)

Two delegated literature packets were attempted; both failed at the provider with "Insufficient
Balance" before returning a result. The sources below were fetched or read directly by the
authoring session. Re-check the paywalled standards (E8, E9) against a held copy before any
compliance wording; nothing here is a compliance claim.

| ID | Source | Access | Supports | Does not establish |
|---|---|---|---|---|
| E1 | Reproducible Builds, "Definitions" (reproducible-builds.org/docs/definition) | Full text read | Reproducibility requires same source, environment, instructions; bit-by-bit comparison | This repository's family-version policy |
| E2 | Lamb & Zacchiroli, "Reproducible Builds: Increasing the Integrity of Software Supply Chains", arXiv:2104.06020 | Full text read | Source + environment identity; independent rebuild as trust mechanism | A specific digest scheme |
| E3 | Cawley & Talbot, "On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation", JMLR 11:2079-2107, 2010 | Citation/abstract | Selection bias and over-fitting in evaluation | The 20-design or 90% gates |
| E4 | Rubin missing-data taxonomy (MCAR/MAR/MNAR) | Metadata only | Framing non-reconstructable rows | The local root cause |
| E5 | ACM artifact-evaluation guidance / reproducible-environment practice | Metadata only | One reproducible environment and documented procedure | A mandate for one interpreter here |
| E6 | AES-5id-1997 (r2003), "Loudspeaker modeling and measurement - Frequency and angular resolution for measuring, presenting, and predicting loudspeaker polar data" | Full public copy read | Beamwidth definition (6 dB below reference axis); 36th-octave measurement; 1/12-octave presentation; 1-octave/5-deg chart smoothing; state resolution and range | Compliance with a paywalled edition |
| E7 | JBL Technical Note Vol.1 No.17, "Measurement and Interpretation of Loudspeaker Polar Data" | Full public copy read | Industry ambiguity: total 6 dB envelope vs -6 dB from axis; state the definition | A unique correct definition |
| E8 | ANSI/CTA-2034-B | Metadata only | Scope page only | Any clause or compliance |
| E9 | IEC 60268-21 | Metadata only | Catalogue page only | Any clause or compliance |
| E10 | Allison, "The Influence of Room Boundaries on Loudspeaker Power Output", JAES 22(5), 1974 | Full public copy read | Boundary/floor effects on power output; placement is physical | A universal clearance rule |
| E11 | Vanderkooy, "Accurate Calculation of Radiation and Diffraction from Loudspeaker Enclosures at Low Frequency", JAES 61(6):356, 2013 (citation as indexed) | Citation only | Enclosure edge diffraction is part of the field | A specific blend radius |
| E12 | Geddes, "Acoustic Waveguide Theory", JAES 37(7/8):554-569, 1989 | Citation | Waveguide theory; mouth/termination mechanisms | A production geometry law |
| E13 | Keele, "What's So Sacred About Exponential Horns?", AES Convention 51, Preprint 1038, 1975 | Citation/abstract | Constant-directivity horn lineage; directivity difficulty with frequency | A universal CD target |
| E14 | Sacks et al., "Design and Analysis of Computer Experiments", Statistical Science 4(4), 1989 | Citation | Matched computer-experiment design | The project's pilot thresholds |
| E15 | NIST SP 800-34 Rev.1, Contingency Planning Guide | Citation | Tested restore as the control objective | Deletion authorization |
| E16 | ISO 14721 (OAIS) | Citation | Fixity and representation information | A local backup runbook |
| E17 | GitHub Docs, workflow syntax: `on.workflow_dispatch` | Full text read | The trigger only receives events when the workflow file is on the default branch | That a non-default dispatch is possible |
| E18 | W3C PROV-O | Citation | Provenance vocabulary (entity/activity/agent) | A schema for this repo |

**Correction.** AES-4id-2001 is surface-scattering uniformity, not loudspeaker polar data. Use
AES56-2008 and AES-5id-1997 for polar claims; keep CTA-2034-B and IEC 60268-21 at metadata level.

---

## 7. Local sources read (for the senior reviewer)

- `AGENTS.md` (precedence, one-checkout, tests, generator replay identity, push rule).
- `docs/knowledge/README.md`; `docs/knowledge/claims/KH-005`, `KH-006`, `KH-011`, `KH-032`,
  `KH-038`, `KH-039`; `docs/knowledge/research_routes.yaml` route
  `measurement_claim_and_standards`; `docs/knowledge/sources.yaml` records for CTA-2034-B,
  IEC 60268-21, AES56, AES75.
- `docs/handoffs/INTEGRATION_HANDOFF_2026-12-10.md` (ledger).
- `docs/handoffs/acoustic_intelligence_2026-12-09/WP7A_PLACEMENT_REGRESSION_PLAN.md` (findings
  6, 7, 11, 14, 17; F1-F4).
- `docs/evidence/rows_bb_replay_2026-12-10/README.md` (parity tool scope; 1117 inventory).
- `docs/evidence/install_check_2026-12-08/README.md` (one-environment static case; expected
  runner failures).
- `docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md` sections E and F.
- `hornlab_search/metrics/home_measurement.py` (W1); `hornlab_search/explorer/score_evidence.py`
  (W3); `hornlab_search/design/generators/rim_beak_family.py`; `tests/system/...` oracle;
  `.github/workflows/install-check.yml`; `hornlab_search/objective/versions.py`.
- `run.json` metadata for the 2026-12-09/10 runs (the provenance grouping in section 1.4).

---

## 8. Questions for the senior agent (short form)

1. D-02: approve the permanent revert and the "new version if ever re-applied" rule?
2. D-03: repair the wrapper identity, or declare the cohort a typed refusal and choose another?
3. D-04: does the install-check run settle the one-vs-two-lane question, or does the owner want the
   split kept regardless?
4. D-05: which beamwidth definition is the contract - first connected -6 dB crossing (AES-5id) or
   the largest 6 dB envelope (JBL)? Is the V band start at 1600 Hz owner-approved?
5. D-06: supply the WP7a policy inputs (keep-outs, support, mass, forward projection) and authorize
   the native regression.
6. D-07: approve a new mounting key, and confirm the frozen-contract amendment path.
7. D-08: authorize the W4 pilot after D-05; confirm V12 remains research-only.
8. D-09/D-10: authorize F verification and the install-check dispatch.
9. D-11: sidecar or frozen-schema change for provenance?
10. D-12: approve the docs-truth commit after verification.
