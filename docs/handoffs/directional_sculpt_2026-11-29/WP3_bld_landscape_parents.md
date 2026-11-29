# WP3 — Native BLD → landscape parents (plan ticket T1; owner brief §1). CPU only, no git, no GPU.

**Read first:**
- the owner brief `docs/research/typologies/rx_freestanding_2026-11-28/07_OWNER_PROGRAM_BRIEF_2026-11-29.md` §1–§2;
- the plan §2 "T1";
- the knowledge card `docs/knowledge/typologies/directional_sculpt_rx.md`;
- the v2 kernel docstring in `hornlab_search/design/generators/_directional_sculpt_v2.py` (angular laws, `return: {native: true}`, entry adaptation);
- the R4_entry / R5_entry cases in `examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml`.

**Goal.** Develop the verified native BLD recipe (the R4_entry spec: a0 = 8 − 35 sin⁴p signed throat angle, 36 mm driver-matched 2° entry, BLD k/q/r/m/b) into landscape RX34-class parents using ONLY the existing v2/v3 YAML laws.
- No new generator, no STL stretching, no CAD re-sectioning.
- Answer the owner's question: **do the native parameters already give the geometric authority we need?**

## Tasks
1. Write `examples/typologies/directional_sculpt_bld_landscape_2026-11-29/bank.yaml`, with each step's `control:` set to the previous step:

| Step | Change |
|---|---|
| L0 | R4_entry unchanged (must reproduce the saved R4_entry mesh SHA from `runs/directional_sculpt_v3_2026-11-28_r2/R4_entry`) |
| L1 | `size_to` 416 × 290 by superellipse a/b only; BLD a0 law and native return untouched |
| L2 | L1 + `front_plane` 204 |
| L3 | L2 with the independent rounded return ρ30 / end 200° / blend 12 (E6 values), with `size_to.sizing_return` = **P2b**. L2 is **P2a** (native rollback). |
| L4 | L3 + body anchors toward 80 × 50 (`a` anchors [30, 28.5, 26, 22, 20], as in the RX bank defaults), keeping the BLD a0 throat law |

2. Build with the tool that built R4_entry: `tools/geometry/directional_sculpt_v3.py <bank.yaml> --out runs/directional_sculpt_bld_landscape_2026-11-29` (mesh defaults: EPW 6, f_max 8 kHz, throat 0.5). If a native-return step cannot be built by v3, say exactly why and fall back to the v2 tool for that step only.
3. Write `tools/geometry/directional_bld_landscape_report.py`. Per step vs its control and vs E6, report:
   - realized min r/r0 and waist ψ/z;
   - orthogonal opening at the waist;
   - outer W×H×D and front aperture;
   - section-area monotonicity and min A/A0;
   - hull ratio;
   - deviation/authority (the v2 tool's `deviation`/`authority`);
   - neck aspect (`_directional_throat_v1.neck_descriptors` on the dense rows).
4. Render the full-horn views (the v2 render tool in `scratch\vizenv`; its manifest needs `status`, `group`, `descriptors`) and atlas plates (the v2 atlas tool) for L0–L4, E6 and R4_entry at one fixed scale.
5. Write `docs/evidence/directional_sculpt_bld_landscape_2026-11-29/README.md`:
   - which BLD features survive landscape sizing;
   - which parameter, if any, is missing for 80 × 50 development;
   - whether P2a/P2b are viable parents (envelope, monotone area, driver match, shell clearance);
   - every refusal, verbatim.

## Deliverables
- The files listed under WP3.
- A list of built case ids with full mesh SHA256.
- Request to the orchestrator: a screen + L3 sweep night for L2 (P2a) and L3 (P2b) **after WP2 lands** (they need control-aware admission).
- Do NOT write nights yourself unless WP2 is already merged.
