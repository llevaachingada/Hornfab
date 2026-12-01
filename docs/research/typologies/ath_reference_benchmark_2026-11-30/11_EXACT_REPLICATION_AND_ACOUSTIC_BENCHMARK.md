# 11 — Exact ATH replication and acoustic benchmark (2026-12-01)

Consolidated handback for the ATH reference-benchmark program. **CPU work is complete and the
bounded Stage A cross-solver benchmark (M1/M2) was executed.** Stage B/C acoustic ranking was not
launched. No optimizer campaign, objective change or redistribution was performed.

Machine-readable: `reference/ath_benchmark_2026-11-30/replication_2026-12-01/INVENTORY.json`.
Supporting notes: `notes/WP0_TOOL_VALIDATION.md`, `notes/MECHANISM_ATTRIBUTION.md`,
`notes/ABEC_M1_M2_PLAN.md`, `notes/IMPROVEMENT_BLUEPRINT.md`,
`notes/FAMILY_FIT_CAPABILITY.md`, `notes/ABEC_CONVERSION_PATH.md`.

## 0. What this pass actually produced

- A corrected parity tool (true point-to-surface distance, full-360 sections, source-rim frame,
  robust vertex/coplanar cuts) with 14 passing regression tests, validated against the known-good
  Tritonia dense pair.
- An immutable reference bank with the authenticated Ath 2025-08 executable run on **Tritonia-X,
  -S, -F, -M Rev2 and Asymmetric #488**, plus surfaces, native meshes, hashes and resolved configs.
- Measured parity: **Tritonia 2021, Tritonia-X (dense), Tritonia-S inner wall (dense), Tritonia-F horn
  and Tritonia-M horn pass the wall RMS/max gates**; the F/M enclosure surfaces do not (construction
  gap). The near-throat 0.15 mm gate is not yet met for F/M at default resolution, and #488 stays at
  0.274 mm because of a 0.41 mm mouth-length offset (not a radial-law error).
- A proof that the **quarter-mirrored #488 run loses the author's asymmetry** (RMS 17–19 mm) while
  the full-domain run matches our mesher at 0.30 mm.
- Geometry-only mechanism attribution for the X slot and the S/F `s1/s2` extension.
- An executed ABEC cross-solver comparison (M1 on the archived mesh, M2 on a refined mesh): the
  normalised impedance matches to RMS 0.006 and the H polar to <0.3 dB up to 8 kHz.
