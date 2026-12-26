# HornFab: finish Design Intelligence, clean up, push, hand off

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

2026-12-08. Branch `hornfab-all-2026-11-18`, HEAD `6a2d449d`.
For: one orchestrator agent and up to three cheap workers.

When the owner starts an agent with the kickoff prompt in section 8, this plan replaces
`HORNFAB_DI_WEEK_SPRINT_2026-12-07.md` and Wave 0 of `HORNFAB_PRODUCT_COMPLETION_ROADMAP_2026-12-07.md`.
Those files stay as background. `AGENTS.md` and the frozen `docs/plan/01_CONTRACTS.md` still apply,
except where section 2 records an owner decision.

## 1. Goal

A collaborator clones `main`, downloads one data bundle, opens the GUI and can do this:
find a horn, open Improve, compute knob doses, make a plan, preview the changed shape, check it and
save the experiment configs. Nothing launches by itself. Remaining work is listed in one place.

### Where things stand

| Area | State | What this plan does |
|---|---|---|
| DI0-DI3: diagnosis, history, precedents | Built. 674 targeted tests passed Dec 8 | Ship |
| DI4: shape preview | Built. Works on 3 pilot horns | Ship |
| DI5: experiment setup | Check works on fixtures. Save code exists, with no HTTP route or button | Finish (A1, A2) |
| DI authority table (knob doses) | **The blocker.** Saved table is stale, so no real horn gets a knob plan | Replace with live compute (A1) |
| DI6-DI9: machine learning | No data: 0 controlled pairs | Backlog |
| Target profile to saved setup | `patch_brief` built, not connected to Launchpad | Connect (C1) |
| Universal scoring | Pilots done. Full replay needs an owner profile choice | Backlog |
| Horn + woofer | Software in. No admitted winner, no real-driver data | Backlog |
| GitHub `main` | 14 local commits behind this branch. Last full CI run: 16 failed, 6930 passed | Fix and merge (B1, wave 3) |
| Collaborator data | Public Hugging Face dataset has no Explorer snapshot, so Explorer and DI are empty on a clone | Bundle (B2) |

### Why DI kept stalling

1. **Speed gates.** G3 fails on Explorer search p95 (43.5 to 58.9 ms, a 15 ms difference). Later
   sessions also chased a 1 s limit on Improve.
2. **The saved authority table.** It is trusted only if a hash of every Python file in the package
   matches, so any edit, even to the GUI, invalidates it. The current fix adds hashes of installed
   packages, DLLs and `PATH`. That is slow, which feeds problem 1, and a table built here could
   never validate on another computer.

Computing the table live takes 4.3, 15.4 and 41.1 s on the three pilots (measured Dec 8, one thread).
With speed no longer a gate, live compute removes the saved table, its hashes and its refresh step.

## 2. Owner decisions

The kickoff prompt adopts all of these. The owner can strike any line before starting.

| # | Decision |
|---|---|
| O1 | Response time and rendering speed are not release gates. G3 row 11 becomes "recorded, waived by owner". Do no performance work. |
| O2 | Ship DI as a **preview release**. G3 row 6 (human-reviewed control pairs) and row 7 (retrieval recall) become documented limitations. Do not mark them passed. |
| O3 | Knob authority is computed live, on an explicit click. The saved authority table is retired. |
| O4 | CPU mesh dry-runs are allowed for the pilot experiment arms. No BEM solves and no GPU. |
| O5 | A test that needs machine-local files or Windows-exact float bytes may use a `requires_*` gate. It must still run on the owner's PC, with its assertion unchanged. This is a narrow exception to hard rule 7. |
| O6 | Commit, push this branch, open a PR, and merge to `main` when section 6 passes. No force push. |
| O7 | One temporary clone outside the repo is allowed for the fresh-clone test. |

**Not adopted. Ask the owner at that step:** uploading the data bundle (public), closing old PRs,
inviting the collaborator, any GPU solve, restarting the GUI on port 8765.

## 3. Rules that keep this moving

