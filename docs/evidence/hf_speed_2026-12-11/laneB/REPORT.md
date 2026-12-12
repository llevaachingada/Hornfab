# Lane B — HF FDTD spike: final report (B5)

2026-12-11 ET · branch `research/hf-speed-2026-12-11`, worktree `.claude/worktrees/hf-research`.
Full evidence: [`cpu_proof/README.md`](cpu_proof/README.md), `ENV.md` (research_runs),
[`../../research/HELIOS_SENIOR_STUDY_2026-12-11.md`](../../research/HELIOS_SENIOR_STUDY_2026-12-11.md).

## Verdict

**CLOSED — F-0 not passed.** FDTD does not become a rough-pass candidate and does not join
Gate R. This is the plan's expected "clean CLOSED with the measured reason"; no GPU time was
spent (0 of the 1.0 GPU-h cap).

## The numbers that close it

1. **Analysis chain is exact, so this is not an evaluation bug.** A synthetic exact monopole
   through the same box/unfold/representation code gives −0.04…−0.09 dB level and 0.03–0.29 dB
   angular spread at 3.15–8 kHz. [measured]
2. **Full-domain pulsating sphere (PPW 4, a = 20 mm, ka ≤ 3).** The pattern is a clean monopole
   (0.08–1.24 dB spread) but the absolute level is **1.3–3.6 dB below** the discrete-flux
   monopole and **+0.2…+6.5 dB above** the exact pulsating-sphere solution. The 0.5 dB F-0 bar is
   missed under both conventions. [measured]
3. **Quarter-domain mirror case.** A **132.6 Pa** source/slab spike against 0.299 Pa in the full
   domain contaminates the traces; far-field errors +10…+13 dB vs the discrete monopole. The
   two attempted fixes (source-plane air criterion; Fortran-row remap) did not remove it; B-1
   stopped on rule 8. The 0.3 dB mirror bar is not assessable. [measured]
4. **Wall density 100x vs 1000x.** Source-rim spikes of **11.1 / 109.2 Pa** (air reference
   ~0.2 Pa); the piston only sits in pure-air nodes after a **3-node (15.4 mm) shift up the M1
   flare** (5 nodes / 21.9 mm for M4). The 0.1 dB decision is not assessable. [measured]
5. **Wall-clock warning for any future F-4.** The CPU runs are I/O-dominated by recording
   `p` + 3 velocities at every box point every step: 335 s for a 19^3 sphere with 1,178 points,
   848 s for M1 PPW 4 with 15,210 points, and a PPW 6 sphere (27^3) did not finish inside a
   50-minute cap. The plan's F-4 arithmetic (≈5–25 s end-to-end) did not include sensor I/O;
   a future spike must record the DFT incrementally or downsample time. [measured/inferred]

## Why it closes rather than retries

The three failures are independent: (a) the full-sphere source strength is a few dB from both
analytic conventions at the coarsest grid; (b) the quarter mirror couples a 1000:1 slab +
`smooth_rho0` + a source on the symmetry plane into a large injection spike; (c) the throat
piston cannot stay at the throat plane with the smoothed wall density. Fixing (b)/(c) needs a
different mirror/source treatment (sharp density or a smoothed-density-aware source), which is
a new engineering decision, not a parameter; fixing (a) needs a finer PPW, whose cost was not
demonstrated. The F-0 timebox (3 agent-hours after B2) is exceeded, and the plan's fallback 1
(PFFDTD) applies only to a *structural* close and still needs a PML substitute and twice the
box; it is not triggered by this accuracy/source result.

If the owner wants to reopen, the cheapest bounded experiments are, in order:
1. quarter sphere with `smooth_rho0=False` (sharp 1000:1 slab) and the source at the plane —
   one ~7-minute CPU run; it would tell us whether the slab/smoothing coupling is the whole
   spike;
2. an off-axis source (sphere at x0,y0 > a + 2 dx) and a matching 4-source full-domain run —
   a well-posed mirror test that avoids the symmetry-plane degeneracy;
3. PPW 8 full sphere (35^3, box ~7.3 k points) — the level reference at a resolved shell, but
   expect ~30+ minutes per run from I/O alone.
None is authorized; each is a new owner decision and a new plan entry.

## What was delivered

| WP | Result |
|---|---|
| B0 | `docs/research/HELIOS_SENIOR_STUDY_2026-12-11.md` (843 lines, read-only clone at `3aff1b0c…`; nothing executed or copied) |
| B1 | `.venv-fdtd` (k-wave-python 0.6.2, k-Wave v1.3.0 binaries, hashes in `ENV.md`); 64^3/200-step CPU smoke 13.2 s |
| B2 | `tools/fdtd/{voxelize,kwave_run,kirchhoff_box,far_field,to_response}.py`, README, two interpreter-split test files; 5+1 BEM tests, 9 engine tests, all green |
| B3 | This evidence; F-0 failed as above |
| B4 | Not run: F-0 failed first; Lane A window-1 references never existed and the GPU stayed with the owner's queue |
| B5 | This report |

Budget: GPU **0 / 1.0 h**; CPU ≈ 2 h of solves/tests (cap 4 h); agent time ≈ 6 h (cap 5–8 h).

