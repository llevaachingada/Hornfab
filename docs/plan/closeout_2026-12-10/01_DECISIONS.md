# 01 - Decisions (D-01..D-20), decided 2026-12-10

Each decision is final for this close-out unless a newer dated owner amendment in AGENTS.md says
otherwise. Format: **Decision**, **Why** (repo facts + sources from `06_SOURCES.md`; access
levels there), **Predicates / stop rules** (what the executor checks), **Owner-reserved** (what
still needs a yes at the moment of action). Packet IDs D-01..D-12 are kept; D-13..D-20 are new
items found in ISSUES, NOTES_FOR_SENIOR and the run logs.

---

## D-01 - Worktrees: freeze as provenance (packet option B)

**Decision.** Keep `hornfab-build-lane`, `hornfab-cleanup`, `hornfab-explorer` and the Claude
worktree `hungry-sinoussi-4bc609` frozen and read-only. Canonical checkout is the only working
tree. No new worktrees.

**Why.** AGENTS one-checkout amendment (2026-11-12); the build lane holds 124 intentional
untracked STEP files; F (D-09) forbids deletion before backup proof.

**Predicates.** Runbook 0.5 writes each worktree's untracked/ignored list. A worktree becomes
*eligible* for removal only when (a) its branch is contained in `main`, (b) every untracked file
is either in the F manifest with a matched restore or listed as disposable.

**Owner-reserved.** The removal itself.

## D-02 - Generator identity: permanent revert (option A)

**Decision.** `3c0e0079...` is the `rows_bb_v1` release identity. The blockwise
`_cross_row_min_distance` memory optimisation is **not** re-applied to `grid.py`. Rule: a
performance-only change must never edit a digest-hashed generator file; it ships as a new,
separately versioned module (own digest, own parity evidence) or not at all. ISSUES "P0 re-apply"
closes as WONTFIX.

**Why.** The edit orphaned 32 saved designs although it was report-only (CONTINUITY 2026-12-10);
no acoustic objective needs it (peak RSS matters only for N in the thousands). Reproducible-builds
practice treats source + environment + instructions as the identity and bit-for-bit rebuild as
the proof [E1, E2].

**Predicates.** `git diff a0d75877 HEAD -- hornlab_search/design/generators/grid.py` empty;
digest printed and `True` (runbook 0.2). The parity rebuild (1.2) is still run because it proves
the wrapper population, not to re-apply anything. `--write-allowlist` is allowed only through the
tool and only when every design of a digest is byte-identical.

## D-03 - `beak_v1` / `iwar_beak_pm5`: bounded repair, typed refusal as fallback

**Decision.** Investigate for one session (two attempts). The census evidence shows two rows with
different recorded hashes and different parent digests re-materialising to the **same** hash
(`b0ef6e6d3ba3` and `24f2c40a1687` -> `364907608d2`, `docs/evidence/bayes_admission_2026-12-09/README.md`).
Distinct CMA rows collapsing to one geometry is the signature of a reconstruction that drops the
row's parameters, so the first hypothesis is an intake bug, not an identity change.

**Predicates (runbook 1.4).**
1. Collapse test on 10 rows per group. If distinct `x` -> one hash: fix the reconstruction with a
   failing test first; the `design_hash` definition is untouched; re-run the census.
2. If rows stay distinct but mismatch: diff the hash-input dicts. Fields added/renamed after the
   run => typed refusal `beak_v1_identity_drift`; C does not use this cohort.
3. Never force the 100-row group, lower the 100-row minimum, or allowlist a wrapper digest.

**Why.** Selection of an evaluation set because it is available, after seeing it, biases the
result [E3]; a group that cannot be reconstructed is not ignorably missing [E4].

**Note.** `364907608d2` has 11 hex characters where the others have 12; check whether the record
was truncated when the evidence was written before treating the collapse as proven.

## D-04 - Validation lanes: keep two complementary lanes; prove coverage by union

**Decision.** Keep production `.venv` and the sanctioned `bayes-venv` (AGENTS adjudication
2026-12-09). The release validation gate is met by **union coverage**: every collected test ID
passes in at least one lane, and every non-pass in the other lane is a `capability_missing`-class
skip/failure. A new tool `tools/agent/lane_coverage.py` enforces this. No install, no third
environment.

