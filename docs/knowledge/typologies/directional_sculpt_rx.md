# Directional sculpt, RX-style free-standing horn (continuous directional flare, throat relief, rounded return)

- **Throat work:** read [throat_constriction.md](throat_constriction.md) and the [geometry log](../GEOMETRY_LOG.md) first; log every shape change there.
- **Status:** navigation summary and lessons, 2026-11-28. **LABELED HYPOTHESIS / screening evidence only.**
  - Historical 2026-11-28 status: not registered; no production optimizer exposure.
  - **Local checkout correction 2026-11-30 (not release status):** V1/V2 registered for CMA; V2 has completed real screen runs.
    V3 and V4 are registered; V3 geometry/mesh evidence is not acoustic validation.
    V2/V3 have no registered BO closed-surface provider in the inspected working tree.
    V4 has a provider and bounded pool evidence, but full study identity/replay/refit is
    not established. V4 calibration was active at review; no acoustic verdict here.
    All cited solves are ideal-source, quarter-symmetry BEM. See [targeted hardening](../../handoffs/directional_sculpt_2026-11-29/12_TARGETED_REPO_HARDENING_2026-11-30.md).
  - Supersedes the "localized throat bump" reading of [throat_sculpt.md](throat_sculpt.md) for this lane.
- **Product reference:** AudioHorn RX-Shape (RX34 envelope ≈ 416 × 290 × 207 mm, HF1440, 750 Hz crossover; RX28 ≈ 337 × 230 × 153 mm).
  - The vendor publishes no throat, return or rear geometry. We build an original horn, not a replica.
  - The owner's photo (`docs/research/typologies/rx_freestanding_2026-11-28/references/01_owner_target.png`) is visual intent only.
- **Owner intent** (owner corrections are binding):
  - a round 36 mm driver interface;
  - smoothly rounded H constrictions that continue toward the face;
  - an **outward** V relief/channel on the upper and lower walls. It is *not* an inward V delay tube: the V-neck V14/V21/V26 arm is deprioritized. Owner D-1 (2026-11-29): V-side constrictions may be run as labelled **study-only** mechanism arms (`STUDY_` prefix), never as RX candidates;
  - a controlled diagonal transition;
  - an integrated rounded termination.
- **Target brief:** Home-700 v11 `examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml` (80° H × 50° V, 700 Hz, HF1440). The eventual HF goal is 16 kHz.

## Construction (what exists)

### Kernel and builders

| Piece | Role |
|---|---|
| v2 kernel `hornlab_search/design/generators/_directional_sculpt_v2.py` (schema `directional-sculpt-v2`) | Independent per-azimuth R-OSSE laws (`angular_law`: anchors at 0/22.5/45/67.5/90° via exact cos 2kψ interpolation; superellipse; pinch; mirrored lobes), C2 driver-matched entry, corrected slot map, per-row front-plane alignment, curvature-blended rounded return. |
| Bank builder | `tools/geometry/directional_sculpt_v2.py` |
| v3 | `_directional_sculpt_v3.py` (seam and continuous-return trial; entry-repaired R4_entry/R5_entry) |
| Relief builder | `tools/geometry/directional_sculpt_relief.py` (V scoops; fixed V outer shell) |
| Photo builder | `tools/geometry/directional_sculpt_photo_throat.py`: V C2 channel at 4/18/28/36 mm, up to ≈3.1 mm outward; H waist 10.5 mm at 32 mm; `long` adds −2.2 mm at 68–105 mm. The outer shell is recomputed. |

### Frozen control and banks

| Item | Location / value |
|---|---|
| Frozen control **E6_replay** | `runs/directional_sculpt_v3_2026-11-28_r2/E6_replay/`, mesh SHA256 `483d3268…be4a`; outer ≈ 411 × 292 × 209 mm |
| Banks | `runs/directional_sculpt_{v2,v3_2026-11-28_r2,relief,photo_throat}_2026-11-28/`. Configs under `examples/typologies/directional_sculpt_v{2,3}_2026-11-28/`. Do not overwrite saved banks. |

### Slot-map defect (v1) and its fix

- v1 `|cos(π/2)|^4 = 1.4e-64 ≠ 0`, and its quintic is not the identity as D → 0.
- So H-only slots also delayed V. The v1 S_* slot pilots are **confounded**; see `docs/evidence/throat_sculpt_anatomy_2026-11-28/`.
- The v2 `slot_map_v2` snaps to the identity and leaves the orthogonal row bit-identical.
- v1 historical identities are unchanged.

## Acoustic results (matched screen: solve `ca3243f60c10`, 18 freqs 250–8000 Hz, 16×32 balloon at 10 m)

