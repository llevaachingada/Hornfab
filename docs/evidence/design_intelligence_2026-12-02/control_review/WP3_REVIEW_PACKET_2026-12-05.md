# HF16K WP3 controlled-pair review packet

Status: **review needed; no P1 admission**. Read-only inspection, 2026-12-05. This packet is not a human review, a certification of acoustic causality, or an instruction to run anything. The six candidates below are paired with the named control by the existing experiment artifact, but the present P1 adapter deliberately refuses all six pending a verified matched-control review contract (`hornlab_search/design_intelligence/precedents.py`, `_p1_entries`). Do not promote them by editing a count or inferring missing checks.

## Source and identities

Pinned Explorer generation `20261202T041828Z-9eea76d0b9`. Source `docs/evidence/hf16k_wp3_v4_2026-12-01/compare.json`, SHA256 `95d244edc0845b1ca9f21d0aa6c8dc7ad73155c96d37f6332ff78d8173386d33`. Its `runs.ctl` explicitly names the control run; each arm has 25 measured rows. The source README records the prespecified roles and compares each arm to that control. Each row below resolved uniquely in the pinned snapshot to `runs/<run>/designs/<design>`.

| Role | Run | Design | config.yaml SHA256 | run.json SHA256 |
|---|---|---|---|---|
| control | 20261202T015015Z-screen-5edd2c | f739cb277093 | 4bff48056f590d08219efbd2cadac66a8b993342dfac93cc72fbb116065a7e28 | e1380d0c8b05ddec581e519988915c70900f3173837199153f3f66df73e7824f |
| pos_early | 20261202T015334Z-screen-5ed425 | a6e645ef0c0b | 33f27a6fd5bd4cc318e730915ddb7c69911adca22f361cf6dcc5b790b2039d01 | 5110610f8f9ab18a628fcd2572b96386968407ec8c0daa4372b368ddbf237f4a |
| v2 | 20261202T015710Z-screen-653dc3 | c9de66591ad8 | 8146c114f3094f97fe8c8beb4b64d7deff9341a02e7746a65f92c35ffb5e526f | 7801c36fde409247bde308f5dd0378b5be7d5cbb6888acf8b9de665052fb3ab1 |
| v4 | 20261202T020048Z-screen-a79f2e | 63d871326be6 | e244e3b3ea8a464dfa59fac828ce71d4990d892be4c0740b1f91accb03e02895 | 2a62572dd09fa4ba14f68cd87b6650058626df1f24b1682ce098842fa4f836fa |
| v6 | 20261202T020405Z-screen-6c17ca | 28751f8797e2 | dfe8091feb581a874484fe9372b1df2533014457a283a5de732f8847a17f62fa | c83dcb206e6c3a77323988ec549e364aef9bc9cb906c4ee136c149abfe87d293 |
| v4_cv50 | 20261202T020725Z-screen-e7f3ec | 4cf7e5ef7cde | 228dfaef3d44276df9bfbc6a607d9640e84129c694e23c20384646b6b69b7f3a | ce494cd4b48bb38afac7db76584494f698271ed404c1273a801e4bcd3ea981a0 |
| v4_cv100 | 20261202T021042Z-screen-06a76f | a5b28b96004b | d19d1a695368f4ee570b592e10311bc1208adeb4f6c6d1ffc25585dfd673e16b | f0a90071da72c53270a75f01e48429473322b4ed5b5619b8d7343bd6047652fa |

## Evidence actually checked

- Parsed `brief`, `mesh`, `solve`, and `target` blocks in all six configs compare equal to the control. Each archived `run.json` says finished; backend and mode match; the recorded BEAT, bempp, mesher and plotting library SHAs match. The README records 36 mm round piston, automatic source cap, quarter symmetry, EPW 8 and 1.5 rear factor. Explicit mounting equivalence is not independently established by this audit.
- Compare-row frequency sequences are identical. SHA256 of the compact JSON representation of each 25-element `f` sequence is `72b42e82596171a0680157da36db1ea95db895d488b20bc39c3b1cbb20766048`. This establishes equality of the reported sequences, not independent response identity or convergence.
- Search package SHAs recorded by the seven runs are not equal: control `82fd3249e5b018837201442ead23b2712a0eb69d`; pos_early `2c6189d94d16e60745e4a3a230d6a6f5ac47cc0c`; v2 `4adc0af1a9289ef505c56cf39481a85a9ab70e0a`; v4/v6/v4_cv50 `fd2b21e882e0c38a9fdbac9ea690abf3d8212e24`; v4_cv100 `95c7f5ecbc46dc99e28e1e8f67f52837de496c03`. Between control and v2, named commit trees differ within `hornlab_search` only in GUI assembly files; the same holds through the v4/v6/v4_cv50 commit. The v4_cv100 commit tree also differs in multiple search and geometry generator modules, including the directional parent v4 path. Commit IDs alone do not prove the state of uncommitted code at solve time.
- The README describes registration and reports direction-specific results, including examples moving away from the target. Those statements and `compare.json` are candidate evidence, not a reviewed per-pair compatibility record. No formal human review signoff was identified in the named WP3 evidence directory.

## Reviewer decision required, per pair

1. Verify the exact control and arm identities and response artifacts against the table and pinned generation; record artifact digests and the reviewer's identity/date.
2. Verify source geometry and motion, mounting, mesh policy, grid, brief and solver identity from the underlying run/mesh artifacts, with explicit evidence for each match. Investigate the recorded search-code differences and any dirty-worktree uncertainty, especially v4_cv100. Mark unknowns unknown; do not infer equivalence from shared labels.
3. Review the actual intervention, arm role, applicable measured metric/band, direction and any adverse or contrary result. Keep screen-fidelity and convergence limitations visible.
4. Record an explicit accept/reject/insufficient-evidence decision for each pair in a reviewed evidence contract. Only then consider an adapter that verifies and consumes that contract with tests; the existing code intentionally admits none. A review alone does not change the current index or census.

## Bounded real-v10 lookup

In the pinned snapshot, all 65,405 observations were inspected for `ledger.native.objective_version`: 10,834 say 11 and 54,571 have no value; none say 10. This is metadata coverage, not proof that no v10 run exists. As an additional bounded check, inspect the first 100 distinct run paths in reverse lexicographic order among observations lacking that field, from `runs/study-f269f257b24e00f2/verify` through `runs/20261201T225922Z-screen-e0e6a1`, reading only each run's `run.json`: 36 said 7, 31 said 11, 3 said 4, and 30 had null/missing objective version; none said 10. No candidate config was selected for v10 validation. The remaining unknown runs were not checked, so the result is not a fleet-wide absence claim.
