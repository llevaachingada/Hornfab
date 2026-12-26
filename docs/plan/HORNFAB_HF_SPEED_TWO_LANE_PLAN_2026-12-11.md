# HornFab HF speed — two-lane architecture and implementation plan

> **Finished, kept as history.** Results in the two HF speed lanes. Status checked 2026-12-26: [register](../handoffs/README.md).

2026-12-11 ET · **Controlling plan for the research worktree**
`C:/Users/hunte/Hrns/hornlab-search/.claude/worktrees/hf-research`, branch
`research/hf-speed-2026-12-11` (from `c5160e14`). Lane handoffs:
[Lane A](../handoffs/HF_SPEED_LANE_A_ORCHESTRATOR_2026-12-11.md) ·
[Lane B](../handoffs/HF_SPEED_LANE_B_ORCHESTRATOR_2026-12-11.md).
Science, thresholds and fidelity semantics come from
[`HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md`](HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md)
("HF18K"), including its §13 addendum. This plan replaces HF18K's *sequencing and staffing*
only; every HF18K threshold, gate and identity rule stands unchanged.

**Owner authority recorded (2026-12-11, this conversation):** proceed with a research worktree;
install dependencies for realistic testing; run two orchestrators with sub-agents in two lanes.
This covers HF18K O-0 (offline start) and O-7 (isolated FDTD environment). It does **not** cover
GPU windows (W-1 below), new production config keys, fitness adoption (O-2/O-3), fork changes
(O-6/O-8), commits/pushes, or pausing any live night.

---

## 1. Straight answers

**Effort.** "Days" in the previous estimate was the wrong unit. The new code is small, about
1,600 lines for Lane A and 900 for Lane B, tests included, and an agent writes and tests it in
hours: Lane A ≈ 4–6 agent-hours, Lane B ≈ 5–8 agent-hours including physics debugging. Elapsed
time is set by **GPU windows**: Lane A needs ≈ 4–5 GPU-hours in two windows, Lane B ≈ 1. The
GPU is currently held by back-to-back nights, so the realistic critical path is "code ready
today, results the day the owner opens a window".

**Worth it?**
- **Lane A: yes, clearly.** It answers the question everything else depends on, *do current
  winners fail above 8 kHz?*, for ≈ 2 GPU-hours. With no installs it also builds and tests the
  4–6× rough BEM pass and measures whether BEAT itself can go 1.3–2× faster. It reuses the
  existing solver, so every positive result is directly usable.
- **Lane B: worth it only as a capped spike, which is how it is planned.** HELIOS's own numbers
  put FDTD at about a tie with full-accuracy BEM at the accuracy its author trusts (14 cells per
  wavelength). Its only possible win is k-Wave's pseudo-spectral scheme holding accuracy at 4–8
  points per wavelength. That is plausible and cheap to test because it runs in parallel on CPU
  until its single ≈ 1 GPU-hour verdict, but its prior is low (≈ 30–50 %). It carries a hard
  adoption rule: FDTD must be **≤ 0.5× the measured rough-BEM time at Gate-R accuracy**, or it
  closes.

**How to spend the time (priority order).**
1. HF leader audit (Gate G-B): if winners don't fail above 8 kHz, most of this program shrinks.
2. Rough BEM pass (Gate R): the cheapest real speedup.
3. HELIOS-style objective guards on existing runs: CPU-only, immediate value to every campaign.
4. BEAT speed bench: decides whether fork work is worth anything.
5. FDTD spike: last, in parallel, capped.

---

## 2. Architecture

### 2.1 Worktree, environments and shared resources

