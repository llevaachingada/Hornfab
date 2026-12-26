# Proposal: a 16 kHz tier for the directional-sculpt (RX throat) lane

> **Proposal, never approved.** Status checked 2026-12-26: [register](../handoffs/README.md).

**Status: PROPOSAL for the owner's decision, 2026-11-29 (WP5). Nothing here changes a cap, a brief, a scorer, a
mesher guard or a solver path.** CPU-only work: the meshes in §2 were built, no solve was run.

Owner-only items this document is asking about (kickoff §"STOP AND ASK"): **the DOF cap**, the **solve identity**,
and the **frequency list**. The lane cannot adopt any of them without that answer.

---

## 1. The four facts this rebuilds on (re-measured, not assumed)

| Fact | Status | Measured value |
|---|---|---|
| 8 kHz meshes at EPW 10 / throat 0.75 meet 12 kHz EPW 6 sizing | **confirmed** | EPW 10 / 8 kHz mouth res **4.2875 mm** (ladder `case.json`) vs 12 kHz EPW 6 = **4.764 mm**; the rung is *finer*. Not adequate for 16 kHz (needs **3.573 mm**). |
| The CUDA mesh budget guard is `FMAX_MESH_DOFS = 8900` | **confirmed, and it is not the only one** | `solve_sculpted_v11.FMAX_MESH_DOFS = 8900` P1 nodes is imported by `solve_directional_convergence.admission`; the **screen** admit path is tighter: `solve_directional_vneck_screen.DOF_CAP = 5000` P1 nodes. |
| The 16 kHz half model was 42–47 k triangles in the v2 pilot | **higher on these parents** | E6 **60 415**, H_only **53 944** triangles at EPW 6 / ts 0.5 (ts 0.75 → 52 783 / 49 728). The pilot figure is a lower bound for other parents, not a budget. |
| The mirror-plane guard refuses many fine quarter meshes | **confirmed, and worse than "many"** | E6 quarter is refused at **12, 14, 15 and 16 kHz**, at throat scale 0.4/0.5/0.6/0.75/1.0 and EPW 5/5.5/6. H_only builds only at `throat_res_scale 1.0` (EPW 6) or EPW 5. The guard is **not monotone** in resolution: E6 builds at EPW 10 / 8 kHz (4.29 mm) but is refused at 12 kHz EPW 6 (4.76 mm). |

Cause of the quarter refusal: the H pinch sits on `psi = 0`, which **is** the quarter model's `y = 0` mirror plane, and
the pinned mesher refuses triangles lying entirely in that plane. The half model (mirror plane `x = 0` only, quadrants
`14`) makes `y = 0` interior — same surface, no crease on a symmetry plane. The half grids used here reproduce the
quarter rows to 2.84e-14 mm (max drift), and the quarter EPW 6 / 8 kHz rebuild reproduces the archived screen mesh
SHA256 exactly (`483d3268…` E6, `7698c56f…` H_only), so the route is pinned before the 16 kHz numbers are trusted.

## 2. What a 16 kHz mesh costs (CPU, measured)

Full table with SHAs, refusals and artifact paths: [`scratch/hf16k_tier_2026-11-29/MESH_TABLE.md`](../../scratch/hf16k_tier_2026-11-29/MESH_TABLE.md).
Config: `fav8__k1_cd_polish.yaml` (`dof_cap_verify: 24000`, `dof_per_triangle: 0.51`); `dofs = max(0.51 × tri, P1 nodes)`.

| Route | E6 triangles / nodes / dofs | H_only triangles / nodes / dofs | Verdict |
|---|---|---|---|
| quarter, EPW 6, 16 kHz, ts 0.5 | **refused** (29 plane triangles) | **refused** (1) | no |
| quarter, EPW 6, 16 kHz, ts 0.4 / 0.6 / 0.75 / 1.0 | **refused** (41 / 4 / 2 / 1) | refused / refused / refused / **meshed 21 528 / 10 995 / 10 995** | case-dependent |
| **half, EPW 6, 16 kHz, ts 0.5** | **refused: 60 415 tri, 30 509 nodes, 30 812 dofs** vs cap 24 000 | **refused: 53 944 tri, 27 246 nodes, 27 512 dofs** | cap must move |
| half, EPW 6, 16 kHz, ts 0.75 | refused: 52 783 / 26 665 / 26 920 | refused: 49 728 / 25 116 / 25 362 | cap must move |
| half, EPW 5, 16 kHz, ts 0.5 | **meshed 46 629 / 23 588 / 23 781** (219 dof headroom) | **meshed 40 083 / 20 279 / 20 443** | builds, but EPW 5 is *not* a 16 kHz claim |
| half, EPW 4.5, 16 kHz, ts 0.5 | meshed 39 420 / 19 967 / 20 105 | meshed 34 249 / 17 348 / 17 467 | 12 kHz-adequate only |
| half, EPW 6, **8 kHz** (reference) | meshed 19 789 / 10 066 / 10 093 | meshed 19 802 / 10 073 / 10 100 | already over both admit caps |

