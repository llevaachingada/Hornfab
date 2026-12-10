# 07 - GPU queue refill (staged, not launched)

**Status (2026-12-10 18:45 ET): research in progress.** The owner asked for the next GPU queue
to be built from the last few days' best seeds, plus new solves, hybrids and seed changes, after
this plan was written. This file will carry: the candidate inventory with W1 measurements, the arm
list with hypotheses and matched controls, preflight evidence (size policy, sigma sweep, mesh
dry-runs), the night YAML and its dry-run log.

Fixed rules for that queue (from `01_DECISIONS.md` and `03_SCIENCE_RULEBOOK.md`):

1. **Arm 1 is verification** of the Home leaders (D-16) at the verify tier, measured with W1.
2. No TuRBO arm until D-17 is fixed and tested on CPU; no arm that can only fail at
   normalisation.
3. No widening of family hard limits (D-18); a new mechanism needs `hornlab-typology-research`.
4. Brief choice by the D-14b re-score predicate; cross-campaign comparison by W1 only.
5. Size: mandatory size5 admission (`campaign_size_policy --config`) on every resolved config.
6. Sigma0 and bounds from `tools/search_preflight.py`; budgets per R-11.
7. GPU hygiene and `HORNLAB_GPU_LOCK=refuse`; launch only on the owner's yes.