| Case vs E6 | J v11 | Where it acts |
|---|---|---|
| E6_replay | 8.120 | reference |
| V_scoop_1 / 1p6 / 1p6_H_soft | 8.034 / 7.978 / 8.006 | only 4–8 kHz; V −6 dB +0.7 to 1.35°, DI −0.1 dB |
| V_channel | 7.842 | 8 kHz pattern inversion (V −3 dB 45.7° > H 39°, axis −1.2 dB) |
| **V_channel_H_round** | **7.445** | H wider at 5.3–7.5 kHz (real); see HF sweep below |
| V_channel_H_long | 7.542 | like H_round, weaker |

- **Mesh-converged at the screen frequencies:**
  - Ladder EPW 6 / 8 / 10: worst drift 0.23° width, 0.03 dB DI, 0.02 dB axis.
  - ΔJ (H_round − E6) = −0.675 / −0.656 / −0.649.
- **HF sweep 4–12 kHz** (solve `14daeb1450c9`, 23 freqs, L2 vs L3 within 0.19°). H_round:
  - holds H −6 dB at 66–70° from 5.3 to 7.5 kHz, where E6 collapses 66 → 61°;
  - has a transition at 7.5–8.5 kHz;
  - **moves E6's 9–10 kHz narrowing (beaming) down to 8.5–9 kHz and deepens it** (9 kHz: V 27°, DI 17.9 dB, axis +2.2 dB).
- The 8 kHz-topped screen cannot see that, and part of its J gain was where the single 8 kHz sample fell.
- Evidence: [photo screen + convergence + sweep](../../evidence/directional_sculpt_photo_screen_2026-11-28/README.md), [relief](../../evidence/directional_sculpt_relief_2026-11-28/README.md), [v3](../../evidence/directional_sculpt_v3_2026-11-28/README.md), [v2 atlas/fidelity](../../evidence/directional_sculpt_v2_2026-11-28/).

## Lessons (apply to any HF throat-sculpt typology)

1. **Throat sculpts act above the throat's first non-plane region.** For an 18 mm rigid duct, m=1 ≈ 5.6 kHz (expanding horns differ). Below about 5 kHz every variant here is identical within 1° and 0.1 dB. Judge them on ≥ 12 kHz data, never on an 8 kHz-topped screen.
2. **One screen sample can sit on a narrow transition.** Before calling a gain real, sweep about 1/12 octave around and above the screen top. This mirrors the 2026-11-23 finding that "detection is not demotion" ([screen_12k](../../evidence/screen_12k_2026-11-23/ADOPTION_DECISION.md)): J barely penalizes HF beam collapse.
3. **Read the full balloon, not J.**
   - Use `python -m tools.analysis.directional_report <response.npz> --out … --band … --target-ellipse 80 50 0` per response.
   - Then `tools/analysis/directional_cohort_compare.py` (cohort table/plots, Δ vs control), `directional_convergence_compare.py` (mesh ladder vs predeclared tolerances) and `directional_hf_sweep_compare.py`.
   - Check the axis level: a "wider" pattern with an on-axis dip is not better control.
4. **Mesh convergence recipe:**
   - Re-mesh the *saved* `rows.npz` with `tools/geometry/directional_convergence_meshes.py`. The EPW 6 rebuild must be byte-identical to the screen mesh, which proves the route.
   - The pinned mirror-plane guard refuses many EPW values (9, 11–13 here). Keep it and pick the levels that build; never remove the guard or edit `.venv`.
   - A coarse 8 kHz-sized mesh at EPW 10 already meets 12 kHz sizing, so it serves for HF sweeps.
5. **Solve runner:**
   - `tools/geometry/solve_directional_vneck_screen.main(variant_root, output, mesh_hashes, freqs_hz=None, score=True)`, with thin wrappers per bank (`solve_directional_{relief,photo}_screen.py`, `solve_directional_convergence.py` [`--hf-sweep`]).
   - Always `--check` first, set `HORNLAB_GPU_LOCK=refuse`, and launch from **PowerShell**: from Git Bash the memwatch child lost `numpy`.
   - Never re-solve the control; reuse its saved response.
6. **Trace fields:**
   - `hornlab_search.solve.traces.field_from_traces` matches the stored far field to 2.4e-4 dB / 0.0017° at 12 kHz when the observation **distance equals the solve's** (2 m on `runs/m3_wp5a`, 10 m on this cohort).
   - Mask points within about 1.2–2.5 mm of the wall.
   - Planes: `tools/analysis/directional_field_planes.py`.
7. **Identity hygiene:**
   - Refined meshes retessellate the source cap (+0.3–0.8 mm² toward π·18²). Record it and match the cap between the cases at each level.
   - The photo cases recompute the outer shell, whereas the relief scoops keep it fixed. Do not conflate exterior boundary conditions.
   - `min_self_approach_grid_proxy_mm` is not shell thickness.
