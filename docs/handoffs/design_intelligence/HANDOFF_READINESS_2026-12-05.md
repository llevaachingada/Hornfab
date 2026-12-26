# Local checkout handoff readiness — 2026-12-05

> **Finished, kept as history.** The whole folder is session history. Status checked 2026-12-26: [register](../README.md).

> **Superseded 2026-12-08** by [COLLABORATOR_HANDOFF_2026-12-08.md](../COLLABORATOR_HANDOFF_2026-12-08.md). Kept as background.

This is a handoff of **unfinished local work**, not a release certification. Canonical checkout:
`C:/Users/hunte/Hrns/hornlab-search`; observed branch `hornfab-all-2026-11-18`, HEAD `755f4706`.
Verify Git, live processes and queue state again before acting. Another checkout receives only
committed files; the changes and new evidence described below are not all in HEAD.

## Where to start

Read [the current DI continuation](HANDOFF_03C_RESUME_2026-12-05.md), then the
[specification and status](../../plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md#12-implementation-status-maintained-by-the-parent-integrator).
The earlier [Session 4 handoff](HANDOFF_04_2026-12-05.md) predates the later scoring and research
changes; do not use its v10/v11 status as current. The later continuation reports 718 selected
tests passing; it does not claim a full, native or GPU test pass.

G3 is **not passed**: Improve, Precedents and Plan warm latency exceeded their budgets; P1/P2
matched-control evidence was unavailable. A network query A/B passed its +10% budget while an
in-process measurement did not; the disagreement remains open. Real v11 historical goals were
checked in two cases; v10 was fixture-tested only. The 19-run census does not meet DI6 thresholds;
this is not a fleet-wide conclusion. Retrieval stays advisory after its blind test failed. DI4/5
remain held until G3; GPU pilot work requires its own authorization.

## What must travel with a handoff

- The current DI/research/scoring source and corresponding tests, status and evidence are local
  uncommitted changes. Review their diff and stage by coherent ownership, not with `git add -A`.
- The current README uses six local images in `docs/images/readme/`; those files are untracked and
  must accompany the README if that README is published. `docs/index.html`, neighborhood planning,
  queue YAMLs and examples are separate untracked work and need their respective owners' review.
- The detailed local continuation references `scratch/` and the bounded index under
  `runs/explorer/di/`. Those are local/ignored and do **not** travel in an ordinary clone. Curated
  evidence is under `docs/evidence/design_intelligence_2026-12-02/di3c_finish/`, presently untracked;
  include reviewed evidence explicitly. Provision the archive and matching index separately, or
  rebuild only an authorized scope from the recipient's own data. Do not claim the pinned generation
  exists on another machine without checking it.
- Raw job-list snapshots are present among untracked evidence; review their contents and necessity
  before sharing. Do not assume local paths or job metadata are suitable for publication.
- `runs/`, caches, private datasets, virtual environments and local solver hosts are not ordinary
  Git handoff artifacts. Preserve them on this machine; never clean or overwrite them as part of a
  source handoff. The GUI may start without a private archive, but archive-backed pages need data.

## Verification and publication

Use the project's `.venv` and thread caps in `AGENTS.md`. The prior 718-test result is a selected
offline run, not full-suite certification. Run the relevant checks for the exact staged content;
full offline, native and GPU categories have separate requirements. No existing process or GPU lane
is transferred by a source commit. Before any measurement, follow the current GPU and queue rules.

Fresh targeted verification of the changed DI, research and scoring files plus Explorer passed:
**249 tests, zero failures, errors or skips**, using the five thread caps. The [JUnit record](../../evidence/design_intelligence_2026-12-02/handoff_readiness_tests_2026-12-05.xml)
is local and untracked until explicitly included in a handoff. This is not a full-suite result.

`git diff --check` passed at this handoff audit (apart from Git's line-ending warnings). Existing
production and private GUI processes were observed; do not restart or stop them without confirming
ownership. The README and historical quickstart now state that GPU locking defaults to warning and
that unattended work, measurements and checkpoints require `HORNLAB_GPU_LOCK=refuse`.

The DI runbook requires explicit owner authorization for a commit and forbids a push while its
baseline is red. A push also requires the project continuity and issues updates in the same commit.
Until the source and curated evidence are reviewed and published, a recipient cannot reproduce the
current local work merely by pulling the branch.
