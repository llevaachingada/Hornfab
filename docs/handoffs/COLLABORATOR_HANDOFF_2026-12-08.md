# Collaborator handoff, 2026-12-08

Start here. This replaces `COLLABORATOR_HANDOFF_2026-12-03.md` and the older Design Intelligence (DI) handoffs.

Current work and plans: [orchestrator handoff](ORCHESTRATOR_HANDOFF_2026-12-08.md). What a good horn is: [home two-way goal](../evidence/home_goal_2026-12-08/README.md).

## What works

- **Search, solve, verify and the GUI**, as described in the [README](../../README.md).
- **Horn Explorer:** search the archive, compare horns, and draft a follow-up search from any horn with local files.
- **Target profiles:** in a horn's Refine, Explore or Bayesian setup, open *advanced* and choose a
  `hornlab-woofer-target-v1` JSON file. The page shows every changed brief field before you save.
- **Quick two-way:** pair any solved horn with a library woofer and a box, and see beam match, crossover and bass.
- **DI, preview release:** diagnose a horn, see earlier experiments, plan a one-knob change, preview the shape,
  and save the experiment configs.

## Set up

```powershell
git clone https://github.com/llevaachingada/Hornfab.git
```

Install as the README describes. Then load the [Explorer data bundle](../guides/EXPLORER_DATA_BUNDLE.md);
without it, Explorer and DI are empty. Mesh checks need the pinned HornLab packages, and solves also need an
NVIDIA GPU and Julia ([TOOLCHAIN.md](../../TOOLCHAIN.md)).

`AGENTS.md` names the owner's folder, `C:/Users/hunte/Hrns/hornlab-search`, as the one working copy. On your
computer, read that as your own clone.

## DI walkthrough

1. Open Explorer, find horn `e85cdd7c61f6` and open **Improve**.
2. Click **Compute knob doses**. This takes 7 to 51 seconds on the three pilots (CPU only). The result lives in
   the server's memory, so a GUI restart asks again.
3. Pick a suggested knob and make the plan.
4. Click **Check experiment configurations**, then **Save experiment configurations**. Saving meshes every arm on
   the CPU and writes the files to `examples/explorer/`. Nothing is launched.
5. To run an arm, start it yourself from the Launch page, one GPU job at a time.

The other pilots are `68001408e339` and `4140768780f0`. Horn `50fef832c23a` is a CAD body, and DI refuses it by design.

After editing Python code, restart the GUI.

Ready to try everything? Follow the [user testing guide](../guides/USER_TESTING_2026-12-08.md).

## Known limits of DI

- **Suggested steps are too small.** In the first controlled tests 0 of 10 were measurable; at up to 4x the step 5 of 10 were
  ([results](../evidence/di7b_larger_steps_2026-12-08/README.md)). Three horns, not yet reviewed.
- **Literature lookup is advisory.** It missed its accuracy target in the blind test (recall 0.17 against 0.80).
- **No noise-floor arm.** The optional remesh arm cannot be saved, so a plan's noise floor is unknown.
- Gate G3 was not passed. The owner released DI as a preview on 2026-12-08, with rows 6 and 7 (reviewed pairs,
  retrieval recall) open and row 11 (speed) waived.

## Tests

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
```

```powershell
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider
```

Install the `[bayes]`, `[qd]` and `[analysis]` extras as well, or the optimiser tests fail. Latest results are at
the top of [CONTINUITY.md](../CONTINUITY.md).

## Check the math

Start with the [optimizer and applied-math audit](../evidence/math_audit_2026-12-08/README.md). Each answer has a command.

## What to do next

The ordered backlog is at the top of [NEXT_DEV_PRIORITIES.md](../NEXT_DEV_PRIORITIES.md). Before acoustic or
geometry decisions, read `AGENTS.md` and [docs/knowledge/README.md](../knowledge/README.md).
