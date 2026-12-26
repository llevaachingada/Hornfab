# Rev 5.5 status vs plan, verification evidence, and ship checklist

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

2026-12-11. This handoff answers "where are we, is it working, what ships". The full
technical report is `scratch/scientific_ai_rev5_5_2026-12-11/REV55_REPORT.md` (gitignored;
ship-relevant artifacts are mirrored under `docs/` and `examples/` as listed below).

## 1. Assignment-to-artifact map (all five Rev 5.5 objectives)

| Objective | Status | Ship artifact (committed surface = `docs/` + `examples/`) |
|---|---|---|
| 1. Hybridization (v2p × OSSE rollback) | 3 compositions **prepared + queued or packaged**; composition C prototype validated | dossier `docs/research/typologies/SCULPTED_ROSSE_OSSE_TERM_RESEARCH_2026-12-11.md` (+ INDEX line); candidate configs `examples/typologies/rev55_append_2026-12-11/`; registration package in scratch `06_registration/` (module + test drafts + checklist) |
| 2. ShinkaEvolve reconsideration | Bounded PoC, corrected protocol — **NO MARGIN verdict** (two runs) | `scratch 02_shinka_poc/` (+ results JSON); revisit trigger documented in REV55_REPORT §4 |
| 3. PySR + GP integration | Loop tools working; normalization bug found+fixed (crowe self-check 0.199→0.046) | `scratch 03_loop/` (discover_loop.py, analyze_group2.py); ARD-GP screening evidence in REV55_REPORT §3 |
| 4. Generate, validate, queue real horns | **21-job append night staged, dry-run exit 0, waiting on the live campaign** | night YAML committed copy + receipts `docs/evidence/rev55_append_2026-12-11/` |
| 5. Repeatable feedback loop | Operational: discover→screen→analysis tooling exercised end-to-end | loop scripts + smoke receipts; hourly watch automation `aut_265496b7e001wPwmq1Eh2XZMla` |

## 2. Verification evidence (all exit 0, in-tree receipts)

1. **Candidate configs (21 + 2 clone-check files)**: individual `run --dry-run` exit 0 for
   every file (dofs recorded in `B_package/MANIFEST.json` (rev54) and per-job receipts in
   `docs/evidence/rev55_append_2026-12-11/rev55_night_dryrun_final.log`).
2. **Night YAML**: 21/21 jobs size-policy-validated (4 lcar carry documented legacy-envelope
   exceptions with reasons); final runner dry-run EXIT=0 (third run, current bytes).
3. **Clone fidelity**: v2p leader replica reproduces the archived mesh byte-exactly
   (4462 nodes); crowe s_v split-path identity check run (3012 vs 2974 — documented, control
   added to compensate).
4. **Loop tooling**: crowe screen (normalized) exit 0; analyzer selftest exit 0.
5. **Gate condition**: 90 GiB disk free (≥20 required); launcher pid 27700 alive, correctly
   still waiting (2 campaign processes live); hourly automation armed.
6. **Bugs found and fixed during verification** (documented in REV55_REPORT §3): raw-unit
   ARD-GP collapse → normalization fix; v2p extractor seed-vs-per-eval knobs → fixed and
   re-verified by knob-variance check; s_v split-path non-identity → matched-path control.

## 3. What is NOT yet shippable (honest gates, none codeable today)

1. **Acoustic evidence**: the append night has not run (GPU owned by the live
   `campaign_home_2026-12-11` chain: system8 block in progress; r3/r4 pending). Nothing may
   claim improvement until those 20 screens + analysis land. The conditional launcher +
   automation make this automatic; ETA tonight/this evening at current pace.
2. **Composition C registration**: `hornlab_search/` and the campaign configs are FROZEN
   while any campaign night runs (ACTIVE_STATE rule). The registration package is complete
   in scratch; application is a ~30-minute mechanical step once the chain exits.
3. **Git integration** (needs one owner authorization, see §5): the ship surface is the
   dossier + INDEX + handoff + evidence dir + candidate configs; CONTINUITY + ISSUES must
   ride the same commit (push rule); the queued night YAML copy is already in the evidence
   dir; scratch/ and runs/ stay uncommitted (gitignored by policy).

## 4. Known limitations (carried, not new)

Surrogate numbers are model opinions; fold evidence is association-only; composition C has
no mesh/solve yet (prototype only); wobble targets are within-instrument consistent
(900–8000 H / 1600–8000 V) and not the official W1 policy readout; the 4 lcar configs run
under the legacy unpenalized v11cd envelope by documented exception (comparability with the
archived verify-tier control).

## 5. Ship checklist (once the owner authorizes git)

- [ ] Commit `docs/research/typologies/SCULPTED_ROSSE_OSSE_TERM_RESEARCH_2026-12-11.md`,
      `docs/INDEX.md` (one line), `docs/evidence/rev55_append_2026-12-11/*`,
      `examples/typologies/rev55_append_2026-12-11/*`, and THIS handoff, as
      `feat(sci): rev5.5 hybrid compositions, queue append and discovery tooling` on
      branch `task/rev55-sci-2026-12-11`.
- [ ] Same commit: CONTINUITY entry (top, status block) + ISSUES mirror per the push rule.
- [ ] No push until the append night has produced its summary — the run outcome receipts
      belong in the follow-up commit (`feat(sci): rev5.5 append-night results`), and the
      analysis stage report follows it.
- [ ] After the chain exits: apply the registration package (§1 row 1), run the new family
      test + the registry tuple pins, then queue composition C candidates.

## 6. Who runs what after this handoff

- Conditional launcher (pid 27700): starts the append night when the chain drains.
- Hourly automation `aut_265496b7e001wPwmq1Eh2XZMla`: reports launch/failure, then triggers
  `analyze_group2.py` on the solved crowe rows and the predeclared contrasts (C-gap,
  C-direction, C-structure).
- Registration (frozen step): the 06_registration checklist, after the last chain night.
