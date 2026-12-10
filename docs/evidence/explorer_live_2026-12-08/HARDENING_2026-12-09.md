# Explorer live-index hardening — 2026-12-09

Adds the four tests the 2026-12-09 orchestrator handoff names under "Explorer hardening", and
reconciles one CI-only failure the 174-test Explorer subset did not cover. No acoustic, scoring or
geometry behavior changed. No GPU work and no full-archive sweep: a night queue held the GPU lock
and imported the canonical checkout's code throughout.

## What changed

| Path | Change |
|---|---|
| `explorer/live.py` | `LiveView` publishes `(snapshot, revision)` as one attribute; a reader can no longer pair a new snapshot with an old revision. `status()` now reports the recorded `sealed_revision` beside `sealed_generation`. |
| `gui/server.py` | `/api/explorer/live` catches `sqlite3.Error` / `LiveIndexError` and returns `{available: false, reason: "live index unreadable: ..."}` instead of a 500. The startup warm-up starts the live index/view **before** loading the published generation, so a checkout with live rows but no sealed snapshot still has a live view. |
| `tests/test_explorer_live.py` | Five hardening tests: HTTP route (ready / deferred / index-less / crashed DB), LiveView single-flight and whole publish, `seal()` → published reader → DI companion index, logic-bump deep re-read, and schema column migration on a populated DB. |
| `tests/test_targets.py` | `examples/explorer_goals.yaml` is excluded from the "every examples YAML is a brief" parametrization, beside the existing `protected_lanes.yaml` / `score_identities.yaml` exclusions. It is a goals list (`hornfab-explorer-goals-v1`) whose entries point at briefs; it has no `target` block. |

## Commands and real output

Interpreter and worktree:

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-explorer"
$venv = "C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe"
cd C:\Users\hunte\Hrns\hornfab-explorer
```

The new file on its own (the Python run that the HTTP tests exercise; real loopback server, synthetic
`runs/` tree, no solver):

```text
$ pytest tests/test_explorer_live.py -v -p no:cacheprovider
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\hunte\Hrns\hornfab-explorer
configfile: pyproject.toml
plugins: anyio-4.16.0, platformdirs-4.13.5, timeout-2.4.0, xdist-3.8.0
timeout: 900.0s
timeout method: thread
timeout func_only: False
collected 15 items

tests\test_explorer_live.py ...............                              [100%]

============================= 15 passed in 2.66s ==============================
```

The handoff's verification set (174 tests before this change; 5 added):

```text
$ pytest tests/test_explorer.py tests/test_explorer_home_goal.py tests/test_explorer_live.py `
    tests/test_explorer_live_strip.py tests/test_explorer_improve_gui.py tests/test_config.py `
    -o addopts="-ra" -q -n 3 --dist loadscope -p no:cacheprovider
........................................................................ [ 40%]
........................................................................ [ 80%]
...................................                                      [100%]
179 passed in 16.25s
```

Node harnesses, unchanged:

```text
$ node tests/explorer_visuals.mjs
explorer_visuals: paintHorn OK (420x263, 46516 px, 143 grey levels)
$ node tests/explorer_live_strip.mjs
explorer live strip ok
explorer live accounting ok
$ node tests/explorer_improve.mjs
explorer improve GUI ok — 57 render calls, 17 render functions, 0 fetches
```

## The CI-only failure this pass reconciled

CI on `2b138f9a` failed `tests/test_targets.py::test_from_dict_round_trips_example_targets[explorer_goals.yaml]`
with `KeyError: 'target'`: the WP3 goals file landed on the branch without the brief-exclusion line.
Reproduced locally, then excluded with the reason above:

```text
$ pytest tests/test_targets.py -q -p no:cacheprovider
...F..............
_______________ test_from_dict_round_trips_example_targets[explorer_goals.yaml] _______________
>       block = yaml.safe_load(path.read_text(encoding="utf-8"))["target"]
E       KeyError: 'target'
tests\test_targets.py:101: KeyError
FAILED tests/test_targets.py::test_from_dict_round_trips_example_targets[explorer_goals.yaml]
```

After the exclusion the file passes:

```text
$ pytest tests/test_targets.py -o addopts="-ra" -q -p no:cacheprovider
.................................................                        [100%]
49 passed in 0.32s
```

## Full offline suite (local, pre-push)

```text
$ pytest -m "not slow and not gpu and not crosscheck and not native" `
    -o addopts="-ra" -q -n 6 --dist loadscope -p no:cacheprovider
58 failed, 7247 passed, 91 skipped, 3 warnings, 4 errors in 490.84s (0:08:10)
```

The 58 failures and 4 errors are the known environment-only BoTorch set: this venv has no
`gpytorch` (`ModuleNotFoundError: No module named 'gpytorch'`), so the optional metric-engine tests
report `capability_missing`. CI installs the pinned `bayes` extras and ran the previous head with
exactly one failure (the goals-file test above), which confirms the diagnosis. No failure is in a
file this pass touched. Nothing was installed to change that result; re-run in a venv with the
pinned `bayes` extras before a merge.

## What each test pins

- **HTTP route** — `/api/explorer/live` over a real loopback `ThreadingHTTPServer`: a ready view
  reports `view_revision == revision`; a deferred view reports `view_revision: null` while the
  database truth is still served, and an unpinned query with no view and no published generation is
  a 404, not an empty live list; a missing DB says `no live index yet`; a file that exists but is not
  SQLite says `live index unreadable: ...` with `available: false`.
- **LiveView** — eight concurrent `refresh()` calls with the materialisation blocked: one snapshot
  call, one `True`, seven immediate `False`, and `current() == (None, None)` until the whole pair is
  published. After release `snap.generation == f"live-{rev}"`.
- **Seal round trip** — `seal()` through `build.build`, `query.load_snapshot` opens the sealed
  generation, `design_intelligence.index_build.build` writes the companion index for it, and a
  read-only live index reports the sealed generation and revision.
- **Logic bump** — changing `LIVE_LOGIC` on a populated DB makes the next routine sweep re-read
  every row (`changed == 2`) while the content digest keeps the same revision; row content is
  byte-identical before and after.
- **Schema migration** — dropping `occurrences.sig_deep` and `tiers.designs_mtime_ns` from a
  populated DB and reopening adds both columns back; the next full sweep keeps scorable rows and
  byte-identical content.

## Not verified

- No run on the real 65,955-folder archive: the night queue owned the GPU and the canonical
  checkout. The plan's perf budget (routine sweep < 20 s, active < 5 s) is therefore not re-measured
  here; the 2026-12-09 WP2 numbers (12.5 s routine, 2.9 s active, first fill 381 s) stand unrefuted
  but are not repeated in this pass.
- No `native`, GPU or crosscheck category was run. No acoustic interpretation, no score claim, and
  no per-goal J: WP3 remains unstarted (the handoff requires the owner's go-ahead for the first full
  scoring run).
- The HTTP tests use the synthetic `runs/` fixture; they prove route/error behavior, not a live
  archive's latency.
