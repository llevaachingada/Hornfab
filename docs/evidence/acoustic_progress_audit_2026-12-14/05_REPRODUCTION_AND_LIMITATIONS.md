# 05 — Reproduction, provenance and limitations

## 1. What this package is

A CPU-only audit of one month of HornFab solves. It reads stored artifacts and replays the
repository’s own measurement and scoring code; it does not solve, mesh, stage, score via GPU, or
write outside `docs/evidence/acoustic_progress_audit_2026-12-14/`. Nothing in the repo was modified
except files in this folder. The live GPU queue was observed, never touched.

| field | value |
|---|---|
| snapshot HEAD | `080be154149b8df7e2dfcd45978aff7a1ed75d7f` |
| branch | `task/rev55-sci-2026-12-11` (dirty worktree, not committed by this audit) |
| cutoff | **2026-12-14T13:26:02Z** = 08:26:02 ET |
| primary window | 2026-11-14T00:00Z → cutoff (sub-bins `baseline_pre_1114`, `m1`, `m2`, `w1`, `w2`) |
| interpreter | project `.venv`, Python 3.12, thread caps set to 1 |
| GPU | none used; `HORNLAB_GPU_LOCK=refuse` set for every Python call |
| lock at snapshot | `runs/.gpu.lock` pid 2980, `--resume runs/20261211T160728Z-screen-b0a825`; released 13:56:46Z when the run finished |

## 2. Reproduce it

All commands are recorded verbatim (with the two-stage fixes) in `data/commands.log`. In order:

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1";
$env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"; $env:HORNLAB_GPU_LOCK="refuse"

$A = "docs\evidence\acoustic_progress_audit_2026-12-14\analysis"
.venv\Scripts\python.exe $A\census_runs.py            # run ledger
.venv\Scripts\python.exe $A\census_month.py           # month bins
.venv\Scripts\python.exe tools\analysis\rev6_w1_replay.py --scan
.venv\Scripts\python.exe $A\dump_w1_replay.py         # 455-row replay pool
.venv\Scripts\python.exe $A\cohort_metrics.py         # cohorts + ECDF/date plots
.venv\Scripts\python.exe $A\response_ledger.py
.venv\Scripts\python.exe $A\physical_table.py
.venv\Scripts\python.exe $A\constancy_profile.py      # low/high-half drift
.venv\Scripts\python.exe $A\lineage_probe.py          # 04d356 -> cd7f1f -> e914 replay
.venv\Scripts\python.exe $A\optimizer_efficacy.py
.venv\Scripts\python.exe $A\parent_child_pairs.py     # best.json-based deltas
.venv\Scripts\python.exe $A\best_objective_check.py   # 5 stale run.json bests
.venv\Scripts\python.exe $A\verify_recall.py
.venv\Scripts\python.exe $A\mesh_tier_compare.py
.venv\Scripts\python.exe $A\extract_row_terms.py
.venv\Scripts\python.exe $A\pareto_plots.py
.venv\Scripts\python.exe $A\candidate_ledger.py
.venv\Scripts\python.exe $A\make_handoff_context.py   # 07 supplement tables (queue/BO/installed)
.venv\Scripts\python.exe $A\make_manifests.py         # run LAST, after every other file is final
```

Each script is deterministic over stored files and prints a one-line-per-row summary; exit 0 for
the whole set at delivery. Runtime: minutes, dominated by the 455-response replay and the 1 063-pair
join. No network, no GPU, no mesher.

**Scoped CPU validation** (no production code was changed by this audit, so only measurement-path
tests were run):

```powershell
.venv\Scripts\python.exe -m pytest tests/test_rev6_speaker_score.py -q -p no:cacheprovider
    # exit 0, 20 passed
.venv\Scripts\python.exe -m pytest tests/test_home_fitness_support.py -q -p no:cacheprovider
    # exit 1: 16 passed, 1 failed
