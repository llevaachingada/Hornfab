# Q2 - run provenance sidecar (D-11, Phase 1.5)

Step / decision: 1.5 / D-11 / R-05
Owned files changed:
- `hornlab_search/search/rundir.py` (new `write_run_provenance`, `PROVENANCE_SCHEMA` and helpers)
- `hornlab_search/search/cma.py` (`_prepare`: one call after the first/resume `run.json` write)
- `hornlab_search/cli.py` (verify new-run block: one call)
- `hornlab_search/gui/study_jobs.py` (`prepare_verify_run`: one call)
- `tests/test_run_provenance.py` (new, 13 tests)

Files outside ownership: none. `run.json` keys are unchanged (no new fields; the sidecar only).

## Contract implemented

`<run_dir>/provenance.json`, schema `hornfab-run-provenance-v1`:

```json
{"schema": "hornfab-run-provenance-v1",
 "starts": [{"utc": "...", "event": "start|resume|verify|study-verify",
             "git_head": "...", "git_branch": "...", "dirty": true,
             "porcelain_sha256": "...", "dirty_paths": ["M hornlab_search/..."],
             "dirty_paths_truncated": false,
             "hornlab_search_file": "...\\hornlab_search\\__init__.py",
             "sys_executable": "...\\.venv\\Scripts\\python.exe", "sys_prefix": "...",
             "generators_tree_sha256": "...",
             "family_digest": "...", "family_digest_reason": null,
             "config_sha": "...", "brief_content_hash": "...",
             "brief_content_hash_reason": null}]}
```

- One entry per start **and** per resume (the code can change between resumes).
- `dirty_paths` = tracked modifications under `hornlab_search/`, `tools/`, `examples/`, as
  `"<XY> <path>"`, sorted, capped at 200 with `dirty_paths_truncated`.
- `generators_tree_sha256` = sha256 over sorted `<relative path>\0<file sha256>\n` of
  `hornlab_search/design/generators/**/*.py`; moved by any generator edit.
- `family_digest` = `implementation_digest()` of the registered family that owns the run's generator
  type (`family_registry.grid_families()`), else null + reason.
- `brief_content_hash` = path-free brief identity: it first asks
  `objective.replay.brief_content_hash` (Phase 3.2); before that lands it hashes the resolved brief
  dict with `path` removed. Relative and absolute spellings of one brief give one value.
- Best effort by contract: git missing / not a repository / unwritable run dir -> null + reason,
  no exception, and the run continues.
- `hornlab_search.config.Config.brief` is a plain dict (not a `Brief` object); pinned by a test.

## Demonstration entry (real repo state, read-only call into a scratch dir)

```text
brief_hash 7e983454425c6a86d6209dece39f24faf22bf5f32f36230efa3b84dffdeed205 reason None
head af5c5e02c838646b38ca4016884f7eecde157039 dirty True
  ['M hornlab_search/cli.py', 'M hornlab_search/gui/study_jobs.py',
   'M hornlab_search/search/cma.py', 'M hornlab_search/search/rundir.py']
```

(`scratch/closeout_code_2026-12-10/provenance_demo/`; event `demo`, config
`examples/typologies/cd_pm5const_2026-11-25/iwar_beak_pm5.yaml`. The dirty paths are this uncommitted
Q2 change itself, which is why the campaign was paused for the commit.)

## Tests

```text
.venv\Scripts\python.exe -m pytest tests/test_run_provenance.py -q -p no:cacheprovider
13 passed
```

Covered: clean repo entry + schema + no `run.json`; dirty repo (scoped tracked paths only, porcelain
sha, untracked/out-of-scope excluded); resume appends; git absent (`dirty` null + `git_error`, no
exception); non-zero git exit recorded; generators-tree hash moves with a new file and is null+reason
without the tree; family digest from the real `beak_v1` module; null+reason without a generator;
path-free brief hash (relative vs absolute) and content sensitivity; dict-brief (real `Config`)
shape; three appends keep order; unwritable target returns None.

```text
.venv\Scripts\python.exe tools/agent/test_runner.py --target search
47 failed, 1182 passed, 27 skipped, 39 deselected, 1 warning, 4 errors in 649.12s (0:10:49)
```

The target's 51 non-passes (47 failed + 4 errors) are exactly the count of non-passes the S.3
full-suite JUnit records inside the same 128 files, and every ID visible in the captured tail is in
the S3 failure set (18/18; the tail was truncated by the pipeline). They are the BoTorch/`gpytorch`
capability group of the production lane (D-04), not a regression: the S.3 ID-level comparison
already found 0 new failures, and the Phase 2.3 full-suite rerun is the settled-state gate.

Identity impact: none on stored designs or scores; no generator, objective or metric file touched.
Production default changed: no (`versions.py` diff empty).
