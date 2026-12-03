# Minimal `runs/` fixture bundle (offline tests)

`runs/` and `system_runs/` are git-ignored, so a fresh clone cannot run the 49
checkout-dependent tests. This directory carries the exact 100 files (21.77 MiB)
they open, hash-locked in `MANIFEST.tsv` (SHA-256, bytes, repo-relative path).

The root `conftest.py` copies each file to its expected repo-relative location
**only when absent**; an existing real run is never overwritten. Two warm-start
run directories are created empty because config validation only checks that
they exist.

Verified 2026-12-02: with only these files present, the 49 failing CI ids pass
(`49/49`, no FAILED/ERROR). No assertion, tolerance or skip was changed.

Regeneration: copy the listed files from a checkout that has the recorded runs.
Do not replace a hash-locked fixture without updating `MANIFEST.tsv` and
re-running the 49 ids.