Mesh CPU time is 3–17 s per case, so meshing is free relative to a solve.

## 3. Expected solve cost (estimates, from measured lane anchors)

Measured, same path the tier would use (`beat_cuda`, `cuda_fused: true`, 512-point balloon, one call per frequency):

| anchor | mesh nodes | frequencies | solve_s | s/freq | peak VRAM (memwatch) |
|---|---:|---:|---:|---:|---:|
| screen, 8 kHz, quarter | 4 195 | 18 | 34.3 | 1.9 | **298 MiB** |
| 4–12 kHz sweep, quarter EPW 8 | 6 336 / 6 385 | 23 | 129.8 / 139.2 | 5.6–6.1 | — |
| 4–12 kHz sweep, quarter EPW 10 ts 0.75 | 8 423 / 8 460 / 8 486 | 23 | 113.9 / 107.5 / 108.0 | 4.7–5.0 | **746 MiB** |

Per-frequency cost does **not** scale monotonically with nodes in this band (6.3 k nodes can be slower than 8.5 k —
GMRES iteration count dominates), so the node extrapolation below is a band, not a curve.

VRAM model fitted to the two fused-path points: `peak ≈ 157 MiB + 8.31e-6 × nodes² MiB` (298 @ 4 195 and 746 @ 8 423
both fit within 5 %). **[inferred] above 8.4 k nodes.**

| candidate tier | nodes | VRAM [inferred] | 13 freqs, 8–16 kHz [inferred] |
|---|---:|---|---|
| quarter 16 kHz, H_only ts 1.0 (the only quarter that builds) | 10 995 | ≈ 1.2 GiB | 2–3 min |
| quarter 16 kHz, E6 (if the plane guard were fixed; est. half ÷ 2) | ≈ 15 300 | ≈ 2.1 GiB | 3–6 min |
| **half 16 kHz EPW 6, H_only** | 27 246 | ≈ 6.2 GiB | 7–18 min |
| **half 16 kHz EPW 6, E6** | 30 509 | **≈ 7.7 GiB** | 9–22 min |

Time band = per-frequency 4.9 s at 8.4 k nodes × nodes^1.5…2 × 1.2–1.6 (8–16 kHz samples cost more than 4–12 kHz).

**Card context (measured, `TOOLCHAIN.md` M2/M3):** on this 8 GB RTX 4060 Laptop the *unfused* path OOMs at a
quarter-domain 15 739 dofs and 9 193 full-domain dofs (peak ≈ 7.8 GB at 8 941 quarter dofs). The *fused* path the lane
uses now is ~10× leaner in VRAM (746 MiB at 8 423 nodes), which is why 8.4 k nodes is routine today — but the model
says E6's 16 kHz half mesh lands within ~0.3 GiB of the card's **total** capacity, before the desktop and any other
lane's baseline. **That is a probe, not a planning number.**

## 4. Recommendation

**Adopt one tier, report-only, finalist-only: half model, EPW 6 at `f_max` 16 kHz, `throat_res_scale` 0.5, 8–16 kHz at
1/12 octave (13 frequencies), no J.** It is the only 16 kHz mesh that builds on the control (E6) as well as on the
best current variant, and it is finer than every mesh the lane has solved (3.573 mm vs 4.288 mm).

Why not the cheaper quarter tier: it does not build on E6 at any EPW/throat setting tried, so it cannot produce the
control's 16 kHz numbers. If the owner prefers it anyway, the prerequisite is a real fix to the `y = 0` plane defect
(never a guard removal), which is a separate mesher ticket; §3 says it would be 3–6× cheaper in VRAM and ~3× in time.

Why "report-only": the tier has a different mesh symmetry, resolution and frequency list, so its numbers are a **new
solve identity** and its J is not comparable with 8 kHz screen J. Use it for gate metrics on finalists (widths, DI,
first node, HF beam), the way the 4–12 kHz sweep is used today.

