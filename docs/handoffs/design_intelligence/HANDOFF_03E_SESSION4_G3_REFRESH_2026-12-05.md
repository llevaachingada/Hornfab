# Session 4 G3 continuation · December 5, 2026

**G3 remains open. DI4 and DI5 remain gated.** The owner authorized one refresh of the original 19 runs and four authority keys and a bounded
archive audit. The research optimization is integrated locally on `hornfab-all-2026-11-18`, HEAD
`755f4706d48c6a25d686e31754eeb8bf6f8f0352`. [Prior checkpoint](HANDOFF_03D_SESSION4_G3_2026-12-05.md).

## Integration and authority refresh

The literature service caches successful small YAML parses by their exact input text and copies
parsed values before handing them to callers. Files are still read and verified at the time of
use. Corpus expansion enumerates paths once per pinned request connection. Explicit index reads
and live fallback keep their own enumeration. Regression tests cover same-size/same-mtime changes,
mutation isolation, corrupt and deleted input, added and deleted paths, and explicit-index isolation.

```text
379 passed in 43.28s
166 passed in 58.55s
archive artifacts 104
changed []
```

The first selection covered DI, Explorer, research provenance and scoring views. The second covered
the broader literature, research snapshot, routing, retrieval and GUI research surface. Both used
the pinned venv, all five thread caps at 1 and the existing offline marker filter. The full suite
retains its red baseline status. Logs and JUnit records are under
`scratch/di_g3_session4_integrated_2026-12-05/`.

The authorized standard builder completed in 110.261 s with the original generation, run scope and
authority key order. Three admitted entries match the exact current authority identity. The fourth
kept its identical `cad_body` refusal. All 104 inventoried pilot and snapshot files retained the
same hash, size and mtime. The new manifest digest is
`486f7f1b34e0e7f028645240fa599363cbc47d12405144f7825da378d4b6bcf6` and the verified authority digest is
`9a3edf59f0965d77303cd98a0f721861387fc4b9db3c3a0d740c3bbebf485160`.
[Authority verification](../../evidence/design_intelligence_2026-12-02/g3_session4_integrated/authority_verification.json).

## Integrated performance and parity

| Route | Warm p95 (ms) | Budget (ms) |
|---|---:|---:|
| History | 168.082 | 500 |
| Improve | **1772.557** | 1000 |
| Precedents | **1892.371** | 1500 |
| Plan | 1836.967 | 2000 |

All 92 loopback HTTP calls returned 200. Every cold-first route budget passed. Improve and
Precedents missed their warm budgets. This sequential route run is slower than both earlier
measurements and supersedes the isolated prototype for gate adjudication.
[Integrated route summary](../../evidence/design_intelligence_2026-12-02/g3_session4_integrated/route_summary.json).

In a separate in-process A/B on the same refreshed index, 12 interleaved pairs across the three
pilots had identical canonical bodies. Improve p50 fell from 963.648 to 650.256 ms (32.5%) and the
sample p95 fell from 1232.538 to 815.641 ms (33.8%). This isolates the contribution of the two
research changes. The HTTP matrix supplies the gate result.
[Paired Improve samples](../../evidence/design_intelligence_2026-12-02/g3_session4_integrated/paired_improve.json).

Nine canonical pilot/route payloads matched the pre-integration baseline on three archived pilots.
The comparison adjusted only the refreshed manifest provenance and derived plan identifiers and
excluded plan creation time. Each unadjusted plan digest also validated.

```text
Pilot 1 {'improve': True, 'precedents': True, 'plan': True}
Pilot 2 {'improve': True, 'precedents': True, 'plan': True}
Pilot 3 {'improve': True, 'precedents': True, 'plan': True}
```

All eight demo steps passed on a fresh private server running the integrated checkout, with no
console errors and a byte-identical jobs response. The downloaded plan matched its API result and
recomputed digest `311d482d6efbacb90924287a7de3eb9f05d6718f18a5104d6fbc7dad4ba92cba`.
Approval was false and the launch policy was `never_from_this_object`.
[Browser verification](../../evidence/design_intelligence_2026-12-02/g3_session4_integrated/verification.json) ·
[eight verified screenshots](../../evidence/design_intelligence_2026-12-02/g3_session4_integrated/browser/).

## Bounded scientific audit

- **Category 11 candidate located.** `runs/20261025T112519Z-screen-c6b2d8/designs/50fef832c23a`
  was already in the pinned cohort under `FREEFORM`. Its archived `config.yaml` identifies
  `wp14_multicell_3x3_cpu_near` and `seed_params.cad.tool: multicell`. The exact authority artifact
  refuses it with `cad_body`. This same observation appeared as category 13 in the earlier pilot
  evidence. Fresh Improve returned HTTP 200 with a resolved historical goal and two incomplete
  coverage checks for missing goal tolerances. It still has two observed acoustic findings. Its
  investigations list supplies no typed `cad_body` refusal, so the pilot is identified and the
  authority result is verified while criterion 4's Improve presentation remains open.
  [Fresh Improve summary](../../evidence/design_intelligence_2026-12-02/g3_session4_integrated/category_11_summary.json) ·
  [original authority refusal](../../evidence/design_intelligence_2026-12-02/di3c_finish/refusal_check.json).
- **Reviewed matched controls remain unresolved.** The HF16K WP3 comparison identifies control
  `f739cb277093` and six finished arms. All six archived brief, mesh, solve and target blocks match
  the control, as do the three solver and mesher library SHAs. The campaign records the source
  diameter, quarter symmetry, grid and negative outcomes. No formal reviewed matched-control
  signoff was found in the bounded materials. All treatments record a different HornLab Search SHA
  from the control. The `cv100` comparison includes changes in generator modules between its
  recorded SHA and the control's and needs explicit provenance review. The other inspected package
  commit diffs concern GUI assembly, which does not establish runtime source identity. The current
  P1 adapter admits none of these pairs. [WP3 registration and results](../../evidence/hf16k_wp3_v4_2026-12-01/README.md) ·
  [raw comparison](../../evidence/hf16k_wp3_v4_2026-12-01/compare.json).

The other four source adapters yield no additional admissible P1 pairs in this scope. The CD
backbone control `e32ca4607424` has no observation in the pinned snapshot. The directional ledger,
termination overlay, and ATH native-transfer seed inputs lack explicit resolved controls in
their respective adapters. [Refreshed census and exclusion counts](../../evidence/design_intelligence_2026-12-02/g3_session4_integrated/new_census.json).

The refreshed 19-run census admits zero compatible pairs and zero independent controlled parent
groups. Neither ML threshold is met. Retrieval remains advisory, based on the existing frozen
blind result. No new training run or GPU pilot was initiated.

## Remaining G3 work

- Bring the integrated Improve and Precedents warm route measurements within their budgets.
- Surface the CAD refusal as geometry capability evidence while preserving supported acoustic findings.
- Establish a reviewed matched-control evidence contract and complete provenance review before
  admitting WP3 pairs. Real v10 historical-goal validation remains fixture-only in this scope.

The source and evidence remain local. The mixed dirty working tree was preserved, and no files
were staged. No commits, pushes, historical rewrites, mesh builds, solves, experiment saves, or job
launches occurred. The production listener on 8765 retained PID 38272, and the temporary replay
listener closed after verification.