**Why.** No mandatory test needs `ribs` and BoTorch in one process (none was found in the
2026-12-09/10 failure lists: the 62 production failures are all the BoTorch group). The union rule
turns the ledger's "one fully provisioned lane" requirement into a checkable predicate without a
dependency change. Hermetic-environment practice requires the environment to be recorded, not
that it be single [E1, E5].

**Predicates.** Runbook 2.2-2.5. Revisit (owner) only if a test needing both capabilities appears
or `install-check.yml` (D-10) proves one environment resolves and the owner wants one lane.

**Owner-reserved.** Any package install (including `ribs` into `bayes-venv`).

## D-05 - Measurement contract: derive identities, AES-style beamwidth, V band from 1600 Hz

**Decision.**
1. **Headline beamwidth** = the angle between the first -6 dB crossing on each side of the
   reference (on-axis) direction at that frequency, crossings interpolated linearly in dB versus
   angle (W1 `first_connected_signed_side`). This is the AES-5id-style definition [E6] and the one
   Klippel publishes [E19]. The outermost -6 dB width and the side-lobe island count stay as
   **diagnostics** (W1 already reports both). The "largest 6 dB envelope" reading [E7] is not
   used for ranking.
2. Every reported beamwidth carries: plane, frequency grid (points per octave), angular step,
   smoothing (none for stored BEM cuts), definition id, and island flag (AES-5id asks for the
   resolution and range to be stated [E6]).
3. **Bands.** H 900-8000 Hz, V 1600-8000 Hz, windows H 75-85 deg, V 45-55 deg (HOME_POLICY_V1),
   approved. The V start is the owner's goal (home goal README: "V above 1600 Hz"; below the knee V
   widens to match the woofer). It is also consistent with the Keele mouth-size heuristic for the
   actual leaders: f ~ 25 000 / (50 deg x h_m) gives 1.45-1.60 kHz for the 313-344 mm mouth
   heights in the 2026-12-10 readout [E20, KH-001]. KH-001's scope applies: this is an empirical CD
   heuristic, not a hard limit, and never a refusal rule.
4. **Identity.** W3 `measurement_policy` = `measurement_profile_id(HOME_POLICY_V1)`; a new
   `support_policy_id()` derived from the support fields (min_bins, max_gap_oct, boundary rule) per
   plane; no free literal strings. Comments and paths never move a digest.
5. **Wiring** only behind the Explorer profile selector `home-v1`; no `versions.py` entry; no
   production objective default changes.

**Why.** The home-goal library table used *outermost* widths; mixing definitions would rank a
side-lobed horn as wide and steady. A ranking contract must name its definition [E7].
Lesson: the 0.17 J steadiness cost let wandering beams tie constant ones; W1/W2 rank by worst-plane
RMS first, which matches the OWNER RULE.

**Predicates.** Runbook 3.1-3.3 tests; `git diff main -- hornlab_search/objective/versions.py` empty.

## D-06 - WP7a placement: repair then integrate (option B) with policy v1 fixed here

**Decision.** Implement `exact_triangle_box_v2`, keep-outs, support/COM and excursion predicates
(F1-F4), driver/woofer/clearance/support in the v2 geometry id, hermetic fixtures, tests first.
Integrate only after G4. **Placement policy v1** (`geometry_first_placement_v1`; every value is in
the policy digest, so changing one makes a new id):

