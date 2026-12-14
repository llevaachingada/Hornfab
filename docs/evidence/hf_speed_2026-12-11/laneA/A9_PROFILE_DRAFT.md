# Lane A — A9 profile freeze draft (PROVISIONAL, no push)

2026-12-12 · Draft from the A7 evidence. **Nothing is frozen yet**: the 6D dense audit was still
running at the split, A8 (6X cross-solve) was not started, and the quadrature bench/batching were
skipped by the owner's split decision. Everything below is `[inferred from A7]` unless marked
`[measured]`.

## Evidence applied

- **6M rules [measured, A7]:** `EPW_A = 6`, `EPW_B = 6`.
  - Band A: EPW 6 passing vs EPW 10; max |ΔBW| 0.0788°, median 0.027°;
    |ΔDI| 0.0055 dB; |Δon-axis| 0.0144 dB; |ΔRe z| 0.00112; L2 max 0.0028.
  - Band B: EPW 6 passing vs the per-design highest fitting arm; max |ΔBW| 0.0433°,
    median 0.0115°; |ΔDI| 0.00499 dB; |Δon-axis| 0.012 dB; |ΔRe z| 0.000405;
    L2 max 0.00163.
  - Convergence sanity: 92.7 % (band A) and 84.4 % (band B), both ≥ 80 %.
- **O1 angular [measured]:** 181 vs 73 angles on M1 band B EPW 6 → max |ΔBW| 0.0772° H /
  0.0687° V (< 1.0°), so HF bands keep the run's angular sampling (73 in this cohort).
- **O2 balloon [measured]:** 4096 vs 1024 on M1 band B EPW 6 → max |ΔDI| 0.421 dB
  (> 0.2 dB), so **HF bands use 4096 balloon points**.
- **6D audit [completed, per band]:** six per-design/band dense runs exit 0
  (`A7/6d/m1_A_epw10`, `m1_B_epw8`, `m2_A_epw8`, `m2_B_epw6`, `m4_A_epw8`, `m4_B_epw6`).
  Combining A+B offline gives **material HF failures on all three C-M designs**:
  M1 hf_rms H 27.97° / V 10.96° (collapse H+V); M2 30.73° / 11.93° (collapse H);
  M4 22.75° / 11.34° (collapse H+V). **PROVISIONAL:** whether the 6 pts/oct grid misses these
  cannot be assessed because no full 6 pts/oct comparator was run (A7 split); the §5.6
  8 pts/oct rule therefore remains undecided.

## Proposed `hf18k_ext_v1` (PROVISIONAL)

| Band | Frequencies (Hz) | `f_max_hz` | EPW | Observation override |
|---|---|---|---|---|
| A | 8000.00, 8979.70, 10079.37, 11313.71, 12699.21 | 12699.21 | **6** | `balloon_points: 4096` |
| B | 12699.21, 14254.38, 16000.00, 17959.39 | 17959.39 | **6** | `balloon_points: 4096` |

- `dof_max = 23000` (unchanged profile resource guard).
- `angle_count` is inherited from the run (O1 found no >1° change at 181); it is **not** pinned
  as an override.
- The profile id must be the content hash produced by `_make_profile("hf18k_ext_v1", …)`; do not
  write a literal digest by hand. The freeze test must pin the resulting id and every constant.

## Proposed `hf18k_audit_v1` (PROVISIONAL; EPW_REF decision open)

- Frequencies unchanged: 29 points `round(8000·2^(k/24), 2)`, k = 0..28, split at 12699.21,
  plus the three pinned off-grid points **8850.96 / 11814.61 / 15770.61 Hz**.
- **EPW_REF is not yet a single number.** The 6D runs used each design's highest fitting arm
  (A: 10/8/8; B: 8/6/6). A10 proposes `--epw-ref 8` for the audit and a typed
  `hf_band_refused_dof` for a band that does not fit; the frozen constant must be chosen from
  the completed 6D evidence, not from this draft.
- `balloon_points: 4096` should match the ext profile.

## `rough_full_v1` — NOT earned

`rough_full_v1` requires Gate R on ≥20 C-B designs (Spearman ≥ 0.85, top-5 recall, width/axis
tolerances). A7 only ran the rough **low band** (`A7/rough/low_epw4`, `low_epw3`); the A10
rough full-band arm is deferred by the split. Do **not** freeze `rough_full_v1`; the fidelity
remains a draft (`rough_full_draft`) and any rough number is provisional.

## Gate G-V status at the split

| Item | Status |
|---|---|
| 6A analytic | **PASS** (R(ka) spread 0.020 dB, monotone convergence) |
| 6M rules | **PASS** → EPW_A 6 / EPW_B 6 |
| O1/O2 | **PASS** → 4096 balloon points |
| 6D dense audit | launched, result pending |
| 6X bempp cross-solve | **NOT RUN** (A8 deferred; quiet-PC requirement) |
| G-V overall | **INCOMPLETE** until 6D + 6X |

Until 6D and 6X report, `hf18k_ext_v1` is a draft and no row may be labelled `hf_verified`.