Precondition (one GPU probe, ~10 minutes, before any tier work): solve the **8 kHz half mesh of E6** at 5 frequencies
(8, 10, 12, 14, 16 kHz). That single job measures fused-path VRAM at 10 066 nodes, the half-vs-quarter symmetry delta
(against the already-measured quarter 4–12 kHz sweep), and the 8–16 kHz per-frequency cost. If it OOMs, the tier's
ceiling is EPW 5.5 half (epw² scaling: ≈ 25.6 k nodes, ≈ 5.5 GiB, 3.90 mm) and the 16 kHz claim is withdrawn in favour
of a "12 kHz-plus" label.

## 5. Owner decisions needed

- [ ] **DOF cap.** Raise `dof_cap_verify` (and `dof_cap_final`) from **24 000** to **32 500** for the 16 kHz tier, or
      add a tier-specific cap (E6 needs 30 812 dofs; H_only 27 512). *Nothing else can build the EPW 6 half mesh.*
- [ ] **Solve identity.** A new admit path (or raised constants) for the tier: today `DOF_CAP = 5000`
      (`solve_directional_vneck_screen`) and `FMAX_MESH_DOFS = 8900` (`solve_directional_convergence`) both refuse
      even the **8 kHz** half mesh (10 066 nodes). Proposed: a `hf16k` admit with a 32 500-dof / 31 000-node limit,
      its own solve hash, `score=False`, frozen 13-frequency list.
- [ ] **Frequency list.** Adopt 8–16 kHz at 1/12 octave:
      `8000, 8485.28, 8980.20, 9514.28, 10079.37, 10679.97, 11313.71, 11988.86, 12702.75, 13459.70, 14273.13,
      15127.27, 16000` Hz. (The existing HF sweep is a different list: 4–12 kHz, 23 points, solve hash
      `14daeb1450c9`.)
- [ ] Authorize the §4 probe once the cap/identity exist, and state whether the tier applies to finalists only
      (recommended) or to a cohort.

## 6. Risks and unknowns

1. **E6's 16 kHz half mesh may not fit the card.** 7.7 GiB estimated vs 8 188 MiB total; the probe decides. Budget
   the fallback (EPW 5.5 / no 16 kHz claim) before promising HF numbers.
2. **Half vs quarter is a real acoustic change**, not just a symmetry flag: the H-plane crease is interior in the
   half model. M6 measured full-vs-quarter differences up to 0.497 dB at 6 kHz on an edge-resolution mesh, so expect
   a few tenths of a dB through the band; the tier must not be mixed with quarter-model sweeps.
3. **One GPU, one solve.** Each tier solve is 0.1–0.4 h and holds ≥ 6 GiB — it collides with any other lane's worker,
   stale Julia host or a second agent's solve (`TOOLCHAIN.md` M2 warning). Run it as a one-job night with
   `HORNLAB_GPU_LOCK=refuse`, VRAM baseline recorded, and no cohort work beside it.
4. **Mesh adequacy is asserted, not proven.** EPW 6 at 16 kHz is the repo's rule of thumb; no convergence ladder exists
   above 12 kHz on these parents (the quarter route cannot build one). The tier's first use should include the usual
   ±3° / ±0.25 dB / ±0.5 dB ladder tolerance against whatever second rung the owner authorizes.
5. The 16 kHz half mesh is **not** the same surface the CMA rows were scored on (see 2); a CANDIDATE promoted to the
   owner must carry the half-model 16 kHz numbers as a separate, labelled row.

## 7. Reproduction (CPU only, no GPU)

```powershell
.venv\Scripts\python.exe -B scratch/hf16k_tier_2026-11-29/build_meshes.py   # 12 routes, 6 meshed / 6 refused
.venv\Scripts\python.exe -B scratch/hf16k_tier_2026-11-29/frontier.py       # 22 routes, 6 meshed / 16 refused
```

Both read only `runs/directional_sculpt_v3_2026-11-28_r2/E6_replay`, `runs/directional_sculpt_throat_bank_2026-11-29_wave1/H_only_r10p5`
and the v3 bank; they write only under `scratch/hf16k_tier_2026-11-29/`. The half-model mirroring is in
`build_meshes.half_rows` (documented in the file): the overlay kernel takes `psi ∈ [0, 90]` and cannot be applied to
negative azimuths, so the half model is the finished quarter rows mirrored, not the kernel re-applied.