| Parameter | v1 value | Basis |
|---|---|---|
| `c_req` minimum solid clearance | 3.0 mm | existing oracle/plan value; print tolerance. If the near-gap BEM study (WP7a risk list) disagrees, v2 raises it |
| Cone keep-out | cylinder, radius = woofer frame outer radius, from z=0 to (one-way Xmech, else 1.5 x Xmax) + surround height + `c_req` | no horn solid over a moving cone; driver record supplies values; missing => `UNPROVEN` |
| Port keep-out | v1 supports `port: none` or rear port only; a front port => `UNPROVEN` | Home A/B controls omit the port; no grounded keep-out size exists |
| Aperture keep-out | no solid inside the mouth aperture prism anywhere in front of the mouth plane | physical: nothing may sit in the radiated aperture |
| Forward projection `P_fwd` | 0 mm (mouth plane flush or recessed) | orthogonal cabinet only; every existing control is flush; forward projection adds an untested diffraction edge [E11] |
| Support model | `seated_contact` with a declared spacer/cradle solid inside F1; `bracket_modeled` allowed; others research-only | WP7a plan section 2.2 |
| COM margin | projected COM inside the contact polygon with >= 20% of the polygon half-width in X and Z | engineering statics practice [E21, citation]; conservative for a top-heavy stack |
| Mass source | compression-driver mass from its datasheet record; horn mass = CAD solid volume x declared material density; missing => `support_unverified` | no invented constants |
| eps margins / tie-break | not used for selection until the same-case refinement study calibrates them; hard predicates only | WP7a OPEN list |
| Fixtures | vendor ~3 MB dedea434 + cabinet fixtures; if their tests import no mesher they run in the standard offline suite (CI) | removes the gitignored `system_runs/` skip |
| Woofer-seed default | unchanged until G4 and an owner merge | |
| Six staged A/B/X flush jobs | remain fixed-pose controls | |

**Acoustic spacing rule.** Report vertical acoustic-centre spacing in wavelengths at the crossover
and the first in-phase null angle `asin(c / (2 d f_c))`. At f_c = 900 Hz, lambda = 381 mm; the
Home fixed-pose spacings 308-360 mm are 0.81-0.94 lambda, inside the common "<= 1 lambda" rule
[E22, E23 practitioner/encyclopedic], and give nulls near 33-38 deg, matching the home-goal note.

**Phase sign.** Contract: `phi = arg(Q_h conj(Q_w))`, tau > 0 => horn leads => horn delayed,
matching `DspPoint.relative_delay_ms`. The seed `_phase_alignment_seed` uses `arg(w) - arg(h)`:
fix with a sign test; then reproduce the reported 2.8% scale error before changing anything else
(check acceleration-vs-velocity `-i omega` applied to one channel only).

**Why.** The v1 "exact" check misses box-edge/vertex-through-face contacts (WP7a repro). Correct
convex-pair distance needs all vertex-face, face-vertex and edge-edge feature pairs; the 13-axis
separating-axis test is the standard exact overlap test [E24]. Boundary proximity changes
radiation [E10].

## D-07 - WP12 aperture-to-baffle blend: new key `aperture_blend_mm` (option A)