- The orchestrator owns git, `gui/server.py`, `docs/CONTINUITY.md`, `docs/ISSUES.md`,
  `docs/ACTIVE_STATE.md`, `docs/INDEX.md`, `docs/CODE_MAP.md` and `NOTES_FOR_SENIOR.md`. Workers never run
  git mutations.
- Workers edit only the files listed for them. Three writers at most, in the one checkout.
- No new plans, ledgers, hash manifests, timing harnesses or screenshot matrices. The evidence for a
  task is its test command and the result.
- Same error twice: write it in `NOTES_FOR_SENIOR.md`, move the item to the backlog and continue.
  Only A1 and section 6 can block the release.
- Cosmetic GUI defects go to the backlog. Fix a GUI problem only if it breaks the journey in section 1.
- Use `.venv\Scripts\python.exe` and the five thread caps from `AGENTS.md`.

**Models.** Orchestrator: a strong model. A: mid-tier, since it changes real logic. B and C: cheap.
If subagents are unavailable, run A1, B1, C1 in order.

## 4. Work

### Wave 0: orchestrator, alone

1. Confirm no other agent is editing the checkout and both solver lanes are free
   (`tools/night_status.py`). If HEAD or the dirty files differ from this plan, reconcile first.
2. Commit the current DI source and tests as a local checkpoint: `config.py`,
   `design_intelligence/{operators,index_build,authority_runtime}.py`, `tests/test_di_*.py`.
   A1 then removes what it does not need, and nothing is lost.
3. Merge `origin/main` into the branch. Expect conflicts in `CONTINUITY.md` and `ISSUES.md` (keep both
   sides), and in `README.md` once the local copy is committed (keep the local copy: it is main's text
   plus three corrections). `docs/index.html` and `docs/images/readme/` are untracked but identical to
   main, apart from line endings. Move them aside before merging.

### Wave 1: three workers in parallel

**A1. Live knob authority** (blocks release)
Files: `hornlab_search/design_intelligence/*.py`, `gui/static/explorer_di.js`, `tests/test_di_*.py`,
`tests/explorer_improve.mjs`.

- Add `POST /api/explorer/di/authority` with `{gen, key}`. It resolves the host, keeps the seed-gate and
  `record_ok` refusals (including `cad_body`), runs `compute_authority` and stores the table in memory.
- Key the memory cache on root, generation, horn key and the host's `_config_inputs` hashes. Keep the
  config-input tracking already in `config.py` and `_host`.
- Allow one compute at a time per horn. A second click waits for the first.
- `catalog_for` reads only this in-memory table. GET routes never compute. With no table, the operator
  reports `not_computed` and the GUI shows a "Compute knob doses (up to about a minute)" button.
- Put the authority table digest, without `timings_s`, in the plan's provenance.
- Remove `authority_runtime.py`, `authority_identity`, `indexed_authority`, the authority section of
  `index_build.py`, and the tests that only cover them. Name the removed tests in the report. Existing
  indexes that still contain authority data must keep loading.
- After a code edit the GUI server needs a restart, as it does today. Say so in the docs.

Done when:
- Tables for the three pilots match the semantic digests in
  `docs/evidence/design_intelligence_2026-12-02/dec11_sprint/s01_isolation_probe_dec08.log` (8, 18 and 9
  knobs), and the CAD pilot still refuses.
- Tests cover: GET never computes, a config edit drops the table, a double click computes once, and a
  plan without a table gets a typed refusal.
- `tests/test_di_*.py`, `tests/test_di5_experiment_setup.py` and `node --test tests/explorer_improve.mjs` pass.

**B1. Make CI green**
Files: the failing tests below, `tests/conftest.py`, `.gitattributes`, `.github/workflows/ci.yml`,
`tools/data/system_cases.py`. For product code outside this list, send the orchestrator the hunk.

Start with draft PR 78 (`origin/claude/hungry-sinoussi-4bc609`). It already edits several of these files.
Port only the relevant hunks, because the branch conflicts. Source run: GitHub Actions `47012788098`.