| Item | Rule |
|---|---|
| Code | All new code lives in the worktree. The canonical checkout is never edited by either lane. |
| Python for BEM work | Canonical interpreter `C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe` with `PYTHONPATH=<worktree>` (verified 2026-12-11: worktree `hornlab_search` wins over the editable install). CLI as `python -m hornlab_search.cli …`, never `hornlab-search.exe` (that resolves to the canonical code). |
| Python for FDTD | New isolated venv `<worktree>/.venv-fdtd` (Python 3.12 from `C:/Users/hunte/AppData/Local/Programs/Python/Python312/python.exe`). Never install into the canonical `.venv` or `bayes-venv`. |
| Runs, cache, lock | **Every** BEM command passes `--runs-dir C:/Users/hunte/Hrns/hornlab-search/runs --cache-dir C:/Users/hunte/Hrns/hornlab-search/cache`. The CLI derives `runs/` and therefore `runs/.gpu.lock` from the code's location, so omitting the flag would bypass the live queue's lock. Tools call `gpu_lock(cmd, runs_root=<canonical>/runs)`. Existing tools without a runs-root option (e.g. `tools/bench/throughput_matrix.py`) lock `<code location>/runs`, so they run from the canonical checkout with `PYTHONPATH` cleared. `HORNLAB_GPU_LOCK=refuse` always. |
| Worker identity | GPU jobs: `HORNLAB_BEAT_WORKER_DIR=C:\Users\hunte\Hrns\hornlab-search\runs\lanes\gpu\workers`. Never run `gpu-clean` while a night holds the lock. |
| Research outputs | `<worktree>/research_runs/hf_speed_2026-12-11/{laneA,laneB}/…` (bulky arrays; not committed). Evidence summaries in `<worktree>/docs/evidence/hf_speed_2026-12-11/{laneA,laneB}/`. |
| Third-party read-only | `<worktree>/third_party_readonly/helios/` (shallow clone; never executed, never copied into HornFab code; its license is `null`). `research_runs/`, `.venv-fdtd/` and `third_party_readonly/` are ignored by the worktree's `.gitignore` (added at setup). |
| Solve cache | HF band solves write new keys into the canonical cache under the A1 physics namespace (excludes `hornlab_search` SHA by design). They are physics-only and harmless, and they make Lane A's later production integration free. FDTD writes nothing to the cache. |

A shared helper `tools/hf/research_env.py` (Lane A, written first) enforces this at runtime. It
asserts that `hornlab_search.__file__` is under the worktree, resolves the canonical
runs/cache roots, refuses to start a GPU job unless `HORNLAB_GPU_LOCK=refuse`, and writes a
provenance JSON. The provenance records the worktree HEAD plus a hash of its dirty diff,
`lib_shas`, interpreter path, env caps, the command line and UTC start/end. Lane B imports the
same helper for its provenance and lock (its GPU jobs use the same lock file).

### 2.2 Fidelities and data flow

```
design (archived run row) ──► legacy ≤8 kHz response (cache, read-only)
        │
        ├─ Lane A ─► hf_ext bands A/B (BEAT CUDA) ──► hf_report ──► F_hf (draft) ──► Gate G-B
        │            rough_full (BEAT CUDA, EPW 3/4, all bands) ──► hf_report ──► Gate R
        │            same meshes → bempp_cl (CPU, double) ──► cross-solve gate 6X
        │            quadrature-order bench ──► Gate G-S
        │
        └─ Lane B ─► voxelize (trimesh) ─► k-Wave CUDA PSTD ─► Kirchhoff box (p, u_n)
                     ─► hornlab_bempp_bem.evaluate_exterior_from_traces (canonical .venv)
                     ─► HornFab-shaped H/V cuts ─► hf_report ─► Gate F (vs Lane A references)
```

Both lanes emit **the same `hf_report_v1` JSON** (HF18K §4.3) from the same
`hornlab_search/metrics/hf_report.py`. Lane B converts its cuts into a `Response`-shaped object
(`freqs_hz`, `h_angles_deg`, `v_angles_deg`, `spl_h_db`, `spl_v_db`) so one scorer judges every
fidelity. Lane B's dependency on Lane A is that interface plus Lane A's references (resolved
`hf_ext` and `rough_full` responses for the same designs).

### 2.3 Fidelity identities (never relabel)

`legacy_screen`, `hf_ext`, `hf_audit`, `hf_verified` (HF18K §4.1); `rough_full_epw4`,
`rough_full_epw3` (Lane A); `fdtd_kwave_ppw{N}` (Lane B, with grid offset seed). Every record
carries fidelity, mesh/grid spec, backend/engine version, source model and `lib_shas` or engine
version string. A rough or FDTD fidelity is a **steering** fidelity. It never appears as a
final score, an `hf_verified` claim or a promotion.

---

## 3. Lane A — BEM HF, rough pass, guards, speed bench

**Orchestrator A** (`horn-optimization` lead) with two writers: **A-1** (metrics, profiles,
guards) and **A-2** (extension, audit tool, mesh flag, bench). Full runbook in the Lane A handoff.

