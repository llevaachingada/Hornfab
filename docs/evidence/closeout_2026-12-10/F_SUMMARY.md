# Phase 6 - data safety (D-09, R-16)

Step: 6.1-6.3 / D-09 / R-16
Read-only: nothing was deleted, moved or uploaded in this pass.

## Finding: the four staging folders are empty

The plan's D-09 names `C:/Users/hunte/Hrns/.hf_stage_hunter*` (the umbrella directory, not the
checkout). At 2026-12-10 19:35 ET every one has **zero files** (checked with `-Force`, hidden files
included):

| folder | files | last write |
|---|---|---|
| `.hf_stage_hunter` | 0 | 2026-12-10 09:23:30 ET |
| `.hf_stage_hunter_20261114` | 0 | 2026-12-10 09:23:42 ET |
| `.hf_stage_hunter_20261128_solve` | 0 | 2026-12-10 09:23:54 ET |
| `.hf_stage_hunter_20261128_text` | 0 | 2026-12-10 09:24:07 ET |

They were already empty (09:23-09:24 ET) when the plan was authored (18:30 ET); this pass did not
delete anything. There are no staging tars in `C:/Users/hunte/Hrns` either.

Manifests (BagIt style, one `sha256  path` line per file) are in `f_manifests/<folder>.sha256`; each
is a zero-line manifest, which is the correct fixity record for an empty folder.

## Backup of record

The public HF dataset `chingadalleva/hornlab-search-data` still holds the lab copy (23 files):

```text
labs/hunter-4060/manifest-000.tar   30,720 B
labs/hunter-4060/text-000.tar       1,877,800,960 B
labs/hunter-4060/solve-000..005.tar 2,176,020,480 B each
labs/hunter-4060/dataset-000..005.tar 2,192,988,160 B each
(+ legacy root-level dataset/solve/text tars)
```

## Restore rehearsal (bounded)

Downloaded `labs/hunter-4060/manifest-000.tar` (30,720 B, sha256
`65e3bd300aaeddb524e1dfc057777850e269af61c0cf6a62dd5ed13af13ed7de`) into
`scratch/closeout_code_2026-12-10/hf_restore/`, extracted its single member and compared:

```text
dataset/MANIFEST.json in the tar : 26,176 B  sha256 9695082762f0065a44d57effbd3cebdd6f5dbf68694927f4d5da560e0bc5df1a
local dataset/MANIFEST.json      : 26,176 B  sha256 9695082762f0065a44d57effbd3cebdd6f5dbf68694927f4d5da560e0bc5df1a
byte-identical: yes
```

A content rehearsal spanning the four folders is **not performable as the plan words it**: the
folders hold nothing to choose from, and every content tar is about 1.9-2.2 GB, far over the
500 MB cap. Downloading one whole content tar would prove the Hub copy but not fixity against a
local original that no longer exists.

## One command to restore the lab copy

```powershell
.venv\Scripts\python.exe tools/hf_sync.py pull --lab hunter-4060 --into dataset_ext/hunter-4060
```

(tool-enforced target shape; it refuses any `--into` inside the local `dataset/`. This is a
multi-GB download; it was not run here.)

## Owner decision needed

The empty-staging premise of D-09 no longer exists. Either (a) accept the public HF dataset as the
backup of record and retire the four empty folders' role, or (b) authorise the full `pull` above as
the restore proof. Nothing in this pass requires a deletion or move.