## HELIOS lessons worth adopting (from the B0 study)

Ranked by value to HornFab; labels are the study's.

1. **Re-solve every incumbent promoted on a coarse fidelity, and publish the per-term delta**
   (ADOPT-IDEA; `hornlab_search/search/hf_extension.py`, `metrics/hf_report.py`, promotion path
   in `search/evaluate.py`). HELIOS's converged seed was fine but its *winner* lost 62 of 242 J
   on refinement, localised to two terms. Gate R protects a fixed cohort, not a live campaign.
2. **Build the held-out set from metrics we compute but do not score** (ADOPT-IDEA; hold out V,
   the diagonals and the report-only CD fields). HELIOS's five held-out metrics all read the
   same plane as the objective, so a 38 % "win" moved none of them.
3. **Reuse `tools/analysis/term_balance.py`'s version-aware share math in A1** and key
   "held out" off the brief's fitness (`home_w1_v1` vs J) (ADOPT-IDEA; `tools/hf/objective_guards.py`).
4. **Do not port the Webster pre-screen** (NOT-APPLICABLE as-is): 1-D, 5–15 dB wrong below
   1.5 kHz, and Home's LOAD band starts at 900 Hz. A zero-GPU offline load screen validated
   against stored `z_throat` is the only defensible version.
5. **Do not port the global Bernstein×cos(mθ) basis** (NOT-APPLICABLE: a new construction
   identity, digest, and typology dossier); keep the two warnings (global bases are worst at
   the mouth; separability must be pinned bit-identical).
6. **Projection-vs-penalty is already solved, differently and correctly** (ALREADY-HAVE):
   constructive generators + graded penalties; no change.
7. **Graded, never flat, infeasibility** (ALREADY-HAVE; config audit only): a constant rejection
   score stalls CMA before the feasible region.
8. **FDTD cost is box × ppw, not engine** (ADOPT-IDEA for any future lane): work ∝ ppw⁴ and
   ∝ f⁴; a HELIOS-sized 18 kHz box is 70–111 s/candidate, Lane B's 2.8 M-cell box was projected
   at 1.5–5 s. The measured B3 wall times show sensor I/O can dominate that projection, so
   publish box, ppw, sensor count and record length beside every timing.
9. **Evidence discipline** (ADOPT-IDEA): shortfalls are numbers, not adjectives; typed
   not-assessable states instead of NaNs or zeros.
10. **Scale-model physical validation (1:4) is the only room-sized check for 18 kHz**
    (future, not this lane).

## Files (Lane B scope)

- New code/tests: `tools/fdtd/**`, `tests/test_fdtd_bem_side.py` (commit request in
  `COMMIT_REQUESTS.md`).
- Docs: this report, `cpu_proof/README.md`, `docs/research/HELIOS_SENIOR_STUDY_2026-12-11.md`
  (already committed by the parent integrator).
- Canonical `NOTES_FOR_SENIOR.md`: dated blocker block appended (append-only, as the runbook
  requires); no other canonical change.

## Continuation after the first verdict (owner-authorized, 2026-12-11 20:00–21:45 ET)

The owner asked the lane to keep running, so the two cheapest reopen ideas were tested. Both are
now measured and neither reopens F-0 for the horn:

1. **Sharp density (`smooth_rho0=False`)** is numerically unstable at every tested contrast
   (1000:1 and 100:1, quarter slab and M1 wall, with and without a one-node gap): 1e32–1e34 and
   non-finite. The adapter now refuses the path before building the grid with a typed message;
   the engine suite pins the refusal and is green (10 passed). Evidence §9.1.
2. **The throat-plane velocity source is not representable** at PPW 4/8 with the smoothed walls:
   the staggered `uz` face below the throat plane sits in 1000× wall material
   (`face_ratio=1000`, `uz_face_rho_max=500.5`), so the only clean source plane is 3–5 nodes up
   the flare (z = 5–22 mm). Smaller piston radii (12–18 mm) do not help. Evidence §9.2. This is
   independent of the sphere/mirror result and is the decisive structural reason for the horn.

A PPW 6 full-sphere convergence run (8 ms record) finished: with the correct PPW 6 source count
(506 nodes), its level errors are within 0.1 dB of the PPW 4 errors at every frequency
(-3.58…-1.42 dB vs the discrete-flux monopole), so the offset is a **source-strength
convention**, not a coarse-grid artifact; a finer grid will not fix it. The run took 1,069 s for
8 ms at 29³ with 3,458 box points. The off-axis mirror test (a source 3 dx clear of both symmetry planes vs a full-domain four-source
run) also fails: quarter-unfolded vs full is 19.1–29.4 dB apart (gate 0.3 dB), and the
post-smoothing source-region density is mean 1.26 / max 1.49 even at that clearance. With the
sharp path unstable, k-Wave's smoothed high-density slab cannot provide a clean quarter mirror
for this source at 1000:1. Evidence §9.4.

**Verdict unchanged: CLOSED for the horn FDTD rough-pass candidacy.** The analysis chain is
exact, the voxelizer is healthy, and the blockers are the source/mirror treatment at the PPWs
that could meet F-4, plus the sensor-I/O wall time.