**Decision.** Add `mounting.aperture_blend_mm` (mm, >= 0, default 0.0 = today's junction). It is
distinct from `edge_mm` (cabinet perimeter rounding). Standalone rectangular HF module first,
orthogonal cabinet only, `plan_type 1` only. The parent adds this dated amendment to AGENTS.md
before code (rule 3 requires a sanctioned key name):

> **Owner amendment 2026-12-10 (close-out plan):** `mounting.aperture_blend_mm` is a sanctioned
> brief key: the radius in mm of the mouth-to-baffle blend, >= 0, default 0 (unchanged geometry),
> distinct from `edge_mm`; `plan_type 1` only. Adding it does not change any stored identity at 0.

**Study values.** 0, 25 and 50 mm. Practitioner rule: a mouth roll-back radius near lambda/4 at
the lowest controlled frequency [E25, experiential]; lambda/4 is 54 mm at 1.6 kHz and 95 mm at
900 Hz. 50 mm is the largest value that stays plausible inside the 500 mm width budget. No acoustic
claim until a matched BEM A/B (same mesh density, source, grid) on two Home leaders.

**Why.** Geddes treats the mouth termination as where most horns fail and separate from the
waveguide law [E12, E25]; enclosure edges are part of the radiated field [E11]. No published
sizing law exists, so the parameter is studied, not assumed.

**Predicates.** `aperture_blend_mm: 0` mesh byte-identical to today; mesh-check 25/50 mm with
`hornlab-shape-check`; the solve is a 07 queue arm, not part of WP12 code.

## D-08 - W4 archive pilot after D-05; V12 research only

**Decision.** Authorise a CPU-only W4 pilot after G3: >= 20 matched designs per goal/profile,
margin frozen in a committed file before any winner is read, 90% holdout inside the margin, no
backfill, no cross-profile J. V12 gets no `versions.py` entry.

**Why.** Separate selection from evaluation and pre-declare margins [E3, E14].

## D-09 - F: verify now, delete never in this plan

**Decision.** Read-only SHA-256 manifests (BagIt-style [E26]) for the four staging folders, a
<= 500 MB restore rehearsal into an empty scratch folder, hash comparison, one-page summary. Use
`tools/hf_sync.py pull` for the restore side if the data lives on the Hub; no new sync framework.

**Why.** Tested restore, not backup existence, is the control objective [E15]; fixity needs a
manifest [E16, E26]. C: has 81 GB free (8%) at authoring; the rehearsal stops under 20 GB free.

**Owner-reserved.** Any deletion, move or upload.

## D-10 - E: dispatch `install-check.yml` on `main` now

**Decision.** `gh workflow run install-check.yml --ref main`; record URL, outcome, versions and the
allowed doctor failures (`gpu`, `backend` only). Failures are fixed on a branch; the workflow is
never weakened. It is not solver or numerical-equivalence evidence.

**Why.** `workflow_dispatch` only receives events for workflows on the default branch [E17].

## D-11 - Run provenance: sidecar `provenance.json`, one entry per start/resume

**Decision.** Keep `run.json` keys unchanged (contract section 14 lists its content); write
`provenance.json` beside it with schema `hornfab-run-provenance-v1` and a `starts` list (fields in
Agent R's brief: HEAD, branch, dirty flag, porcelain hash, dirty paths, import path, interpreter,
generator-tree hash, family digest, config sha, path-free brief hash). Resume appends an entry,
because the code can change between resumes. `23ccca8b` and `0d1e30f6`/`118fae69` cohorts are
non-poolable for rows-family statistics.

**Why.** Experiment-tracking practice records commit and dirty state per run [E27]; provenance
vocabularies model run (activity), code (entity) and agent separately [E18]. The 2026-12-09 night
showed that one night can import two implementations.

## D-12 - Documentation truth: done in the plan commit, maintained per phase

**Decision.** The plan commit refreshes ACTIVE_STATE, adds a superseding status note to the
integration ledger, CONTINUITY and ISSUES. Each later phase commit updates the README status table,
CONTINUITY and ISSUES (push rule).

---

## D-13 - OpenCode preset (S-13): owner choice, file left untouched until then

**Facts.** Working-tree `.opencode/oh-my-opencode-slim.json` sets `preset: deepseek-flash` and adds
that preset; the umbrella mirror matches it except for a canonical-root prefix in six specialist
prompts (umbrella-specific, acceptable); `doctor` exits 0; AGENTS.md still names `opencode-go-max`.

**Decision.** Not decided by this plan: it is the owner's runtime routing. Ask once (runbook 0.4).
If adopted: commit the file and update the AGENTS.md routing line in one commit. If not: restore
from HEAD.

## D-14 - Home evidence and Home brief identity

**D-14a.** Commit the finished `docs/evidence/home_integrated_2026-12-10/READOUT.md` and
`gate_receipts.jsonl` unchanged (runbook 0.3): the night is finished and the files are evidence.

**D-14b.** Two Home briefs exist with the same owner words: the reseed family
`examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml` (steadiness
tolerance 0.165, band from 350 Hz; used by **every** Dec 9-10 CMA campaign) and the Explorer goal
`examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml`
(tolerance 0.0625, steadiness weight 2, equal H/V; a random 45-55 beam costs about 2.6-2.7 J).
**Ranking and promotion across campaigns use W1 measurements (brief-independent), never J.** For
new CMA campaigns (07), the brief is chosen by a CPU re-score predicate: re-score the stored Home
leaders under both briefs; use the home-goal brief unless it ranks a leader with larger W1
worst-plane RMS above one with smaller RMS more often than the reseed brief does. Record the
choice in the night README. J is never compared across the two.
**Outcome 2026-12-10:** the predicate favours the home-goal brief (Spearman with W1 0.57/0.70 vs
0.47/0.58), but the mandatory size-policy admission refuses it for search (an all-unmeasurable
design scores J 1225 > half the refusal penalty). New arms use the reseed brief until D-21 gives a
search-safe, W1-aligned fitness.

## D-15 - `brief_hash` path sensitivity

**Decision.** Do not edit the legacy `objective/replay.py::Brief.brief_hash()` (it pins stored
identities). Add a path-free `brief_content_hash()`; W3 and the provenance sidecar use it; test
relative/absolute equality (repro in NOTES_FOR_SENIOR 2026-12-09).

## D-16 - Product goal: verify the Home leaders on the finer grid first

**Decision.** The ISSUES goal (<= 500 mm wide, H 75-85, V 45-55, <= 3 deg RMS per plane on the
finer grid) has screening candidates: `cma_a` `04d3561b8b20` (479 x 317 x 275 mm, H 77.47 +/- 1.77,
V 50.55 +/- 1.73), `cma_b` `8cebebf89fe7` (444 x 312 x 279, H 76.13 +/- 1.79, V 49.94 +/- 1.66),
baseline A `d22f9a6d46cd`. **Update 2026-12-10 19:30:** the `ig_promote_*` jobs had already re-solved them at the verify
tier; measured with W1 the goal is **met**: `04d3561b8b20` worst-plane RMS 2.18 deg (H 77.46 +/-
1.77, V 50.85 +/- 2.18), then `d22f9a6d46cd` 2.21, `cd7f1fa3199c` 2.40 (table in `07`). Still
simulated, ideal-source, unbaffled; the product claim waits for G3 wiring and a render review.

## D-17 - Zero-eval GPU failures must refuse at dry-run

**Decision.** (a) `GeneratedSpace.normalize: design was not produced by this space`: a warm start
that cannot be normalised into a generated space is a **preflight refusal**, never a queued GPU
job. (b) `GP fit failed: ModelFittingError`: log fit inputs (n, dims, duplicates, y scale);
standardise outputs and allow one bounded retry; otherwise a typed refusal. No TuRBO arm is
re-queued before (a) and (b) are tested on CPU.

## D-18 - Bound pinning is not convergence; do not widen illegal boxes

**Decision.** The dimple (`g_dt5_crest_growth` low 0), X-waist (`g_dt5_recovery_frac` low 0.2) and
roll (`join_d` low 230, a hard family limit) arms stopped on bound pins. These families are
closed for this goal unless a new versioned mechanism passes `hornlab-typology-research`. The roll
v2/v3 limit is not widened in place.

## D-19 - Tie margin

**Decision.** No J tie margin is used for promotion. Ties are decided on W1 worst-plane RMS with a
margin equal to the observed screen-vs-verify RMS shift at the 90th percentile of matched pairs
(measured, D-16 arm), frozen before winners are read (WP5).

## D-20 - Below-knee woofer matching

**Decision.** Research only (W5/V12). Not in this close-out's scoring. The home goal's woofer
note (12-inch cone about 100 x 118 deg at 900 Hz versus about 90 deg V for the 500 mm horns) is
reported per candidate in the 07 readout as a diagnostic, not scored. Directivity matching at
crossover is the accepted practitioner aim [E28], but no repo objective encodes it yet.

## D-21 - Upgraded Home search scorer: W1-based research fitness, BEFORE the next GPU queue (Phase S)

**Facts.** No V12 code existed. V12-A (Rev2 dossier section 5, Appendix A) proposes seven terms; its
A1 beamwidth term is what W1 measures. Measured 2026-12-10: stored v11 J tracks W1 only loosely
(Spearman 0.47 cma_a / 0.58 cma_b) and cma_a improved J but not W1; the strong-steadiness home-goal
brief is refused by size-policy admission (J 1225). On the eight verify-tier leaders the other
V12-A terms barely discriminate: load deficit 0 for all, DI std 0.13-0.25 dB, detrended axial
0.57-1.06 dB (the raw axial tilt of about -6 dB/oct is the unit-acceleration drive, not the horn).
V12-A's perceptual sources (Olive 2004, Toole 2006, Toole & Olive 1988, Udawalpola & Berggren
2007) are cited in the dossier but not recorded in `docs/knowledge/sources.yaml`; Sridhar et al.
2019 is `excerpt_seen` only; the balloon lobe/DI code has open defects (dossier R03-R05).