| Failures | Cause | Fix |
|---|---|---|
| `test_research_blind_harness`, `test_research_blind_fixture_lock` (2) | Pinned hash is of CRLF bytes; git stores LF | Mark the frozen fixtures `-text` and commit their original bytes. Do not change the pins |
| `test_tools_data_system_cases` (1) | Windows path parsed on Linux | Fix the parser (PR 78 touches it) |
| `system/test_reference_cli`, `system/test_gui_hw_study` (2) | Regex mismatch, probably path separators; confirm | Fix the cause |
| `system/test_assemble` (1) | Needs a Boundary Lab file on the owner's PC | PR 78, or gate under O5 |
| `test_directional_multiparent` (3), `test_directional_throat_v2` (2), `test_sculpted_rosse_generator` (3) | One missing mesh; the rest differ from saved geometry on Linux, probably float bytes; confirm | Gate under O5 only after confirming the cause. No wider tolerance |
| `test_study_production` (1) | Measured pin missing from the cohort | PR 78 |
| `test_gui_hw_lifecycle` (1) | The page never shows "Design a two-way" | Find out whether the page or the stub is wrong, then fix it |

Done when: all 16 pass on the owner's PC, and each gated test is listed with its reason. The PR run in
wave 3 is the real check.

**C1. Connect target profiles to Launchpad**
Files: `explorer/launchpad.py`, `explorer/target_profile.py`, `gui/static/explorer.js`, and their tests.

- Pass an optional `brief_override` through the existing draft and save path, using `patch_brief` and
  `brief_diff`. Show the diff before saving.
- Write the patched brief only into the draft's own copy. Keep the seed gate and size policy.
- Unsupported mappings, such as load deficit, stay unsupported and say so.
- Send the orchestrator any `server.py` hunk.

Done when: tests cover the saved diff, an unsupported mapping and an unchanged draft with no override,
and the existing Launchpad tests pass. If it is not done when A2 finishes, move it to the backlog.

### Wave 2: after A1 is integrated

**A2. Save an experiment**
Files: A1's files plus `explorer/experiment_setup.py` and its tests. Contract: section 2 of
`docs/plan/design_intelligence_2026-12-02/06_DI4_DI5_AND_LATER.md`.

- Add `POST /api/explorer/di/experiment-save`, calling the existing `save_experiment` with the approval
  digest shown in the GUI, and a Save button with a confirm.
- Admit an arm as `changed_child_run` only when its seed hash matches the preview, it has no
  upstream-change warning, and its CPU mesh dry-run passes. First prove that a zero-dose child
  reproduces the parent mesh.
- FAV001's lip change carries the upstream warning, so it stays preview-only. That is correct behaviour.

Done when: one OSSE pilot experiment saves, `hornlab-search run --config <arm> --dry-run` passes for each
arm, lineage shows the set and the jobs list is unchanged.
If mesh parity fails twice, ship preview-only and put Save in the backlog.

**B2. Data bundle**
Files: new `tools/data/explorer_bundle.py`, its test, and a new guide `docs/guides/EXPLORER_DATA_BUNDLE.md`.

- Pack the files below with a sha256 list, about 75 MB in total. Include the `current` pointer if the
  loader needs one:
  - the Explorer snapshot `20261202T041828Z-9eea76d0b9` (`.json.gz` and `.curves.npz`)
  - `runs/explorer/di/<generation>/`
  - the three pilot runs and the CAD pilot run
- Scan the contents for secrets and personal data.
- The guide gives download and unpack commands, and says that horns outside the four runs show archive
  data but have no local run files.

Done when: the bundle unpacks and loads in the temporary clone. **Stop there. The owner approves the
upload and where it goes.**

**C2. Docs cleanup** (after C1)
Files: `docs/handoffs/COLLABORATOR_HANDOFF_2026-12-08.md` (new), `docs/NEXT_DEV_PRIORITIES.md`, and
one-line "superseded" notes at the top of the old DI handoffs and `COLLABORATOR_HANDOFF_2026-12-03.md`.

- Handoff, two pages at most: what works, install, get the data, the DI walkthrough, known limits, and
  which document to read next.
- Put the backlog (section 7) at the top of `NEXT_DEV_PRIORITIES.md`.

## 5. Wave 3: orchestrator integrates and publishes

