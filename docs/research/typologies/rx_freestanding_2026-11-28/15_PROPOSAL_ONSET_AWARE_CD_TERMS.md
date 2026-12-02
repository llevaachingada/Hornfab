# Proposal: onset-aware DI / NACC terms for compact two-way briefs (2026-11-30) - OWNER APPROVAL REQUIRED

Status: proposal only. The production v11 scorer is frozen; nothing here is implemented.

## 1. Problem (measured)
Briefs A/B set a vertical control onset (first V anchor + `f0_v_hz`, 1500 / 1250 Hz) with `cov_below_f0: one_sided`, so
`cov_profile` correctly treats V widening below the onset as physics. Four other terms do not know the V onset:

| term | where | band actually scored |
|---|---|---|
| `cd_di_std` (w 0.75, tol 1 dB) | `metrics/cd.py::cd_metrics` -> `di_std_log_db(f, di, objective.cd.band_hz)`; `objective/scalar_v11.py` | 700-8000 Hz |
| `cd_nacc` (w 0.75, tol 0.02) | `metrics/cd.py::nacc_mean` (phi = (mH + mV)/2 over all in-band pairs) | 700-8000 Hz |
| `dislope` (w 0.5) | `objective/scalar_v9.py::_objective_v9` via v3, `score = band & (f >= f0_effective_hz())` | f >= f0_hz = 700 |
| `di_roughness` (w 0.5) | same `score` mask | f >= 700 |

Counterfactual audit (`tools/analysis/v_onset_term_audit.py`; DI below onset corrected by 10 log10(bw_v / bw_v(onset)),
NACC V pairs below onset dropped, dislope through the production term), J charged for V widening below the onset:
- large stored 80x50 designs (300 best): median 0.14-0.15 J, p10 0.49-0.62, max 0.8-1.2;
- compact brief-B designs: median 0.57 J, p10 1.47, max ~2.0 (`docs/evidence/compact_home_2026-11-30/term_audit_*.json`).
That penalty grows as the mouth shrinks, so the frozen objective systematically pushes compact searches toward larger
apertures - opposite to the owner's compact two-way intent.

## 2. Options (versioned, opt-in, byte-identical when off)
- **O1 (recommended): brief flag `objective.cd.v_onset_mask: true` under a NEW objective version (v12, or v11 + a schema
  bump)**. With the flag: (a) NACC uses mH alone for any pair with a frequency below the V onset; (b) DI-based terms
  (`cd_di_std`, `dislope`, `di_roughness`) use the H-plane-only DI proxy below the V onset, i.e. DI corrected to the V width
  at the onset (the audit's Molloy-type correction, `DI' = DI + 10 log10(bw_v(f)/bw_v(onset))`), above the onset unchanged.
  Rationale: below the onset the brief declares V width free; H control still counts.
- **O2**: restrict the CD band to `[onset_v, 8000]` for those terms. Simpler, but also drops H DI/NACC information
  between 700 Hz and the V onset (H must be controlled from 700 Hz) - not recommended.
- **O3**: keep v11 and only report the audit per design (status quo). Cheapest; leaves the bias in the search.

## 3. Proof obligations before any use
1. Flag off / absent: byte-identical J for every stored row (replay of the 3329-row bank under 80x50 and A/B; parity 0).
2. Flag on: unit tests on synthetic polars (V widening below onset costs 0; H narrowing below onset still costs;
   V narrowing below the V floor still costs through `cov_profile`).
3. New score identity (brief hash changes); never pooled with v11 rows; replay is the bridge.
4. Re-rank the compact bank on CPU and report which candidates move (expected: smaller horns gain ~0.3-1.5 J).

## 4. Decision needed from the owner
Approve O1 (implementation + tests by the integrator), choose O3, or ask for O2. Until then searches keep v11 and every
compact report lists the audit number next to J.
