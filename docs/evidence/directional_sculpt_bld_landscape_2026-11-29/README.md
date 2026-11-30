# Native BLD → landscape parents (WP3 / plan ticket T1), 2026-11-29

**Scope.** CPU geometry only, no GPU, no night, no `hornlab-search run/search`. It answers the owner brief §1
question — *do the native BLD parameters already give the geometric authority we need for a landscape
(RX34-class, then 80 × 50) parent?* — by developing the verified native BLD recipe (R4_entry: `a0 = 8 − 35 cos⁴ψ`,
36 mm driver-matched 2° entry, BLD `k 3 / q 4.5 / r 0.25 / m 0.82 / b 0.29`, native rollback) into landscape
proportions with the **existing** v2/v3 YAML laws only. No new generator, no STL stretch, no CAD re-section.

| | |
|---|---|
| Machine / date | Windows, `.venv\Scripts\python.exe` (3.12), 2026-11-29; a GPU night was live → offline/CPU only |
| Bank | `examples/typologies/directional_sculpt_bld_landscape_2026-11-29/bank.yaml` |
| Built run | `runs/directional_sculpt_bld_landscape_2026-11-29/` |
| Report tool | `tools/geometry/directional_bld_landscape_report.py` |
| Tables / JSON | `authority_table.md`, `report_2026-11-29.log`, `runs/…/report.json` (this directory) |
| Raw build log | `build_2026-11-29.log`; v2-fallback probe log `l2_v2_fallback_2026-11-29.log`; parent-admission probe log `parent_admission_probe_2026-11-29.log` |

**Answer in one paragraph.** The native parameters carry the *aperture* and the *constriction* to landscape
proportions with no new parameter (superellipse a/b alone reproduces 416.0 × 290.0 exactly, and the H waist stays
at 0.359 r0). They do **not** carry the *depth* or a *planar mouth*: the native rollback has no axial station to
plane, so the front-plane lever is refused (L2) and the landscape mouth turns over 67.7 mm deeper on H than on V.
They also cannot carry *coverage development onto 80 × 50* while keeping the full BLD pinch: the RX anchor `a_H 30°`
and the BLD `a0_H −27°` are individually legal but jointly infeasible (the H meridian crosses the axis), so the
deepest pinch the RX anchors admit is `amp 27` (0.409 r0). Every case is non-monotone in section area by 1.5–3.2 %
at z ≈ 7–8 mm — **the same 3.2 % the CAD-verified R4_entry parent already has**, so this is a property of the BLD
entry, not of landscape sizing.

---

## 1. What was built

`[measured]` — invocation (RECONSTRUCTED: the build log does not echo its own command line):

```
.venv\Scripts\python.exe tools/geometry/directional_sculpt_v3.py examples/typologies/directional_sculpt_bld_landscape_2026-11-29/bank.yaml --out runs/directional_sculpt_bld_landscape_2026-11-29
```

mesh defaults = the R4_entry settings: epw 6, f_max 8000 Hz, throat res 0.5 (with the tool's documented step-up
to 0.75 when the 0.5 attempt is refused). The six status lines of `build_2026-11-29.log`, quoted verbatim and in
order — **eliding** the mesher warning blocks that sit between them (quoted in §7) and PowerShell's
`NativeCommandError` frame at lines 1–10, trailing whitespace trimmed:

```
L0: meshed  tri=7215  scale=0.5
L1: meshed  tri=6954  scale=0.5
L2: refused  tri=None  scale=None  ValueError: native return cannot be combined with slot, front_plane or independent return settings
L3: meshed  tri=5661  scale=0.75
L4: refused  tri=None  scale=None  ValueError: row psi 0.0: non-positive radius
L4b: meshed  tri=5609  scale=0.75
```

The case table's SHAs are the full `mesh_sha256` from each `case.json`.

