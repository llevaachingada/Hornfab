# WP8 — HF-floor-as-constraint screen identity (owner decision 2026-11-29 ~18:00). CPU only, no git, no GPU.

**Owner decision (chat 2026-11-29):** keep the v11 score; make HF beam collapse **infeasible** instead of
invisible. Form: opt-in HF-floor infeasibility key + the 10 kHz screen grid. Base document:
`docs/plan/HF_SCREEN_10K_PROPOSAL_2026-11-28.md` (read it first; §4 checks are mandatory).

**Read first:** that proposal; `hornlab_search/objective/versions.py` and the objective v11 scorer; the
search layer's infeasible machinery (`resample_strict`, outcome classes `invalid_geometry` /
`invalid_envelope` — find them in `hornlab_search/search/*` and the night runner's outcome taxonomy);
`tests/test_metrics_*.py` patterns; `tests/conftest.py` markers.

## Deliverables

1. **Brief variant** `examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd_hf10.yaml`
   — copy of the v11cd brief with: `target.band_hi_hz: 10000`; coverage_profile H and V anchors extended
   to 10 kHz (same corridor values); `objective.cd.band_hz: [700, 10000]`; `objective.cd.offaxis.band_hz:
   [2500, 10000]`; `solve.screen_grid: {lo_hz: 500, hi_hz: 10000, points_per_octave: 6}` (plus the
   existing `screen_extra_hz`). Nothing else moves.
2. **Opt-in HF-floor infeasibility key** in the scorer/search layer:
   - Semantics: over all *solved* response samples in 6–10 kHz, compute the minimum −6 dB H width and
     −6 dB V width; plus a DI excursion guard (max DI deviation from the 4–8 kHz DI trend, tolerance in
     the key's config). If `min_h_width < floor_h` or `min_v_width < floor_v` or the DI guard trips →
     the record is **infeasible** with a new outcome class (e.g. `invalid_hf_floor`), consumed by the
     existing `infeasible_penalty: resample_strict` machinery exactly like geometry refusals.
   - **J is untouched for feasible rows.** The key only decides feasible/infeasible; it never adds to J.
   - The key is OFF unless the config opts in (default off → every existing config and saved run
     reproduces bit-for-bit; add a test proving byte-identical J on E6_replay with the key off).
   - Floors live in the config (defaults proposed in the YAML comment; the owner tunes later): proposal
     starting point `hf_floor: {min_h_width_deg: 54.0, min_v_width_deg: 30.0, di_excursion_db: 1.5,
     band_hz: [6000, 10000]}` — justified against E6 (57/34 at 8 kHz) and wave-1 data in the card.
   - Screen mesh: when the key is on, the mesh f_max follows the brief's band_hi (10 kHz, EPW 6).
   - Respect the frozen contracts: additive config key, additive outcome class, no schema renames.
3. **Tests** (offline; `-p no:cacheprovider`):
   - key off → byte-identical E6_replay J and outcome vs before;
   - key on → a synthesized beam-collapsed response (H width pulled below the floor in 8.5–10 kHz) is
     infeasible `invalid_hf_floor`, a healthy response stays feasible with identical J;
   - DI excursion guard trips on a synthesized response;
   - the brief variant loads and its grid is 27-ish points ending at 10 kHz;
   - the search-layer plumbing: an `invalid_hf_floor` outcome triggers resample under
     `resample_strict` (unit-level, no solve).
4. **§4 check 1 (CPU):** re-score the saved 12 kHz-study responses truncated at 10 kHz
   (`docs/evidence/screen_12k_2026-11-23/…`): Spearman rank correlation of hf10-J vs the dense
   reference, and defects caught vs false alarms. Paste the numbers in the report.
5. **§4 check 2 (CPU):** run the HF floor over the photo-throat cohort responses
   (`runs/directional_sculpt_photo_throat_2026-11-28*/**/response.npz`, wave-1 screen + sweep
   responses) and the 2026-11-23 defect set: it must demote the known beam-collapse designs
   (V_channel_H_round, all 7 wave-1 V-channel arms) and must NOT flag E6_replay or the node-free
   H_only family. Print the per-case table.
6. **GPU request for the orchestrator (do not run it):** §4 check 3 — one cohort night under the
   variant brief. Hand me the exact night YAML path / command line (which bank, which solve recipe,
   expected cost per case) plus the acceptance criterion (measured cost ≤ 2.0× of the 8 kHz screen).

## Rules
- `.venv\Scripts\python.exe`; offline tests only (a GPU night is live).
- No git. Touch only: the new brief YAML, the scorer/search-layer files the key needs, new test file
  `tests/test_hf_floor_constraint.py`, and a small evidence dir
  `docs/evidence/hf_floor_constraint_2026-11-29/` (README with the §4 check-1/2 tables).
- Do NOT edit `01_CONTRACTS.md`, `objective/versions.py` version list semantics (adding a key is fine —
  it is opt-in and off by default), existing test assertions, or any brief other than the new variant.
- If the infeasibility plumbing cannot express an HF-floor refusal without changing a frozen schema,
  STOP and report the exact blocker instead of improvising.
- Report: what changed, test summary line, §4 check-1/2 tables, the exact GPU night spec for check 3,
  open risks.