| WP | Content | Writer | New/changed files (worktree) | Done when |
|---|---|---|---|---|
| A0 | Environment proof | Orch A | `tools/hf/research_env.py`, `tests/test_hf_research_env.py` | Test passes; dry provenance JSON written; the worktree `hornlab_search` is the one imported |
| A1 | HELIOS-style objective guards on existing runs (CPU) | A-1 | `tools/hf/objective_guards.py`, `tests/test_hf_objective_guards.py` | Audit table for every 2026-12-09..11 Home run: dominant term (> 40 % of fitness), scored-term regression first→last generation (> 10 %), held-out drift (W1 per plane, angle, load, size) |
| A2 | HF profiles + HF report | A-1 | `hornlab_search/search/hf_profiles.py`, `hornlab_search/metrics/hf_report.py`, tests | HF18K §5.1 tests green |
| A3 | HF band solver + audit CLI | A-2 | `hornlab_search/search/hf_extension.py`, `tools/hf/hf_band_audit.py`, tests | HF18K §5.2 tests green, plus `--fidelity rough_full --epw-low E` (coarse re-mesh of the ≤ 8 kHz band through the same module) |
| A4 | `--f-max-hz` for mesh A/B tools | A-2 | `tools/analysis/mesh_policy_ab.py`, `tools/analysis/mesh_acoustic_ab.py`, tests | Default path byte-identical; flag honoured |
| A5 | Quadrature bench | A-2 | `tools/bench/beat_quadrature_bench.py`, test | HF18K §13.4 spec; `--dry-run` GPU-free |
| A6 | Cohorts + E0 mesh sizing (CPU) | Orch A | `research_runs/.../laneA/WP0`, `E0` | HF18K §5.0/§5.5 tables, rule E0 applied |
| A7 | **GPU window 1** (≈ 3 GPU-h): 6A analytic, 6M ladder incl. EPW 3/4 rough arms for every band, O1/O2, 6D dense audit, quadrature bench, batching at small N | Orch A runs | evidence `laneA/window1/` | HF18K G-V rules give `EPW_A/B/REF`; Gate G-S verdict |
| A8 | Cross-solve 6X (CPU, bempp_cl, quiet machine) | Orch A runs | evidence `laneA/crosscheck/` | HF18K 6X bars |
| A9 | Freeze profiles (`hf18k_ext_v1`, `hf18k_audit_v1`, `rough_full_v1` if earned) | A-1 | `hf_profiles.py` + tests | Constants pinned from evidence bytes |
| A10 | **GPU window 2** (≈ 2 GPU-h): leader audit C-B at `hf_ext` and `rough_full`; `hf_audit` on top 5 + failures | Orch A runs | evidence `laneA/audit/` | **Gate G-B** and **Gate R** tables; renders of top 5 |
| A11 | Owner report | Orch A | `docs/evidence/hf_speed_2026-12-11/laneA/REPORT.md` | One page: G-B, R, G-S, 6X verdicts with numbers; what to adopt |

Writer order: A0 first (orchestrator). Then A-1 does A2 → A1 → A9, and A-2 does A3 → A4 → A5.
A2's interface `hf_report.compute(legacy_resp, hf_resp, profile)` is fixed now, so A3 codes
against it in parallel. Integration order inside the worktree: A2 before A3.

**Status 2026-12-13 (measured, A10 closed out).** A0-A7 executed; A8 and A7.7 still open.
- **A7 done:** `EPW_A = 6`, `EPW_B = 6`; O1 keeps 73 angles, O2 requires 4096 balloon points;
  6D dense audit gives material HF failures on M1/M2/M4 (H rms 27.97/30.73/22.75 deg, H collapse),
  so the 8 pts/oct rule stays **provisional** (no 6 pts/oct comparator). Spend 0.972 GPU-h.
- **A10 executed, stopped at 15/19 audit designs on the owner's instruction:**
  finalist `e914a2d42736` and **21/21** priority-cohort designs are material HF failures;
  Gate G-B failure rate 100 %, Spearman(`F_hf`, `fit_w1_v1`) 0.119 (n = 19) and the top 3 by
  `F_hf` rank 6th/12th/16th by low-band fit → **`F_hf` is not a discriminator; HF stays a
  pass/fail build gate.** 15/15 ext-vs-audit verdict agreement, median Δrms −0.06 deg H.
  Spend 2.56 GPU-h (+3.5 min over cap, explained), peak 4042 MiB, 0 spill.
  Evidence: [A10_STATUS](../evidence/hf_speed_2026-12-11/laneA/A10_STATUS.md).
- **Gate R not run** (rough full-band did not fit the window) → `rough_full_v1` not earned.
- **A11 open:** owner report + renders; four audit designs remain
  (`A10/cohort_audit_remaining.json`, ~35 min). A8/6X still blocked on a quiet machine.

**Gate R (restated from HF18K §13.2, unchanged):** on ≥ 20 cohort designs,
Spearman(rough `F_hf`, resolved `F_hf`) ≥ 0.85; ≥ 4 of the resolved top 5 inside the rough
top 10; recall of material HF failures 100 % on known collapses and ≥ 90 % overall; median
|ΔBW| ≤ 4°; |mean ΔH − mean ΔV| ≤ 1.5°. EPW 4 is tried first, EPW 3 only if it also passes.

