# Collaborator handoff candidate - 2026-11-30

**Candidate, not a validated release.** Use only after the candidate's own CI is green and the integrator approves the exact commit. This branch deliberately does not include all live local experiments.

## Pull and launch (Windows, source checkout)

    git fetch origin
    git switch --track origin/task/00-collaborator-handoff-2026-11-30

If that local branch exists, switch only with a clean status and use git pull --ff-only. Do not reset or overwrite local work. Fresh clone:

    git clone --branch task/00-collaborator-handoff-2026-11-30 https://github.com/llevaachingada/Hornfab.git

    py -3.12 -m venv .venv
    .venv\Scripts\python.exe -m pip install -e ".[dev,crosscheck]"
    .venv\Scripts\python.exe -m pip check
    .venv\Scripts\hornlab-search.exe --help
    .venv\Scripts\hornlab-search.exe gui

For an existing environment, skip venv creation and repeat install/check. Open http://127.0.0.1:8765; use --port 8766 if busy. Install bayes, analysis, qd or cad extras only when needed. Use doctor before a solve, not as a prerequisite for viewing. GPU/Julia setup and pins: [TOOLCHAIN](../../TOOLCHAIN.md). No GPU needed for initial GUI launch.

## What this checkpoint includes

- Consolidated committed directional program through local 02999343 (V2, multi-parent infrastructure, ledger and convergence evidence), packaged with the missing registered sculpted R-OSSE throat provider and fixtures. Original nine commits remain on owner's integration branch; candidate incorporates their tree, not their individual unpublished history.
- PR #78 CI/agent tooling content at af910ad5, with docs conflict resolution and synchronized skills.
- Source-checkout beta acoustic field GUI, 45-degree balloon slices, worker/catalog and explicit backfill/capture planning. Actual GPU backfill parity and near-wall convergence remain outstanding; don't enable bulk capture. See [field handoff](../plan/ACOUSTIC_FIELDS_GUI_HANDOFF_2026-11-29.md).
- Checkout-relative system horn asset discovery, respecting HORNLAB_SYSTEM_RUNS_ROOT; portable initial setup. No claim that combined system program is complete.

## Explicit exclusions and data

New V3/V4/V5 geometry and active queues, uncommitted directional metric-BO lifecycle, full FAV-008 roll research, favorites changes, score registry and findings cleanup, PR #75/#77, and separate targeted preflight branch are not promoted by this candidate. Local runs and archive contents are not delivered by Git. The owner must provide a dated manifest and verify the snapshot, including CPU/GPU datasets, solve caches, traces and required mesh files. [November 2 runbook](COLLABORATOR_PULL_RUNBOOK_2026-11-02.md) is historical, not authority for today's archive. Download to staging, verify checksums, never extract unverified archives over existing work. Empty tabs are expected without data. Committed docs/system_data/ is a compact historical export, not the full raw store.

## Validation

Check the exact candidate's CI and checkpoint output. No fresh BEM solve, GPU replay, full data restore or clean dependency installation is claimed. Tests on owner's venv against a separate source checkout do not establish cross-platform runtime or acoustic validity. Report any errors with exact SHA, OS, Python and command output.

Focused clean-source checkpoint (existing pinned Windows interpreter; no copied runs/dataset):

    113 passed, 8 skipped, 1 deselected in 14.53s
    param catalog OK: all three artifacts match a fresh build

The first pass failed because the V2 bank builder read an ignored parent archive before rejecting a study-only variant. Candidate fixes refusal ordering, with no relaxation of the existing test. Raw terminal evidence logs retain original whitespace; non-log staged diff check is clean. Full CI remains a release gate.
