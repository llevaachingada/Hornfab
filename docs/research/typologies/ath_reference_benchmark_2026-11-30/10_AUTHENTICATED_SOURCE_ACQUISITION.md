# WP10 — authenticated source acquisition

2026-11-30/12-01. Authenticated in-app browser session on HAL (diyAudio login confirmed by successful
credentialed attachment downloads). Paced navigation, one page at a time, no challenge bypass. No
downloaded binary or script was executed. No GPU job, production change, commit or purchase.

Private library root (gitignored): `reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/`
Machine-readable manifest: `.../FORUM_2026-11-30/manifest.json` (34 files, 17 Ath scripts, 43 posts).

## 1. Acquisition inventory

| Item | Count | Location |
|---|---|---|
| Thread pages saved as raw DOM | 26 | `FORUM_2026-11-30/source/` |
| Posts indexed (author, date, permalink) | 499 | `FORUM_2026-11-30/index/posts.ndjson` |
| Relevant posts (targets + context) | 43 | `manifest.json: posts` |
| Code blocks extracted verbatim | 115 | `FORUM_2026-11-30/scripts/` |
| Ath-related scripts (OSSE / R-OSSE / legacy) | 17 | `scripts/index.json` |
| Attachments downloaded, hashed, signature-checked | **34** | `FORUM_2026-11-30/original/` |
| ZIPs safely extracted (no traversal/absolute paths) | 21 | `FORUM_2026-11-30/extracted/<stem>/` |
| 7z archived, not extracted | 1 | `original/Tritonia.7z` |
| Direct at-horns.eu archives | 9 ZIP + 1 STL (unique) | `direct_at_horns_2026-11-30/` |
| Other public repo | 1 | `direct_other_2026-11-30/UICW-master.zip` |

Threads covered: ATH main thread pages 326, 513, 522, 614, 701, 702, 807, 808, 810, 913, 914, 915,
919, 1001, 1019, 1035, 1075; Boundary Lab page 25; Open Source Image Control Waveguide p1;
Open Source Waveguides for CNC p1 and p128; Unitized Image Control Waveguide p12; Metlako p6;
Image Dynamics HLCD clone p1; T25A p1.

## 2. Priority results