---

## 4. Lane B — HELIOS study and FDTD spike

**Orchestrator B** (`horn-acoustics` lead) with one writer **B-1**, plus the read-only
`horn-research` agent for the study. Full runbook in the Lane B handoff.

| WP | Content | Agent | Files (worktree) | Done when |
|---|---|---|---|---|
| B0 | HELIOS senior study (read-only clone) | horn-research | `docs/research/HELIOS_SENIOR_STUDY_2026-12-11.md` | Solver/scoring/optimizer/validation dissected; transferable lessons ranked; nothing copied |
| B1 | FDTD environment | Orch B | `.venv-fdtd`, `research_runs/.../laneB/ENV.md` (pip freeze, k-Wave binary version and hash) | `kspaceFirstOrder3D` CPU smoke on a 64³ homogeneous grid runs |
| B2 | Adapters | B-1 | `tools/fdtd/voxelize.py`, `tools/fdtd/kwave_run.py`, `tools/fdtd/kirchhoff_box.py`, `tools/fdtd/far_field.py`, `tools/fdtd/to_response.py`, `tools/fdtd/README.md`, `tests/test_fdtd_bem_side.py`, `tools/fdtd/engine_tests/test_engine_side.py` (outside `testpaths`, run by the FDTD venv only) | Unit tests green in both interpreters (voxel volume vs mesh volume ≤ 2 %, flood-fill leak test, box geometry, sign conventions on synthetic monopole data) |
| B3 | CPU pipeline proof | Orch B runs | evidence `laneB/cpu_proof/` | **F-0:** free-field pulsating sphere (ka ≤ 3) far field vs analytic ≤ 0.5 dB on k-Wave CPU at a coarse grid; mirror-slab quarter vs full domain ≤ 0.3 dB on the same case |
| B4 | **GPU spike** (≤ 1 GPU-h, only after Lane A window 1 has delivered references) | Orch B runs | evidence `laneB/gpu_spike/` | Gates F-1..F-4 + speed rule below |
| B5 | Verdict | Orch B | `docs/evidence/hf_speed_2026-12-11/laneB/REPORT.md` | ADOPT-AS-ROUGH-CANDIDATE or CLOSED with the measured reason |

**Settled engineering choices for B (no implementer decisions):**
- Engine: `k-wave-python==0.6.2` with the k-Wave C++/CUDA binaries (Windows, compute
  capability 8.9 ≥ 7.5). Pseudo-spectral PSTD is chosen because its low dispersion is the only
  route to fewer cells than BEAT's mesh. Yee FDTD at 10–14 cells per wavelength is already
  shown, by HELIOS, to tie BEM at best.
- Walls: density contrast ρ_wall = 1,000 ρ_air, same c (no CFL penalty), with at least one solid
  voxel across every wall. Walls thinner than one cell are thickened outward and the thickening is
  recorded per design. Check both 100× and 1,000× in F-0; use 1,000× unless they differ by
  > 0.1 dB.
- Symmetry: quarter domain with two 3-cell high-density mirror slabs at x = 0 and y = 0. PML only
  on the four open faces (k-Wave `pml_size` per axis), `pml_inside = False`. F-0 proves the slab
  mirror against the full domain once.
- Source: velocity source `source.u_mask` on the throat-plane cells inside the throat radius
  (normal component), Gaussian-modulated pulse with −20 dB at 20 kHz, ideal piston like BEAT.
  Results are compared as normalized directivity (−6 dB widths need no absolute level). Throat
  impedance is out of scope for the spike.
- Recording: Kirchhoff box two cells inside the PML on the four open sides plus the mirror
  planes, recording `p` and the three velocity components. The box is unfolded to a full closed
  box by mirroring before the far field.
- Far field: FFT at the HornFab frequencies (the resolved Lane A grid), then
  `hornlab_bempp_bem.evaluate_exterior_from_traces(mesh, f, k, pressure_p1, neumann_dp0,
  points_xyz)` in the canonical `.venv` on a triangulated box (P1 pressure at nodes, DP0
  `∂p/∂n = iωρ u_n` with the outward normal, convention checked in B2 tests). Points are the 10 m
  HornFab H/V cut angles. No hand-written Green's function.
- Grid: points per wavelength at 18 kHz ∈ {4, 6, 8}; 25 ms record; CFL 0.3; one random sub-cell
  translation per run (seed recorded), repeated once for F-3.
- Designs: M1 (leader `04d3561b8b20`) and the known collapse design (HF18K C-M M4); a third (M2)
  only if both pass.