8. **Fixtures:** `preview.build(...)` returns 7 items; `info` is index 4.

## HF16K continuation (2026-12-01)
The 16 kHz extension of this lane (native signed-a0 Track B, V5gd X sections on H-major parents, V-rate coupling,
throat delay/extension, driver interface) lives in `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/07_HANDOFF_2026-12-01_PM.md`.
Key lessons: realised waist width sets 12.7-16 kHz H (KH-024); deep V-wide waists add a 9.5-12 kHz event (KH-025);
V opening rate moves all planes (KH-026); shape rules are diagnostics, not refusals (V5gd).

## Continuing the lane

Program (owner brief, 2026-11-29): multi-parent mechanism study (E6, BLD-landscape, sculpted R-OSSE, compact CD, slow-flare, RX28), campaigns A–E, evidence ledger. See [plan](../../plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md) and [brief](../../research/typologies/rx_freestanding_2026-11-28/07_OWNER_PROGRAM_BRIEF_2026-11-29.md).


The procedure for the next waves is the [orchestrator runbook](../../research/typologies/rx_freestanding_2026-11-28/06_ORCHESTRATOR_RUNBOOK.md), and the skill is `hornlab-directional-sculpt`. Tools:

| Step | Tool |
|---|---|
| Build | `tools/geometry/directional_sculpt_throat_bank.py`. YAML terms `v_channel`, `h_waist`, `h_soften`, `h_tail`, `h_extension`, `diagonal`. Reproduces the legacy photo bank and E6 bit-for-bit. |
| Queue | `directional_wave_queue.py` |
| Solve | `solve_directional_bank.py` |
| Gates | `tools/analysis/directional_wave_gate.py`, with thresholds predeclared 2026-11-29 |
| Neck probe | `directional_axis_probe.py` |
| Next wave | `tools/geometry/directional_wave_next.py` (coordinate pattern search) |

**Mechanism (corrected 2026-11-29 01:15 EST by wave 1; supersedes the "neck ellipticity" reading of 00:10):**
- **Measured (photo case):** the trace field shows an on-axis node in the neck (−10.8 dB at z 32 mm at 8.5 kHz; −13.3 dB at z 48 mm at 9 kHz). E6 stays ≥ +1.3 dB at every frequency. Field planes and axis probe: `docs/evidence/directional_sculpt_photo_screen_2026-11-28/field_planes/` and `axis_probe_hf_sweep.json`.
- **Measured (wave 1, gate 2):**
  - **Every variant WITH the outward V channel** has the node at 8482 Hz. That holds for waist radius 10.5, 11.0 and 11.4 mm, waist z 24/32/44 mm, diagonal ±1 mm and the clean extension.
  - **`H_only_r10p5`** has the same 10.5 mm waist and the same neck aspect (2.467) but no V channel, and it has **no node** up to 12 kHz. It gives +3.5° H at 5.3–7.5 kHz, DI 16.5 dB at 8–10 kHz (E6 16.1) and an axis deviation of 0.43 dB. It fails only G3, by 0.1°.
  - The aspect ratio therefore does **not** predict the node. **The V channel (z 4–36 mm, ≈3.1 mm outward) does.**
- **Inferred, open:** the near-cylindrical outward V section (slope 0.035 between 18 and 28 mm) behaves like a short resonant duct segment or step, which couples a transverse mode at about 8.5 kHz.
- ~~**Decisive check still missing:** `V_channel` alone (screen-solved, never swept).~~ **DONE 2026-11-29 12:34:** `V_channel__epw10_ts1` swept (4–12 kHz, EPW 10/ts 1.0, `ds_vchannel_sweep3_2026-11-29` after two hygiene retries): **node 8482.26 Hz, fail G1,G2,G3,G4,G5**. The V channel alone carries the neck mode.

## Wave log (one line per wave; newest last)

