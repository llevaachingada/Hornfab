# Close-out implementation plan (2026-12-10) - decisions baked in

**What this is.** The hardened, executable form of
[`docs/handoffs/SENIOR_DECISION_PACKET_2026-12-10.md`](../../handoffs/SENIOR_DECISION_PACKET_2026-12-10.md).
The packet asked twelve owner questions (D-01..D-12) and listed thirteen senior checks
(S-01..S-13). On 2026-12-10 the owner asked for those decisions to be made, grounded in the repo,
its lessons and outside horn/loudspeaker science, and turned into a plan a lower-reasoning
orchestrator can follow to completion. This package does that. The packet stays the controlling
*facts* document; this package is the controlling *decisions and procedure* document.

**Precedence.** AGENTS.md (dated owner amendments) > `docs/plan/01_CONTRACTS.md` (frozen) > this
package > the packet > the 2026-12-10 integration ledger's status cells (superseded) > older
handoffs. Where this package and a newer dated owner amendment disagree, the amendment wins.

## Files (read in this order)

| File | Use |
|---|---|
| `00_README.md` | This page: scope, status, what the orchestrator may and may not do |
| [`01_DECISIONS.md`](01_DECISIONS.md) | D-01..D-22: decision, why (repo + sources), predicates, stop rules |
| [`02_RUNBOOK.md`](02_RUNBOOK.md) | Phases 0-8: steps, exact commands, expected results, gates |
| [`03_SCIENCE_RULEBOOK.md`](03_SCIENCE_RULEBOOK.md) | R-01..R-16: acoustic, numerical, statistical and geometry rules |
| [`04_AGENT_BRIEFS.md`](04_AGENT_BRIEFS.md) | One paste-ready prompt per worker, with the skills each must load |
| [`05_ACCEPTANCE_TEMPLATES.md`](05_ACCEPTANCE_TEMPLATES.md) | Checkpoint formats |
| [`06_SOURCES.md`](06_SOURCES.md) | External sources with access levels; what each does and does not establish |
| [`07_GPU_QUEUE_REFILL.md`](07_GPU_QUEUE_REFILL.md) | Next GPU queue: W1 readout of the leaders, J-vs-W1 finding, staged hybrid arms (NOT launched; held for review) |
| [`08_CODE_AGENT_HANDOFF.md`](08_CODE_AGENT_HANDOFF.md) | **Start here if you are the code agent:** state, order of work, file ownership, two-agent git rules, no runtime edits during a night |

## Authority granted by this plan (owner request, 2026-12-10)

The orchestrator may, without asking again:

- run every read-only command, CPU test, CPU tool and the native (mesher) category on an idle queue;
- implement the code steps in Phases 1-5 on branches `fix/<slug>` or `task/<NN>-<slug>`, with
  tests first, and open PRs;
- dispatch `install-check.yml` on `main` (D-10);
- write the parity allowlist **only through the tool** and only when every design is identical (D-02);
- stage (not launch) GPU nights.

Owner-reserved (ask in chat at the step, one line, wait for a yes): data or worktree deletion or
move; merges into `main`; Hugging Face uploads; package installs; production objective defaults or
`versions.py`; launching a GPU night; the OpenCode preset choice (D-13).

## Status table (update in every phase commit)

| Phase | Gate | Status (2026-12-10 authoring) |
|---|---|---|
| S Upgraded Home scorer (D-21) | G-S0..S5 | S.1-S.3 done (8 unit tests, CPU gates, 335 targeted tests, full suite 0 new failures vs baseline); GPU gates S4/S5 are the campaign's first jobs |
| 0 Record truth | G0 | 0.2 and 0.5 done (`phase0_state.txt`, `worktrees.txt`); 0.3 done in the plan commit; 0.4 owner-reserved (preset left untouched) |
| 1 Identity and provenance | G1 | 1.1 closed WONTFIX; 1.2 parity 100 % identical (different/failed/ambiguous 0; 6 no_mesh); 1.3 allowlist tool-written, `d6fb8c…` added; 1.4 typed refusal `beak_v1_identity_drift`; 1.5 provenance sidecar + 13 tests; 1.6 cohorts written. Digest `3c0e...` current and accepted (verified) |
| 2 Validation | G2 | 2.1 install-check success (macOS+Windows, run 48679533370); 2.2 `lane_coverage.py` + 9 tests; 2.3-2.6 wait for an idle machine |
| 3 Acoustic contract | G3 | Not started. W1/W2/W3 on `main`, unwired |
| 4 Placement and enclosure | G4 | 4.1-4.5 done (v2 additive, policy v1 record, F1-F4 with witnesses, vendored fixtures, frontier; 62 focused + 97 adjacent tests, mutation 8/8); 4.6 (D-07) blocked while the campaign runs |
| 5 Optimizer repair | G5 | Not started. Both TuRBO failure messages located |
| 6 Data and install | G6 | Not started |
| 7 Product path | G7 | Goal met at verify tier under W1 (`04d3561b8b20`, 2.18 deg); refill staged and held for review (07); V12-A path D-21 |
| 8 Release | - | PRs per phase; merges owner-reserved |

## Verified at authoring (2026-12-10, 18:30 ET, canonical checkout)

- Branch `docs/senior-decision-packet-2026-12-10` at `58b5a5a5` on top of `main` `e8869c4f`.
- `cd_backbone_rows_family.implementation_digest()` = `3c0e0079b926...`, accepted.
- `tools/night_status.py`: GPU and CPU lanes free, no running job; `home_extension_2026-12-09`
  finished 11:59 ET exit 1 (156 jobs).
- TuRBO zero-eval failures: `GP fit failed: ... ModelFittingError` (turbo_rosse_dir) and
  `GeneratedSpace.normalize: design was not produced by this space` (turbo_fav004_2in and
  siblings), from `runs/nights/reseed_home_2026-12-08_runner_stdout.log`.
- `_phase_alignment_seed` computes `arg(woofer) - arg(horn)`; the WP7a contract and
  `DspPoint.relative_delay_ms` use `arg(horn) - arg(woofer)` (horn leads => horn delayed). Sign
  defect confirmed in code.
- W1 already reports outermost width and island counts beside the connected first-crossing width.
- OpenCode preset: working tree switched to `deepseek-flash`; plugin `doctor` exits 0; differs
  from AGENTS.md's `opencode-go-max` (D-13).
- Packet errata: it names its own commit `dee050b8`; the branch commit is `58b5a5a5` (rebased).

## Lessons this plan encodes (from CONTINUITY/ISSUES/NOTES)

1. A report-only edit to a hashed generator file orphaned 32 designs (2026-12-09/10). Identity is
   sacred; performance changes ship as new versioned modules (D-02).
2. Mid-campaign runtime edits produced an attributable but mixed cohort; provenance must be
   written per start, including dirty state (D-11).
3. A weak steadiness term let a wandering beam tie a constant one (0.17 J); ranking uses
   worst-plane RMS first (D-05, R-03).
4. Two "home" briefs with the same owner words are different score identities (D-14).
5. Coarse screen grids move J by 0.13-0.49; a screen winner is a candidate, not a result (R-10).
6. GPU jobs that can only fail (normalisation refusal) must refuse at dry-run, not after 50
   minutes of queue time (D-17).
