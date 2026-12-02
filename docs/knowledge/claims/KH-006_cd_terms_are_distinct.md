---
id: KH-006
short_title: The four v11 CD terms measure four different things and none of them is DI
status: supported_with_scope
kind: implementation_behavior
statement: >
  `cd_lw_db`, `cd_nacc`, `cd_di_std_db` and `offaxis_smooth_db` are four distinct computations
  (window uniformity, cross-frequency polar correlation, DI spread, and a worst fixed-angle
  residual), and none of them is directivity index, DI slope, or a coverage-corridor error.
scope:
  sources: [SRC-SRIDHAR-1017743JAES20190022, SRC-GU-1017743JAES20220265]
  units: "mixed: dB, dimensionless 0-1"
  conditions: [objective_version_11]
does_not_apply_when:
  contexts: [adding_the_terms_together_and_calling_the_sum_DI, comparing_across_objective_versions]
evidence:
  - relation: supports
    ref: hornlab_search/metrics/cd.py
    locator: "nacc_mean / di_std_log_db / listening_window_metrics / offaxis_smooth_db"
    note: "four separate functions with four separate normalisations"
  - relation: supports
    ref: docs/research/cd_metrics_2026-11-20/V11_CD_MATRIX.md
    locator: "metric matrix and worked fixtures"
  - relation: qualifies
    ref: docs/knowledge/SCORING_REFERENCE.md
    locator: "section 4, the v11 cd block"
    note: "the prose authority for weights and tolerances; this claim records only identity"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/metrics/cd.py, symbol: "cd_lw_db / cd_nacc / cd_di_std_db / offaxis_smooth_db"}
  - {path: hornlab_search/objective/scalar_v11.py, symbol: "v11 weighting"}
supersedes: []
---

# KH-006: four terms, four questions

| term | question it answers |
|---|---|
| `cd_lw_db` | is the listening window uniform after power weighting? |
| `cd_nacc` | do the polars keep the same shape as frequency rises? |
| `cd_di_std_db` | does DI wander across the band? |
| `offaxis_smooth_db` | how bad is the worst fixed off-axis angle? |

DI slope is a fifth, different question and is not any of these. A horn can improve one while
worsening another; reporting a single number without naming the term is uninformative.

## Common incorrect transfer

WRONG: "`cd_nacc` rose, so directivity improved."

CORRECT: `cd_nacc` reports polar-shape consistency. Directivity would have to be stated as DI, with
its `di_source` (see KH-013 / `di_source_identity`), and within one score identity.
