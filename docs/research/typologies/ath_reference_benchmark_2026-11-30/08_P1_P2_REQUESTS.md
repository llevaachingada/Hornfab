# P1/P2 solve requests — for owner review, NOT launched

2026-11-30. Nothing in this document has been run. No GPU lock was taken, cleared or deleted; the
GPU lane's stale holder from a finished `rd2c_home400B_cma` job was left untouched. All work so far
is CPU-only geometry, replay and scoring from stored artefacts.

## What is actually ready (and what is not)

| Candidate | Status | Native mesh | Notes |
|---|---|---|---|
| Tritonia (author parameters, 2026 syntax) | **ready** | 10 182 triangles / 5 093 dofs (`TRITONIA_2021/mesher/tritonia.msh`) | D36, L135, morph on; parity ≤0.06 mm |
| Tritonia as published (Ath 4.9) | blocked | – | Ath 4.9 executable unavailable |
| ATH CORE free-standing | **not buildable** | – | roundover + rear 3 + NAC refused; `sf` not evaluable |
| CORE wall-only reconstruction (`core_fit12`) | geometry only | 30 756 tri / 15 380 dofs | derived, no roundover/rear; wall-only parity not yet extracted |
| Tritonia-X, Slot, F/S/M, Sheeple, Asymmetric | source blocked | – | diyAudio challenge; no scripts |
| TwinRay 25-31-266 STEP | geometry reference only | – | STEP import path exists; no ATH script |
| ST260-BLD | existing archive | – | already has a measured-build study; not re-opened here |

Consequence: a "four external candidates" P1 as originally sketched is **not** available. The
honest P1 today is **one external design** (Tritonia) plus native controls, or a P1 that runs the
author surfaces through Boundary Lab's Ath import instead of our mesher.

## P1 — proposed (maximum 8 new screen solves, 18-frequency grid)

Scope: v11, brief `room_landscape_80x50_700_hf1440_v11cd`, 36 mm interface where applicable,
HF1440 ideal source 2° half-angle, fixed auto source cap, identical mounting, 8 kHz identity.

| arm | case | solve needed? |
|---|---|---|
| E1 | Tritonia native D36 (shared-application adaptation: throat 36 already, entrance angle adapted to 2° source) | **yes** (1) |
| N1 | FAV-001 `4140768780f0` | **no** — exact cache key `4140768780f0-8e78…-ca3243f60c10`, same brief |
| N2 | `ath_core_petal 2683984c802c` | **no** — 6 runs share the key, three `cached=true` |
| N3 | `ath_tritonia_v9 e0afacc68811` | yes (1) if a matched re-solve is required; otherwise use the stored v11cd row |
| N4 | `dt_parent_E6 64d805b58ad1` | yes (1) or stored row |
| C1 | CORE-equivalent **only if** the wall-only extraction passes the parity gate | yes (1), mesh must be imported, not native |
| R1–R3 | reserve for repeat/mesh-variation arms | up to 3 |

So the minimum new-solve P1 is **2 solves** (Tritonia adapted + one native control); a fuller
version is **4–5**.

Before any lock:

- `HORNLAB_GPU_LOCK=refuse`; `hornlab-search gpu-clean` only if the lane is confirmed idle;
  one solve at a time; record VRAM baseline next to peak.
- Mesh preflight (CPU, already done for Tritonia): 10 182 triangles, 5 093 dofs, bbox
  0.422 × 0.364 × 0.135 m, source-cap area 1 016 mm², wall tag `SD1G0`, aperture tag
  `mouth_aperture`. A 36 mm source and the 600 × 480 × 480 envelope both fit.
- Cost estimate from today's `dt_A` logs (≈35–40 s per 18-frequency eval at 3–6 k dofs): one
  Tritonia screen solve ≈ 12–15 min wall, peak VRAM below 2.5 GB. **Estimate, not measured** for
  this exact mesh.
- The solve must carry the parity provenance (`config_sha`, `mesh_hash`, source tags, cap area) and
  must be recorded as `ATH_DERIVED` (Tritonia native) — never as the author horn.

## P2 — proposed after P1 review

Four finalists (two external/derived, two native), 29-frequency verify grid, **two converged mesh
levels each**; then a 4–16 kHz sweep at 1/12 octave (25 points) on the same two levels. Gates:

- the two mesh levels must agree within the existing convergence tool's tolerance before any
  ranking;
- reuse exact cache entries where they exist; never assume reuse without the key;
- HF sweep is a separate report identity until an extended brief is approved;
- no J ranking across the screen and verify grids.

If the laptop cannot hold a 16 kHz mesh, the HF arm is refused, not coarsened.

## Boundary Lab route (P4, optional, no GPU contention)

Because CORE cannot be built natively, its only admissible acoustic evaluation is the author
surface through Boundary Lab's Ath import (documented in `boundary-lab/docs`). That is a separate
project with its own raw complex data; `compare/bl_import.py` imports headless BL data (not clipped
GUI exports) for scoring. It needs its own approval and must not run beside a CUDA solve.

## Decisions requested

1. Approve or reject the reduced P1 (2–5 solves) and the case list.
2. Approve or reject importing the Ath CORE surface for a CORE-only arm, or defer CORE until the
   wall-only extraction passes parity.
3. Confirm that Tritonia (2026 syntax mapping) may be solved as `ATH_DERIVED` under the shared
   36 mm brief, with the original 4.9 artefact still unexecuted.
4. Confirm the 8 kHz identity for P1 and that 16 kHz remains a separate, later approval.