**Lane B gates** (HF18K §13.3 F-1..F-4, with the adoption rule tightened):
- F-1 pulsating sphere to 18 kHz-equivalent ka within 0.5 dB.
- F-2 vs resolved BEAT on M1/M4: median |ΔBW| ≤ 3°, max ≤ 8°, collapse detected.
- F-3 grid-offset robustness: median |ΔBW| ≤ 1.5°.
- F-4 end-to-end wall time (voxelize + solve + far field) at the chosen PPW
  ≤ **0.5 × Lane A's measured `rough_full_epw4` time on the same design**.

Fail any → CLOSED. Pass all → FDTD becomes a rough-pass candidate and joins Gate R's rank test
on the C-B cohort in a later window (owner approval). **Kill switches:** two failed attempts on
the same blocker (hard rule 8); F-0 not passed within 3 agent-hours of B2 completion; any
voxelization leak not fixable by thickening.

Fallbacks in fixed order, each only after the previous closes for a *structural* reason (not
accuracy):
1. PFFDTD under the existing WSL2 Ubuntu (MIT, FCC grid, native rigid voxels). It has no
   PML, and adding one is out of scope, so it is tried only if a domain twice as large with
   absorbing impedance walls still fits F-4.
2. Stop and ask the owner whether to amend hard rule 2 for a minimal in-house Warp Yee kernel
   (HELIOS pattern, written fresh). The plan does not assume this.

---

## 5. Coordination between lanes

| Topic | Rule |
|---|---|
| Writers | ≤ 3 concurrent in total: A-1, A-2, B-1. The B0 study agent is read-only. |
| Files | Lane A owns `hornlab_search/**`, `tools/hf/**`, `tools/analysis/**`, `tools/bench/**` and their tests. Lane B owns `tools/fdtd/**`, `tests/test_fdtd_bem_side.py`, `docs/research/HELIOS_*`, `.venv-fdtd`, `third_party_readonly/`. Either lane needing the other's file → message the other orchestrator, never edit. |
| GPU | One job at a time across the machine. **Lane A has priority.** Lane B's GPU spike runs only after Lane A window 1 completes, inside an owner-granted window. Both use the canonical lock (`refuse`). |
| GPU windows (W-1) | The orchestrators never pause or reorder a night. At each GPU phase they run `tools/night_status.py`. If a live holder exists, they finish CPU work, report "waiting for GPU window" and stop. The owner opens windows (e.g. a `PAUSE` file at a job boundary) and tells the orchestrator. |
| CPU | Two extra workers in total across both lanes, BLAS caps = 1, free RAM ≥ 8 GiB (16 GiB for bempp 6X), sustained CPU < 70 %. 6X and B3 never run at the same time. |
| Git | Only the parent integrator (this session or the owner's) commits on `research/hf-speed-2026-12-11`, and only on the owner's go. No pushes. No merge to the canonical branch in this plan. |
| Messages | Each orchestrator sends the parent one receipt per WP: files, pasted test count lines / `RESULT` lines, gate verdicts, GPU-h/CPU-h spent. |

## 6. Budgets

| Lane | Agent-hours (est.) | GPU-h cap | CPU-h cap | Installs |
|---|---|---|---|---|
| A | 4–6 code + reviews | 5.0 (W1 3.0, W2 2.0) | 8 (E0 2, 6X 6) | none |
| B | 5–8 incl. study | 1.0 | 4 (F-0 + tests) | `.venv-fdtd`: `k-wave-python==0.6.2`, `trimesh`, `numpy`, `scipy`, `h5py`, plus k-Wave binaries fetched by k-wave-python on first run |

Any block over its cap by 25 % stops at the next job boundary (HF18K S-4).

## 7. Owner decisions still open

| ID | Decision | Needed by |
|---|---|---|
| W-1 | GPU windows: ≈ 3 h (A7), ≈ 2 h (A10), ≈ 1 h (B4) | A7 |
| O-2/O-3 | HF fitness rule and `home_w1_hf_v1` sanction (after G-B) | production use, not this plan |
| O-6/O-8 | Quadrature key / BEAT fork work (after Gate G-S) | follow-up |
| R-2 | Only if Lane B closes structurally: amend hard rule 2 for an in-house Warp FDTD kernel | never assumed |
| C-1 | Commit the worktree branch (docs + tools) | after reports |

## 8. Cleanup / rollback

Nothing in the canonical checkout changes. To discard: `git worktree remove
.claude/worktrees/hf-research` and `git branch -D research/hf-speed-2026-12-11` (owner's call),
then delete `research_runs/` and `.venv-fdtd`. Canonical cache entries written by HF band solves
are new keys and are left in place.
