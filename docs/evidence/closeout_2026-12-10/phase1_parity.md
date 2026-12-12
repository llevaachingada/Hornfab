# Phase 1.2-1.3 - native parity rebuild and the allowlist write (D-02, S-02)

Interpreter: `C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe`
Imported checkout: canonical `C:/Users/hunte/Hrns/hornlab-search`
Pre-job block (run at 2026-12-10 19:19 ET):

```text
- lane gpu: lock ...\.gpu.lock free      -> running job: none
- lane cpu: lock ...\.cpu.lane.lock free -> running job: none
full-suite lock: free
```

Command (background, CPU only; 1185 s wall):

```powershell
.venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity *> docs\evidence\closeout_2026-12-10\parity_rebuild.log
```

The redirect is UTF-16 (PowerShell 5.1); decode with `Get-Content -Encoding Unicode`.
Exit: `EXIT=0` (`parity_rebuild.exit.txt`).

## Result (per-digest counts, real bytes)

```json
{
 "344c386ea472cc15c39576939e44bfe7fea8281985fa9a86a27f7e7e47fe9e08": {"n": 14, "identical": 14, "different": 0, "failed": 0, "no_mesh": 0, "ambiguous": 0},
 "3ce85c423949e196a6abf7b5da29360fe7aac8baffed0c4c3d94b4405fb19607": {"n": 871, "identical": 865, "different": 0, "failed": 0, "no_mesh": 6, "ambiguous": 0},
 "d6fb8c3a1154be443ddde791e381e3280ae67cecb7675b757cb5c7dfc1355ea1": {"n": 200, "identical": 200, "different": 0, "failed": 0, "no_mesh": 0, "ambiguous": 0},
 "3c0e0079b926fcf4cebccc890a2bbf6c4fe4780c92a7a1b69b1b68cbd96e03e3": {"n": 63, "identical": 63, "different": 0, "failed": 0, "no_mesh": 0, "ambiguous": 0}
}
```

**Every saved design that has a stored mesh rebuilds byte-identically. `different 0`,
`failed 0`, `ambiguous 0` in every digest group.** The 6 `no_mesh` designs are records without a
saved mesh, not failures.

## 1.3 Allowlist write (tool-written only, after 100 % identity)

Condition met (`d6fb8c…`: 200/200 identical), so:

```powershell
.venv\Scripts\python.exe -B -m tools.geometry.rows_bb_replay_parity --write-allowlist
```

```text
allow-listed 344c386ea472cc15
allow-listed 3ce85c423949e196
allow-listed d6fb8c3a1154be44
```

`git diff -- hornlab_search/design/generators/rows_bb_v1_replay_allowlist.json` (tool-written, never
edited by hand):

```diff
   "344c386e…": { "date": "2026-11-29" -> "2026-12-10", … },
   "3ce85c42…": { "date": "2026-11-29" -> "2026-12-10", "n_identical": 181 -> 865,
                  "n_without_saved_mesh": 0 -> 6, … },
+  "d6fb8c3a1154be443ddde791e381e3280ae67cecb7675b757cb5c7dfc1355ea1": {
+   "checked_against_digest": "3c0e0079b926…", "date": "2026-12-10",
+   "evidence": "docs/evidence/rows_bb_replay_2026-11-29/parity.json",
+   "n_identical": 200, "n_without_saved_mesh": 0, "parity": "all_meshes_identical" }
```

The tool also refreshed its own evidence file `docs/evidence/rows_bb_replay_2026-11-29/parity.json`
(638 KB) — that path is the allowlist's `evidence` field by tool convention, so the pointer is not
stale.

## What this does and does not change

- The `rows_bb_v1` implementation digest is unchanged (`3c0e0079…`, `git diff a0d75877 HEAD --
  hornlab_search/design/generators/grid.py` empty). The allowlist is deliberately outside the digest.
- `d6fb8c…` is now an **accepted replay digest** for stored rows-family designs (it is no longer
  "neither current nor allow-listed"); the ISSUES line from 2026-12-10 is answered by parity, not by
  a hand edit.
- It does **not** qualify the `beak_v1` census cohort: the strict-intake recipe rebuild writes
  today's digest into the rebuilt params, so the recorded-vs-rebuilt hash still differs (1.4,
  `beak_v1_identity_drift`). C admission stays closed.
- Focused test: `pytest tests/test_family_registry_and_directional_throat.py -q` -> 16 passed
  (includes `test_rows_bb_allowlist_entries_are_parity_backed`).
