# Test-infrastructure regression review (companion to the Rev 2 dossier) — 2026-12-10

**Status:** READ-ONLY reconciliation for the integrated architecture review. No production scoring,
backend selection, optimizer policy or campaign was changed. Full evidence:
`docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`, `docs/CONTINUITY.md` 2026-12-10,
`docs/ISSUES.md` 2026-12-10, `runs/junit/adjudication_offline_2026-12-09.xml`.

## Reconciliation against the governing decisions

- **Nov 29 generator replay decision.** Honoured. The 2026-12-09 grid memory change moved the
  `rows_bb_v1` implementation digest and orphaned 32 saved `3c0e…` designs. `grid.py` was restored;
  the digest is `3c0e…` again and accepted. No digest was manually whitelisted. The 195-design parity
  evidence remains valid; 871+14 saved designs with parity-backed digests are still accepted.
- **December 2 test-failure handoff.** All 73 IDs are gone. The handoff is archived at
  `docs/archive/2026-12/TEST_FAILURES_HANDOFF_2026-12-02.md` and marked CLOSED.
- **Original Bayesian architecture freeze.** Preserved: production `.venv` is unchanged, the CPU
  Bayesian runtime remains isolated, and no dependency was installed. The proposed `[qd]` completion
  is documented with production-matching pins (numba 0.68.0, not the default 0.68.1), wheel hashes,
  backend/thread capture and a rollback plan; it is not executed.
- **Current optimizer integration research.** No optimizer switch or backend change was authorised.
  The capability gate makes a fully provisioned validation lane FAIL when CMA-ME/BoTorch
  capabilities are missing, so optimizer coverage cannot silently disappear.
- **Integrated Rev 2 acoustic dossier.** This work does not touch the dossier's scoring, placement
  or system claims. The dossier's own review-only status is unchanged; these are test-infrastructure
  and provenance changes only.

## Measured outcome

- Production-lane complete offline suite on the reverted tree: 7410 cases, 62 bad (all the known
  BoTorch-capability group absent from `.venv`), 40 skipped, 7308 passed, 614.2 s, exit 1.
  Versus the preserved 2026-12-01 baseline: **0 new failing IDs, 14 resolved**.
- Native category: 323 collected; execution separately authorised and queue-idle gated.
- Targeted set: 141/141 passed (cancel routing and GPU-ownership guard, corridor caption,
  metric-policy provenance, v8, cache audit, pin refusal, capability gate, grid/replay, QD).
- Peak resource: 100% RAM / 14.43 GB Python working set at 6 workers. Do not add workers.

## Release recommendation

- **Verified:** P0 digest revert; D2 required-capability gate; D3 provenance proof; targeted D4;
  documentation/archival.
- **Unresolved compatibility:** the pre-existing 200-design `d6fb8c…` `beak_v1` parent gap; the P0
  optimisation may be re-applied only after an idle-queue native parity run.
- **Environment limitation:** no fully provisioned unified interpreter (no `[qd]` in the Bayesian
  runtime) and native execution not authorised, so no blanket green claim.
- **Actual regression:** the 2026-12-09 grid digest change, now reverted and covered by guidance.
- **Do not merge to `main`** until the unified lane and native category are provisioned/authorised
  and the remaining 62 capability IDs are executed in that lane.