**A1 Tritonia-X (#14,013, mabat, 2023-12-14).** Authentic *legacy* script recovered verbatim
(`scripts/post_14013_01.txt`, sha256 `d44b91b0fd9b…`): `Throat.Diameter 36`, `Throat.Angle 0`,
`Throat.Profile 1`, `Length 140`, `Coverage.Angle = 38 − 20cos(2p)^5 − 25sin(p)^12`,
`Term.s = 0.7 + 0.2cos²p`, `Term.n 3.7`, `Term.q 0.995`, `Slot.Length = 20sin(p)^4`,
`Morph` corner 4, **`Morph.TargetWidth = 400`**, ABEC infinite baffle. Attachments on p701/p702 are
images except `BC4ND.zip`, which is a `Source.Contours` driver definition set (B&C 4NDF34), not the
horn. No STL/STEP for X was posted.

**A2 Slot (#6,510, mabat, 2021-03-24).** `slot.zip` → `slot.stl`, 47,644 B, sha256 `d94e30e63c77…`.
**3,448 triangles; bbox 495.26 × 384.56 × 200.00 mm** — matches the author's quoted 495 × 385 × 200
device. This is the missing CAD: the geometry can now be measured instead of inferred from the
partial formula.

**A3/A4 Tritonia-S and -F (#18,258 / #18,261, mabat, 2025-08-02).** Both authentic, complete scripts
with licence headers, mesh, ABEC polars and Report blocks:
`post_18258_02.txt` (S) and `post_18261_01.txt` (F). S: `Scale 0.48`, `r0 26.458333`, `a0 10`,
`q 0.992`, `s1 0.8`, `s2 0.06`, mesh 80/18, polars 0–180°/37, V inclination 270. F: `r0 12.7`,
`a0 1`, `s1 0.7`, `s2 0.06`, full `Mesh.Enclosure` (Spacing 30,25,25,25; Depth 280; EdgeRadius 18;
EdgeType 2; Front/BackResolution) and a disabled `_LFSource.B`. Author build link
`release/ath-2025-08.zip` was fetched (below).

**A5 Tritonia-M / Rev2.** `Tritonia-M-rev2.txt` (1,746 B, sha256 `208691036157…`, #18,276) is the
authentic Rev2: `Scale 0.702`, `r0 18.091168` (= 12.7/0.702), `a0 10`, `n 4.7`, `q 0.992`,
`a = 48.5 − 7cos(2p)^5 − 16sin(p)^12`, `s = 0.7 + 0.2cos²p`, enclosure Spacing 40,45,40,40,
Depth 200, EdgeRadius 35, EdgeType 1. `Tritonia-M-rev2-sample.zip` (#18,363) contains a **complete
free-standing ABEC project** (`bem_mesh.geo`, `Project.abec`, `observation.txt`, `solving.txt`,
`Results/` with CEA2034, DI, polars, polars_norm, radimp, Spectrum_ABEC). Cross-solver reference.
The #18,287 script is a *different* user variant by sheeple (`Term.n 4.5`, legacy keys, `LFSource`),
not Rev2.

**A6 Sheeple (#16,123/16,145/16,155/16,158/16,181).** Authentic R-OSSE scripts recovered, including
the full `#16,155` block (`r0 9.3`, `a0 10.85`, `R = 160 − 40sin²p`, `trwu(0.4363,0.6,5,p)` terms in
a, k and q). This confirms the 9.3 mm throat in the script versus the one-inch CAD release — they are
not the same geometry.

**A7 Tritonia-Mefisto (#12,263/#12,265).** `Tritonia-Mefisto v1.step` (551,404 B),
`v1.stl` (2,700,284 B), `v2.step` + `v2.stl` (same sizes). **V1 and V2 have identical bounding boxes
(420.34 × 362.34 × 135.00 mm) and identical triangle counts (54,004)** but different SHA256 — a
normals/winding fix, not a different shape, matching the thread's reversed-normals discussion.

**A8 Gen2 / curved adapter (#20,682/20,684/20,686).** No script was posted; the posts explain the
`Throat.Ext.Ctrl` cubic-Bézier adapter and `trunc` junction. Captured for the mechanism record, no
fabricated script.

**B. 2026 system / wide horn (#21,486/21,493/21,498).** `Tritonia.7z` (2,814,374 B, archived only —
no 7z extractor available), `120degHorn.zip` (single `120degHorn.cfg`), `120degHorn_FRD.zip` (147 FRD
files), `wooferRS225paper.zip` (38 FRDs), `demos.zip` (12 demo cfgs + `ST260B.zip` + `Tritonia.zip`).
`120degHorn.cfg` is an R-OSSE by CinnamonRolls with **`arcterm = 160`**, `Rot = 30`,
`Throat.Ext.Angle 0 / Length 10.75`, `k = 30`, `q = 2.5`.

**B. Boundary Lab (#481/487/488).** `keele_horn.zip` (a Keele-horn provider: `geometry.py`,
`backend.py`, `provider.json` — code, not executed) and `Asymmetrical-directivity horn.txt`
(1,188 B). The corrected OSSE at #488 was recovered verbatim
(`a = 40 − 10cos(2p)^2 + 15cos(p) − 5cos³p`, `r0 12.7`, `a0 10`, `L 115`, `n 4`, `q 0.996`, `s 0.5`,
`k 1`).

**C. Other waveguide threads.** `BMS_4526HE_Image_Control_Waveguide.stl` (627,984 B), four
`JBL PT Waveguide` STLs (3.1/1.5/2.9/1.6 MB), `T25A-Surface Profile.step`, Metlako 123D models,
`DS9.txt` (Ath config) + `DS9.stl`, `K-horn-example.zip` (complete ABEC project), `test.asc`,
`roundover may21.stl`, ESP-Radian850-v2 (`.f3d` + DXF) and ESP-2450-V1 (DXF).

**Direct at-horns.eu** (all HTTP 200, ZIP/STL magic checked): ST260-KVAR-2022-4 (5.08 MB),
ATHEX-460-36 (STEP+ASC), ATHEX-460-36-CAST.stl (valid binary STL, 11,528 tri), MAXVAR-TEST-STL,
ST280E, ST260W_STL+STEP, ST260-30, ST260-petals, SWG25, **ath-2025-08.zip (ath.exe only, 811,520 B —
archived, NOT executed)**.
404: `ATHEX-400-3625-STL-1.zip`, `ATH-DOME-T34B-V1.zip`. Google Drive archive returned a 2,463-byte
confirmation page (needs an interactive Google session).

## 3. Importer probe of the authentic scripts (CPU, no build)

| Script | load_config | Note |
|---|---|---|
| Tritonia-X #14,013 (legacy) | **parsed** | `Slot.Length` expression and `Morph.TargetWidth` accepted |
| Tritonia-S #18,258 | **parsed** | including `Scale` and enclosure-free mount |
| Tritonia-F #18,261 | **parsed** | `Mesh.Enclosure` accepted; disabled `_LFSource.B` tolerated |
| Tritonia-M Rev2 | **parsed** | `Scale`, n=4.7 |
| Asymmetric #488 | **parsed** | odd cos terms retained |
| Sheeple #16,155 | parsed, but `trwu(...)` **fails evaluation** (`unknown function 'trwu'`) | same class as `sf` |
| Sheeple #16,181 | **refused**: `Mesh.InterfaceDraw` | policy refusal, not a surface gap |
| Tritonia-M user variant #18,287 | **refused**: multi-source (`LFSource.B`) | only a single cap/disc throat source is modelled |

Control expressions: `20*sin(p)^4` → 2.0329 at p=0.6; `40 − 10cos(2p)^2 + 15cos(p) − 5cos(p)^3` →
48.256. Both evaluate.

## 4. Corrections against the earlier web transcriptions

Both versions are kept; nothing was overwritten. A mechanical key-by-key diff
(`tools/ath_benchmark/compare_transcriptions.py`) shows the earlier transcriptions are numerically
faithful: the only value differences are `Morph.FixedPart 0` vs `0.0` and `-1*sin(p)^2` vs
`-sin(p)^2`, both identical in meaning. What the authentic bytes add is the licence text, the full
Report/polar blocks, the enclosure resolutions, the disabled LF source, and the attachments.
(One reported `Spacing` mismatch is an artefact of the flat diff reading the nested LF-source
`Spacing = 35`; it is not a transcription error.)

| Item | Earlier transcription | Authentic source |
|---|---|---|
| Tritonia-X | modern OSSE block, r0 18 derived from D36 | legacy `Throat.Diameter 36` / `Profile 1`; same numeric geometry; **licence absent in the post** |
| Tritonia-S | geometry only, reporting abridged | complete script with polars, Report, mesh 80/18, `NormAngle 10`, V inclination 270 |
| Tritonia-F | enclosure present, LF source omitted | LF source present but `DrivingWeight 0`; Front/BackResolution included |
| Tritonia-M | "user variant partial" n=4.5 | Rev2 is a different design: n=4.7, r0 18.091168, q 0.992, no s1/s2 |
| Sheeple | r0 9.3 flagged as mismatch | confirmed; a0 is 10.85 and the `trwu` terms are exactly as published |
| Slot | five parameters only | full CAD now available; bbox matches the author's printed size |

## 5. Mechanisms the authentic sources add

- `arcterm` (120degHorn.cfg) — refused by our importer.
- `Throat.Ext.Angle` / `Throat.Ext.Length` (120degHorn.cfg) — straight extension, supported path.
- `Slot.Length` as a p-expression together with `Morph.TargetWidth` (X) — both accepted.
- `trwu(window, width, order, p)` in a/k/q (Sheeple) — parsed, not evaluable.
- `Mesh.InterfaceDraw` (Sheeple 16181) and multi-source `LFSource` (M variant) — refused by policy.
- `Mesh.Enclosure` Front/BackResolution (F, M Rev2) — accepted in the parse probe.
- Full ABEC free-standing project with raw results (M Rev2 sample) — cross-solver reference.

## 6. Ranked shortlist for the current benchmark

1. **Tritonia-X** — D36, slot + strong azimuth law + morph; targets directional V2–V5, CROWE-X/FAV-001.
2. **Tritonia-S** — extension on/off with the author's own control (#18,246 s1 0.44/s2 0.07).
3. **Tritonia-F** — same-a0 extension arm with enclosure; target ext_throat families.
4. **Tritonia-M Rev2** — full ABEC project and results; geometry cross-check without a new solve.
5. **Slot 2021 CAD** — resolves the slot construction; compare as a labelled variant.
6. **Sheeple (trwu)** — parser/evaluation regression and azimuth-window mechanism.
7. **Asymmetric #488** — symmetry and odd-term regression.
8. **Mefisto V1/V2** — CAD import and normals handling.
9. **120degHorn / arcterm** — a refused-feature case with a real author config.
10. JBL PT, BMS, T25A, Metlako, ESP — secondary typology references.

Mapping to existing families: X→directional V2–V5, CROWE-X, FAV-001; S/F→ext_throat; Tritonia v8/v9→
authentic Tritonia/S/F/M; CORE Petal→CORE (already held) + Mefisto; TwinRay→STEP + Gen2 note;
Sculpted R-OSSE→Sheeple, #488; FAV-008/010→X and #488 mechanisms.

## 7. Recommended generation/comparison order

1. **Geometry parity first, CPU only** for X, S, F, M Rev2 and #488: build with the pinned mesher
   (already parses), then generate the author surface with the matching Ath build (X needs a legacy
   build; S/F need `ath-2025-08`; Rev2 and #488 can be tried on V2026-09a) **in a separate, approved
   step that runs the archived binary deliberately**. Until then, no Ath comparison number exists.
2. Slot: compare `slot.stl` sections to a native `Slot.Length(p)` variant; report the difference as a
   mechanism finding, not parity.
3. Sheeple: sample the Ath surface (after step 1 approval) and fit angular functions; do not claim
   `trwu` support.
4. Only after geometry gates pass: the bounded P1/P2 acoustic arms already drafted in
   `08_P1_P2_REQUESTS.md`, with X and S/F added as external candidates.

## 8. Licensing and compatibility blockers

- CC BY-NC-SA 4.0 with explicit notice: Tritonia 2021, S, F, M, M Rev2. Keep private; no redistribution.
- Tritonia-X: **no licence stated** in the post → private research only.
- Sheeple, CinnamonRolls, Frunse, John van Ommen, jseigz: unverified; private only.
- JBL/BMS/Metlako/T25A/ESP CAD: third-party; provenance unverified; do not publish.
- `ath-2025-08.zip`: author freeware, non-commercial; do not redistribute; not executed.
- Blockers: no 7z extractor (Tritonia.7z uninspected); no legacy Ath build (X cannot be generated
  exactly until one is obtained or approved); `trwu`, `arcterm`, `Mesh.InterfaceDraw`, multi-source
  and `Throat.Ext.Ctrl` remain unsupported.

## 9. Exact local paths

```
reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/
  manifest.json                  consolidated manifest (files, scripts, posts, hashes)
  source/                       26 raw thread pages (HTML)
  index/posts.ndjson            499 posts: author, date, permalink, code/attachment counts
  index/attachments.json        245 attachment records
  scripts/                      115 verbatim code blocks + index.json (17 Ath-related)
  original/                     34 attachments (archives and text, untouched)
  extracted/<stem>/             21 safely extracted archives (incl. slot.stl, Mefisto, ABEC project)
  extracted/archive_inventory.json
reference/ath_benchmark_2026-11-30/direct_at_horns_2026-11-30/  10 ZIP + 1 STL + manifest.json
reference/ath_benchmark_2026-11-30/direct_other_2026-11-30/     UICW-master.zip (Drive = blocked HTML)
```

## 10. Instructions to the benchmark agent

Handoff commands (run from the canonical checkout; CPU only):

```powershell
# 1. confirm what the pinned importer accepts, per authentic script
.venv\Scripts\python.exe tools/ath_benchmark/mesher_probe.py `
  reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/scripts/post_14013_01.txt `
  reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/scripts/post_18258_02.txt `
  reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/scripts/post_18261_01.txt `
  reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/original/Tritonia-M-rev2.txt

# 2. build the native geometry (writes a HornFab .msh; no solver, no GPU)
.venv\Scripts\python.exe tools/ath_benchmark/build_native.py <script.txt> --out <case>.msh --allow-large-mesh

# 3. once an author surface exists (separate approved step runs the archived Ath build):
.venv\Scripts\python.exe tools/ath_benchmark/export_surface.py --geo <case>\bem_mesh.geo --out <case>\surface.npz --quadrants 1 --label <case>
.venv\Scripts\python.exe tools/ath_benchmark/surface_compare.py --ath <case>\surface.npz --native <case>.msh --out <case>_parity.json
```

- Use `scripts/post_<n>_*.txt` as `ATH_ORIG` **only** where the post itself published the script
  (X, S, F, M Rev2, Sheeple, #488); `slot.stl` and Mefisto are CAD references, not scripts.
- Never label a parsed-but-unevaluable script as parity: Sheeple fails at `trwu`.
- Reuse the existing tooling: `tools/ath_benchmark/{mesher_probe,build_native,export_surface,
  surface_compare,atlas,cohort}.py`. The Ath invocation rule from the lane README is unchanged
  (`ath.cfg` in the working directory, `ath.exe <case>.cfg`).
- Before any acoustic arm: confirm source cap, symmetry and mounting per the authentic script
  (X is infinite baffle; S is free space; F and M Rev2 carry enclosures).
- Do not execute `ath-2025-08.zip` or any downloaded binary in this acquisition task; propose it as
  a separate, explicit step.