**Decision (owner yes, 2026-12-10).** Integrate the narrow, evidenced part now, as Phase S, and run
every new Home search on it:
1. Opt-in `search.fitness: home_w1_v1` (new module `search/home_fitness.py`; dated AGENTS.md
   amendment sanctions the key). F = A1 + LOAD/3 + MISS + size5, capped at 500; unmeasurable 700;
   failures keep 1000. v11 J (with size5) stays in `terms["J_v11"]`. No `versions.py` entry, no
   default change.
2. Load is a hinge (zero for every current leader), as V12-A's A6 with weight BW 3 : load 1.
3. Seat, edge, shape, DI and axial flatness stay finalist diagnostics until R03-R05 are fixed and
   their sources are recorded (R9).
4. **Acceptance (corrected; "Spearman with W1" would be circular):**
   - G-S0 unit/ordering tests: `tests/test_home_fitness.py` 8/8 [done].
   - G-S1 screen->verify stability on the five verify-tier leaders: max |dF| 0.011 (about 0.03 deg
     RMS), Kendall tau 0.8 (one swap of near-ties) [done, `docs/evidence/closeout_scorer_2026-12-10/`].
   - G-S2 admission: `campaign_size_policy` admits a config with the key [done].
   - G-S3 targeted regression: 335 passed, 0 failed, 0 skipped [done]; full offline suite before merge.
   - G-S4 end-to-end on GPU: first queue job is a one-solve `run` with the key; `terms` must carry
     `J_v11`, `fit_*`, `w1_*` and `objective == min(fit_raw, 500)`.
   - G-S5 matched pilot: identical start/knobs/bounds/seed/budget, v11 J vs `home_w1_v1`; winners
     compared on verify-tier W1, not J. This decides whether `home_w1_v1` becomes the default
     for Home searches (owner).