| case | what it is | control | status | mesh SHA256 |
|---|---|---|---|---|
| L0 | R4_entry unchanged (square 368.5 × 368.5 × 156.8) | R4_entry | meshed, 7215 tri | `93058ec6fee4f9de9db554a6183e42cacc7d9a3f82ff201a5d98770ca5df27a3` |
| L1 | aperture 416 × 290 by superellipse a/b only | L0 | meshed, 6954 tri | `894f1cc908375072fae54cd6cf827dd754597a9f2e56a0918f06360c76aa8993` |
| L2 | **P2a**: L1 + `front_plane 204` | L1 | **refused** | — |
| L3 | **P2b**: L1 laws + `front_plane 204` + independent return ρ30/200°/12 | L2 | meshed, 5661 tri | `82c53df8498cf4b35b79d19a44727bf219f4a0d91f205650735b30f3cfac3866` |
| L4 | L3 + RX body anchors `a [30, 28.5, 26, 22, 20]` | L3 | **refused** | — |
| L4b | probe beyond the WP table: L4 intent at the deepest legal pinch (`amp 27`) | L3 | meshed, 5609 tri | `6f2bba1a71887714f9f9517900cc7eecf0777abd9f657b1cec744b2b8d9f6ee7` |

Reference anchors rendered from the archived run (`runs/directional_sculpt_v3_2026-11-28_r2/`, untouched):
`R4_entry` `93058ec6fee4f9de9db554a6183e42cacc7d9a3f82ff201a5d98770ca5df27a3` (= L0),
`E6_replay` `483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a`.

**L0 reproduces the saved parent bit-for-bit** `[measured]`: `rows_sha256`
`3cab8b2ae0c46144416ae1d7ac4ccd6b68b960c79472cbea940f0a8ca255b92f` and `mesh_sha256` are identical to
`runs/directional_sculpt_v3_2026-11-28_r2/R4_entry/case.json`, and the report's deviation of L0 against
R4_entry is `max |delta| 0.00 mm` (first row of the deviation table). One provenance difference: the archived
run pinned `grid.py` `04a89ef1…`, the current tree has `26864f36…`; the emitted grid and the mesh are
nevertheless unchanged, so that edit is mesh-neutral for this geometry. A second full rebuild into a scratch
directory reproduced every `mesh_sha256` and `rows_sha256` of all six cases (checked case by case).

### Two kernel facts that shaped the bank (both measured, not assumed)

1. **The v3 native branch does not evaluate `size_to`** (it builds `case["spec"]` verbatim). L1/L2 therefore
   carry the *solved* superellipse `a/b` as numbers: `208.0 / 145.0`, n 2.0 = the `directional_sculpt_v2.size_to`
   solution for a 416 × 290 outer envelope on the pinch-free body. n 2.0 is the one exponent for which the R4
   anchor `a = b = 184.252` is exactly a circle, so the exponent is not a free choice.
2. **`front_plane` and `return.native` are mutually exclusive.** `_directional_sculpt_v3.validate` refuses the
   pair, and the v2 native branch ignores `front_plane` *and* `entry`. That is why L2 has no legal fallback —
   see §5.

---

## 2. Authority tables

Generated by `tools/geometry/directional_bld_landscape_report.py … --md authority_table.md`
(byte-identical copy in this directory; `report.json` carries every field plus the per-case purpose strings).

### 2.1 Constriction and termination