| Wave | Bank | Built | Screen best ΔJ | CANDIDATEs | Incumbent after | Notes |
|---|---|---|---|---|---|---|
| photo (11-28) | `runs/directional_sculpt_photo_throat_2026-11-28` | 3/3 | −0.675 (H_round) | 0 (H_round fail G1,G3,G4,G5) | V_channel_H_round | mode trap at the waist |
| 1 (11-29) | `runs/directional_sculpt_throat_bank_2026-11-29_wave1` | 8/10 (2 inward refused) | −0.738 (Hr10p5_z44); all 8 ≤ −0.40 → all PROMOTE | 0. **H_only_r10p5 fails only G3 (by 0.1°)**; all 7 V-channel arms fail G1,G3,G4,G5 (node 8482 Hz) | H_only_r10p5 | **the V channel carries the neck mode**; H waist alone is node-free; CMA campaign A (H-only) launched |
| decisive (11-29) | `ds_vchannel_sweep3_2026-11-29` | — | — | `V_channel__epw10_ts1` **fail G1,G2,G3,G4,G5, node 8482.26 Hz** | — | V channel alone carries the neck mode (card open item closed) |
| cmaA1 (11-29) | `runs/directional_sculpt_throat_bank_2026-11-29_cmaA1` (12 = top 4 × 3 CMA runs, tranche 1) | 12/12 | −0.46…−0.50; all PROMOTE | **0 — all 12 fail G3 only** (H beam 52.4–53.1° vs E6 57°; node-free, DI/axis pass) | unchanged | 8 kHz CMA J trades gain into HF beaming; tranche 2 runs in the owner-widened box |
| vocab pilot (11-29) | `runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab` (10 v2-term arms; 7 promoted at gate 1) | 10/10 | −0.686 (aw60); 7 ≤ −0.17 → PROMOTE | **3 CANDIDATEs: `vw_aw60` (+7.9°, beam 56.0°), `vw_ff_m0p6_r45` (+4.6°, 55.1°), `vw_ff_p0p6_r0` (+3.9°, 55.8°)** — node-free, DI/axis pass; `vw_ff_p0p6_r45` fail G3; ext_mid/ext_body fail G3,G4 with a 10089 Hz node; STUDY fourfold rot-0 (V-inward) fail G3,G4 | aw60 (pending §5 convergence) | **angular width + fourfold decouple gain from beaming** — the v1 3-knob space could not; §5 L2 convergence + §7 packet before owner review |
| cmaA2v2 (11-30) | `runs/directional_sculpt_throat_bank_2026-11-29_cmaA2v2` (8 = top 4 × 2 A2_v2 runs, 9-knob v2 box, σ0 0.117) | 8/8 | −0.567…−0.919; all PROMOTE | **8/8 CANDIDATEs, all §5-converged** (L2 deltas ≤ 0.1°/0.1 dB): best `cma_b5869a_e42/e44` **+11.6° gain, H beam 59.2–61.4° = wider than E6**; diagonal −0.7…−2.8 on every finalist, width 40–54°, fourfold 0.06–0.35; ext ≈ 0, z ≤ 44.5, no pinning | 8 converged (review pending) | the unlocked vocabulary inverts the gain-vs-beaming trade; DI cost 0.3–0.6 dB; addendum `docs/evidence/directional_sculpt_vocab_pilot_2026-11-29/cmaA2v2_addendum.md` |

Production CMA (2026-11-29): `directional_throat_v1` is a registered family (`family_registry.py`). Campaign A smoke `runs/20261129T061809Z-screen-47791b` gave 4/4 ok, J 7.597 at the H_only start (production mesh EPW 8), ≈ 50 s/eval. Tranche 1 (`dt_A_tranche1_2026-11-29`, 3 × 40) was running at that historical checkpoint. CMA→lane round trip is bit-identical (eval 0 = wave-1 `H_only_r10p5` mesh `7698c56f…`). Metric-BO task `dt_A_honly__home700_v11cd` is registered; 100 compatible rows is an operational floor, not BO authorization (runbook §13). Ledger: `docs/evidence/directional_sculpt_ledger/`.

## Open items (in order)

1. Attribute the cause of the 8.5–9 kHz narrowing with trace planes (in progress: `docs/evidence/directional_sculpt_photo_screen_2026-11-28/field_planes/`). Then try an H pinch that keeps the 5.3–7.5 kHz gain without moving the narrowing: waist position/length, angular crest width, diagonal compensation.
2. Build a clean same-precursor long/short H pair (the current `long` changes 32–68 mm too), and a ± diagonal-compensation arm.
3. Odd modes and a real driver source: the quarter model with an ideal piston cannot test them.
4. Integration (owner/integrator):
   - dispatch registration moved to the registry (2026-11-29); preserve the approved
     rows_bb replay allow-list and finish capability-specific BO identity validation;
   - an HF screen identity (see `docs/plan/HF_SCREEN_10K_PROPOSAL_2026-11-28.md`);
   - full 3D shell clearance before fabrication.

## Related body-relief evidence (2026-12-10; different mechanism)
[KH-045](../claims/KH-045_signed_body_sculpt_screen_tradeoff.md) and [literature/next protocol](../../evidence/fold_study_2026-12-10/RESEARCH_AND_NEXT.md) concern mid/late radial body folds beyond the source collar, not the RX throat-waist/slot mechanisms. KH-043 is the existing separate area compensation precedent; KH-044 constrains source claims above 9.26/11.62 kHz. Do not transfer the observed sign trend across these constructions.