```

The failure is `test_replay_equality_on_all_saved_cohort_responses`, which asserts
`len(_COHORT_RESPONSES) == 127`; the local checkout now contains **669** saved responses, so the
hardcoded cohort size is stale. It is an environment-size assertion, not a measurement regression,
and this audit did not change it (the brief forbids fixing discovered bugs). No full-suite run was
made and no `native`/`gpu` test was invoked.

The two lane outputs (`data/queue_ledger.csv` + `queue_findings.md`, `data/installed_cases.csv` +
`system_findings.md`, `data/historical_candidates.md/.json`) were produced by sub-agents under the
same frozen snapshot; their exact commands are recorded in their own headers where present and are
summarized in `data/commands.log`. They were spot-checked by the coordinator against
`CHECKIN_2026-12-14_0730.md`, `S2_readout_v2.md` and the run queue logs.

## 3. Manifests

- `data/input_manifest.csv` — **31 rows, 0 missing**, full SHA-256 + size + role for every source
  artifact this audit depends on (handoff, dataset registries, scoring/measurement code, run/best
  JSONs, finalist response, installed case/fields, build docs). LIVE files are labelled and were
  hashed at delivery, not at the cutoff; the GPU lock was released at 13:56:46Z and is not a row.
- `data/evidence_manifest.csv` — SHA-256 + size for every deliverable file in this folder
  (self-excluding this manifest). Regenerated after all documents are written; a final check
  re-hashes and compares (see `commands.log`, last line).
- `data/commands.log` — command record, exit codes, the four failing drafts and their fixes.
  **Annotation: reconstructed invocation.** It is not a decoded run log and is not presented as one.

Identity anchors: `HOME_POLICY_V1` profile id `816cb3e56efdf5dd`; `home_w1_v1` load band
900–5600 Hz (`home_fitness.py:14,37,55`); `speaker_l_spk_v2` (`speaker_score.py:12-17`);
`analysis/rev6_w1_replay.py` replay parity **0 mismatches / 451 valid**.

## 4. Limitations that bound every claim

1. **The replay pool is stratified, not exhaustive.** 384 unique designs / 455 responses: all
   verify-tier designs in the archive plus named screen responses. The month contains ~29k screen
   designs; a sub-2° screen-only design outside the pool cannot be excluded, only made unlikely
   (52/451 both-corridor rate). Section `02` §10 states this.
2. **Design age is a join, not a field.** Origin = earliest run directory containing the design
   hash (`data/design_origin.json`). A design re-solved later is assigned to the earlier date; this
   is correct for “when was this horn invented”, not for “when was it measured”.
3. **Objective identity is not comparable across families.** F (`home_w1_v1`), J_v4/6/7/9/10/11
   and `speaker_v1` L_spk are separate scales. This audit never ranks one against another; pairs
   are compared only within one basis. `6552` (J 1.388 old brief → 6.3633 v11) is the cautionary
   example. Within one run, the **optimized `objective`** (size penalty included) and the raw
   acoustic term **`fit_A1`** also differ once the size policy bites: 9dbd 1.463 vs 1.395, 2d33
   2.574 vs 1.410. Search values use `objective`; physical comparisons use `fit_A1`.
4. **`run.json.best` lagged `best.json` on live runs** at the snapshot; `best.json` is authoritative.
   Five month runs were understated at read (max gap 1.266). By delivery the `b0a825` run had
   finished (13:56Z) and caught up, so this is a sampling-time lag, not a permanent freeze. All
   `best`-objective claims use `best.json`; `seed.objective` is the seed under the child’s own
   fitness and is the correct parent value.
5. **Pair deltas are tautologically ≥ 0** (best includes seed). Only the improvement rate and the
   size of the delta are informative; “worse” counts are zero by construction, not evidence.
6. **Verify-tier shift.** Screen and verify meshes disagree by up to ~0.12° on replayed pairs with
   verify usually lower; old 570c moved +0.48° H RMS between tiers. The finalist `e914` is
   **screen-only**, so its 1.791° carries a tier uncertainty of roughly ±0.3–0.5° until verified.
7. **Old designs lack generator identity.** Pre-v11 `design.json` has no `generator` key; the
   archaeology compares replays, not reconstructed CAD. Old `response.npz` also lacks `z_throat`,
   so loading for them comes from `metrics.json`/`status.json`, not replay.
8. **Three loading definitions are not interchangeable**: 900–5600 Hz (F), 700–900 Hz (B2), and
   800–1100 Hz (owner Home goal). The compact 1065 Hz `f_load` is the only statement this audit
   makes about its product crossover.
9. **Installed scores are proxies.** Unit acceleration on a cone surface, fixed pose, no box air,
   motor, compression driver, distortion or headroom; `L_spk` is an equalised 300–8000 Hz adaptation;
   the >4 kHz octave is a splice. Convergence is not established (nulls move up to ~16 dB under
   refinement). No installed case passes SYS-18, and SCREEN_ONLY is never a pass.
10. **Queue economics are reconstructed.** The queue ledger dedupes resume chains by `job_id` and
    run directory; its 121.21 GPU-h month total and the run ledger’s 316.4 solve-hours measure
    different things (queue occupancy vs summed solve seconds). Both are reported; neither is
    “the” answer. Queue-log timestamps are ET (UTC+5).
11. **Exit status is not acoustic success.** 357 of 1301 exit-0 jobs wrote no valid row. The
    queue lane counted rows, not exits. This audit did the same.
12. **No new thresholds were invented.** The 4.0° compact gate, 3.0° Home gate, SYS-18 and the
    corridor come from the campaign/owner documents cited in `02`/`03`. The low/high-half drift is
    a diagnostic, not a gate.
13. **Cost model is a measured proxy.** 31.2 s/screen solve and 2.165 h/250-eval run come from the
    winning run’s own status files; a different mesh, balloon or band changes them. `04` marks the
    derived numbers INFERRED.

## 5. What would change the verdict

| finding | effect |
|---|---|
| verify-tier `e914` worst > 2.6° | weakens the “material improvement” claim to “probable”; Tier 1 stops |
| a pre-2026 screen design replayed < 2.0° both-corridor | breaks the “December transition” claim; not found in 451 |
| a 10-inch installed case scoring worse than its 12-inch sibling | breaks the 10-inch policy in `04`; all five stored pairs say otherwise |
| any installed case passing SYS-18 | promotes evidence level C; none exists in 64 cases |
| a persisted `score.json` disagreeing with the CHECKIN table | invalidates `03` §2; the 13-case replay matched to 4 dp |
| `best.json` disagreeing with a fresh search minimum | would reopen the stale-best finding; 0 disagreements in 1221 runs |

## 6. Evidence hygiene notes

- All quoted JSON keys and file:line references were read from the frozen tree; no value in this
  package is typed from memory without a citation.
- The audit’s own failing drafts and fixes are kept in `commands.log` rather than hidden: an
  audit that only reports clean runs is harder to trust.
- The three sub-agent outputs are treated as **REPORTED** until the coordinator reproduced their
  headline numbers; §2 of `03` and §3 of `01` are the reproductions that passed.