5. Known risk: `objective` in run rows and dataset records holds F for these runs (identity differs
   via `config_sha`); readers must use `terms.J_v11` for J. Never rank F against J.

## D-22 - Smaller woofers (8-inch, dual 6-inch): deferred, recorded

**Decision.** Not in this close-out and not in the refill queue. Entry criteria: the 10/12-inch
Home pairing has a WP7a-placed, phase-aligned, verified candidate (G4 + the D-16 product claim).
Then open a scoped study: woofer directivity near the crossover (an 8-inch cone beams later than a
12-inch, widening the mismatch with a ~90 deg V horn at 900 Hz; a vertical dual-6 pair narrows
vertical dispersion near the crossover, which may match better), crossover range, cabinet size.
Owner note 2026-12-10: wait "until we have the 10 and 12 [inch] stuff dialed in".

## D-23 - W400 packet vs the original P1-P4 successor: separate cohort, no jobs carried, optional arms deferred

**Facts (verified 2026-12-11, HEAD 4d4371c1).** The W400 packet is a v11-J cohort over brief content
`7d952879…`; the staged P3 campaign is a W500-F cohort over `d5f27c72…` and the matched v11 control is
W500-J. The W400 compact arms and the P3 compact arms have the same generator block, bounds, seed
params and seed design hashes (`fc403b07466a`, `56aeac1d883a`, `ec6090705597`); only name, brief,
fitness and RNG seed differ, so they are one physical question under two score identities, not two
independent searches. The two follow-ons (`v2p_broad`, `crowe_x_expanded`) have geometry-only evidence
(81/15, 96/0) and no full-mesh/DOF result; `v2p` has no P3 counterpart. The scratch and tracked W400
briefs are byte-identical (`sha256 1889ee16d456…` file bytes; content hash `7d952879…`). The four
P1-P4 night caps in `docs/evidence/campaign_home_2026-12-11/MANIFEST.md` are the owner-signed caps.

**Decision (parent, 2026-12-11; launch still needs owner authorization).**
1. The W400 J cohort stays separate and inactive. Its queue is not edited or activated, and no J is
   ranked or pooled against W500 F/J.