<!--TABLE:CONSTRICTION-->
| case | status | min r/r0 | waist psi (deg) | waist z (mm) | waist z / d | waist chord (mm) | orth. opening at waist (mm) | orth / waist | mouth z spread (mm) | roll-on station z range (mm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 | meshed | 0.359 | 0.0 | 36.9 | 1.02 | 12.9 | 63.9 | 4.94 | 27.7 | - |
| L1 | meshed | 0.359 | 0.0 | 37.7 | 1.05 | 12.9 | 65.5 | 5.07 | 67.7 | - |
| L3 | meshed | 0.359 | 0.0 | 38.6 | 1.07 | 12.9 | 57.6 | 4.46 | 3.4 | 204.0 .. 204.0 |
| L4b | meshed | 0.409 | 0.0 | 51.0 | 1.42 | 14.7 | 56.9 | 3.87 | 0.8 | 204.0 .. 204.0 |
| E6_replay | meshed | 0.650 | 0.0 | 31.5 | 0.87 | 23.4 | 49.3 | 2.11 | 1.6 | 204.0 .. 204.0 |
| R4_entry | meshed | 0.359 | 0.0 | 36.9 | 1.02 | 12.9 | 63.9 | 4.94 | 27.7 | - |
<!--END:CONSTRICTION-->

"orth. opening" = the inside diameter at the waist station on the meridian orthogonal to the waist azimuth
(ψ 90 for an H waist); "mouth z spread" = ptp over rows of the z of each row's maximum z (native: the rollback
apex; independent return: the lip's outermost station).

### 2.2 Envelope, area, neck

<!--TABLE:ENVELOPE-->
| case | outer W x H x D (mm) | roll-on aperture W x H (mm) | widest aperture W x H (mm) | area monotone | min A/A0 | min A at z (mm) | hull | neck aspect max (@ z mm) | aspect @ 20/40/60 mm | r_H min/r0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 | 368.5 x 368.5 x 156.8 | - | 282.8 x 299.1 | NO | 0.968 | 7.4 | 0.875 | 5.273 (43.5) | 2.53/5.18/4.15 | 0.359 |
| L1 | 416.0 x 290.0 x 171.7 | - | 321.5 x 235.4 | NO | 0.968 | 7.4 | 0.875 | 5.358 (44.0) | 2.53/5.24/4.33 | 0.359 |
| L3 | 386.9 x 290.0 x 213.7 | 297.2 x 191.4 | 325.4 x 231.6 | NO | 0.968 | 7.5 | 0.875 | 4.517 (41.6) | 2.47/4.50/3.29 | 0.359 |
| L4b | 390.7 x 290.0 x 209.0 | 307.1 x 215.3 | 331.1 x 231.4 | NO | 0.985 | 8.2 | 0.875 | 3.992 (57.7) | 1.82/3.22/3.98 | 0.409 |
| E6_replay | 411.3 x 292.1 x 209.2 | 328.0 x 228.2 | 346.3 x 234.4 | yes | 1.000 | 0.0 | 0.893 | 2.217 (40.6) | 1.71/2.22/1.91 | 0.650 |
| R4_entry | 368.5 x 368.5 x 156.8 | - | 282.8 x 299.1 | NO | 0.968 | 7.4 | 0.875 | 5.273 (43.5) | 2.53/5.18/4.15 | 0.359 |
<!--END:ENVELOPE-->

"roll-on aperture" = the inside W × H at the core join station (`core_join_station`; independent return only).
"widest aperture" = the `v2.descriptors` front aperture, i.e. 2 × inside radius at each row's maximum z — for
the independent return that is the lip, not the roll-on, which is why L3's two apertures differ by 28 / 40 mm.

### 2.3 Deviation / authority against the declared control and against E6 (threshold 1 mm = 3 × 0.25 mm surface error)

<!--TABLE:DEVIATION-->
| case | vs | common domain (mm) | max abs delta (mm) | at z / psi | contiguous >= thr in 0.4-0.8 L (mm) | fraction of L | last z/L | max |delta| in 0.4-0.8 L (mm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 | R4_entry | 126.1 | 0.00 | 0.0 / 0.0 | 0.0 | 0.00 | - | 0.00 |
| L0 | E6_replay | 126.1 | 88.90 | 126.1 / 90.0 | 50.4 | 0.40 | 1.00 | 40.06 |
| L1 | L0 | 101.0 | 28.26 | 101.0 / 90.0 | 25.2 | 0.25 | 1.00 | 4.50 |
| L1 | E6_replay | 101.0 | 68.42 | 101.0 / 90.0 | 40.5 | 0.40 | 1.00 | 29.82 |
| L3 | L1 (via refused L2) | 101.0 | 71.91 | 101.0 / 90.0 | 40.5 | 0.40 | 1.00 | 30.54 |
| L3 | E6_replay | 204.6 | 54.34 | 204.6 / 31.9 | 82.1 | 0.40 | 1.00 | 42.22 |
| L4b | L3 | 205.1 | 18.29 | 205.1 / 88.1 | 82.1 | 0.40 | 1.00 | 12.01 |
| L4b | E6_replay | 204.6 | 46.40 | 193.6 / 31.9 | 82.1 | 0.40 | 1.00 | 42.92 |
<!--END:DEVIATION-->

Raw quantities (from `report.json`): realized R laws L1 `208.0 / 145.0`, L3 `232.6503 / 135.8762`,
L4b `223.2815 / 137.1928`; measured entry tangents 1.745–2.046° on every built case (the 9 mm / 2° driver match
survives every step); realized shell offsets 1.14–3.0 mm with 12.36–12.43 mm minimum self-approach (E6:
1.366–3.0 mm, 11.94 mm).

---

## 3. Which BLD features survive landscape sizing

`[measured]`, from §2 vs L0 = the verified parent.

| BLD feature | Verdict at 416 × 290 | Evidence |
|---|---|---|
| H constriction (the BLD pinch) | **survives unchanged** | min r/r0 0.359 at ψ 0, z 37.7 (L0 0.359 at z 36.9); waist chord 12.9 mm; orth/waist 5.07 |
| Continuous orthogonal expansion | **survives** | the orthogonal opening at the same station is 65.5 mm (5.07 × the waist), area rises monotonically after z ≈ 8 mm |
| Rounded throat / 36 mm driver match | **survives** | measured entry 1.817–2.046° over 9 mm on every case; source-disk occlusion 0.21 |
| Native rollback termination | **survives geometry, loses the mouth plane** | mouth z spread 27.7 → 67.7 mm (H turns over 68 mm deeper than V) |
| BLD k/q/r/m/b + `a 39.5` body | **survives, but cannot reach 80 × 50** | see §4 |
| Section-area monotonicity | **never held, not lost here either** | min A/A0 0.968 at z 7.4 mm in R4_entry itself (L0 = R4_entry bit-for-bit) |

The one *new* thing landscape sizing does is make the rollback non-planar: 27.7 mm was tolerable on the square
368.5 mm-wide parent, but 67.7 mm is 39 % of the L1 depth and is visible in the front-3/4 render as an inclined
mouth.

---

## 4. Which parameter is missing for 80 × 50 development

`[measured]` — the L4 bank case is refused, and the report tool's `--feasibility-case L4b` scan (rows only, n_phi 7,
no mesh, the L4b resolved spec) shows *why* and *how far*. Row 7 (`RX anchors, pinch amp=35`) **is** L4 as
specified; row 10 (`amp=27`) is L4b:

<!--TABLE:FEASIBILITY-->
| L4b body variant (rows only, n_phi 7) | min r/r0 | result |
|---|---|---|
| constant a=30 | - | ValueError: row psi 0.0: non-positive radius |
| constant a=32 | - | ValueError: row psi 0.0: non-positive radius |
| constant a=34 | - | ValueError: row psi 0.0: non-positive radius |
| constant a=35 | 0.059 | built |
| constant a=39.5 | 0.359 | built |
| constant a=45 | 0.582 | built |
| RX anchors, pinch amp=35 | - | ValueError: row psi 0.0: non-positive radius |
| RX anchors, pinch amp=30 | 0.144 | built |
| RX anchors, pinch amp=28 | 0.329 | built |
| RX anchors, pinch amp=27 | 0.409 | built |
| RX anchors, pinch amp=26 | 0.480 | built |
| RX anchors, pinch amp=25 | 0.545 | built |
| **constant a floor with the BLD a0 law** | | **a_H >= 34.35 deg** |
<!--END:FEASIBILITY-->

So: `a` (the mouth wall angle) and `a0` (the throat angle) are **not independent variables** in the way the
brainstorming assumed. The RX coverage anchors fix `a_H = 30°`; the BLD throat law fixes `a0_H = −27°`; that pair
drives the H meridian through zero radius with the BLD `k/q/r/m/b` unchanged (it is not a one-dimensional
accident: a constant `a` below 34.35° cannot recover from −27° at any of the tested values). The existing laws
have no element that couples them.

**The missing parameter** is a *coupled constriction–coverage law*: either an `a0` pinch whose amplitude is a
function of the local `a` (so "80 × 50 with a BLD throat" is one knob pair, not two independent angular laws), or
a per-azimuth `a` floor derived from `a0`. Within today's laws the only legal "80 × 50 + BLD throat" body is
L4b: RX anchors with `amp 27` → min r/r0 0.409 at z 51.0 mm (still inside the plan's 0.36–0.6 window) — that is
the parent to screen if the lane wants an 80 × 50-flavoured BLD body before any kernel change. Note L4b's
constriction is both shallower (0.409 vs 0.359) and deeper down the horn (z 51.0 vs 38.6 mm), so it is **not**
area-matched to P2b; it is a distinct parent, not a controlled variant.

---

## 5. Refusals, verbatim

All three are recorded in each case's `case.json` (`error` / `throat_res_refused`).

1. **L2 (P2a)** — `_directional_sculpt_v3.validate`:
   `ValueError: native return cannot be combined with slot, front_plane or independent return settings`
   The native rollback *is* the R-OSSE curve's own turning point; there is no independent roll-on station to
   place at z = 204, and v3 refuses the pair rather than producing a silently un-stretched horn.
   **No v2 fallback is legal.** WP3's fallback clause was tested rather than assumed
   (`l2_v2_fallback_2026-11-29.log`, verbatim):

   ```
   v2 route built L2: directional-sculpt-v2 grid (49, 181, 3)
   front_plane 204 vs None on the v2 native branch: max |delta| = 0.0 mm
   v2-native L2 vs v3 L1 on the emitted grid: max |dr| at z < 15 mm = 0.993 mm; overall max = 0.993 mm
   v2-native L2 throat radius at z ~ 4.5 mm (psi 0): 17.613 | v3 L1: 18.011
   ```

   i.e. the v2 native branch ignores `front_plane` exactly (0.0 mm) *and* drops the 9 mm / 2° entry (0.993 mm at
   the throat). A v2-built "L2" would be a different horn wearing the step's label, so L2 is reported as a
   refusal and **P2a is L1** (landscape aperture, native rollback, no depth control, non-planar mouth).

2. **L4** — `ValueError: row psi 0.0: non-positive radius` (see §4 for the scan).

3. **Mesh rung step-up on L3 and L4b** (not a geometry refusal, a refinement one) — the 0.5 throat-res attempt:
   `GeometryInvalidError: mesh build failed: 1 non-sliver triangle(s) lie entirely in the y=0 symmetry plane; the geometry is defective`
   Both cases meshed at 0.75 instead. **Consequence for any screen:** P2b/L4b sit one rung coarser at the throat
   than P2a/L0/E6, so a raw ΔJ between them mixes rungs; the ladder (runbook §5) is mandatory before any
   termination claim.

---

## 6. Are P2a and P2b viable parents?

| criterion | P2a = L1 (native rollback) | P2b = L3 (independent return) | note |
|---|---|---|---|
| envelope | 416.0 × 290.0 × 171.7 (exact 416 × 290 in W/H) | 386.9 × 290.0 × 213.7 | E6 is 411.3 × 292.1 × 209.2 |
| depth vs RX34 204 | **171.7 — 32 mm short, no lever** | 213.7 (front plane at 204 exact) | native depth is set by R/k/q/m/b, not by a station |
| planar mouth | **no** — 67.7 mm spread | yes — roll-on station 204.0..204.0, mouth spread 3.4 mm | |
| constriction | 0.359 r0 at z 37.7 | 0.359 r0 at z 38.6 | identical pinch law |
| monotone area | **NO**, min A/A0 0.968 at z 7.4 | **NO**, 0.968 at z 7.5 | R4_entry (CAD-verified) is 0.968 too → inherited, not induced |
| driver match | entry 1.817–2.018° over 9 mm | entry 1.745–2.046° | both match the 36 mm / 2° source |
| shell clearance | 1.17–3.0 mm offset, 12.36 mm self-approach | 1.14–3.0 mm, 12.42 mm | E6 1.366–3.0 / 11.94 → same construction class |
| mesh | 6954 tri, throat 0.5 | 5661 tri, throat 0.75 | rung difference, see §5 item 3 |

Verdict: **P2a is a usable parent only as a "native BLD, shallow, non-planar mouth" reference** (it is the true
native rollback baseline, and it is the L0 → L1 continuation), while **P2b is the usable landscape parent** —
RX34-class envelope, planar 204 mm mouth, driver-matched, BLD constriction intact. Neither is area-monotone, and
that will not change without touching the BLD entry.

### Confounds the owner must see before any A/B

1. **P2a vs P2b is not a termination-only contrast.** The two return families consume the R law differently:
   sizing P2a's native body to 416 × 290 needs `a/b = 208.0 / 145.0`, sizing P2b (whose roll-on + 39 mm outward
   lip is what reaches the envelope) needs `232.6503 / 135.8762`. So the step changes the core scale, the return
   *and* gains the front plane at once (the deviation table shows 71.91 mm max |Δr| vs L1, not a lip-sized
   number). A clean separation needs `front_plane` support in the native branch — a kernel change, out of this
   WP's scope.
2. **`size_to` solves the pinch-free body** (the bank's documented convention), so the pinched realised H is
   29 mm under the 416 target on P2b (386.9 vs 416.0) while V hits 290.0 exactly (the a0 pinch is H-only). If the
   lane wants 416 × 290 *realised* on a pinched body, size on the pinched body — not done here.
3. **L4b is not area-matched or pinch-matched to P2b** (§4).
4. **The independent return is a large outward roll, not a small lip:** at ρ 30 / 200° from a 72° roll-on the
   lip travels ~39 mm outward, so P2b's widest point is the lip (325.4 × 231.6) and its roll-on is only
   297.2 × 191.4. Any "aperture" claim must say which one.

---

## 7. Mesher warnings (verbatim, from `build_2026-11-29.log`)

Every built case prints the outer-wall clearance warning; the acoustic surface is unaffected (mesher's own words).
The block below is the L1 instance joined from log lines 12–14 (**wrapping only**, no text added or removed):

```
[hornlab-mesher] outer wall clearance wants 1.561 mm on 14 of 181 rings, finer than the 1.786 mm this build requests anywhere; holding at 1.786 mm. The outer shell may still chord through its own wall there -- reduce the wall thickness or open the throat curvature. The acoustic (inner) surface is unaffected.
```

L3 adds a second one after the step-up (`1.551 mm on 27 of 181 rings … finer than the 2.680 mm this build
requests`) and L4b `1.987 mm on 23 of 181 rings … finer than the 2.680 mm`. `[inferred]` this is the outer shell
of the lip chording near the H side; it does not show in `min_self_approach` (12.4 mm) and the mesh is
watertight (single component, no triangle < 1e-4 mm², 4× mirror weld ⇒ 0 boundary edges).

---

## 8. Views and atlas

One fixed camera scale for all six surfaces (`--viewset` staging directory, group `bld_landscape`):

```
.venv\Scripts\python.exe tools/geometry/directional_bld_landscape_report.py runs/directional_sculpt_bld_landscape_2026-11-29 --viewset runs/directional_sculpt_bld_landscape_2026-11-29/_viewset
scratch\vizenv\Scripts\python.exe tools/geometry/directional_sculpt_v2_render.py runs/directional_sculpt_bld_landscape_2026-11-29/_viewset
.venv\Scripts\python.exe tools/geometry/directional_sculpt_v2_atlas.py runs/directional_sculpt_bld_landscape_2026-11-29/_viewset --out docs/evidence/directional_sculpt_bld_landscape_2026-11-29/atlas
```

`atlas/sheet_bld_landscape.png` (L0, L1, L3, L4b, E6_replay, R4_entry at one scale — L2 and L4 are refused and
have no mesh, so the set is six surfaces) and `atlas/plate_<case>.png` per case. The four views per case
(front / 3-4 / rear / curvature) are the delivered comparison; the plate's "side"/"top" panels are the v2 tool's
fixed cameras and read poorly for a horn whose mouth is wider than its depth — read the 3-4 and front panels.

`[measured]` render note: on L3/L4b the v2 render tool's *mirrored* full-horn view shows a small dark spot on
the H lip (3 o'clock in the front view, upper right in the 3-4). It is the lip's 200° end face and the pocket it
opens, seen at a grazing angle — the emitted quarter grid is one component, sliver-free and watertight after the
mirror weld (0 boundary edges), and the same quarter rendered without mirroring shows no discontinuity. It is not
a surface defect, but it should not be read as a feature either.

---

## 9. GPU request (for the orchestrator, after WP2 lands)

**Bank to screen:** `examples/typologies/directional_sculpt_bld_landscape_2026-11-29/bank.yaml`, cases
**L1 (P2a)** and **L3 (P2b)**, plus **L4b** as the 80 × 50 probe. L2 and L4 are refused and must not be queued.

WP2's parent-baseline builder has landed, and P2a/P2b **admit to it** `[measured]` — a parents-bank probe with
`format: v3` rebuilt both cases and matched `runs/directional_sculpt_bld_landscape_2026-11-29/{L1,L3}/rows.npz`
bit-for-bit (`parent_admission_probe_2026-11-29.log`, verbatim):

```
L1: built | H waist r 6.459 | V relief 0.000 | min A/A0 0.968 | no tri |
L3: built | H waist r 6.456 | V relief 0.000 | min A/A0 0.968 | no tri |
```

So the two entries the orchestrator adds to `examples/typologies/directional_parents_2026-11-29/parents.yaml`
(WP2's file — not edited here) are:

```yaml
  - id: L1
    label: P2a
    bank: examples/typologies/directional_sculpt_bld_landscape_2026-11-29/bank.yaml
    case: L1
    reference: runs/directional_sculpt_bld_landscape_2026-11-29/L1
    format: v3
    note: "P2a native rollback landscape (L2 refused; P2a = L1)"
  - id: L3
    label: P2b
    bank: examples/typologies/directional_sculpt_bld_landscape_2026-11-29/bank.yaml
    case: L3
    reference: runs/directional_sculpt_bld_landscape_2026-11-29/L3
    format: v3
    note: "P2b independent return, front plane 204"
```

then `directional_wave_queue screen --bank runs/directional_parents_2026-11-29 --night ds_parent_baselines_2026-11-29
--baseline` (the WP2 invocation). L4b needs its own parents entry if the lane wants the 80 × 50 probe screened.

- Each parent needs its own baseline under the one lane brief (`room_landscape_80x50_700_hf1440_v11cd.yaml`),
  then the L3 ladder and a 4–12 kHz sweep — i.e. exactly the T5/T6 per-parent control-aware admission that WP2
  owns. `r0 = 18` already matches the E6 admission, but the *control* and the gate defaults do not.
- Do not compare J across parents before each has its own screen; and note P2b/L4b were meshed at throat 0.75
  while P2a/E6 were meshed at 0.5 (§5 item 3).
- No GPU work was done by this WP; nothing is running from it.

---

## 10. Reproduction

```
.venv\Scripts\python.exe tools/geometry/directional_sculpt_v3.py examples/typologies/directional_sculpt_bld_landscape_2026-11-29/bank.yaml --out runs/directional_sculpt_bld_landscape_2026-11-29
.venv\Scripts\python.exe tools/geometry/directional_bld_landscape_report.py runs/directional_sculpt_bld_landscape_2026-11-29 --out runs/directional_sculpt_bld_landscape_2026-11-29/report.json --md docs/evidence/directional_sculpt_bld_landscape_2026-11-29/authority_table.md --feasibility-case L4b
```

The build is deterministic: a second full run into a scratch directory reproduced every `mesh_sha256` and
`rows_sha256` of all six cases.
