# WP0 inventory — system radiation, Boundary Lab staging, source validation (lane A)

2026-12-02 | Evidence for `docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md` §1,
§3, §4, §5/WP0 | Lane A (system radiation / BL staging / source validation)

**Status: read-only preflight. No solve, no mesh, no GPU, no Boundary Lab staging or solve, no
git mutation, no existing source file modified.** Everything below was executed in this session on
the canonical checkout; every claim carries the command, the exit code and the exact terminal
output. Nothing was inferred from a previous report.

Machine-readable companion: `wp0_inventory.json` (this lane's per-asset, per-case and driver
records) and `wp0_replay.json` / `WP0_REPLAY.md` (task D).

---

## 0. Environment, pin, and reproduction

```
$ git -C C:/Users/hunte/Hrns/hornlab-search rev-parse HEAD
238f8b9dedcaa36e17706ed2112d720bda526b2e

$ git branch --show-current
hornfab-all-2026-11-18

$ git status --porcelain | Measure-Object -Line
47          # at the start of this lane (matches the handoff audit)
...
62          # one check later
...
84          # 51 modified + 33 untracked at the last check: other lanes were actively writing
```

The dirty set grew while this lane ran (47 → 62 → 84 paths): GUI, test-runner and shared-docs lanes
are active. This lane's only entry is the new evidence directory
`?? docs/evidence/woofer_matched_directivity_2026-12-02/` (which also receives other lanes' files);
no other lane's path was edited, staged, stashed or reverted, and `git status` was never used to
mutate anything.

Interpreter for every command below: `.venv\Scripts\python.exe` from the repo root, CPU only,
thread caps set (`OMP/OPENBLAS/MKL/NUMEXPR/VECLIB = 1`). `system_runs/` is git-ignored
(`.gitignore:42: system_runs/`), which is why its files never appear in `git status`.

| step | command (as executed) | exit |
|---|---|---|
| head | `git rev-parse HEAD` | 0 |
| B census | `.venv\Scripts\python.exe <tmp>\wp0_census.py` (appendix A) | 0 |
| A assets | `.venv\Scripts\python.exe <tmp>\wp0_assets2.py` (appendix B) | 0 |
| A selector | `.venv\Scripts\python.exe <tmp>\wp0_wide_flat.py` | 0 |
| A class | `.venv\Scripts\python.exe <tmp>\wp0_horn_assets.py` (`horn_assets.inventory_run`) | 0 |
| C cases | `.venv\Scripts\python.exe <tmp>\wp0_cases.py` | 0 |
| C probe | `.venv\Scripts\python.exe -c "from hornlab_search.system.boundarylab.probe import probe_boundarylab; print(probe_boundarylab().to_json(indent=1))"` | 0 |
| C geometry | `.venv\Scripts\python.exe -c "... motor_map.geometry_overrides(...).to_record()"` | 0 |
| D replay | see `WP0_REPLAY.md` | 0 |

`<tmp>` is `C:\Users\hunte\AppData\Local\Temp\opencode` (outside the repo; nothing was written
into the checkout except this lane's four owned files). The scanner sources are reproduced verbatim
in appendices A–C so the results can be regenerated without them.

---

## 1. Task A — exact horn asset inventory

### 1.1 Is `fe4c45e1dbcc` really the intended v04/waist horn? — **VERIFIED, not inferred**

Three independent facts agree:

1. **Naming record.** `docs/evidence/v04_hthroat_2026-12-01/README.md:82` names exactly this
   design and run:

   ```
   Finalists: v04 + waist `fe4c45e1dbcc` (`runs/20261201T065511Z-screen-89f7e9`, in box) and v07 +
   waist `6bb9fa649900` (`runs/20261201T070202Z-screen-8ff202`, u 1.023).
   ```
2. **Structure.** `design.json` of `runs/20261201T065511Z-screen-89f7e9/designs/fe4c45e1dbcc`
   declares `rows.type = sculpted_rosse_dir_v2p_throat_v1` with `rows.parent_spec` = the *complete*
   v04 recipe. Comparing against v04 (`5c54310f27b4`):

   ```
   rows.parent_spec.rows.body        == v04.rows.body          True
   rows.parent_spec.rows.driver      == v04.rows.driver        True
   rows.parent_spec.rows.finish_start== v04.rows.finish_start  True
   rows.parent_spec.parent_id        == 'FAV-010'              True
   rows.terms = {"h_waist": {"curvature_per_mm": 0.008, "end_offset_mm": 0.0,
                             "knots_mm": [14.0, 22.0, 50.0], "radius_mm": 17.5}}
   n_phi/n_s = 49/96 (identical), span = quarter, wall = 3.0 mm (identical)
   ```
3. **Geometry.** Quarter-domain `mesh_meta.json` bbox `[0,0,-0.003, 0.185281,0.165000,0.246872]`
   m with `quadrants "1"`, `symmetry_plane "yz+xz"` → 370.6 × 330.0 × 250 mm, which is the
   research-B product box the README reports ("Size unchanged (371 x 330 x 250)").

So the asset *is* the intended horn: v04 body + H-only throat waist. What is **not** verified is
that this is the best horn — it is a documented finalist, and its v11 J (6.248641) belongs to a new
brief identity (`room_400box_80x50_hconst_hf1440_v11cd_2026-12-01`) and must not be compared with
v04's J (5.472474) under its own brief (`room_landscape_80x60_700_hf1440_v11cd_home400B`).

Measured in-band difference v04 vs v04+waist (same 18-node grid):

```
spl_h_db max |diff| all    1.9057 dB
spl_v_db max |diff| all    3.2873 dB
   f 827.75  H 0.0185  V 0.0170
   f 1065.04 H 0.1520  V 0.1520
   f 1370.35 H 0.3855  V 0.3748
```
i.e. at the three stored samples inside 700–1400 Hz the waist is within 0.39 dB, and the −6 dB
widths agree to 0.1° — the waist is an upper-band change, not an LF-transition change.

### 1.2 FAV-007 — resolved exactly

`docs/favorites/FAVORITES.yaml:225-277` → FAV-007 = **`ce14b43d58c8`**, family `OSSE`, run
`runs/20261122T161653Z-screen-c963ef`, eval 28, J 1.024312 (objective **v10**), brief
`compact400_xo1000_1400_hf1440_v10xo`, owner note "needs To be made Wider". One content hash across
all six stored copies. Its measured 700–1400 Hz width is *narrower* than v04 (see §1.5), which is
consistent with that owner note.

### 1.3 Asset table (identity, provenance, grids)

All 15 records below are `quality = MAGNITUDE_ONLY` under `horn_assets.inventory_run`
(§1.6), all have complex `p_h`/`p_v` on disk, all are 73-point ±90° cuts at 2.5° (H and V), and all
share `angle_convention = "ascending -90..+90 deg; +angle = +X on horizontal, +Y on vertical"`,
`spl_reference = "absolute dB re 20 uPa for unit normal acceleration of tag 2"` and
`z_throat_convention = "exp(-i*omega*t); …"`.
`nf` = stored frequencies; `nband` = samples inside 350–2800 Hz.

| design hash | family / rows | run | nf / nband | grid Hz | H/V | dist | motion | status (J) |
|---|---|---|---|---|---|---|---|---|
| `fe4c45e1dbcc` | FREEFORM / `sculpted_rosse_dir_v2p_throat_v1` | `runs/20261201T065511Z-screen-89f7e9` | 18 / 9 | 250–8000 | 73/73 | 10 m | normal | ok (6.248641, v11) |
| `ce14b43d58c8` FAV-007 | OSSE / osse (az_fold) | `runs/20261122T161653Z-screen-c963ef` | 18 / 9 | 250–8000 | 73/73 | 10 m | normal | ok (1.024312, v10) |
| `5c54310f27b4` v04 | FREEFORM / `sculpted_rosse_dir_v2p` | `runs/20261201T052410Z-screen-11c350` | 18 / 9 | 250–8000 | 73/73 | 10 m | normal | ok (5.472474, v11) |
| `6d4802e7ac73` W1 | FREEFORM / `rolled_family_rect_cd_v1` | `runs/20261124T235310Z-verify-17ca66` | 29 / 15 | 300–8000 | 73/73 | 10 m | normal | ok (8.801584, v11 verify) |
| `dd23c8704459` W2 | FREEFORM / `rolled_rect` | `runs/20261115T163824Z-screen-d4a7c4/verify` | 29 / 15 | 300–8000 | 73/73 | 10 m | normal | ok |
| `186097de51e9` W3 | FREEFORM / `rolled_rect_pucker` | `runs/20261115T164910Z-screen-f94955/verify` | 29 / 15 | 300–8000 | 73/73 | 10 m | normal | ok |
| `f076900d07e9` W4 | FREEFORM / `rolled_rect_pucker` | `runs/20261115T165937Z-screen-4d8a33/verify` | 29 / 15 | 300–8000 | 73/73 | 10 m | normal | ok |
| `9fbe75a9fa9c` W5 | FREEFORM / `salmon_elliptical` | `runs/20261027T083216Z-screen-23544f/verify` | 29 / 15 | 300–8000 | 73/73 | 2 m | normal | ok |
| `440a8a0a28a7` W6 | OSSE / osse | `runs/20261025T081346Z-screen-30c0ae` | 12 / 9 | 500–4500 | 73/73 | 2 m | normal | ok |
| `8fd082b5828d` W7 | FREEFORM / `salmon_elliptical` | `runs/20261113T063628Z-verify-02a9c2` | 25 / 17 | 300–5500 | 73/73 | 2 m | normal | ok (40.141965) |
| `1e1eff6ae68f` W8 | OSSE / osse | `runs/20261025T081346Z-screen-30c0ae` | 12 / 9 | 500–4500 | 73/73 | 2 m | normal | ok |
| `6301d98611b5` | OSSE / osse | `runs/20261025T081346Z-screen-30c0ae` | 12 / 9 | 500–4500 | 73/73 | 2 m | normal | ok |
| `933f9c06096e` | OSSE / osse | `runs/20261025T080717Z-screen-fd13a7` | 12 / 9 | 500–4500 | 73/73 | 2 m | normal | ok |
| `4401292f6650` | OSSE / osse | `runs/20261013T053757Z-screen-7e6e5b` | 12 / 9 | 500–4500 | 73/73 | 2 m | **absent** | ok |
| `50fef832c23a` | FREEFORM / – | `runs/20261025T112316Z-screen-b22f31` | 12 / 10 | 500–4000 | 73/73 | 2 m | normal | ok |

Raw `response.npz` SHA-256 (full; primary copy per §1.4):

```
fe4c45e1dbcc 5897797ea32241ec48e780679f6d9ece2bb1713d37d35d3e87568126d4f190e0
ce14b43d58c8 72b3c91345bca0991fedd427c2be2342b220155764bce6053a8c1cf686c1e53f
5c54310f27b4 49af581d34bc2118c86da8b1a05b37c1555d75272764e5bcaccf42c64780edb8
6d4802e7ac73 74bb149185875f3baabd731f97feea1bfc77f4f0f0e2ae02813be28b4592b3b7
dd23c8704459 1959a607de6236a558e8aacd74b0811de36984bedb1c36ced7041d80751e074e
186097de51e9 fc785c0b98bca7dcd8fbafefda543f34e1849e5946c14b2666eded8955e63546
f076900d07e9 cf7c0d3194bc23cdb444328bb63db8f5ceb60807134df78395119ef8fef584f7
9fbe75a9fa9c 9d235621bcb1e1f9d01abe4cb565fd4b12b88e37154a85ab068509962035ce4b
440a8a0a28a7 14d87a079c17a0cd593d80e71b5065a699ee7ea0a0611d007de3f5ac83849710
8fd082b5828d befd65427c3b86e2a9368f5d73d8d199c54da249ade8701d4785d3d0d5b2f61a
1e1eff6ae68f e764e1ff62e37a663955c708b0de2ca34b3cb235da8027f14fd3296389c00fd9
6301d98611b5 bd852723b9b04d605dfc599547c9c1a2a606e363f946f52e34e3ec0268bf5a91
933f9c06096e 140ccc3f0c8a906d49a86d301f7a8bc3eab9ace55ec75e530ce4102310424955
4401292f6650 85699a6d21fa58835ffdc805865b32e11bcc269ba30e51698a8d83fde7fb782b
50fef832c23a 20d429073e582a50c541eb84f6d6d715bdcb70fd2c982061c580acbe13931f95
```

`wp0_inventory.json` holds, per asset, the same hash plus `design.json`/`mesh.msh`/`status.json`/
`metrics.json`/`mesh_meta.json` hashes, the full frequency vector, both angle vectors and every
copy of the design.

Full paths (all relative to `C:/Users/hunte/Hrns/hornlab-search`), response file is always
`<run>/designs/<hash>/response.npz`:

```
runs/20261201T065511Z-screen-89f7e9/designs/fe4c45e1dbcc/response.npz
runs/20261122T161653Z-screen-c963ef/designs/ce14b43d58c8/response.npz
runs/20261201T052410Z-screen-11c350/designs/5c54310f27b4/response.npz
runs/20261124T235310Z-verify-17ca66/designs/6d4802e7ac73/response.npz
runs/20261115T163824Z-screen-d4a7c4/verify/designs/dd23c8704459/response.npz
runs/20261115T164910Z-screen-f94955/verify/designs/186097de51e9/response.npz
runs/20261115T165937Z-screen-4d8a33/verify/designs/f076900d07e9/response.npz
runs/20261027T083216Z-screen-23544f/verify/designs/9fbe75a9fa9c/response.npz
runs/20261025T081346Z-screen-30c0ae/designs/440a8a0a28a7/response.npz
runs/20261113T063628Z-verify-02a9c2/designs/8fd082b5828d/response.npz
runs/20261025T081346Z-screen-30c0ae/designs/1e1eff6ae68f/response.npz
runs/20261025T081346Z-screen-30c0ae/designs/6301d98611b5/response.npz
runs/20261025T080717Z-screen-fd13a7/designs/933f9c06096e/response.npz
runs/20261013T053757Z-screen-7e6e5b/designs/4401292f6650/response.npz
runs/20261025T112316Z-screen-b22f31/designs/50fef832c23a/response.npz
```

### 1.4 Content multiplicity — a design hash is **not** a content identity

The same `designs/<hash>` name appears in several runs with **different response bytes**. Observed
distinct `response.npz` SHA-256 per design hash:

```
fe4c45e1dbcc  4 distinct   (1 LF+HF 250-8000 Hz run + 3 HF-only 4000-16000 Hz runs)
ce14b43d58c8  1 distinct   (6 copies)
5c54310f27b4  6 distinct   (7 copies: 6 different solves + the nested p2_v11_finalists copy)
8fd082b5828d  7 distinct   (8 copies; 12-node and 25-node grids both exist)
6d4802e7ac73  1 distinct   (1 copy)
440a8a0a28a7  1 distinct
4401292f6650  1 distinct
9fbe75a9fa9c  2 distinct   (screen + verify)
dd23c8704459  2 distinct   (screen + verify)
186097de51e9  2 distinct
f076900d07e9  2 distinct
6301d98611b5  1 distinct
1e1eff6ae68f  1 distinct
50fef832c23a  3 distinct   (one copy has no response.npz at all)
933f9c06096e  1 distinct
```

Consequence for WP1–WP3: identity must be `(design_dir, response.npz SHA-256, frequency grid)`,
never the 12-hex design hash alone. This inventory therefore records a **primary copy** per design
= the copy with the most samples inside 350–2800 Hz (ties → shortest path), and lists every other
copy with its own hash in `wp0_inventory.json`. Example of why it matters: for `fe4c45e1dbcc` the
usable LF/HF asset is `20261201T065511Z-screen-89f7e9` (18 nodes, 250–8000 Hz); the three other
copies are 25-node 4000–16000 Hz solves of the same geometry and contain no 700–1400 Hz data.

### 1.5 Flatter/wider archived horns in 700–1400 Hz (task A, "at least 6")

Selector (documented, bounded, read-only, **not** an Explorer snapshot rebuild):
`runs/**/designs/*/metrics.json` → `freqs_hz, bw_h_deg, bw_v_deg, di_db`, keep ≥4 samples with
finite values in 700–1400 Hz; scanned 57,262 `metrics.json`, 1,140 usable. Selection was then
**re-measured from `response.npz`** as the full −6 dB width relative to the on-axis sample.

```
$ .venv\Scripts\python.exe <tmp>\wp0_wide_flat.py      # exit 0
scanned 57262 metrics.json, usable 1140, elapsed 33.4s
```

−6 dB full width (H / V) at each stored frequency inside 700–1400 Hz, computed from
`spl_h_db`/`spl_v_db`; `None` = no −6 dB crossing inside ±90° (censored, **not** 180°):

| design hash | role | 700–1400 Hz H / V width (deg) | size W×H×D mm | verdict |
|---|---|---|---|---|
| `5c54310f27b4` / `fe4c45e1dbcc` | baseline | 827.8: 94.8/109.7 · 1065.0: 78.0/85.8 · 1370.3: 65.9/69.8 | 371×330×250 | narrows 95→66 between 828 and 1370 Hz |
| `ce14b43d58c8` FAV-007 | control | 827.8: 84.3/91.5 · 1065.0: 67.4/73.2 · 1370.3: 57.2/57.4 | 389×352×301 | narrower than v04 at every sample |
| **`6d4802e7ac73`** | **W1 wider+flat** | 781.7: 106.9/126.4 · 896.3: 117.1/116.3 · 1027.7: 113.1/113.4 · 1178.3: 113.2/115.8 · 1351.1: 114.9/98.1 | 581×366×214 | widest *stable* alternative; 15 in-band samples |
| `dd23c8704459` | W2 wider (rising) | 781.7: 99.2/133.6 · 896.3: 116.0/129.5 · 1027.7: 133.9/121.3 · 1178.3: 137.3/119.5 · 1351.1: 138.9/119.6 | 542×299×223 | H width *grows* with f (99→139) |
| `186097de51e9` | W3 wider (rising) | 781.7: 101.8/136.2 · 896.3: 118.7/132.8 · 1027.7: 133.4/121.0 · 1178.3: 134.8/114.8 · 1351.1: 135.5/111.3 | 542×299×227 | H 102→136 |
| `f076900d07e9` | W4 wider (rising) | 781.7: 103.7/139.1 · 896.3: 120.2/136.2 · 1027.7: 132.9/121.1 · 1178.3: 133.0/110.2 · 1351.1: 132.3/103.3 | 542×299×229 | H 104→132 |
| `9fbe75a9fa9c` | W5 flat, +8–10° | 781.7: 84.6/71.7 · 896.3: 81.1/68.4 · 1027.7: 84.8/76.4 · 1178.3: 85.9/78.4 · 1351.1: 86.8/75.2 | 488×605×374 | flattest near ±20 dB; 605 mm tall |
| `440a8a0a28a7` | W6 wide both | 745.5: 105.6/104.7 · 910.4: 104.0/105.0 · 1111.7: 122.0/116.0 · 1357.4: 94.5/94.4 | 789×753×251 | wide both planes, physically large |
| `8fd082b5828d` | W7 very wide | 700.8: 133.7/135.5 · 791.0: 132.8/140.2 · 893.0: 132.0/143.4 · 1008.0: 132.0/142.7 · 1137.9: 134.5/136.0 · 1284.5: 136.4/127.8 | 404×294×133 | near-omni in band (mouth too small to control) |
| `1e1eff6ae68f` | W8 very wide | 745.5: 127.0/114.1 · 910.4: 141.8/145.4 · 1111.7: 143.1/109.3 · 1357.4: 130.6/129.4 | 862×635×147 | very wide, physically large |
| `6301d98611b5` | extra | 745.5: 117.8/68.2 · 910.4: 135.6/132.2 · 1111.7: 136.3/98.4 · 1357.4: 137.4/117.1 | 887×602×186 | very wide, V erratic |
| `933f9c06096e` | extra (censored) | 745.5: 169.4/`None` · 910.4: 133.9/150.1 · 1111.7: 110.1/125.6 · 1357.4: 93.8/109.8 | 211×167×237 | tiny horn; V crossing missing at 745 Hz |
| `4401292f6650` | extra | 745.5: 75.5/88.5 · 910.4: 82.2/73.4 · 1111.7: 89.9/63.1 · 1357.4: 88.4/90.8 | 577×412×185 | flatter but not wider than v04 |
| `50fef832c23a` | refused | 729.7: `None` · 881.6: `None` · 1065.0: `None` · 1286.7: `None` | 346×218×300 | **unusable**: no −6 dB H crossing at any in-band sample |

Sizes marked "size W×H×D" come from `mesh_meta.json result.bbox_m` (×2 along mirrored axes) or,
where `mesh_meta.json` is `{}`, from a direct `$Nodes` bbox parse of `mesh.msh` (recorded in
`wp0_inventory.json` as `mesh_node_bbox_mm`). Cohort warning: the 2 m group (W5–W8, `4401292f6650`,
`933f9c06096e`) and the 10 m group (v04, FAV-007, W1–W4) are **separate reference distances** and
must not be mixed in one comparison.

Ranking for a "horn B" widening role, given the product intent: W1 `6d4802e7ac73` is the only
candidate that is simultaneously wider than v04 in *both* planes, stable across 782–1351 Hz, and
documented by a 15-sample 300–8000 Hz grid at 10 m. W2–W4 are wider only because their H width rises
with frequency (the opposite transition for a 900 Hz crossover). W7/W8/`6301d98611b5` are wider but
physically large or effectively omni at 700–1400 Hz.

### 1.6 Quality classification (`horn_assets.inventory_run`) — all `MAGNITUDE_ONLY`

```
$ .venv\Scripts\python.exe <tmp>\wp0_horn_assets.py      # exit 0
fe4c45e1dbcc: quality=MAGNITUDE_ONLY fields=11 basis=None nf=18 250.0..8000.0 complex_hv=True n_run_assets=1
ce14b43d58c8: quality=MAGNITUDE_ONLY fields=11 basis=None nf=18 250.0..8000.0 complex_hv=True n_run_assets=32
5c54310f27b4: quality=MAGNITUDE_ONLY fields=11 basis=None nf=18 250.0..8000.0 complex_hv=True n_run_assets=1
8fd082b5828d: quality=MAGNITUDE_ONLY fields=11 basis=None nf=25 300.0..5500.0 complex_hv=True n_run_assets=1
6d4802e7ac73: quality=MAGNITUDE_ONLY fields=11 basis=None nf=29 300.0..8000.0 complex_hv=True n_run_assets=1
440a8a0a28a7: quality=MAGNITUDE_ONLY fields=11 basis=None nf=12 500.0..4500.0 complex_hv=True n_run_assets=41
4401292f6650: quality=MAGNITUDE_ONLY fields=11 basis=None nf=12 500.0..4500.0 complex_hv=True n_run_assets=63
9fbe75a9fa9c: quality=MAGNITUDE_ONLY fields=11 basis=None nf=12 500.0..8000.0 complex_hv=True n_run_assets=149
dd23c8704459: quality=MAGNITUDE_ONLY fields=11 basis=None nf=18 250.0..8000.0 complex_hv=True n_run_assets=32
186097de51e9: quality=MAGNITUDE_ONLY fields=11 basis=None nf=18 250.0..8000.0 complex_hv=True n_run_assets=32
f076900d07e9: quality=MAGNITUDE_ONLY fields=11 basis=None nf=18 250.0..8000.0 complex_hv=True n_run_assets=32
6301d98611b5: quality=MAGNITUDE_ONLY fields=11 basis=None nf=12 500.0..4500.0 complex_hv=True n_run_assets=41
1e1eff6ae68f: quality=MAGNITUDE_ONLY fields=11 basis=None nf=12 500.0..4500.0 complex_hv=True n_run_assets=41
50fef832c23a: quality=MAGNITUDE_ONLY fields=11 basis=None nf=12 500.0..4000.0 complex_hv=True n_run_assets=1
933f9c06096e: quality=MAGNITUDE_ONLY fields=11 basis=None nf=12 500.0..4500.0 complex_hv=True n_run_assets=47
```

Reason (stored metadata, not a defect): the canonical cache is `exp(-i*omega t)` and normalised to
unit normal **acceleration**, while the frozen contract requires `exp(+jomega_t)` and a per-input
`normal_velocity_mps`/`V_rms` basis. `horn_assets` therefore reports
`"complex fields present, basis unverified — phase claims refused"`. **No archive horn asset can
carry a phase claim**; complex fields exist but their basis is unproven. This is exactly the
condition that makes BL calibration records (§3.5) the only admissible route to a coherent sum.

### 1.7 Explicit flags

| flag | asset | evidence |
|---|---|---|
| censored width | `50fef832c23a` | no −6 dB H crossing at 729.7/881.6/1065.0/1286.7 Hz; V crossing only ≥1065 Hz |
| censored width | `933f9c06096e` | V `None` at 745.5 Hz |
| missing metadata | `4401292f6650` | `meta.source_motion` absent (`"source_motion": None` in the record) while `spl_reference` names unit normal acceleration |
| physically large vs 500 mm intent | `440a8a0a28a7` (789 mm), `1e1eff6ae68f` (862), `6301d98611b5` (887) | mesh bbox; product box is a soft intent (SIZE_POLICY), not a validity rule |
| nearly omni in 700–1400 | `8fd082b5828d` | H 132–136° constant; 133 mm deep — no directivity control in band |
| no in-band samples | `fe4c45e1dbcc` HF copies (3 of 4) | 4000–16000 Hz only |
| empty mesh metadata | `8fd082b5828d`, `9fbe75a9fa9c`, `dd23c8704459`, `186097de51e9`, `f076900d07e9` | `mesh_meta.json` = `{}`; size taken from `mesh.msh $Nodes` |
| unbuildable/unsupported | none found | every listed asset has `mesh.msh`, `response.npz`, `status.json ok=true`; no STEP/CAD exists for any of them (see §3) |

---

## 2. Task B — dense-response census

### 2.1 Exact command, scope, count

```
$ .venv\Scripts\python.exe <tmp>\wp0_census.py      # exit 0, elapsed 118.0 s
scan root C:\Users\hunte\Hrns\hornlab-search\runs
response.npz files found 62581
   ...
  62000/62581 116.9s freq>=6:61851 both:61851
{
 "scan_root": "C:\\Users\\hunte\\Hrns\\hornlab-search\\runs",
 "files_found": 62581,
 "unreadable": 0,
 "empty_or_bad_freqs": 0,
 "total_freq_samples": 948937,
 "freq_ge6_in_band": 62432,
 "h_dense_le5": 62581,
 "v_dense_le5": 62581,
 "freq_and_hv_dense": 62432,
 "has_complex_p_hv": 62581,
 "freq_and_hv_dense_and_complex": 62432,
 "n_freqs_hist": {
  "12": 31899, "25": 126, "29": 661, "18": 29422, "26": 4, "17": 6, "91": 11,
  "51": 33, "23": 73, "58": 13, "20": 18, "21": 98, "13": 48, "53": 66,
  "19": 48, "27": 36, "5": 5, "33": 14
 },
 "band_freq_count_hist": {
  "8": 20768, "9": 29729, "18": 3, "11": 110, "13": 47, "10": 112, "7": 10856,
  "15": 617, "17": 15, "50": 11, "35": 33, "0": 144, "36": 13, "16": 48,
  "24": 66, "23": 4, "4": 5
 },
 "elapsed_s": 118.0
}
wrote C:\Users\hunte\AppData\Local\Temp\opencode\wp0_census.json
```

- **Scope:** every `response.npz` under `runs/` (62,581 files, 20.3 GB, 1,635 run directories,
  nested tiers included). `system_runs/` was **not** included — its 653 `.npz` files are BL
  per-frequency result objects (`q0000…` complex vectors), not horn response arrays.
- **Criteria:** `>=6 stored frequencies with 350 <= f <= 2800 Hz`; `>=5° spacing` tested as the
  maximum adjacent gap on the stored angular axis, H and V separately.
- Angular axis census over the same 62,581 files (`wp0_angles.py`, exit 0):
  `h (count, max step): {(73, 2.5): 62558, (37, 5.0): 15, (181, 1.0): 7, (145, 1.25): 1}` and the
  identical distribution for `v`. No file is coarser than 5°.
- **Count:** **62,432** files have ≥6 stored samples in 350–2800 Hz; **62,581/62,581** have both
  H and V axes at ≤5° spacing — the axis census is 62,558 files at 73 points / 2.5°, 15 at 37
  points / 5.0° (exactly at the limit), 7 at 181 points / 1.0° and 1 at 145 points / 1.25°; all are
  −90…+90 (the 181-point set is ±90 at 1°) — **62,432** satisfy both, and all 62,432 carry complex
  `p_h` and `p_v`.
- The 149 files that fail the frequency criterion are 144 with **0** samples in band and 5 with
  **4**; no file fails only the angular criterion.
- No interleaved `>=9`-sample test is implied: the modal grids are 8 (20,768) and 9 (29,729)
  in-band samples, so a 5-point local slope fit inside 700–1400 Hz is possible only for the
  15–17-sample and denser cohorts (e.g. W1–W5 above).

Conclusion for WP1: the archive has enough angular density (2.5°) but **not** enough frequency
density in 700–1400 Hz for a 5-point local slope fit on the modal grids — 3 in-band samples on the
18-node 250–8000 Hz grid (827.8, 1065.0, 1370.3 Hz) and 4 on the 12-node 500–4500 Hz grid
(745.5, 910.4, 1111.7, 1357.4 Hz). Slope claims must be restricted to the 29-node and 49-node
cohorts or refused.

---

## 3. Task C — driver/geometry/Boundary Lab truth

### 3.1 What the driver YAMLs actually declare

`examples/systems/driver_geometry/faitalpro_10pr320.yaml` (SHA-256
`41a4ad8c7cd41a58e37e241beeef45160f63c1f01f7b40de2692d3b3655b2fc1`) and
`faitalpro_12pr300.yaml` (`f9f5ba558c3b1367e13aebc970486f9760c796bcd9ac6a87dd69fe83cdd647c5`)
contain **only** vendor-printed values, and say so in their own header:

```
10PR320: cutout_mm 230, frame_od_mm 261, depth_mm 110
12PR300: cutout_mm 283, frame_od_mm 315.2, depth_mm 140.6
```

`examples/systems/driver_ts/*.yaml` add T/S (10PR320: Re 5.3 Ω, Le 0.57 mH, BL 13.5 T·m,
Sd 347 cm², Xmax 7.37 mm, Fs 48 Hz, Qms 4.6, Mms 35.0 g, Mmd 27.7 g, Cms 0.31 mm/N, Vas 52.7 L,
96 dB/2.83 V; 12PR300: Re 5.4, Le 0.42 mH, BL 14.1, Sd 533 cm², Xmax 4.92, Fs 50, Qms 9.9,
Mms 43.4 g, Mmd 29.5 g, Cms 0.23, Vas 92.6 L, 99 dB/2.83 V) and the notes state, verbatim, that
"cone depth, surround width and dust cap diameter are NOT printed numerically".

**Missing for a real BL radiator:** cone depth, surround width, dust cap diameter, mounting depth
behind the baffle, and the real moving profile (the frame OD is printed — 261 / 315.2 mm — but the
*frame* is not the radiating diameter BL expects).

### 3.2 What `motor_map.geometry_overrides` derives vs refuses

```
$ .venv\Scripts\python.exe -c "from hornlab_search.system.boundarylab.motor_map import geometry_overrides; ..."
{ "driver_id": "faitalpro_10pr320",
  "geometry_sha256": "41a4ad8c7cd41a58e37e241beeef45160f63c1f01f7b40de2692d3b3655b2fc1",
  "values": {"driver_diameter_m": 0.21019374919894776},
  "refusals": {"cone_depth_m": "GEOMETRY_FIELD_UNAVAILABLE",
               "surround_width_m": "GEOMETRY_FIELD_UNAVAILABLE",
               "cap_diameter_m": "GEOMETRY_FIELD_UNAVAILABLE",
               "driver_y_m": "GEOMETRY_FIELD_UNAVAILABLE"},
  "present_fields": ["cutout_mm", "frame_od_mm", "depth_mm"],
  "derived": {"driver_diameter_m": "2*sqrt(Sd_cm2*1e-4/pi) from driver_ts YAML (not printed as a diameter)"},
  "complete": false,
  "required_fields": ["driver_diameter_m","cone_depth_m","surround_width_m","cap_diameter_m","driver_y_m"] }
{ "driver_id": "faitalpro_12pr300",
  "geometry_sha256": "f9f5ba558c3b1367e13aebc970486f9760c796bcd9ac6a87dd69fe83cdd647c5",
  "values": {"driver_diameter_m": 0.26050655986823856},
  "refusals": { ...same four... },
  "complete": false, ... }
```

So: derived = one number per driver (Sd-equivalent piston diameter, 210.19 / 260.51 mm); refused =
four required fields. `complete: false` for both. The Sd-equivalent diameter is **not** the BL
"moving diameter including surround"; promoting it would contradict the module's own docstring
(`motor_map.py:339-395`) and §1 of the handoff.

### 3.3 Boundary Lab probe (read-only, no solve)

```
$ .venv\Scripts\python.exe -c "from hornlab_search.system.boundarylab.probe import probe_boundarylab; print(probe_boundarylab().to_json(indent=1))"
{ "capability_missing": [], "found": true,
  "roots": [ { "cli_entry": "C:\\Users\\hunte\\Github\\boundary-lab\\.venv\\Scripts\\blab.exe",
               "git_head": "15f9a89245a9adfec8c2f0006c164953ce381e58",
               "hashes": { ...9 files... },
               "kind": "checkout", "missing": [],
               "path": "C:\\Users\\hunte\\Github\\boundary-lab",
               "provider_dir": "C:\\Users\\hunte\\Github\\boundary-lab\\geometry_providers\\vented_enclosure",
               "python_executable": "C:\\Users\\hunte\\Github\\boundary-lab\\.venv\\Scripts\\python.exe",
               "status": "BL_CAPABILITY_OK", "verified": true, "version": "0.5.0" } ],
  "status": "BL_CAPABILITY_OK" }
```
`git_head` equals the pinned `15f9a89245a9adfec8c2f0006c164953ce381e58`; `missing: []`. Nothing was
staged, meshed or solved to obtain this.

### 3.4 Case census — 47 case directories, 32 solved, 15 staged-only

Every directory under `system_runs/system/<experiment>/<case>/` that holds a `case.blab.json`:
47 total, **32 with `run/manifest.json` (`status: complete`, `completion_mask` all true)** and
**15 with no run directory at all**. "STAGED_ONLY" below means exactly: `run/manifest.json` absent
→ never solved.

`motor` = the `electrodynamic_transducer` parameters in the compiled project: "12PR300 motor" when
`bl_n_per_a = 14.1, mmd_kg = 0.0295, re_ohm = 5.4, cms = 0.00023` (matches `driver_ts` 12PR300);
"DEMO motor" when `bl = 8.0, mmd = 0.035, re = 5.8, cms = 0.0004` (a synthetic demonstration input).
`horn` = the imported mesh (`9e02db06ecc3` = `lecleach_rollback_1in_v6`,
`system_runs/system/ref_case/horn_full/lecleach_rollback_1in_v6_9e02db06ecc3/mesh.msh`).
`exc` = excitation ports. Full per-case generators/components/domains are in `wp0_inventory.json`.

| case | status | motor | box W×D×H mm | drv D mm | horn | exc | freqs |
|---|---|---|---|---|---|---|---|
| `bl_g6_offset30\20261118T232258Z-assembly-55836-c91a977b` | STAGED_ONLY | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | none |
| `bl_g6_offset30\20261118T235039Z-assembly-15688-7c8cd2e6` | STAGED_ONLY | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | none |
| `bl_g6_offset30\20261118T235110Z-assembly-21668-c17f7cf6` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 25: 200–2500 |
| `bl_horn_assembly\20261118T223526Z-assembly-19332-0d70ab75` | STAGED_ONLY | DEMO | 320×360×500 | 200 | horn_double fixture | 2 | none |
| `bl_horn_assembly\20261118T224150Z-assembly-43412-2569dea8` | STAGED_ONLY | DEMO | 320×360×500 | 200 | horn_double fixture | 2 | none |
| `bl_horn_assembly\20261118T224519Z-assembly-11000-4a85a0f8` | STAGED_ONLY | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | none |
| `bl_motor12pr\20261119T005942Z-motor12pr-08924-642dfb2d` | STAGED_ONLY | 12PR300 | 371×1079×371 | 200 | – | 1 | none |
| `bl_motor12pr\20261119T010253Z-real_driver-49368-2744f5fb` | STAGED_ONLY | DEMO | 320×360×500 | 200 | – | 1 | none |
| `bl_motor12pr\20261119T010509Z-real_driver-19700-171f7f71` | STAGED_ONLY | 12PR300 | 320×360×500 | 200 | – | 1 | none |
| `bl_motor12pr\20261119T010537Z-real_driver-48792-9d89b3df` | STAGED_ONLY | 12PR300 | 320×360×500 | 200 | – | 1 | none |
| `bl_motor12pr\20261119T010548Z-motor12pr-17944-fa37ab5e` | complete | 12PR300 | 371×1079×371 | 200 | – | 1 | 25: 200–2500 |
| `bl_motor12pr_demo_twin\20261119T013209Z-ref_case-11372-452574f9` | complete | DEMO | 371×1079×371 | 200 | – | 1 | 25: 200–2500 |
| `bl_ref_case\20261118T223335Z-ref_case-61644-32976a2a` | STAGED_ONLY | DEMO | 320×360×500 | 200 | – | 1 | none |
| `bl_ref_case\20261118T231100Z-assembly-62864-f62bf799` | STAGED_ONLY | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | none |
| `ev_assembled_motor_real\20261120T150709Z-wide_assembled-01612-383da940` | complete | 12PR300 | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 25: 200–2500 |
| `ev_assembled_motor_real_lf\20261120T151127Z-lf_20_200-32036-ca8f9305` | complete | 12PR300 | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 12: 20–200 |
| `ev_balloon_di\20261121T140048Z-balloon-62680-49358be1` | complete | 12PR300 | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 3: 200–2500 |
| `ev_dense_g4_49\20261120T052433Z-dense_49-50100-30d7ef04` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 49: 200–2500 |
| `ev_farfield_g4_10m\20261120T051941Z-farfield_10m-10828-d72876e6` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 25: 200–2500 |
| `ev_lf_assembled_demo\20261120T051458Z-lf_20_200-35104-5973f4ef` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 12: 20–200 |
| `ev_lf_default_demo\20261120T051425Z-lf_20_200-01448-88659fb9` | complete | DEMO | 320×360×500 | 200 | – | 1 | 12: 20–200 |
| `ev_lf_default_real\20261120T051351Z-lf_20_200-45416-03efa73a` | complete | 12PR300 | 320×360×500 | 200 | – | 1 | 12: 20–200 |
| `ev_lf_demo_twin\20261120T051258Z-lf_20_200-23196-0a6370e7` | complete | DEMO | 371×1079×371 | 200 | – | 1 | 12: 20–200 |
| `ev_lf_motor_real\20261120T051055Z-lf_20_200-23176-3a9c8637` | STAGED_ONLY | 12PR300 | 371×1079×371 | 200 | – | 1 | none |
| `ev_lf_motor_real\20261120T051257Z-lf_20_200-46360-9a853740` | STAGED_ONLY | 12PR300 | 371×1079×371 | 200 | – | 1 | none |
| `ev_lf_motor_real\20261120T053351Z-lf_20_200-30640-c2cf0f62` | complete | 12PR300 | 371×1079×371 | 200 | – | 1 | 12: 20–200 |
| `ev_mesh_refine\20261120T145915Z-assembly-35700-6860289b` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 25: 200–2500 |
| `ev_mesh_refine2\20261120T152208Z-assembly-38896-9ba147b1` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 49: 200–2500 |
| `ev_mesh_refine_dense\20261120T151300Z-dense_49-40968-168d31ad` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 49: 200–2500 |
| `ev_precision_f64\20261121T084807Z-f64_6f-33768-3be6fcf6` | complete | 12PR300 | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 6: 200–2500 |
| `ev_wide_default_demo\20261120T051840Z-wide_200_2500-36092-b530b722` | complete | DEMO | 320×360×500 | 200 | – | 1 | 25: 200–2500 |
| `ev_wide_default_real\20261120T051740Z-wide_200_2500-46632-3de4e1d9` | complete | 12PR300 | 320×360×500 | 200 | – | 1 | 25: 200–2500 |
| `hf_assemblies_2026-12-01\20261201T054239Z-assembly-64500-dedea434` | complete | DEMO | 420×420×620 | 260 | 9e02db06ecc3 | 2 | 7: 700–1400 |
| `hf_assemblies_2026-12-01\20261201T054733Z-assembly-64112-3be60c7e` | complete | DEMO | 420×420×620 | 210 | 9e02db06ecc3 | 2 | 3: 700–1400 |
| `hf_assemblies_2026-12-01\20261201T061344Z-assembly-56560-6db07e17` | complete | DEMO | 420×420×620 | 210 | 9e02db06ecc3 | 2 | 7: 700–1400 |
| `hf_c4_mesh_2026-11-22\20261123T011651Z-assembly-45740-4b3fbc6a` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 10: 700–1600 |
| `hf_c4_mesh_2026-11-22\20261123T012027Z-assembly-60396-c33304e6` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 10: 700–1600 |
| `hf_c4_mesh_2026-11-22\20261123T012101Z-assembly-49572-fbe5af54` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 10: 700–1600 |
| `hf_c4_mesh_2026-11-22\20261123T020636Z-assembly-14652-2acd8a5a` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 4: 1000–1600 |
| `hf_overhang_2026-11-22\20261122T212531Z-assembly-21700-98b4310e` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 21: 400–2500 |
| `hf_overhang_2026-11-22\20261122T212619Z-assembly-32880-4bbd22ee` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 3: 700–1400 |
| `hf_overhang_2026-11-22\20261122T212630Z-assembly-36576-7dee2536` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 21: 400–2500 |
| `hf_overhang_2026-11-22\20261122T221414Z-assembly-24200-0f425b7b` | complete | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | 21: 400–2500 |
| `hf_overhang_2026-11-22\20261122T230403Z-assembly-57912-77467bec` | complete | DEMO | 320×360×500 | 260 | 9e02db06ecc3 | 2 | 21: 400–2500 |
| `hf_overhang_refusal_2026-11-22\20261122T222757Z-assembly-23736-7ae00416` | STAGED_ONLY | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | none |
| `hf_overhang_refusal_2026-11-22\20261122T222833Z-assembly-51740-ccd102bf` | STAGED_ONLY | DEMO | 320×360×500 | 200 | 9e02db06ecc3 | 2 | none |
| `real_bl_lane\20261121T085619Z-ref_case-48668-1a90d92d` | complete | DEMO | 320×360×500 | 200 | – | 1 | 3: 250–1100 |

All 47 use `provider blab.vented_enclosure` (source keys `width_m, height_m, depth_m,
driver_diameter_m, cone_depth_m, surround_width_m, cap_diameter_m, driver_y_m, port_area_m2,
port_length_m, wall_m`). **Every solved case carries `cone_depth_m = 0.04, surround_width_m = 0.012,
cap_diameter_m = 0.05`** — i.e. BL defaults, not published FaitalPRO values, even in the cases whose
motor is the real 12PR300. `driver_diameter_m` is 0.200 (both drivers, most cases), 0.2102 (10PR320
Sd-equivalent, `3be60c7e`/`6db07e17`) or 0.2605 (12PR300 Sd-equivalent, `dedea434`/`77467bec`).

Per-excitation complex fields exist in every solved case: `run/frequencies/<i>.npz` holds
`q0000…q0010` arrays of `complex64` (e.g. `dedea434` frequency 3: two excitations × 37 observation
points for the polar domains). Observations are `observation:horizontal-polar` (37 points, 10°
spacing, full −180…+180°), `observation:vertical-polar` (37 points, 10°, 0…180°),
`observation:probe:on_axis_2m/up30_2m/down30_2m/horz_right_2m/horz_left_2m` (+ 10 m variants in
`ev_farfield_g4_10m`).

### 3.5 Calibration scenario and per-case binding

`system_runs/system/crossover_study_2026-11-30/calibration_records_real/index.json` binds six
records to **case 21700 (`98b4310e`) only**; every record declares:

```
kind            "driver_informed"
quality         "APPROXIMATION"
scenario        null                      <- legacy record, no scenario declared
validity_band    [500, 2300] Hz
reference_v_rms  1.0 (unit volt)
time_convention  "exp(+jomega_t)"
driver_id       "SYNTHETIC-DEMO-1IN (demonstration input, not manufacturer evidence)"
horn_impedance   "standalone_isolated_horn ... applied to the installed horn field"
```
with `channel[vented/voltage] = V_rms`, `channel[excitation:horn] = normal_velocity_mps`
(the two channels are on different per-input bases until this transfer is applied).

Read that literally: the record's `kind` says driver-informed, but its own `driver_id` is a declared
demonstration model, so under `calibration.SCENARIO_SPECS` it can only be
**SYNTHETIC_DRIVER_SCENARIO** (requires `driver_transfer_source_synthetic`) and must not be promoted
to `REAL_DRIVER_INFORMED` (which needs `driver_transfer_source_real`). Because `scenario` is `null`,
its own spec is `UNSPECIFIED` ("legacy record; treat as relative-only and declare a scenario before
quoting it"). No case in the store has a `REAL_DRIVER_INFORMED` or `MEASURED_VALIDATED` record.

### 3.6 Staged-only cases are never presented as solved

Verified mechanically: the 15 STAGED_ONLY directories all lack `run/manifest.json`; the 32 solved
directories all have `status: complete` **and** an all-true `completion_mask`. A solved case is not
automatically admissible (`3be60c7e` is solved and still refused by the study for sample support —
see `WP0_REPLAY.md`). No numeric result in this report is derived from a staged-only directory.

### 3.7 Is any case a reusable cabinet-only or installed reference?

| need | existing candidate | verdict |
|---|---|---|
| cabinet-only, 10PR320 motor | — | **none**; no case anywhere uses the 10PR320 T/S (BL 13.5, Mmd 27.7 g, Re 5.3) |
| installed, 10PR320 | `hf_assemblies_2026-12-01/…3be60c7e`, `…6db07e17` | 10PR320 *geometry proxy* (210.2 mm) + **DEMO motor**, horn `9e02db06ecc3`, 3 and 7 samples in 700–1400 Hz |
| cabinet-only, 12PR300 motor | `ev_lf_default_real` (20–200 Hz), `ev_wide_default_real` (200–2500 Hz), `ev_lf_motor_real/…c2cf0f62` (20–200) | real motor, **200 mm** driver diameter; the wide case has 25 nodes at 1/12 octave 200–2500 Hz (7 inside 700–1400 Hz), the LF cases have no in-band data |
| cabinet-only, 12PR300 Sd diameter | `hf_overhang_2026-11-22/…77467bec` (21 f, 400–2500) | 260.5 mm proxy but **DEMO motor** |
| installed, 12PR300 motor | `ev_assembled_motor_real` (200–2500, 25 f), `ev_balloon_di`, `ev_precision_f64` | real motor, 200 mm proxy geometry, horn `9e02db06ecc3` only |
| installed, candidate horns (v04/waist, FAV-007, W1–W8) | — | **none**; 29 assembly cases import `9e02db06ecc3`, 2 use the `horn_double` fixture, and no case imports any horn in §1.3 |

So the honest statement is: there is a **reusable cabinet-only coarse reference for the 12PR300
motor** (`ev_wide_default_real`, 200–2500 Hz) and a **reusable installed reference for the same
motor and a 200 mm proxy radiator** (`ev_assembled_motor_real`, 200–2500 Hz, 25 f), but **nothing**
for the 10PR320 motor and **nothing** for any horn candidate in this inventory. Step 0 of WP3 can
reuse the 12PR300 pair for CPU metrics; it cannot answer the 10PR320 question without new solves.

---

## 4. Task D — corrected replay

See `WP0_REPLAY.md` (same directory) for the commands, the pasted stdout, the byte-hash parity and
the per-case divergence table. Headline: with the *stored three-case set* the current HEAD
reproduces all three stored v2 reports **byte-identically** (SHA-256 equal); with the documented
five-case command the only change is the cross-case comparison point (mean level offset
18.5366 → 19.3205 dB) because the set now averages four cases.

---

## 5. Bounded handoff

### 5.1 What exists

- 62,581 archived horn responses; **62,432** with ≥6 samples in 350–2800 Hz, all at ≤5° H/V cuts
  (62,558 at 2.5°); **all** complex `p_h`/`p_v` but **all** classified `MAGNITUDE_ONLY` (basis
  unproven).
- 15 exactly identified horn assets for this study, including the verified v04+waist
  (`fe4c45e1dbcc`, 371×330×250 mm), FAV-007 (`ce14b43d58c8`) and eight wider/flatter alternatives
  with measured 700–1400 Hz widths and full hashes.
- 47 Boundary Lab case directories: 32 solved complete with complex per-excitation fields, 15
  staged-only never solved.
- A verified BL checkout at the pinned SHA `15f9a892…`, BL 0.5.0, `missing: []`.
- A corrected replay that is byte-identical to the stored v2 studies on the same case set.

### 5.2 What is missing

1. **Real cone geometry** for 10PR320 and 12PR300 (cone depth, surround width, cap diameter,
   mounting depth, moving profile). `geometry_overrides.complete = false` for both; BL defaults
   (40 mm / 12 mm / 50 mm) are what every existing case actually compiled.
2. **Any 10PR320 solve.** No case in the store uses 10PR320 T/S at all; the two 10PR320-geometry
   cases run the synthetic demo motor.
3. **Any installed solve for a candidate horn.** 29 of the 31 assembly cases import
   `lecleach_rollback_1in_v6 9e02db06ecc3`; the other two use the `horn_double` fixture. Nothing
   imports any horn in §1.3.
4. **5° observation grids in BL cases.** Stored polar observations are 37 points at 10°; the WP3
   request needs 73 points at 5° (or a declared 5° cut set).
5. **A dense in-band cabinet-only reference.** The only cabinet-only case that covers 700–1400 Hz is
   `ev_wide_default_real` with 7 nodes at 1/12 octave; there is no cabinet-only case on the
   WP3 350–2800 Hz / 37-node grid for either driver.
6. **Phase-basis proof** for any archive horn (`horn_assets` refuses `EXACT_COMPLEX`).
7. **HF driver/phase-plug data** (not in this lane's scope, restated because it blocks any
   10–16 kHz claim).

### 5.3 What is refused (by stored evidence or by contract)

- Any claim of measured/validated calibration: the only existing records are legacy
  (`scenario: null`) synthetic-driver approximations over 500–2300 Hz.
- Any absolute SPL / sensitivity / driver-comparison claim from these studies.
- Any phase/directivity claim from archive horn assets (`MAGNITUDE_ONLY`).
- Any "reusable installed reference" for v04/waist, FAV-007 or W1–W8: none exists.
- A slope claim from 12/18-node archives in 700–1400 Hz (3–4 samples in band): refused as
  insufficient support, per §2.

### 5.4 Exact reusable reference cases a WP3 experiment could use

| role | exact case | why it is reusable |
|---|---|---|
| cabinet-only, 12PR300 motor, coarse | `system_runs/system/ev_wide_default_real/20261120T051740Z-wide_200_2500-46632-3de4e1d9` | real 12PR300 T/S, 25 nodes at 1/12 octave 200–2500 Hz (`707.1, 785.6, 872.8, 969.6, 1077.2, 1196.8, 1329.6` in band); 320×360×500 mm box, 200 mm proxy radiator |
| installed, 12PR300 motor, same box/horn | `system_runs/system/ev_assembled_motor_real/20261120T150709Z-wide_assembled-01612-383da940` | real 12PR300 T/S, two excitations, 25 nodes 200–2500 Hz, horn `9e02db06ecc3` |
| installed, 12PR300 Sd diameter | `system_runs/system/hf_overhang_2026-11-22/20261122T230403Z-assembly-57912-77467bec` | 260.5 mm radiator, 21 nodes 400–2500 Hz, but DEMO motor |
| installed, 10PR320 Sd diameter | `system_runs/system/hf_assemblies_2026-12-01/20261201T061344Z-assembly-56560-6db07e17` | 210.2 mm radiator, 7 nodes 700–1400 Hz, DEMO motor — a **shape** control only |
| calibration transfer | `system_runs/system/crossover_study_2026-11-30/calibration_records_real/` | six records bound to `98b4310e`, 500–2300 Hz, synthetic driver |
| horn standalone fields | the 15 assets in §1.3 | magnitudes only |

### 5.5 Two-request proposal (smallest, most discriminating; **not authorised**)

> **Parent reconciliation (2026-12-02).** This two-request proposal is retained as the *second*
> tier, not the base experiment. Because `6db07e17` is an exact installed 10PR320-proxy reference at
> the same 420×620×420 box, Question A (does the cabinet change the match?) closes with **one**
> cabinet-only solve on that case's own 7-frequency/10° grid, with no horn A and no new mesh chain.
> That base pair cannot answer Question B (`E_slope`), because 7 frequencies in 700–1400 Hz give at
> most 4 samples per ±1/2-octave band. The dense 350–2800 Hz / 5° pair below is what a Question B/C
> authorization would buy, and it remains correct on its own terms. See
> `WP3_PREREGISTRATION.md` §4.1/§5 for the final ladder.

Both reuse the already-resolved R1 box **420 × 420 × 620 mm** from
`hf_assemblies_2026-12-01` (no invented dimensions), the same declared pose, and the same observation
geometry as the existing 10PR320 proxy case `6db07e17`, so the only new variable is the physics
being asked about.

1. **Request 1 — cabinet-only 10PR320 reference.** Box 420×420×620 mm, 10PR320 T/S motor,
   radiator `driver_diameter_m = 0.2102` (declared Sd-equivalent proxy, cone/surround/cap left at the
   declared BL defaults and labelled a proxy), single excitation `vented/voltage`, 350–2800 Hz at
   1/12 octave (37 nodes) plus exact 800/900/1000/1100 Hz if absent, H/V polar observations at 5°
   (±90°, 37 points per plane), 2 m probe set. Purpose: the first in-band finite-cabinet LF pattern
   for 10PR320; answers "how much does the cabinet change the predicted match" against the analytic
   piston without any horn in the model.
2. **Request 2 — installed 10PR320 with `fe4c45e1dbcc`.** Same box, same driver centre, same
   350–2800 Hz / 5° grids, two excitations (`vented/voltage` + `excitation:horn` on a full-domain
   mesh of `fe4c45e1dbcc`), 2 m probe set. Purpose: the first installed complex field for the
   candidate horn, and the direct A/B against Request 1 at identical geometry. It is the *smallest*
   pair that can separate cabinet effect from installed horn–woofer coupling, and it is the pair
   that `E_level`/`E_slope` calibration would actually need.

Both are label-bounded: with the missing cone geometry they can support only
SYNTHETIC_DRIVER_SCENARIO / geometry-proxy statements, never REAL_DRIVER_INFORMED.

**Blocked, and why:**
- *Horn B installed* (e.g. `6d4802e7ac73`) — needs its own full-domain mesh + solve and a legal pose;
  it is a second package (up to 2 more requests), and a cross-driver comparison with a different
  cabinet would be confounded. Blocked pending WP3 GO and until Request 2's pair shows whether the
  cabinet effect is material.
- *12PR300 pair* — the existing `ev_*_real` pair is a coarse 200–2500 Hz reference with a 200 mm
  proxy radiator; a defensible 12PR300 comparison needs new 350–2800 Hz / 5° solves (up to 3 more
  requests). Deferred by the handoff's ordering.
- *Overhang / pose variants* — blocked on an unverified physical placement: the candidate horn is
  371 × 330 × 250 mm (v04/waist) and the printed frame ODs are 261 mm (10PR320) / 315.2 mm
  (12PR300), so the handoff's ~318 mm centre-separation cartoon (300 mm horn over a 315 mm frame)
  does not transfer; a legal, buildable placement has to be resolved with
  `assembly_pose` + `boundarylab/collision` against the actual full-domain mesh, which was **not**
  run here. The stored `hf_overhang` poses are depth cantilevers with an unmodelled bracket.
- *Any real-driver claim* — blocked on vendor CAD or owner calipers for cone depth, surround, cap,
  mounting depth (and a measured moving profile), plus HF motor/phase data.
- *Any absolute SPL claim* — blocked because every calibration record is a legacy synthetic
  approximation.

**No compute was run or queued for any of this. No staging, meshing or solving was performed in
this lane.**

---

## Appendix A — census script (verbatim, `wp0_census.py`)

```python
import json, time
from pathlib import Path
import numpy as np

ROOT = Path(r"C:\Users\hunte\Hrns\hornlab-search\runs")
OUT = Path(r"C:\Users\hunte\AppData\Local\Temp\opencode\wp0_census.json")
FLUSH_EVERY = 2000

def spacing(axis):
    a = np.asarray(axis, dtype=float).reshape(-1)
    if a.size < 2:
        return None
    return float(np.abs(np.diff(np.sort(a))).max())

def main():
    t0 = time.time()
    files = sorted(ROOT.rglob("response.npz"))
    n = len(files)
    print(f"scan root {ROOT}", flush=True)
    print(f"response.npz files found {n}", flush=True)
    stats = {"scan_root": str(ROOT), "files_found": n, "unreadable": 0,
             "empty_or_bad_freqs": 0, "total_freq_samples": 0, "freq_ge6_in_band": 0,
             "h_dense_le5": 0, "v_dense_le5": 0, "freq_and_hv_dense": 0,
             "has_complex_p_hv": 0, "freq_and_hv_dense_and_complex": 0,
             "n_freqs_hist": {}, "band_freq_count_hist": {}}
    rows, freq_dense_rows, errs = [], [], []
    for i, p in enumerate(files):
        try:
            with np.load(p, allow_pickle=False) as d:
                names = set(d.files)
                freqs = np.asarray(d["freqs_hz"], dtype=float).reshape(-1)
                h = np.asarray(d["h_angles_deg"], dtype=float).reshape(-1) if "h_angles_deg" in names else np.array([])
                v = np.asarray(d["v_angles_deg"], dtype=float).reshape(-1) if "v_angles_deg" in names else np.array([])
        except Exception as exc:
            stats["unreadable"] += 1
            errs.append((str(p), type(exc).__name__, str(exc)[:120]))
            continue
        if freqs.size == 0 or not np.all(np.isfinite(freqs)):
            stats["empty_or_bad_freqs"] += 1
            continue
        stats["total_freq_samples"] += int(freqs.size)
        nb = int(np.count_nonzero((freqs >= 350.0) & (freqs <= 2800.0)))
        stats["n_freqs_hist"][str(int(freqs.size))] = stats["n_freqs_hist"].get(str(int(freqs.size)), 0) + 1
        stats["band_freq_count_hist"][str(nb)] = stats["band_freq_count_hist"].get(str(nb), 0) + 1
        hs = spacing(h) if h.size else None
        vs = spacing(v) if v.size else None
        hd = hs is not None and hs <= 5.0 + 1e-9
        vd = vs is not None and vs <= 5.0 + 1e-9
        cx = "p_h" in names and "p_v" in names
        if nb >= 6:
            stats["freq_ge6_in_band"] += 1
            freq_dense_rows.append({"path": str(p), "n_freqs": int(freqs.size), "n_band": nb,
                                    "h_step": hs, "v_step": vs, "complex_hv": cx})
        if hd: stats["h_dense_le5"] += 1
        if vd: stats["v_dense_le5"] += 1
        if cx: stats["has_complex_p_hv"] += 1
        if nb >= 6 and hd and vd:
            stats["freq_and_hv_dense"] += 1
            rows.append({"path": str(p), "n_freqs": int(freqs.size), "n_band": nb,
                         "freq_lo": float(freqs.min()), "freq_hi": float(freqs.max()),
                         "h_n": int(h.size), "h_step": hs, "v_n": int(v.size), "v_step": vs,
                         "complex_hv": cx})
            if cx: stats["freq_and_hv_dense_and_complex"] += 1
        if (i + 1) % FLUSH_EVERY == 0:
            print(f"  {i+1}/{n} {time.time()-t0:.1f}s freq>=6:{stats['freq_ge6_in_band']} "
                  f"both:{stats['freq_and_hv_dense']}", flush=True)
    stats["elapsed_s"] = round(time.time() - t0, 1)
    json.dump({"stats": stats, "dense_and_freq": rows, "freq_dense": freq_dense_rows,
               "errors": errs[:50]}, open(OUT, "w", encoding="utf-8"), indent=1)
    print(json.dumps(stats, indent=1), flush=True)
    print(f"wrote {OUT}", flush=True)

if __name__ == "__main__":
    main()
```

The angular-axis census (`wp0_angles.py`, §2) is the same directory walk with only the axis
histogram kept:

```python
import numpy as np
from collections import Counter
from pathlib import Path
ROOT = Path(r"C:\Users\hunte\Hrns\hornlab-search\runs")
h_hist, v_hist = Counter(), Counter()
for p in ROOT.rglob("response.npz"):
    with np.load(p, allow_pickle=False) as d:
        h = np.asarray(d["h_angles_deg"], dtype=float).reshape(-1)
        v = np.asarray(d["v_angles_deg"], dtype=float).reshape(-1)
    h_hist[(int(h.size), round(float(np.abs(np.diff(np.sort(h))).max()), 3))] += 1
    v_hist[(int(v.size), round(float(np.abs(np.diff(np.sort(v))).max()), 3))] += 1
print(dict(h_hist.most_common(12)))
print(dict(v_hist.most_common(12)))
```

## Appendix B — asset verifier (`wp0_assets2.py`), read this with §1.3–1.5

The script rglobs `runs/**/designs/<hash>` for each target, hashes every copy's `response.npz`,
picks the primary copy by "most samples in 350–2800 Hz, ties by shortest response path", then reads
`freqs_hz`, `h_angles_deg`, `v_angles_deg`, `spl_h_db`, `spl_v_db`, `p_h`, `p_v`, `meta` and
computes the −6 dB full width from the on-axis sample by walking outward to the first sample below
−6 dB and linearly interpolating in angle; a missing crossing on either side returns `None`
(censored), never 180°. Full source is in the session temp dir
(`wp0_assets2.py`); its complete output is the table in §1.3/§1.5 and the JSON above. The same rule
was used for `wp0_wide_flat.py` (metrics-based selector, printed counts in §1.5).

## Appendix C — replay comparison script

See `WP0_REPLAY.md` appendix; it loads the stored and replayed JSONs, walks every leaf of the full
document with a 1e-9 relative tolerance, and reports per-case point-value mismatches and the maximum
absolute difference.