1. **Journey test** on a private port, not 8765. Run the full path on both OSSE pilots, the path up to
   preview on FAV001, and the refusal on the CAD pilot. One screenshot each, kept local.
2. **One full offline suite** with the `AGENTS.md` command. Compare against the known baseline: 5
   failures from missing `ribs` in the bayes venv. The main venv has no BO extras, so those tests fail there.
3. **Clean the tree:**

   | Files | Action |
   |---|---|
   | Source, tests, README, guides, the three untracked `docs/handoffs/*.md`, this plan | Commit |
   | Evidence `.md` files, and text or zip files under 100 KB that a tracked doc links to | Commit |
   | Other DI screenshots, logs and probe scripts (most of 17 MB) | Keep local, list in `.git/info/exclude` |
   | `examples/typologies/home_qd_2026-12-02/` | Commit, still marked HELD |
   | Four `docs/queue/*.yaml` from before the size policy | Keep local, list in `.git/info/exclude` |

4. **Scan staged files for secrets.** The repo is public. The Dec 8 pattern scan of changed and untracked
   files found none.
5. Update `CONTINUITY.md`, `ISSUES.md`, `ACTIVE_STATE.md`, `INDEX.md` and `CODE_MAP.md`. Record O1-O7 as
   dated owner decisions, and set the G3 result to "preview release, rows 6, 7 and 11 as decided". Local
   commit `6a2d449d` did not touch the two logs, so this commit must go up in the same push.
6. Push, open the PR, fix CI, merge when section 6 passes.
7. **Fresh-clone test:** clone `main`, install from the handoff doc, unpack the bundle, open Explorer and
   compute knob doses on one pilot. Delete the clone afterwards.

## 6. Release checklist

- [ ] Both OSSE pilots complete the journey through Check, and through Save if A2 shipped
- [ ] FAV001 previews, the CAD pilot refuses clearly, and nothing launched
- [ ] Full offline suite shows no failure outside the known baseline
- [ ] PR CI is green. If a listed test resists two attempts, ask the owner before merging red
- [ ] No secrets, no bulk evidence, clean `git status`
- [ ] Merged to `main`, and the fresh-clone test passes
- [ ] Handoff doc and backlog are on `main`

Final report, one page: what shipped, what moved to the backlog, test and CI results, and the owner
actions still open.

## 7. Backlog for the collaborator

1. **DI evidence:** review the six candidate control pairs
   (`docs/evidence/design_intelligence_2026-12-02/control_review/WP3_REVIEW_PACKET_2026-12-05.md`).
2. **DI7 pilot, then DI6 models:** needs GPU approval. Zero controlled pairs exist today.
3. **Universal scoring:** choose the comparison profile, then run the bounded replay
   (`docs/handoffs/universal_scoring_2026-12-02/`).
4. **Horn shortlist** of 12-20 candidates, then the matched benchmark (roadmap Wave 2).
5. **Horn + woofer:** one measured 1-inch driver transfer, and the L1 1250-1600 Hz mesh check
   (`docs/handoffs/HORN_WOOFER_REMAINING_2026-12-02.md`).
6. **Prototype and measurement** (roadmap Wave 3).
7. **Old draft PRs 75, 77, 78 and 79:** all conflict with `main`. 75 and 77 hold unique work. Review
   before closing.
8. **GUI polish and speed:** plan result lost on resize or theme change, and the Explorer search tail.

## 8. Kickoff prompt

```text
You are the orchestrator for HornFab in C:/Users/hunte/Hrns/hornlab-search.
Read AGENTS.md, then docs/handoffs/HORNFAB_FINISH_AND_HANDOFF_PLAN_2026-12-08.md in full. Execute that plan.
I adopt owner decisions O1-O7 in section 2, including push and merge to main once section 6 passes.
Speed and rendering are not gates. Do not write another plan.
Run wave 0 yourself. Then use up to three subagents for A1, B1 and C1: a mid-tier model for A, cheap
models for B and C. Give each worker its task text, its file list and section 3. Review each diff and
rerun its tests before you integrate it.
Ask me only for the items under "Not adopted" and the red-CI case in section 6. Keep working on
everything else while you wait. Finish with the one-page report from section 6.
```