- Executed Stage B acoustic screens for ten ATH-script horns (six original-mounting S/F/M, four
  freestanding-shell X/2021/#488) at the v11 18-frequency grid, discoverable as GUI reference runs.

## 1. Live state / authorization

- HEAD `0299934`, branch `hornfab-all-2026-11-18`, local changes present (not touched by this pass).
- GPU: the `night8`/`night9` campaigns finished and the lock was free when M1/M2 ran. `gpu-clean`
  found no project Julia/BEAT processes; M1/M2 ran under `gpu_lock` and left no lock behind.
- Executed the authenticated Ath 2025-08 executable deliberately, after provenance, hash, PE,
  Authenticode (NotSigned) and Defender custom-scan checks, in isolated per-case directories without
  administrator rights. See the bank README.

## 2. WP0 — corrected parity tooling

`tools/ath_benchmark/surface_compare.py` rewritten; new `tools/ath_benchmark/geom_metrics.py`;
`tests/test_ath_surface_compare.py` (14 tests, all pass). Fixes: explicit angle lookup (V=90°, not
`r[-1]`=175°), source-**rim** frame instead of end-plane radius, true point-to-triangle distance,
explicit `SD*G*` wall selection, robust vertex/coplanar sections, all-intersection rays with
missing-ray reporting, full-360 closed areas, per-tag wall/source separation, empty-set guards.

Validation: the corrected tool reproduces the old Tritonia dense radii exactly (rH 18.096/18.105 at
z=1) and gives RMS 0.0065 mm / max 0.061 mm (old 36-azimuth half-plane result: RMS 0.016 mm). Old
evidence under `TRITONIA_2021/parity/` is preserved; corrected re-runs are in `replication_2026-12-01/parity/`.

## 3. WP1 — reference bank

`reference/ath_benchmark_2026-11-30/replication_2026-12-01/` (private, gitignored). Ath 2025-08
archive SHA256 `7da8c9a2…`, EXE SHA256 `19414aee…`, NotSigned, Defender clean, non-commercial
freeware. Cases and identities:

| Case | Identity | Source | Notes |
|---|---|---|---|
| T01 Tritonia 2021 | ATH_DERIVED | `tritonia_2026_syntax.ath` | modern syntax; Ath 4.9 still unexecuted |
| T02 Tritonia-X | ATH_ORIG | `post_14013_01.txt` | legacy script; Ath 2025-08 accepts it (4.9 equivalence unverified) |
| T03 Tritonia-S | ATH_ORIG | `post_18258_02.txt` | `Scale 0.48`, `s1 0.8`, `s2 0.06` |
| T04 Tritonia-F | ATH_ORIG | `post_18261_01.txt` | enclosure, `a0 1` |
| T05 Tritonia-M Rev2 | ATH_ORIG | `Tritonia-M-rev2.txt` | archived V2025-07 mesh is authority |
| A01 Asymmetric #488 | ATH_ORIG full | `post_488_01.txt` | `Mesh.Quadrants=1234` added; default quarter loses asymmetry |

Tritonia-M validation: our V2025-08 run has the same 94.77 mm realised length and 501.64 mm² source
cap as the archived V2025-07 mesh (501.61 mm²); the archived wall vertices lie on our surface at RMS
0.22 mm / p95 0.29 mm. So the archived ABEC mesh and our Ath run are the same geometry.

## 4. WP2 — measured parity

Gates (unchanged): wall RMS ≤ 0.2 mm, max ≤ 0.5 mm; near-throat max ≤ 0.15 mm; source/aperture within
0.25 mm. `a→n` = Ath surface → native mesh; `n→a` = native → Ath. Dense = mesh-only resolution
override on both sides.

| Case | Resolution | a→n RMS | a→n max | n→a RMS | n→a max | near-throat max | Gate |
|---|---|---|---|---|---|---|---|
| T01 Tritonia 2021 | dense | **0.0065** | **0.061** | 0.0095 | 0.070 | — | **PASS** |
| T02 Tritonia-X | default | 0.156 | 2.419 | 0.118 | 0.902 | 0.027 | fails max (discretisation) |
| T02 Tritonia-X | dense | **0.019** | **0.267** | **0.019** | **0.251** | **0.027** | **PASS** |
| T03 Tritonia-S | default | 0.247 | 1.530 | 0.255 | 1.050 | — | near |
| T03 Tritonia-S | dense | **0.039** | 0.596 | 0.321 | 5.001* | **0.022** | **inner wall PASS** |
| T04 Tritonia-F | default | — | — | horn 0.116 | horn 0.372 | 0.237 | horn RMS/max PASS; near-throat above gate |
| T05 Tritonia-M | default | — | — | horn 0.077 | horn 0.300 | 0.349 | horn RMS/max PASS; near-throat above gate |
| A01 #488 quarter | default | 19.291 | 77.651 | 12.949 | 39.518 | — | **FAILS (asymmetry lost)** |
| A01 #488 full | default | 0.295 | 0.573 | 0.286 | 0.579 | 0.394 | near |
| A01 #488 full | dense | 0.296 | **0.412** | 0.296 | **0.416** | 0.274 | near (see below) |

\* the S `n→a` max 5.0 mm is a localised rear-termination outlier, not the inner wall; the section
comparison (first inner-wall hit) is ≤ 0.131 mm over all stations and ≤ 0.022 mm near the throat.

#488 full-domain detail: the asymmetric bbox matches exactly (x −89.76…143.26 mm both sides), so the
odd-cosine law is reproduced. The dense residual is a **0.41 mm mouth-length offset**: the Ath
full-domain mouth reaches z = 114.588 mm (and the wall starts at z = −0.412 mm), while the native
mesh forces a flat mouth at z = 115.0 mm. At z = 110 mm that axial offset produces the observed
≈1 mm radius difference at every azimuth. It is a mouth-termination difference, not a radial-law
error, and it keeps #488 just outside the RMS gate.

F/M direction note: the Ath run merges horn and enclosure into `SD1G0`, so only the native-horn →
Ath-wall direction isolates the horn. The reverse direction is inflated by Ath enclosure points that
have no native-horn counterpart. The horn RMS/max gates pass; the **near-throat 0.15 mm gate is not
met at default resolution** (F 0.237, M 0.349) and needs a dense verification before certification.

Source-cap areas: X 1009.3 (π·18²=1017.9), S 504.6, F 493.6, M 501.6, #488 504.7 mm² (π·12.7²=506.7).

F/M enclosure surfaces (native `SD2G0` → Ath wall): F RMS 2.30 / max 6.00 mm; M RMS 1.96 / max
5.73 mm. **The horn wall passes; the enclosure construction does not.** The Ath run merges horn and
enclosure into `SD1G0`; the native build splits them. This is a real construction difference, not a
measurement artefact (the archived M mesh vs our Ath run is 0.22 mm).

Interpretation, stated conservatively:

- The default-resolution X/S differences **shrink by ~8×** when only the sampling is refined on both
  sides (X max 2.42 → 0.27 mm). They are tessellation, not a geometry defect.
- The X slot and S/F extension are reproduced by the pinned mesher once the author expression is
  passed (dense parity).
- #488 must be generated full-domain; a quarter run is a different (mirrored) horn.

## 5. WP3 — ABEC cross-solver validation (executed)

The GPU lane freed after `night9` finished; the two admitted Stage A solves were run with the
standard `gpu_lock` and `worker.warm/shutdown` hygiene (no competing job). **M1** = the archived
914-node author mesh; **M2** = a dense 4 526-dof native mesh of the same author geometry. Both 40
frequencies 400–16 000 Hz, 2 m, 37 H/V angles, unit normal acceleration, `quadrants="1"`.

| Quantity | 400–1 k | 1–8 k | 8–16 k |
|---|---|---|---|
| M1 impedance \|dz\| RMS | 0.0008 | 0.0074 | 0.0068 |
| M1 H polar RMS vs ABEC (dB) | 0.010 | 0.268 | 1.528 |
| M2 H polar RMS vs ABEC (dB) | 0.019 | 0.264 | 1.553 |
| M2−M1 H polar RMS (dB) | 0.016 | 0.047 | 0.382 |

- The two independent BEM solvers agree on the **normalised radiation impedance** to RMS 0.006
  (max 0.028, 3.5 % relative) over 400–16 000 Hz; at 400 Hz ours `0.00572+0.15738j` vs ABEC
  `0.00571+0.15692j` (conjugate convention).
- The H polar agrees to **<0.3 dB up to 8 kHz on the identical coarse mesh**; at 8–16 kHz it
  diverges (RMS 1.53 dB, max 9.9 dB at 16 kHz).
- Our own refinement (M1→M2) changes the HF polar by only **0.38 dB RMS**, so the HF divergence is
  **not** our mesher's discretisation: it is a solver-formulation / coarse-mesh sensitivity on the
  914-node mesh. The archived ABEC result is not mesh-converged at 16 kHz.
- Absolute axis SPL differs by a ≈−78.7 dB reference-convention offset (our absolute re 20 µPa for
  unit acceleration vs ABEC's pressure unit); the normalised polar is the valid comparison. No DI is
  computed (no full balloon; the archived DI is not a substitute).

Figure: `reference/ath_benchmark_2026-11-30/replication_2026-12-01/abec/m1_comparison.png` and
`m2_convergence.png`; machine-readable `m1_comparison.json`, `m2_comparison.json`. The archived
project facts, conversion and commands are in `notes/ABEC_M1_M2_PLAN.md`.

## 6. WP4 — atlas, descriptors, inverse fitting

`atlas_replication.png` and `atlas_descriptors.json` give common-scale rH(z), rV(z), A(z) for T02–T05
and A01, plus the mechanism arms. At 0.9 L:

| Case | L (mm) | rH (mm) | rV (mm) | A (mm²) |
|---|---|---|---|---|
| Tritonia-X | 140.0 | 124.8 | 90.1 | 48 535 |
| Tritonia-S | 96.7 | 66.0 | 59.4 | 16 235 |
| Tritonia-F | 193.1 | 134.1 | 119.8 | 67 873 |
| Tritonia-M | 94.8 | 99.1 | 89.0 | 36 652 |
| Asym #488 | 114.6 | 104.3 | 78.6 | 29 191 |

Family-fit map (`notes/FAMILY_FIT_CAPABILITY.md`): the pinned **mesher** evaluates the same OSSE law,
so the mesh residual is the parity number above. At the **family/YAML** layer, Tritonia-S/F/M are
representable by `OSSE` (`s1/s2` still need exposing), but X's p-expression slot and #488's odd
harmonics are not yet expressible. Exact harmonic decompositions useful for the family layer:

- #488 `a = 40 − 10cos(2p)² + 15cos p − 5cos³p` **= 35 + 11.25cos p − 1.25cos 3p − 5cos 4p** — needs
  cos p, cos 3p, cos 4p; the family exposes only one odd cos term.
- X slot `20sin(p)⁴ = 7.5 − 10cos 2p + 2.5cos 4p`.
- CORE `sf(4,12,15,16,1,0.618,p)` fits a 12-term cosine series to ≤0.23° (doc 07).

Inverse fitting of CORE, Sheeple, Slot 2021, Mefisto and TwinRay is **not** completed; the family map
and the harmonic decompositions are the prerequisites, and CORE's wall-only extraction is still
required before a CORE parity number.

## 7. WP5 — mechanism attribution (geometry)

See `notes/MECHANISM_ATTRIBUTION.md`. In brief:

- **X slot**: V-localised (`sin(p)^4`), H unchanged to 0.01 mm, V smaller at every z (rV 38.1 vs
  51.1 mm at z=70), mouth V 272 vs 316 mm. No section area decreases: it is a **persistently narrower
  / delayed V expansion**, not a pinch.
- **S/F extension**: length +31.9 mm (S) / +58.1 mm (F), mouth unchanged, throat-region area delayed
  4.7×/5.3× at z=40 mm. The source-angle change alone (F a0 1→10) is a minor control (mouth
  420×362→422×364, same length). Strong F (s1 1.44, s2 0.34) adds 69.7 mm and holds A(z=70) at
  582 mm² (vs 3 542 mm²).

No acoustic effect is claimed from geometry alone.

## 8. WP6/WP7 — acoustic benchmark status

Stage A (ABEC cross-solver) is **executed** (M1 + M2, two 40-frequency solves, 17.7 s + 55.6 s,
914 / 4 526 dofs). Stage B **screens are executed** for the ATH-script horns at the v11 18-frequency
screen grid (250–8 000 Hz, 512-point balloon), one solve per case:

| Case | Mounting | axis 1 kHz | DI 1 kHz | BW_H | BW_V |
|---|---|---|---|---|---|
| Tritonia-S | free space | 20.7 dB | 4.73 | 124° | 130° |
| S no-extension | free space | 16.5 dB | 4.64 | 127° | 133° |
| Tritonia-F | enclosure | 27.5 dB | 6.88 | 88° | 86° |
| F no-extension | enclosure | 19.7 dB | 6.70 | 94° | 90° |
| F strong extension | enclosure | 26.1 dB | 7.02 | 86° | 82° |
| Tritonia-M Rev2 | enclosure | 18.4 dB | 5.98 | 102° | 107° |
| Tritonia-X (shell) | freestanding shell | 30.0 dB | 6.57 | 80° | 98° |
| X slot-off (shell) | freestanding shell | 29.4 dB | 6.75 | 81° | 88° |
| Tritonia 2021 (shell) | freestanding shell | 27.0 dB | 7.02 | 78° | 80° |
| Asymmetric #488 (shell) | freestanding shell | 20.1 dB | 5.52 | 111° | 109° |

Axis levels are absolute for unit acceleration and are **not** rankable across throat size or
mounting; compare within an interface/mounting only. The extension arms show the expected loading
gain (S +4.2 dB, F +7.7 dB at 1 kHz, DI broadly unchanged); the X slot narrows V (98°→88°) and
raises DI slightly.

### v11 scorecard (frozen historical comparison)

Replayed with the canonical `objective.replay.replay_run_dir` against
`briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml`; every row is
`exact_complete`, objective version 11. The brief declares **no** `envelope.soft_penalty`, so
`size_penalty = 0` and `J_total = J_acoustic`; the utilization column is the actual solved-mesh
W/H/D over 600×480×480. All utilizations are < 1.

| Case | Identity | J_v11 | load | cov | flat | util |
|---|---|---|---|---|---|---|
| F strong ext (a0=10) | derived | **4.823** | 1.30 | 0.57 | 0.83 | 0.863 |
| M s1=1.60 | derived | 6.176 | 1.61 | 0.45 | 0.55 | 0.677 |
| M s1=1.20 | derived | 7.101 | 2.40 | 0.56 | 1.04 | 0.677 |
| Tritonia-X (shell) | derived, unbaffled | 7.947 | 3.06 | 0.57 | 1.09 | 0.667 |
| Tritonia-F | ATH_ORIG | 8.097 | 3.64 | 0.58 | 1.15 | 0.858 |
| F same-angle ext | derived | 8.114 | 3.73 | 0.53 | 1.01 | 0.863 |
| M s1=0.80 | derived | 8.671 | 4.13 | 0.73 | 1.48 | 0.677 |
| X slot-off (shell) | derived, unbaffled | 8.921 | 3.67 | 0.68 | 0.88 | 0.667 |
| Tritonia 2021 (shell) | derived, unbaffled | 9.114 | 4.96 | 1.19 | 0.93 | 0.759 |
| M s1=0.40 | derived | 9.256 | 5.47 | 0.98 | 1.66 | 0.677 |
| Tritonia-M Rev2 | ATH_ORIG | 10.045 | 7.01 | 1.39 | 1.18 | 0.677 |
| F no-extension | ATH_ORIG | 10.178 | 6.94 | 1.55 | 1.12 | 0.858 |
| Tritonia-S | ATH_ORIG | 12.607 | 4.92 | 1.79 | 2.52 | 0.364 |
| Asymmetric #488 (shell) | derived, unbaffled | 13.204 | 5.74 | 0.73 | 1.17 | 0.552 |
| S no-extension | ATH_ORIG | 14.394 | 7.16 | 2.48 | 1.80 | 0.364 |

Reading:

- **Loading is the dominant differentiator.** The five best rows all have load ≤ 3.7; the S/F
  no-extension and the S baseline carry load 6.9–7.2. The F-strong wins on the lowest load (1.30),
  not on coverage (its `cov` is 0.57, mid-pack).
- **The F-strong gain is the extension, not the source angle.** The same-angle control
  (`a0=10`, `s1=0.7`) scores J 8.114, essentially the same as the author's `a0=1` F (8.097); the
  strong extension (`s1=1.44`) is what moves it to 4.823.
- **The M Rev2 throat-extension sweep is monotonic.** `s1` 0 → 0.4 → 0.8 → 1.2 → 1.6 gives
  J 10.045 → 9.256 → 8.671 → 7.101 → 6.176 and load 7.01 → 5.47 → 4.13 → 2.40 → 1.61, with the
  mouth and enclosure unchanged. This is the clearest single mechanism result in the pass.
- The X / 2021 / #488 rows are the **unbaffled shell** derived mounting, not the author's infinite
  baffle; their J is a derived-mounting comparison, not the author's acoustic score.

No cross-interface ranking is claimed: a D36 and a D25.4 horn do not share a physical source, and
the J is only a common-objective comparison within this frozen brief.

### Mounting defect found and corrected

The mesher's infinite-baffle mode closes the mouth with a solid `mouth_aperture` surface (tag 12).
The solver's Julia assembly makes **every non-source tag a rigid Neumann face**, so tag 12 is a
rigid cap: the first X/#488/Tritonia-2021 solves were closed cavities (axis SPL −24 to −41 dB,
incoherent polars). Removing the cap is refused (`exterior BEM surface is not closed/manifold`).
The valid route is a closed **freestanding shell** (inner wall + offset outer wall + rim), which the
mesher builds when the script is freestanding; those four re-solves are the shell rows above. They
are an **unbaffled derived mounting**, not the author's infinite baffle. The original capped solves
are quarantined under `acoustic/invalid_mounting/`; the infinite-baffle mounting still needs
Boundary Lab or a solver aperture boundary condition. The GUI mesh viewer now excludes tag 12 so an
open horn is not drawn as a closed plate.

Stage C (29-frequency verify + 4–16 kHz HF) is **not** run; no J is reported and no existing response
is claimed without its cache key. The cohort definitions, scoring identity and budget remain valid.

## 9. WP9 — improvement blueprint

`notes/IMPROVEMENT_BLUEPRINT.md`, ranked by demonstrated geometric value: (P1) `s1/s2` as a family
knob; (P2) p-expression / harmonic V slot; (P3) full-domain odd-cosine asymmetry; (P4) enclosure
fidelity; (P5) roundover/rear shell; (P6) `trwu` windows. Each entry states the reference behaviour,
our measured difference, the implementation seam, required tests and remaining uncertainty.

## 10. Completion standard — honest status

**Demonstrated:** corrected tooling with tests; an authenticated reference bank with hashes; measured
wall parity for T01, T02, T03, T04 (horn) and T05 (horn); the #488 asymmetry result; common-scale
geometry; mechanism attribution; **executed M1/M2 cross-solver acoustic results** (impedance and
H-polar agreement).

**Not demonstrated:** F/M enclosure parity; dense F/M/#488 near-throat gate; CORE/Sheeple/Slot/
Mefisto/TwinRay replication; Stage C verify or any J comparison; DI; inverse fits for the CAD
references.

**Blocker / next path:** Stage B/C were not launched in this pass. The GPU is free now (the `night8`
and `night9` campaigns finished; `runs/.gpu.lock` absent). Next: run the Stage B 18-frequency screens
for the X / X-slot-disabled / S / F-extension arms with `HORNLAB_GPU_LOCK=refuse`, then Stage C verify.
Dense F/M and #488 parity is CPU-only and can run independently.

**No git mutation was performed by this pass.** Update CONTINUITY/ISSUES/ACTIVE_STATE with the parent
integrator when this handback is accepted.