2. No W400 job is carried into the successor. The compact physical questions are already represented
   by the P3 F arms; running the W400 duplicates would double-spend one physical question. The W400
   packet's contribution to the successor is the compact-family geometry review, the tracked brief
   path, and the deferred v2p option - not jobs.
3. `v2p_broad_w400_cma` and `crowe_x_expanded_w400_cma` are deferred optional arms. Entry
   prerequisite: full native mesh/DOF preflight (`search_preflight --samples 96`, no
   `--geometry-only`) plus explicit native-work authorization. They are not staged and are not a
   release blocker.
4. Any future W400 work uses the tracked path
   `examples/briefs/home_w400_2026-12-11/home_two_way_80x50_xo900_w400_v1.yaml`; the scratch copy is
   provenance only. Changing a `brief_file` path changes the strict-resume `spec_sha` even when the
   content hash is unchanged, so existing lineages keep their original path.
5. Budgets: retain the owner-authorized MANIFEST caps (hybrids 150 each, Crowe-X 120, biradial 120,
   narrow 80 -> 160 -> 260, V2A 80, TuRBO/QD as staged). Do not adopt the W400 proposal numbers
   (v2p 160, 100/100/100/100) and do not average them with the staged caps. Any different budget is a
   proposal that needs its own authorization, recorded as proposed-not-authorized.
6. V2A is held as a non-CD hypothesis: no in-window archived design and no compatible CD comparison.
   It is not a successor search arm; the W400 non-CD reference stays diagnostic-only.
7. ATH (`ath_native_s1s2_research`, objective v4, native OSSE) stays research-only and is not a Home
   arm; it is not rankable against W400/W500 Home J.

## D-24 - P1 exit-75 cause, strict-resume compatibility and the narrow continuation

**Facts (parent-measured 2026-12-11, CPU-only, HEAD 4d4371c1).**
1. All three exit-75 stops are the night watchdog's `bound-pinned` verdict: 3 of the top 6 rows sit at
   the high limit of `g_width_mm` ([360,420] for the d5f6 pair, [350,400] for 748a). They are not
   crashes, not convergence, and not an orderly pause. The fourth run (`n420_2964_fit`) was killed by
   the pause at 21 unique `ok` rows with `strict_state` `valid=11 told=11`, i.e. a 10-row partially
   evaluated current generation.
2. Strict resume identity is compatible across the D-15 commit: re-resolving each of the four configs
   today reproduces the stored `identity.spec_sha` exactly (`9f0bc65bc56b`, `fd280fae61e1`,
   `a83667248e93`, `2e2f8e86fe89`), same protocol (`strict-cma-v1`), same code marker
   (`hornlab_search.search.cma/strict/1`), same seed. D15 changed `rundir.py`/`replay.py`
   additively (provenance only), not `cma.py`, the fitness kernel or the objective.
3. The checkpoint is coherent for the partial generation: `valid` counts new valid work (cached
   designs are free). b5551e: 30 rows = 22 new + 8 cached; 24eb2d: 30 rows = 11 new + 19 cached
   (12 of them cross-run); c0ec91: 21 rows = 11 new, 9 evaluated-but-untold, 1 mesh-only slot.
   `run.json` was left `status: running` because the processes were killed before the final update;
   the strict artifact, not `run.json`, is the resume authority.
4. B1 replay (temp copies, 0 dispatches): an external kill drops the `pending` block, so the 9
   untold rows replay from the memo for free but never count as valid. Reaching the counter cap 80
   therefore performs a true physical 89/89/87/87 valid evaluations - a bounded 7-9 row overshoot.
   The strict path also double-advanced `generation` on resume, which would have made the C1
   coherence check refuse the next chunk; B1 repaired it with one guarded `gen += 1`
   (proposal/tell/refusal behaviour pinned unchanged, 110 strict tests pass).
5. Preliminary G-S5 signal, not a verdict: at 22-32 new valid (about 2-3 CMA generations) both
   `home_w1_v1` arms are seed-dominated (best eligible W1 2.7505 and 3.1492, i.e. their seeds), while
   the matched v11 control improved eligible W1 from 2.75 to 2.529. Three generations is far too
   short to decide the scorer; the authorized 160 chunk is what makes G-S5 meaningful.

