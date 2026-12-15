# HF band-audit tool integration (2026-12-14)

**Status: INTEGRATED, TESTED, NOT YET DISPATCHED.** This is the execution-tooling half of R7, R2
Stage A and the HF16K calibration tranche. Claude owns selection and acoustic interpretation; this
note records provenance, the reviewed imports, the dry-run pricing and the limits.

## 1. Provenance

The tool and its HF modules were taken from the acoustics research worktree
`.claude/worktrees/hf-research` at commit **`7121bfab`** (clean tree), which contains the code
commits:

- `28e6dcb4` — A0 research env guard and provenance (`tools/hf/research_env.py`);
- `f9ee0897` — A1/A2 profiles, report kernel, objective guards (`hf_profiles.py`, `hf_report.py`,
  `tools/hf/objective_guards.py`);
- `0d6a57ea` — A3/A4/A5 HF band solver, audit CLI, f-max/quadrature (`hf_extension.py`,
  `tools/hf/hf_band_audit.py`, bench/diagnostic tools);
- `1fbb9a47` — fix: mirror `solve.cuda_fused` into the band-audit backend and refuse mixed
  cohorts.

Copied into the canonical tree at `f047262d` + this integration; no core solver, scoring, frozen
contract, archive response or campaign identity was changed. The HF worktree's evidence docs are
not copied; this note is the engineering provenance.

## 2. What the tool does (reviewed behavior)

`tools/hf/hf_band_audit.py`:

- reads one source run/design or a `hf18k_cohort_v1` JSON (source run, design hash, optional
  config/brief path); rebuilds the design exactly and refuses a hash mismatch;
- reads the stored legacy response at or below 8 kHz and never re-solves it; a missing/unreadable
  legacy response is a typed status, not a silent zero;
- plans and solves the HF bands (A: 8/8.98/10.08/11.31/12.7 kHz; B: 12.7/14.25/16/17.96 kHz) with the
  existing `hf_extension`, EPW `--epw-a/--epw-b`, DOF guard, mesh-fidelity report and per-band
  typed refusals;
- writes only under `--out` (per-design `bands/`, `bands.json`, `result.json`, `hf_report.json`,
  `RESULT.jsonl`, `provenance.json`); it never overwrites a source run, archive response or shared
  index;
- takes the canonical GPU lock through `research_env.gpu_job` for a `beat_cuda` job and refuses
  unless `HORNLAB_GPU_LOCK=refuse`; `--dry-run` meshes and applies the DOF guard only, no solver;
- exits 1 if any design ends in a bad status; the successful designs are still written, so a
  partial cohort is visible, not lost.

Tests (canonical production `.venv`, reduced-capability lane, `-p no:cacheprovider`):
`tests/test_hf_research_env.py`, `test_hf_profiles.py`, `test_hf_report.py`,
`test_hf_objective_guards.py`, `test_hf_extension.py`, `test_tools_hf_band_audit.py`,
`test_tools_hf_sync.py`, `test_hf16k_compare.py` — **119 passed, exit 0**. The copied mesh
diagnostics `test_mesh_acoustic_ab_fmax.py`, `test_mesh_policy_ab.py`,
`test_bench_beat_quadrature.py` — **13 passed, exit 0**.

## 3. Dry-run receipts (E0 sizing, no solver)

**R7 sample, f9e06f122c15 band A** (`runs/20261211T015220Z-screen-0b19f9`, `--profile ext
--epw-a 6 --epw-b 6 --bands A --dry-run`): 5,563 dofs, 10,860 triangles, 2.58 s mesh, status
`hf_ok`; the legacy response loaded (24 points to 8 kHz); mesh fidelity `source_valid_only`
(`SD1D1001` passes, `SD1G0` failing) — a reported diagnostic, not a refusal.

**HF16K calibration cohort** (`docs/evidence/reference_speaker_2026-12-14/hf16k/
cohort_hf16k_calibration_v1.json`, 9 designs, bands A+B, dry-run):

| design | A | B | note |
|---|---|---|---|
| `2c313fc0707c` | 4,629 dofs | 8,988 dofs | full A+B |
| `7f8f6b53cf36` | 21,298 dofs | refused: 83,584 triangles > 54,118 cap | band B unknown |
| `e3225da2241d` | 5,488 | 10,793 | full A+B |
| `16d1b116ee4c` | 10,539 | 20,691 | full A+B |
| `633fd6ee2f61` | 15,535 | refused: 61,037 triangles > 54,118 cap | band B unknown |
| `1a98dfdd578f` | 12,050 | refused: 23,803 dofs > 23,000 cap | band B unknown |
| `560560538705` | refused: `grid rows: unknown key(s) ['driver','implementation_sha256','schema']` | refused | config/record route issue, not a tool fault; report unknown |
| `429fb51658f1` | 6,738 | 13,088 | full A+B |
| `20247d07ab7e` | 6,250 | 12,219 | full A+B |

The 23:25 band-B-only design `2e92fec2ee09` (25.4 mm / 2 deg, run `20261214T175112Z-screen-310ddd`)
is a separate manifest and is not in this 9-design table. The 25.4 mm / 36 mm distinction is carried
by each run's own brief exit; the observation/identity key is `(run, design hash, exit)`, and a
36 mm cache entry is never served for the 25.4 mm run.

## 4. What is ready and what is not

**Ready to schedule** (after the current chain and the owner's HF allocation): R7 on
`f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6` (bands A+B, ~1-1.5 min band A / ~3-5 min A+B); R2
Stage A (S1 → X04 → X05 → S2, 15-min ceiling, its own reviewed configs); the 9-design HF16K
calibration tranche (A+B, ~9-15 min, 3 band-B DOF refusals as above).

**Not done**: no actual HF solve has been dispatched yet; the tool is integrated and priced. The
30-40 design archive enrichment is a separate proposal, not queued. R7 does not promote any design;
the HF16K calibration does not promote any HF claim. A finalist still needs the dense A10
confirmation before an HF claim.
