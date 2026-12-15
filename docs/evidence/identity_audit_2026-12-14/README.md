# Installed-identity audit and repair — 2026-12-14

Two independent audits of the installed-system working tree (HEAD `f0e4ab1c` plus the uncommitted
installed slice) and the repair that followed. Read this before trusting any installed cache or
session claim from before this date.

## 1. External audit (verbatim)

[`EXTERNAL_AUDIT_REPORT_2026-12-14.txt`](EXTERNAL_AUDIT_REPORT_2026-12-14.txt) — sha256
`2ddbae95646a7ca438652a2fa0618fc07c6dd8032894db0989beb3b974b59488`. It was written by an
independent reviewer against these exact bytes:

```
speaker_fitness.py            A58CEE49
installed_session.py          F9C26FA5
support_gate.py               5F0E6EAB
alignment_study.py            98427DE6
speaker_solve.py              5CD4DF47
config.py                     6F84599D
types.py                      B51BA35D
test_rev6_speaker_fitness.py  E2C04815
```

Its two must-fix findings:

1. **Grid integrity.** `_solve_and_store` published whatever frequency vector the solver returned
   under the requested physical identity; `_cache_is_current` never read the stored vector. A
   51-point reference field could be served as a 28-point search identity. The guard had been
   *removed* to make two incompatible fixtures pass.
2. **Reverse legacy-v2 collision.** `_legacy_reuse_justified` could only show that the *request* was
   the legacy configuration, not that the stored v2 field was produced by it, so an alternate-exit
   result could answer an 18 mm / 2 deg request.

## 2. Independent in-session audit (second reviewer)

A second read-only audit on the same slice confirmed V1–V4 and V6 (identity bindings, separation,
zero-solve reuse, named grids and comparability, no physical-delay export) and found the same two
failures plus four API-level risks:

| id | finding | disposition |
|---|---|---|
| R1 | the legacy pose fixture wrote unreadable `fields.npz` bytes, so a stale test was red | fixture rewritten to a real npz (co-writer) |
| R2 | a verified field without a derived score was re-solved and rewritten by the search path | fixed: `field_hit` reuse + a `_solve_and_store` never-overwrite guard |
| R3 | `fields_case_record` ignored its own `pose_offset_mm` argument | fixed: an inconsistent pair refuses |
| R4 | `angle_count` / `balloon_points` entered the identity but were never compared to the arrays | fixed at write and read boundaries |
| R5 | `solver_meta` / `drive` are declarations outside the identity | documented limitation, not bound (numerically inert today) |
| R6 | the v1 support gate could never emit PASS | fixed by `installed_support_gate_v2` (D-ENG-06) |
| R7 | `_cache_is_current` serves a self-consistent record when no expectation is supplied | API contract, no production caller; documented |

## 3. Repair (this commit)

- `speaker_fitness`: `_grid_problem` / `_check_grid_vector` / `_check_field_arrays`; pre-write
  validation in `_solve_and_store` (vector, ordering, finiteness, pressure/balloon dimensions,
  declared angle and balloon counts); read-boundary vector/shape verification in
  `_cache_is_current`; exact frequency-count comparison in `_case_matches_physical` (the 51/34
  legacy exemption removed); a verified field is reused as `field_hit` / `verified_field_reuse`
  with zero solver calls; `_solve_and_store` refuses to overwrite a verified field; pre-manifest v2
  records are never served automatically, and the refusal is recorded (`speaker_legacy_v2_refused`).
- `support_gate`: `installed_support_gate_v2` (D-ENG-06), v1 addressable, FAIL always preserved.
- `installed_session`: lifecycle regressions (`tests/system/test_installed_session_lifecycle.py`)
  for build/solve/reuse/tamper/retry/readers; pose-argument and sampling checks in
  `fields_case_record`.
- Exposure inventory: [`../identity_exposure_2026-12-14/README.md`](../identity_exposure_2026-12-14/README.md)
  — no stored installed field is affected; minimal recomputation list empty.

## 4. Current receipts (canonical checkout, production `.venv`, reduced-capability lane)

```
tests/test_rev6_speaker_fitness.py tests/system/test_installed_session.py
tests/system/test_installed_session_lifecycle.py tests/system/test_support_gate.py
tests/system/test_alignment_study.py                        exit 0, 138 passed
tests/test_driver_exit_cache_identity.py tests/test_home_fitness_12k7.py
tests/test_rev6_speaker_solve.py tests/system/test_freestanding_e2e.py
tests/system/test_stage_packet_verification.py tests/test_rev6_installed_nested_run.py
tests/components                                            exit 0, 115 passed
```

These are focused receipts for the changed paths and their neighbours, not a capability-matrix
release.