**Decision (parent, 2026-12-11; launch still needs owner authorization).**
1. Diagnosis recorded: bound pin, expected for a deliberate compact width target. Do not widen the
   box (D-18), do not delete the watchdog, do not add `pin_ignore`, do not weaken any guard.
2. Continue the four narrow arms to the owner-authorized P2 cumulative cap of 160 valid (P1 cap 80
   for the interrupted arm first), exact strict resume on the pinned run dirs:
   `20261211T003653Z-screen-b5551e`, `20261211T011003Z-screen-24eb2d`,
   `20261211T015220Z-screen-0b19f9`, `20261211T022459Z-screen-c0ec91`. Same config, same seed, same
   run directory, no `--allow-config-change`, no warm-seeded replacement.
3. Count all prior unique valid work against the lineage cap; the resume is a cumulative extension,
   not a new budget. No arm gets more than its authorized cap.
4. P4 (260) stays conditional on the frozen `any_improved` 0.10 deg screen rule. A pin verdict at 160
   is information for that gate, not an automatic extension.
5. G-S5 remains open until the 160 chunk and a verify-tier comparison exist. `home_w1_v1` stays
   opt-in and is not promoted to default on this evidence.
6. Scoped protection (doc 12 ACTIVE item 1): the four narrow config stems are listed in the
   successor-only `docs/evidence/campaign_home_2026-12-11/protected_lanes_successor_2026-12-11.yaml`.
   For those jobs a J-based verdict (bound-pinned / no-gain / stalled) is advisory; refusal storms,
   timeouts, solver/resource guards and every other hard limit still stop. No global protection
   change, no `pin_ignore`, no box widening, no watchdog disable. The runner's protected branch no
   longer disables later polling after the first advisory (small fix, regression pinned).
7. Cap compensation (doc 12 ACTIVE item 4): the P2 extension passes the authorized physical cap
   minus the proven uncharged tail, i.e. 153 / 153 / 151 / 151 for the 160 target (tails 7 / 7 / 9 /
   9 for d5f6_fit / d5f6_v11 / 748a / 2964). Both the authorized cap and the offset are recorded in
   the manifest; the compensation is recomputed from actual charged work at every later extension.
   No optimizer identity or cap check is weakened and no historical record is rewritten.

## D-25 - Q-F load/size support: latent only, typed guard added, `home_w1_v1` semantics frozen

**Facts (A1 replay of the real P1 cohort, 2026-12-11, HEAD 4d4371c1 + A1 patch).** 127 stored
responses across 17 runs, all `complete_score`: `z_throat` present 127/127, 15/15 finite in-band
900-5600 Hz samples each, min Re z 0.593479-0.969422 (every row above the 0.5 hinge), computed load
deficit exactly 0 everywhere, size support valid 127/127, no non-finite size, 0 saturated F rows. On
the 85 recorded-F rows, dropping the load term changes 0 ranks (worst |delta| 0, Spearman 1.0). The
Q-F early returns for missing z / no finite in-band sample and the arithmetic (not log-weighted) RMS
are therefore never taken on this cohort and cannot affect it.

**Decision (parent, 2026-12-11).**
1. No row is held and `home_w1_v1` numeric semantics stay frozen; no versioned fitness and no
   backfill. The Q-F defect is latent, not material, for the admitted campaign.
2. Additive typed support keys (`fit_load_status`, `fit_load_n_band`, `fit_load_n_finite`,
   `fit_load_min_re_z`, `fit_load_support_reason`, `fit_size_status`, `fit_size_support_reason`) are
   the guard; they never change the numeric value or a pre-existing key. Replay equality on all 127
   saved responses is the pin.
3. The consumer boundary enforces the guard: readout/promote/gate must treat a non-`valid` load or
   size support as not-eligible / typed-unknown, never as a real zero. `home_w1_v1` itself is not
   changed, so strict resume identity is unaffected.
4. Documentation drift recorded, not expanded here: `home_w1_v1` and the 900-5600 Hz load profile are
   not registered in `SCORING_REFERENCE.md`/`metrics.yaml`; the authority remains `HOME_POLICY_V1`,
   the resolved brief and `search/home_fitness.py` (D-21).
