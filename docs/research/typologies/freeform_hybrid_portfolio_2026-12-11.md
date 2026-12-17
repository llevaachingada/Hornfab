# Freeform-hybrid portfolio for the Home 80x50 brief — geometry/source audit

2026-12-11. **Read-only audit; no GPU solve, no queue, no edit to imported `hornlab_search/` code,
campaign configs or successor YAMLs.** The live night `campaign_home_2026-12-11_r2` (chain
`r2 -> system8 -> v12diag -> r3 -> r4`) is unchanged ([ACTIVE_STATE.md:3,18](../../ACTIVE_STATE.md);
[SUCCESSOR_MANIFEST:34-43](../../evidence/campaign_home_2026-12-11/SUCCESSOR_MANIFEST_2026-12-11.md)).
This dossier is advice for the next freeform-hybrid night, not a launch authorization.

Evidence labels used below:

- **[measured]** — a number this session computed from the installed code (CPU geometry only) or a
  stored BEM result quoted from the repo. No acoustic solve was run for this audit.
- **[verified]** — pinned by a source/dossier check or a repo test.
- **[inferred]** — a construction or arithmetic consequence of the code, not an author statement.
- **[unverified]** — a claimed result or source I could not re-check today.

Our own hypothesis shapes are marked **[our hypothesis]**; they are not published constructions.

---

## 1. Source table

| Source | What it gives us | Status | Access today |
|---|---|---|---|
| Batík, *OS-SE Waveguide* (Oct 2020), pp. 2-7, 10-11, eqs. (3)-(5) | OS/OS-SE meridian, angle and morph definitions, baffle/free-standing scope | primary (author) | Read via the saved audit [`PRIMARY_GEOMETRY.md:12,29`](audit_2026-11-15/PRIMARY_GEOMETRY.md); PDF not re-fetched 2026-12-11 |
| Batík, *R-OSSE Waveguide rev7*, pp. 2-4, 9, 15-17, 21-22 | R-OSSE parametric \(x(t), y(t)\), \(t_{max}\) truncation, apex/lip parameters, source mismatch | primary (author) | Read via [`PRIMARY_GEOMETRY.md:13,29,42`](audit_2026-11-15/PRIMARY_GEOMETRY.md); PDF not re-fetched |
| Keele/JBL **US4308932A** (filed 1980-05-06, granted 1982-01-05) | Bi-radial two-pair power-series wall \(y=a+bx+cx^n\), gap/connector topology, numeric reference case | primary (patent) | Read via [`BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:85,145-196`](BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md), which re-fetched and quoted it twice; not re-fetched today |
| Keele, *What's So Sacred About Exponential Horns?*, AES 1038 (1975) | CD-horn problem statement, two-section principle | primary (author) | Abstract only via `BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:86` |
| Crowe ES-600 drawing 1148-01-001 sheet 2 + article | Product dimensions, section markings, 270-degree wrap claim, self-measured ES-290 claims | primary (author) | Drawing/article via [`PRIMARY_GEOMETRY.md:9,19`](audit_2026-11-15/PRIMARY_GEOMETRY.md); **CAD not accessed (paid), drawing not fully dimensioned**; exact Crowe equation unavailable — do not invent it |
| AudioHorn pages (x-shape, cross-wavefront, pressurewave) + PubMed links | Shape intent, screenshots, manufacturer narrative | primary (manufacturer), marketing/annotated | Pages/screenshots via [`audiohorn_followon_2026-12-09/README.md:3`](../../evidence/audiohorn_followon_2026-12-09/README.md); **no construction text** |
| JBL 2370 product page | Cross-check on the patent's V-narrowing behaviour | secondary, cross-check only | `BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:89` |
| JBL Japan "ITS JBL vol.07" | Attribution/date only | marketing | `BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:88` |
| audioasylumtrader listing | Usage of the words "Iwata/Biradial"; not a construction | marketing | `BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:100` |
| Crowe ES-290 polar article (self-measured) | Practitioner claims on loading/window | primary (author, self-measured; no independent replication) | `BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:94-95` |
| Repo BEM evidence (`home_integrated`, `home_xo900`, `fold_study`, `audiohorn`, `cd_backbone`, `chanterelle` renders) | Internal [measured] geometry/W1/J results | internal evidence, not external source | Read in place; exact paths cited per section |

Internal synthesis used for applicability: [`FAMILY_LAWS.md`](../../knowledge/FAMILY_LAWS.md),
[`sculpted_rosse_crowe.md`](../../knowledge/typologies/sculpted_rosse_crowe.md),
[`favl_canonical.md`](../../knowledge/typologies/favl_canonical.md),
[`biradial.md`](../../knowledge/typologies/biradial.md),
[`rolled.md`](../../knowledge/typologies/rolled.md),
[`rim_beak.md`](../../knowledge/typologies/rim_beak.md),
[`cd_backbone.md`](../../knowledge/typologies/cd_backbone.md),
[`crowe_v2a_and_crowe_x_osse.md`](../../knowledge/contracts/crowe_v2a_and_crowe_x_osse.md).
These are navigation/contract summaries, not primary sources.

**Source stop conditions.** Crowe's proprietary ES equation and full CAD are not reachable; the
drawing constrains a reconstruction but not an exact surface (`PRIMARY_GEOMETRY.md:9,19,25`). The
AudioHorn pages do not publish a construction; only the owner's screenshots and the manufacturer's
claims exist. Do not name a construction "Crowe" or "AudioHorn" as a replica.

---

## 2. Construction math and reference cases

### 2.1 Sculpted R-OSSE v2p (`sculpted_rosse_dir_v2p`)

Per azimuth the kernel evaluates the installed R-OSSE curve
([`_sculpted_rosse_v1.py:114-126`](../../../hornlab_search/geometry/_sculpted_rosse_v1.py);
[`profile_formulas.py:651-662`](../../../.venv/Lib/site-packages/hornlab_mesher/profile_formulas.py)):

```
x(t) = L (sqrt(r^2+m^2) - sqrt(r^2+(t-m)^2))
     + b L (sqrt(r^2+(1-m)^2) - sqrt(r^2+m^2)) t^2
throat_r = sqrt((k r0)^2 + 2 k r0 L t tan(a0) + (L t)^2 tan(a)^2) + r0 (1-k)
mouth_r  = max(0, R + L (1 - sqrt(1 + tan(a)^2 (t-1)^2)))
y(t)     = (1-t^q) throat_r + t^q mouth_r
```

with `x(t)` the axial station, `y(t)` the radius, `t in [0, tmax]`. At `t=0`, `x=0`, `y=r0`
[verified by the equation]. At `t=1`, `y=R` [verified by `_rosse_length`, `profile_formulas.py:551-568`].
The v2p wrapper solves `R` so that the truncated mouth at `tmax` reaches the requested half
width/height ([`_sculpted_rosse_v1.py:117-126`]); it then blends a short physical collar
(`collar_mm=(8,42)`, line 102) and applies a `Finish()` (line 136).

The four `Finish` amplitudes are zero by default (`_sculpted_rosse_v1.py:46-51`), so the default
`finish_meridian` is the identity (`:68-69`).

### 2.2 OS-SE wall + Gielis morph + circular lip (`osse_rollback`)

The wall is the published OS/OS-SE law
([`profile_common.py:285-306`](../../../.venv/Lib/site-packages/hornlab_mesher/profile_common.py);
audit formula [`PRIMARY_GEOMETRY.md:29`](audit_2026-11-15/PRIMARY_GEOMETRY.md)):

```
r(z) = sqrt((k r0)^2 + 2 k r0 z tan(a0) + z^2 tan(a)^2) + r0 (1-k)
     + (s L / q) (1 - (1 - (q z / L)^n)^(1/n))          for z <= L/q
```

with the saturated term `s L/q` beyond `L/q`. At `z=0`, `r=r0` [verified]; for `n>1` the initial
slope is `tan(a0)` [verified in the audit]. The per-azimuth coverage half-angle is
`a(phi) = a_h cos^2 phi + a_v sin^2 phi`
([`grid.py:2224-2225`](../../../hornlab_search/design/generators/grid.py)); the wall is single-valued
`r(z)` and cannot return in `x` (audit `PRIMARY_GEOMETRY.md:29,31`).

The superformula morph is
([`grid.py:2205-2209, 2270-2275`](../../../hornlab_search/design/generators/grid.py)):

```
sf(phi) = (|cos(m phi/4)|^n2 + |sin(m phi/4)/ab|^n2)^(-1/n1)
y <- y * (1 + sf_amt * w(sigma) * (sf(phi)/mean_sf - 1))
```

with `sigma` the normalized arc length of the OSSE wall (not `z/L`), and `mean_sf` a global
full-circle mean (`grid.py:2211-2212`). At `sf_amt=0` the morph is the identity. For the
`crowe_x_fit` seed (`m=4, n1=2, n2=7, ab=1`), our CPU check gives `sf(0)=1`, `sf(45 deg)=2.378`,
`mean_sf=1.4824` [measured].

The returned lip is an **appended circular arc**, not a Crowe exponential-spiral rollback
([`grid.py:2346-2374`](../../../hornlab_search/design/generators/grid.py)): the arc has radius
`r_lip`, is C1 at the wall end, and sweeps `wrap_deg` with the wall angle increasing. The code label
is explicit: `"[inferred] tangent-continuous circular lip continuation; not a published lip
construction"` (`grid.py:2371-2373`). The beak is a separate optional axial offset
(`grid.py:2279-2291`), off in `crowe_x_fit`.

`wrap_deg` is capped at 200 degrees (`grid.py:2029, 2300-2302`) and `r_lip_mm` at 100 mm
(`grid.py:1085-1094`; `FAMILY_LAWS.md:137-143`). The cap is on the *wrap*, not on the total
`end_deg + wrap`; the `crowe_x_fit` H row ends at 80.22 degrees and stops at 200.22 degrees
[measured], so the stop can exceed 200 while the wrap stays legal.

### 2.3 Keele/JBL biradial (`typology`, `profile_h/v: biradial`)

Per plane ([`profiles.py:257-328`](../../../hornlab_search/design/generators/profiles.py)):

```
r(z) = r0 + tan(a) z + c z^n
c    = (rm - r0 - tan(a) L) / L^n          # c >= 0 enforced
```

with `n in [2,8]` (patent claim 14; preferred 4-6), `0 < a < 89 deg`, `rm > r0`, and the refusal
of an inward-turning end (`end_slope = tan(a) + n c L^(n-1) > 0`, `profiles.py:303-310`). The
dossier's V-plane reference case is pinned by tests: `r0=24.4, rm=390, L=815.1, a=18 deg, n=4`
gives `c ~= 2.28e-10`, `r(516)=208.2 mm`, end wall 39.3 degrees
(`tests/test_design_generators_biradial.py:36-39`; dossier
`BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:198-212`). The dossier's H-plane check at a 40 deg
half-angle / n=5.5 gives `c < 0` and an inward end (-52.6 degrees); the patent's H pair therefore
lives in a swept frame, and a single axial-frame H meridian is not the patent's H pair
(`BIRADIAL...:211,219-221`). Note the patent's own `A = 0.9 B` rule and the dossier's 40/18 deg
checks are not identical (the patent's printed table is internally inconsistent; dossier
`:198-212,216-221`), so treat the V case as the dossier's verified arithmetic, not a universal
patent gate.

The implementation is honest about that limit in `biradial_contour` (`profiles.py:273-278`): the
full two-pair assembly (connector + 18 mm gap + swept H pair) is deferred. The config's
`throat_blend_mm` is our WP9 blend (`registry.py:142-160`), not the patent's exponential-area
connector; the `mouth: superellipse` is a HornFab cross-section, not the patent's "substantially
rectangular" mouth (`BIRADIAL...:174-175`).

### 2.4 FAV008 / v5gd / rolled family (our hypotheses)

FAV008 is a fixed-mouth (500 x 390 in v1) independent V-roll family; v2 only widens the entry/exit
fraction caps ([`fav008_roll_v2_family.py:1-62`](../../../hornlab_search/design/generators/fav008_roll_v2_family.py)).
It has no FAMILY_LAWS card and no published construction (`ISSUES.md:404`); **[our hypothesis]**.
The v5gd audiohorn child is a throat overlay on an `osse_rollback` parent
([`audiohorn_followon_2026-12-09/README.md:5-6`](../../evidence/audiohorn_followon_2026-12-09/README.md));
it is also **[our hypothesis]**, not an AudioHorn replica. The rolled rectangle is an original
HornFab construction (`rolled.md:3`), **[our hypothesis]**; its relief is not Batík's radial morph
(`rolled.md:19-21`).

---

## 3. Q1 — Truth table: which arms are the same generator?

All rows below are configs in `examples/typologies/campaign_home_2026-12-11/` unless noted.
`rows.type` / generator name is the discriminator; a shared brief or objective does not make two
arms the same generator.

| Arm | Config | Generator / `rows.type` | Same as | Active / total knobs | Budget | State |
|---|---|---|---|---|---|---|
| `n420_d5f6_fit` | `n420_d5f6_fit.yaml:9,38` | `grid` / `sculpted_rosse_dir_v2p` | A | 11 / 13 | 160 physical (80 P1) | live/resumed |
| `n420_d5f6_v11` | `n420_d5f6_v11.yaml` (same seed, no `fitness`) | A | A | 11 / 13 | 80 | matched v11 J control |
| `n400_748a_fit` | `n400_748a_fit.yaml:8,37` | A | A | 11 / 13 | 160 | live |
| `n420_2964_fit` | `n420_2964_fit.yaml:9,38` | A | A | 11 / 13 | 160 | live |
| `hyb_ab_fit` | `hyb_ab_fit.yaml:8,37` | A | A | 11 / 13 | 150 | staged r3 |
| `hyb_ba_fit` | `hyb_ba_fit.yaml:8,37` | A | A | 11 / 13 | 150 | staged r3 |
| `s4_probe_04d3` | `s4_probe_04d3.yaml` | A | A (seed = `hyb_ab`) | 11 / 13 | 1 | control |
| `qd_n420_d5f6` / `_w1` | `qd_n420_d5f6*.yaml` | A | A (seed = `n420_d5f6`) | 11 / 13 | 100 / 150 CMA-ME | `_w1` live; legacy archived |
| `crowe_x_fit` | `crowe_x_fit.yaml:9` | `grid` / `osse_rollback` | B | 5 / 15 | 120 | staged r3 |
| `biradial_fit` | `biradial_fit.yaml:7-11,14` | `typology` / `biradial` H+V, superellipse mouth | C | 8 / 10 | 120 | staged r3 |
| `v2a_fit` | `v2a_fit.yaml:7` | `crowe_hv_area_aspect_v1` | D | 4 / 4 | 100 | held (non-CD) |
| `neck/a395`, `neck/b395` | `neck/*.yaml` | `grid` / `sculpted_rosse_dir_v2p_throat_v1` | E (v2p child, H throat waist) | 3 | 1 each | p1 diagnostics |
| `chanterelle_hybrid_2026-10-28_v4/*` | all `os*.yaml` | `grid` / `osse_rollback` | B | 8-11 / 15 | 40 each | historical v4 |
| `audiohorn_followon_2026-12-09/*` | `control`, `long*`, `roll24_only`, `cma_long*` | `grid` / `directional_throat_v5gd` on `osse_rollback` parent `9c5bef58145a` | F | 7 / 10 in `cma_long`; 0 in controls | 60 / 1 | held/geometry-only |
| `rev55_append_2026-12-11/c1x_*` | `c1x_A/B_*` | `grid` / `fav008_roll_v2` | G | 8 / 8 | 80 | staged rev55 (not main queue) |

**Answer.** Yes: `n420_d5f6`, `n400_748a`, `n420_2964`, `hyb_ab`, `hyb_ba` (and `s4_probe_04d3`,
`n420_d5f6_v11`, both `qd_*`) are all the **same `sculpted_rosse_dir_v2p` generator**. `crowe_x` is
`osse_rollback`; `biradial` is `typology`/`biradial`; `v2a` is the separate
`crowe_hv_area_aspect_v1`; the neck screens are a `v2p_throat_v1` child; the audiohorn is a
`directional_throat_v5gd` child on an `osse_rollback` parent. The r3 night already runs Crowe-X 120,
biradial 120, then hyb_ba/hyb_ab 150 each (`SUCCESSOR_MANIFEST:43`;
[`r3.yaml:25-152`](../../../runs/nights/campaign_home_2026-12-11_r3.yaml)).

---

## 4. Q2 — Parent/seed parameterization: coherent? Does the search vary the intended physics?

### 4.1 `parent_id: FAV-010` is a template label, not the immediate parent

The `rows.body` block in every v2p config is the **FAV-010 base body** copied verbatim from
`examples/typologies/cd_explore_2026-11-25/sculpted_sweep_r3.yaml:174-200` (same width 575.46,
height 442.95, exponent 6.9356, k 2.4795, q 3.0, tmax 0.96699, angles 37.5/28/20, apex radius
0.2820, apex shift 0.85, bend 0.0002389). `parent_id: FAV-010` is written into the recipe
(`n420_d5f6_fit.yaml:39`; `sculpted_rosse_dir_v2p_family.py:112-113`), but the knobs **replace**
width, height, exponent, k, q, tmax, the three angles, and the H/V apex radius/shift
(`sculpted_rosse_dir_v2p_family.py:80-86`). The only body field inherited from the parent is
`bend` (~2.4e-4, essentially zero). The immediate seeds are the designs named in the descriptions:
`d5f665f17c37` (415 mm), `748aceaacb7c` (400 mm), `296434a0914f` (419 mm), `04d3561b8b20`
(479 mm), `cd7f1fa3199c` (441 mm).

**Verdict:** mechanically coherent, semantically loose. `parent_id` is a lineage/schema label, not
the design's immediate parent. A reader who treats the base body as the parent geometry is wrong by
a large margin (width 575 vs 415, exponent 6.94 vs 4.83, k 2.48 vs 3.28).

### 4.2 `finish_start` is parsed but not used

`_inputs` parses `rows["finish_start"]` into a `Planes` object
(`sculpted_rosse_dir_v2p_family.py:74`), but `resolve_grid` never uses it: it calls
`sculpt.surface(b, sculpt.Finish(), ...)` with a fresh default finish
(`sculpted_rosse_dir_v2p_family.py:101`; `_sculpted_rosse_v1.py:46-51`). The default `Finish` has
zero axial/radial/roundover amplitudes and `start_arc=0.76`, so the geometry is unchanged for the
current zero-amplitude parents. But the docstring says "bend and finish are inherited from the
parent" (`sculpted_rosse_dir_v2p_family.py:20-21`), which is false for `finish`. This is a latent
provenance/identity defect: a saved recipe's `finish_start` has no effect, and a future parent with
a nonzero finish would silently lose it. It does **not** explain any current acoustic difference.
Proposed CPU check (not added): build the same v2p block twice with `finish_start` 0.76 and 0.90;
the current `resolve_grid` should return identical inner/outer arrays, proving the field is inert;
a future fix must add a non-neutral finish parity test before the field is allowed to matter.

### 4.3 Seed vectors, bounds, and realized geometry

CPU geometry replay (`rows_grid_points` for rows families, `registry.materialize` for the typology
family; no mesh, no BEM) [measured]:

| Config | Seed (`seed_params`) | Realized mouth W x H x depth (mm) | Width bound / seed fraction | Searched / total | Fixed `g_exponent` / `g_tmax` | `tmax - m_H` |
|---|---|---|---|---|---|---|
| `n420_d5f6_fit` | w 414.55, h 342.39, ah 38.21, av 26.59, ad 22.87, ar 0.4070, arv 0.3332, m 0.7435, mv 0.7507, k 3.2766, q 2.2721 | 414.55 x 342.39 x 283.12 | 360-420 / 0.909 | 11 / 13 | 4.8258 / 0.97703 | 0.2335 |
| `n400_748a_fit` | w 399.60, h 343.10, ah 37.16, av 25.03, ad 22.83, ar 0.4070, arv 0.3332, m 0.7515, mv 0.7538, k 3.2766, q 2.2721 | 399.60 x 343.10 x 285.89 | 350-400 / 0.992 | 11 / 13 | 4.8258 / 0.97703 | 0.2256 |
| `n420_2964_fit` | w 419.35, h 337.79, ah 37.81, av 26.38, ad 24.52, ar 0.4112, arv 0.3186, m 0.7496, mv 0.7435, k 3.2766, q 2.2721 | 419.35 x 337.79 x 261.19 | 360-420 / 0.989 | 11 / 13 | 4.8258 / 0.97703 | 0.2274 |
| `hyb_ab_fit` | w 479.17, h 317.08, ah 39.16, av 23.53, ad 24.72, ar 0.3180, arv 0.3504, m 0.7350, mv 0.7899, k 3.4223, q 2.1322 | 479.17 x 317.08 x 271.84 | 410-510 / 0.692 | 11 / 13 | **4.2** / **0.92998** | 0.1950 |
| `hyb_ba_fit` | w 441.23, h 309.08, ah 37.56, av 24.50, ad 22.78, ar 0.4075, arv 0.3130, m 0.7807, mv 0.7848, k 3.2766, q 2.2721 | 441.23 x 309.08 x 288.02 | 410-510 / 0.312 | 11 / 13 | 4.8258 / 0.97703 | 0.1963 |
| `crowe_x_fit` | L 180.0, ah 38, av 24, k 1.5, n 4, q 0.996, s 0.3, r_lip 12, wrap 120, sf_m 4, sf_amt 0.2, sf_ab 1, sf_n1 2, sf_n2 7, sf_start 0.25 | 346.47 x 247.99 x 180.16 | no width knob; L 140-210 | 5 / 15 | n/q fixed; r_lip/wrap/sf fixed | wall end 80.22 deg, stop 200.22 deg |
| `biradial_fit` | L 175, ah 35, av 22, h_rm 182, v_rm 155, n 5, blend 25, mouth exponent 3 | 364.0 x 310.0 x 175.0 | h_rm 175-190 / v_rm 130-180 | 8 / 10 | n searched 3-7; blend fixed | H end 62.05, V end 66.48 deg |
| `audiohorn_followon/control` | parent 9c5bef + dt5 overlay | 487.93 x 295.06 x 204.25 | family hard bounds | 0 / 10 | n 3.155, q 0.996 | not applicable |
| `audiohorn_followon/long_roll24` | same parent, r_lip 24, wrap 155 | 515.23 x 311.46 x 204.57 | family hard bounds | 0 / 10 | same | same |
| `chanterelle/sf_x4` | L 205, ah 45, av 45, k 1, sf_m 4, sf_amt 0.75 | 679.23 x 679.23 x 225.49 | 90x90 brief | 10 / 12 | n 4, q 0.996 | 90x90 |
| `chanterelle/ns_72x44` | L 250, ah 36, av 22, k 1, sf_ab 2.6, sf_amt 1.1 | 362.81 x 509.40 x 274.60 | 60x40 tall brief | 11 / 15 | n 4, q 0.996 | 72x44 |
| `chanterelle/ns_60x40_deep` | L 390, ah 32, av 20, k 5, sf_ab 2.9, sf_amt 1.05 | 368.21 x 528.85 x 417.24 | deep 60x40 brief | 11 / 15 | n 4, q 0.996 | 60x40 deep |

The realized mouth equals the commanded `g_width_mm` / `g_height_mm` for every v2p seed above to
12 significant digits (e.g. 414.5534977998001 vs 414.5534978) [measured]. The Rev7 `R` solve is
doing what it claims. The depth is **not** commanded; it emerges from `L` (the R-OSSE length), the
angles, the apex shift/radius and `tmax`; it ranges 261-288 mm at nearly the same body fields.

Normalized seed distances (11 common searched keys; mean |delta| / mean bound width) [measured]:

| Pair | Mean | Max | Reading |
|---|---|---|---|
| `n420_d5f6` vs `n400_748a` | 0.046 | 0.272 (width) | same point; width is the only real difference |
| `n420_d5f6` vs `n420_2964` | 0.048 | 0.133 | same point; not a second basin |
| `n400_748a` vs `n420_2964` | 0.083 | 0.359 | still close |
| `n420_d5f6` vs `hyb_ba` | 0.142 | 0.416 | related; `cd7f` basin |
| `n420_d5f6` vs `hyb_ab` | 0.255 | 0.808 | distinct basin; `04d3` leader |
| `hyb_ab` vs `hyb_ba` | 0.221 | 0.597 | two basins, same generator/body law |

The seed W1 values quoted in the config descriptions are 2.75 (`d5f665f17c37`), 3.15
(`748aceaacb7c`), 2.88 (`296434a0914f`), 2.18 (`04d3561b8b20`) and 2.40 (`cd7f1fa3199c`)
(`n420_d5f6_fit.yaml:5`; `n400_748a_fit.yaml:4`; `n420_2964_fit.yaml:4`;
`07_GPU_QUEUE_REFILL.md:19-21`). The 2.75-3.15 spread among the compact arms is real, but the
vectors are within ~5-8 % of each other in normalized parameter space; the large gain is the move
to the 04d3 basin (2.18), not another 80-row refinement of the same basin.

### 4.4 Are the differences physically material?

- **Width / height / angles / apex / k / q** are physically material. The five v2p seeds span
  400-479 mm width, 309-343 mm height, 23.5-26.6 deg V angle, 0.318-0.411 H apex radius,
  0.735-0.781 H apex shift. The measured W1 difference between the 04d3 leader (2.18) and the
  n420_d5f6 seed (2.75) is real; the seeds are not equivalent acoustically.
- **`g_exponent` and `g_tmax` are frozen** in every fit arm: 4.8258/0.97703 in
  `n420_d5f6`/`n400`/`n420_2964`/`hyb_ba`; 4.2/0.92998 in `hyb_ab`. These are physical levers (R-OSSE
  section corner fill and the returned-lip truncation), so the search does **not** vary the
  termination or the section shape that the family docstring advertises
  (`sculpted_rosse_dir_v2p_family.py:10-14`; `sculpted_rosse_crowe.md:40-50`). `hyb_ab` differs from
  the other arms in both fixed values, so part of its "hybrid" identity is a different fixed
  termination/section, not only a different seed.
- **The `tmax - m` rollback window** is 0.195-0.234 across the arms. This is the length of the
  returning lip; it is material. The rev55 pre-registration treats 0.195 -> 0.225/0.075 as the
  termination contrast (`r55_rollH_deep.yaml:4-6`; `r55_rollH_short.yaml:4`).
- **The width box is one-sided for the compact arms**: the n4xx seeds sit at 0.909/0.992/0.989 of
  their width bounds, so the search can only shrink the width, never widen it. That is consistent
  with the "sub-420/sub-400" compactness goal, but it means these arms cannot use a wider H mouth
  to buy low-band H margin. The manifest itself says "below 420 mm the H plane limits 100% of the
  top designs" (`MANIFEST.md:25-26`). This is a deliberate compactness trade-off, not an
  unphysical box.
- **The `feasibility` block uses `f0_v_hz: 900`** (`n420_d5f6_fit.yaml:403`) while the brief's V
  corridor starts at 1600 Hz
  (`examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml:37-45`;
  embedded copy `n420_d5f6_fit.yaml:156-165`). It therefore prints `feasible_v: false` for the
  390 mm envelope even though the brief explicitly allows V to widen below 1600. The scorer uses
  the profile, not this block, but the block is misleading. The `KEELE_K` rule it uses
  (`n420_d5f6_fit.yaml:393`) is a **biradial** sizing heuristic, not a universal geometric limit
  (`docs/knowledge/README.md:8-13`); applying it as a family-agnostic feasibility check is a
  cross-family heuristic transfer.
- **`mesh.rear_res_factor: 1.5`** in the Home configs (`n420_d5f6_fit.yaml:118`) vs the v2p lineage
  default 4.0 (`sculpted_rosse_crowe.md:126-133`). The p2 evidence says 4.0 vs 1.5 at the same EPW
  changes worst on-axis/DI by 0.002-0.004 dB, beamwidth by <=0.08 deg, J by <=0.0007, and cuts solve
  time 31 %. The 1.5 value is not wrong (historical comparability may justify it) but it is a
  cost inefficiency, not a physics requirement.

**Coherence verdict.** The parent/seed/bounds are mechanically valid
(`validate_search_config`, `sculpted_rosse_dir_v2p_family.py:132-138`) and the search does vary the
11 physical knobs it exposes. Every seed and every bound endpoint loads (our CPU replay and the
campaign preflight; the boxes are not invalid geometry). The defects are semantic and one-sided,
not unphysical: the label `parent_id: FAV-010` overstates the lineage, the `finish_start` field is
inert, and the two termination/section knobs are frozen in every fit arm.
The compact arms are coherent with a *compact* 80x50 interpretation, not with the full 500 mm
envelope; the leader at 479 mm is the only seed with a comfortable H margin.

---

## 5. Q3 — Crowe-X / `osse_rollback`: faithful hybrid or mis-parameterized approximation?

### 5.1 Equation-by-equation check

| Element | Code | Check against the saved audit |
|---|---|---|
| OS-SE wall | `grid.py:2247-2250` -> `profile_common.py:285-306` | Matches the published OS-SE formula in `PRIMARY_GEOMETRY.md:29` exactly (same `sqrt((k r0)^2 + 2 k r0 z tan a0 + z^2 tan^2 a) + r0(1-k) + (sL/q)(1-(1-(qz/L)^n)^(1/n))`). q is the OS-SE superellipse truncation (`0.996`), not the R-OSSE mixing exponent — the audit explicitly warns not to conflate them (`PRIMARY_GEOMETRY.md:29`). |
| Per-azimuth angle | `grid.py:2224-2225` | `a(phi)=a_h cos^2 + a_v sin^2`, mirror-safe; `a_fold=2`, `a_union=0` in this config (`grid.py:2018-2028`). This is the OS-SE CD throat assumption, not a Crowe section law. |
| Superformula | `grid.py:2205-2209, 2270-2275` | Gielis formula, global `mean_sf` (`grid.py:2211-2212`), multiplicative on radius and not area-normalized (`crowe_v2a_and_crowe_x_osse.md:142-144`). It is **not** Crowe's X; it is a published math morph used as a house hypothesis. At `sf_amt=0` it is the identity. |
| Termination | `_osse_radius` `s,n,q`; `grid.py:2247-2248` | The OS-SE `s` term is the published termination; `q=0.996` and `n=4` are fixed in `crowe_x_fit`. The wall is single-valued `r(z)` and cannot return in `x` (`PRIMARY_GEOMETRY.md:29,31`). |
| Lip / "rollback" | `grid.py:2297-2303, 2346-2374` | Only the appended circular arc returns. It is C1, `[inferred]`, not a Crowe exponential-spiral rollback and not ATH's "rollback angle" law. The audit says ATH rollback is a desired terminating wall angle relative to the horn axis, with rollback start based on curve distance, not axial distance (`PRIMARY_GEOMETRY.md:31`); this implementation does not claim that law. |
| Beak | `grid.py:2279-2291` | Off in `crowe_x_fit`. It is a separate signed axial offset hypothesis, not a Crowe feature; no acoustic evidence (`rim_beak.md:84-89`). |
| Wrap | `grid.py:2029, 2300-2302` | `wrap_deg` is capped at 200 deg; the total stop is `end + wrap`. `crowe_x_fit` has wrap 120, end 80.22, stop 200.22 [measured]. Crowe's article claims ~270 deg; this seed does not reproduce that, and the code caps the *wrap*, not the stop. |

### 5.2 Realized seed and what is frozen

`crowe_x_fit` realizes 346.47 x 247.99 x 180.16 mm [measured] from
`crowe_x_fit.yaml:15-30`. The H wall end is at radius 170.34 mm / angle 80.22 deg; the appended lip
lifts the maximum radius to 173.24 mm, giving the 346.47 mm mouth; the V maximum is 123.996 mm,
giving 247.99 mm. Only five knobs are searched: `g_L_mm`, `g_a_h_deg`, `g_a_v_deg`, `g_k`, `g_s`
(`crowe_x_fit.yaml:31-63`). Fixed: `g_n=4`, `g_q=0.996`, `g_r_lip_mm=12`, `g_wrap_deg=120`,
`g_sf_m=4`, `g_sf_amt=0.2`, `g_sf_ab=1`, `g_sf_n1=2`, `g_sf_n2=7`, `g_sf_start=0.25`
(`crowe_x_fit.yaml:21-30, 52-91`). The X strength, the lip radius, the wrap and the termination
progression are therefore **not** search dimensions.

### 5.3 Is it a faithful freeform hybrid?

It is a **faithful implementation of its own labeled construction** (OS-SE CD wall + Gielis morph +
appended circular lip), and the code label is honest: "LABELED HYPOTHESIS-SHAPE EXPERIMENT ...
no published name is used" (`grid.py:2059-2063`). It is **not** a Crowe X, ES-600, or ATH rollback
reconstruction; the contract says exactly that (`crowe_v2a_and_crowe_x_osse.md:104-123`). The config
name/description "Compact Crowe-X (osse_rollback)" is a house lineage label; under the R9/rename
gate it should be neutralized before any publication claim. The saved audit's Crowe findings
(drawing not fully dimensioned, CAD not accessed, exact equation unavailable) mean there is no
verifiable Crowe X reference to match (`PRIMARY_GEOMETRY.md:9,19,25`).

**Mis-parameterized for the Home 80x50 brief?** The seed is a *compact, high-frequency* variant, not
a Home-size body. The nominal OS-SE half-angles are 38/24 deg (nominal full 76/48), which is inside
the Home windows; the measured FAV-001 cousin at 36.4/22.7 gave H 77.5 / V 50.8. So the angle law is
plausible. The problem is the **mouth size/loading**: 346 x 248 mm is a compact mouth inside the
500 x 390 envelope, and the V mouth 248 mm is below the ~317 mm Keele planning length for 50 deg
at 1600 Hz; the V
corridor at 1600 will be mouth-limited unless the search climbs to a larger `a_v`/`L`/`s`. The
5-knob box can reach a larger V (a_v 30, L 210, k 1.5, s 0.5 -> ~370 mm full height at the
corner), but the seed is far from it and the lip/termination are frozen. A 120-eval run may spend
its budget climbing.

### 5.4 What would improve it in a new config identity

- Start from the **FAV-001 B7 seed** (`crowe_v2a_and_crowe_x_osse.md:181`): L 259.60, a_h 36.389,
  a_v 22.708, k 1.0, s 0.390, n 2.144, q 0.996, r_lip 18.28, wrap 86.09, sf_m 4, sf_n1 1.8,
  sf_n2 7, sf_ab 0.848, sf_amt 0.239, sf_start 0.25. Its realized geometry is 592.7 x 411.6 x
  260.0 mm [measured], a 500-class seed with measured home-900 J 2.607
  (`favl_canonical.md:107-110`). Shrink it to the Home 500 x 390 envelope (e.g. L ~220, a_h ~36,
  a_v ~23.5, k ~1.05, s ~0.38, sf_amt 0 or small), or keep the size-soft penalty and start there.
- Search the **termination**: `g_r_lip_mm` 10-30, `g_wrap_deg` 90-150, `g_n` 3-6, `g_s` 0.2-0.55.
  This is the part the current seed freezes. A return requires `end + wrap > 180`; a 90-deg wrap
  at an 80-deg end does **not** return, so do not call a 90-deg wrap a "rollback".
- Search the **mouth size** indirectly through L/a_v/s, or add a mouth-size target to the brief
  (the generator has no commanded mouth). Keep `sf_amt` at 0 for a first body/termination arm; the
  X morph is a separate cosmetic/directivity hypothesis and its global mean shifts mouth size
  (`crowe_v2a_and_crowe_x_osse.md:142-144`).
- Keep the neutral controls: `sf_amt=0` (morph off), `r_lip=0` (row untouched), `a_h=a_v`
  (axisymmetric OS-SE) (`crowe_v2a_and_crowe_x_osse.md:170-177`). A new identity must reproduce the
  seed row at `r_lip=0`/`sf_amt=0` before claiming an effect.

---

## 6. Q4 — Biradial: Keele/Iwata equations, mouth, throat blend, seed/bounds

### 6.1 Equations and reference case

The implementation is the Keele/JBL power-series contour, per plane
(`profiles.py:257-328`; `BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:157-162`):

```
r(z) = r0 + tan(a) z + c z^n
c    = (rm - r0 - tan(a) L) / L^n
```

with `n` in claim 14's [2,8] and preferred 4-6; `a` is the **initial wall half-angle**; `rm` is the
mouth radius. The code requires `c >= 0` and a positive end slope (`profiles.py:294-310`). The
dossier's V-plane reference case is pinned: `c ~= 2.28e-10`, `r(516)=208.2 mm`, end 39.3 deg
(`tests/test_design_generators_biradial.py:36-39`). The dossier's H-plane check fails this
axial-frame law (`c < 0`, end -52.6 deg), which is why the patent's H pair is a swept surface of
revolution (`BIRADIAL...:211,219-221`).

The current `biradial_fit` seed (`biradial_fit.yaml:16-26`): L 175, a_h 35, a_v 22, h_rm 182,
v_rm 155, n 5, throat blend 25, mouth superellipse exponent 3. It realizes 364.0 x 310.0 x 175.0 mm
[measured]; the H meridian ends at 62.05 deg, the V at 66.48 deg; `c_H=2.526e-10`,
`c_V=4.039e-10` [measured]. Both are `c>=0`, so the seed is legal.

### 6.2 Is it a real biradial?

It is a **valid per-plane Keele power-series contour**, and the V plane matches the published
construction. It is **not** the full biradial:
- the H pair is an axial-frame contour, not the patent's swept H pair; the patent's own H case is
  geometrically impossible here (`BIRADIAL...:211,219-221`);
- the 25 mm `throat_blend_mm` is our WP9 blend (`registry.py:142-160`), not the patent's
  exponential-area connector and 18 mm gap (`BIRADIAL...:165-170`);
- the `mouth: superellipse` is a HornFab cross-section, not the patent's "substantially
  rectangular" mouth (`BIRADIAL...:174-175`; `registry.py:329-338`).

The config description "Compact patent biradial (c>=0 coupled bounds)" over-claims. Use "Keele
power-series per-plane (partial)" and reserve "patent biradial" for a construction that actually
implements the two-pair swept assembly.

### 6.3 Are the seed/bounds consistent with the 80x50 target?

Using the repo's own Keele planning heuristic (a biradial-scoped heuristic, not a universal limit;
`knowledge/README.md:8-13`):

- H mouth 364 mm -> ~77.5 deg at 900 Hz; the corridor is 75-85. Seed is inside, with ~3 % margin
  relative to the 353 mm required for 80 deg. (`rm` is the mouth **radius**: `h_rm=182` gives a
  364 mm full width; do not read `rm` as the full dimension.)
- V mouth 310 mm -> ~51.2 deg at 1600 Hz; the corridor is 45-55. Seed is inside but only just; the
  317 mm required for 50 deg at 1600 is 2 % above the seed.
- The H box 175-190 (full mouth 350-380) maps to ~80.6-74.3 deg at 900; the upper edge is just
  below 75.
- The V box 130-180 (full mouth 260-360) maps to ~61.0-44.1 deg at 1600; the upper edge is just
  below 45.
- The `c>=0` constraint is checked at every endpoint by the code (`profiles.py:294-302`); the
  manifest calls the box "coupled" (`MANIFEST.md:44-45`). Our corner check: the seed and the
  extreme `L=200, a=38, rm=175` H corner and `L=200, a=28, rm=130` V corner are all `c>=0`.

So the box is a **compact corridor box**, not a 500 x 390 envelope box: `h_rm`/`v_rm` are mouth
radii, and the 500 x 390 envelope is a maximum, not a target. The seed is V-marginal and the H
upper edge is just outside 75; the box can reach the corridor but has little margin. The current
r3 120-eval arm is a reasonable first test of this construction; it is not a 500 mm H-margin test.
If it survives, a new identity should re-center the box on the corridor (`h_rm ~170-200`,
`v_rm ~145-185`) and use `mouth: rounded_rectangle` (patent fidelity) or keep the superellipse as a
labeled variant. Do **not** widen to the 500 x 390 envelope: a 500 mm full width would make the H
beam narrower than 75 deg at 900 under the Keele planning rule.

**Iwata.** The `iwata_ar` path is a Le Cleac'h march with an aspect-ratio stretch, not this
power-series biradial; the audit stops the "Iwata" name under R9
(`BIRADIAL...:354-372`; `biradial.md:3`). Do not conflate the two. The `biradial_fit` should not be
described as an Iwata.

### 6.4 What should change

- Rename to a neutral "Keele power-series per-plane" identity; do not call it a patent biradial
  until the two-pair assembly (connector + 18 mm gap + swept H pair) exists.
- If the goal is Home 80x50: re-center the H/V mouth-radius bounds on the corridor
  (`h_rm ~170-200`, `v_rm ~145-185`), keep the `c>=0` coupling, and test
  `mouth: rounded_rectangle` with a corner radius; keep the 25 mm blend as our labeled
  construction, not the patent connector. Do not target the 500 x 390 envelope directly; it is a
  maximum, and a 500 mm full width would narrow the H beam below 75 deg at 900.
- Keep the reference test (`tests/test_design_generators_biradial.py:36-39`) as the R9 gate for the
  V plane, and the existing H-pair refusal test (`tests/test_design_generators_biradial.py:54`);
  add a build test for `mouth: rounded_rectangle` if that variant is used.
- The 80x50 target does not require the patent's 780 mm mouth at 400 Hz; it requires a
  compact 900 Hz / 1600 Hz corridor. The compact box is a legitimate different scaling, but the
  partial construction must be labeled.

---

## 7. Q5 — Chanterelle / AudioHorn `osse_rollback` hybrids: inventory and Home conversion

### 7.1 Chanterelle v4 (`examples/typologies/chanterelle_hybrid_2026-10-28_v4/*`)

All eight are `grid` / `rows.type: osse_rollback`; all are on the 90x90 `b3a` brief or the 60x40
tall/deep briefs, not the Home 80x50 brief. v4 screen J values are from the 2026-10-28 renders and
the historical continuity log (`docs/renders/2026-10-28/README.md:7-13`;
`docs/history/CONTINUITY_2026-10-23_2026-10-31.md:1214-1218`). They are **not** v11 J or W1; never
rank them against Home.

| Variant | Seed (realized mouth x depth, mm) | What it adds | v4 screen J (b3a/60x40) | Home status |
|---|---|---|---|---|
| `sf_x4` | 679.2 x 679.2 x 225.5 | 4-lobe X mouth, `sf_m=4`, `sf_n1=1.2`, `sf_n2=8`, `sf_amt=0.75` | 3.31 | 90x90, 679 mm; not Home |
| `sf_star6` | 611.1 x 703.2 x 243.8 | 6-lobe star, `sf_m=6`, `sf_n1=3`, `sf_n2=8` | 3.74 | 90x90, 611 mm; not Home |
| `ns_72x44` | 362.8 x 509.4 x 274.6 | non-axisymmetric OS 36/22 half-angles, `sf_ab=2.6`, tall; 8 flutes | 11.89 | 60x40 tall, 509 mm high; not Home |
| `ns_60x40_deep` | 368.2 x 528.9 x 417.2 | deep variant, `k=5`, `sf_ab=2.9`, 8 flutes | 20.46 | 417 mm deep, 529 high; not Home |
| `os_ruffle` | 621.4 x 597.7 x 242.5 | 10 flutes + wrap_follows_flutes (`wrap_cos_amp=0.35`) | 3.83 | 90x90, 621 mm; not Home |
| `os_curl` | 623.4 x 598.7 x 242.6 | 10 gentle flutes, 120 deg curl | 4.59 | 90x90, 623 mm; not Home |
| `osse_flare_curl` | 697.2 x 697.2 x 210.0 | OSSE flare `s=0.7`, 12 fine flutes, 90 deg curl | **1.11** | 90x90, 697 mm; not Home |
| `os_deepflute` | 623.0 x 623.0 x 236.8 | `k=1.5`, 8 deeper flutes from earlier, 100 deg curl | 3.09 | 90x90, 623 mm; not Home |

Reading: all are **osse-flute/superformula cosmetic variants** on the same OS-SE wall. The
`osse_flare_curl` 1.11 is the only strong within-brief result; it is also one of the largest
(697 mm) and a 90x90 design. The `ns_*` variants are poor (11.9/20.5) and the deep one is 417 mm deep. The
flutes are an even-lobe ripple, not a coverage law; the superformula is a mouth morph, not a CD
guarantee (`favl_canonical.md:3-20`; `crowe_v2a_and_crowe_x_osse.md:142-148`).

**Home conversion:** a new identity, not a re-score. Re-seed inside the 500x390x300 envelope, set
the angles to the Home corridor, rebuild the mesh at `n_phi=49`, `n_s>=96`, `epw=8`, W1 fitness,
and run 40-60 valid. Do not carry the 90x90 v4 J across briefs. `osse_flare_curl` is the only one worth
one such arm; the rest are cosmetic/low-evidence for Home.

### 7.2 AudioHorn follow-on (`examples/typologies/audiohorn_followon_2026-12-09/*`)

These are **`directional_throat_v5gd`** children on a frozen `osse_rollback` parent `9c5bef58145a`
(parent knobs: L 203.74, a_h 38.36, a_v 24.60, k 1.0, n 3.155, q 0.996, r_lip 12.08, s 0.3366,
sf_m 4, sf_amt 0.338, sf_ab 0.700, sf_n1 1.8, sf_n2 7, sf_start 0.25, wrap 133.13
[`cma_long.yaml`](../../../examples/typologies/audiohorn_followon_2026-12-09/cma_long.yaml)). They are
not pure `osse_rollback`; the v5gd overlay is a throat mechanism, and the parent return/lip and
superformula are frozen.

| Config | Changed from control | Realized mouth x depth | Budget / fitness | Home evidence |
|---|---|---|---|---|
| `control` | parent | 487.9 x 295.1 x 204.3 | 1 / v11 J | W1 worst RMS 11.25 deg; H 83.02 +/- 8.25, V 47.58 +/- 11.25 |
| `long` | dt5 long throat | 487.9 x 295.0 x 204.3 | 1 / v11 J | diagnostic; H 85.15 +/- 16.66, V 46.89 +/- 12.27 |
| `roll24_only` | parent `r_lip=24`, `wrap=155` | 515.2 x 311.5 x 207.3 | 1 / v11 J | diagnostic; H 84.36 +/- 6.75, V 47.83 +/- 11.53 |
| `long_roll24` | long + roll24 | 515.2 x 311.5 x 207.3 | 1 / v11 J | diagnostic; H 86.65 +/- 15.86, V 47.09 +/- 12.49 |
| `long_roll32` | long + roll32 | 533.6 x 322.7 x 207.5 | 1 / v11 J | diagnostic; H 86.74 +/- 15.88, V 47.30 +/- 12.79 |
| `cma_long` | 7 dt5 knobs searched | 487.9 x 295.1 x 204.3 | 60 / v11 J | not yet evidence |
| `cma_long_roll24` | long + roll24, 7 dt5 knobs | 515.2 x 311.5 x 207.3 | 60 / v11 J | not yet evidence |

The evidence is in [`home_integrated_2026-12-10/READOUT.md:16-20`](../../evidence/home_integrated_2026-12-10/READOUT.md)
and [`audiohorn_followon_2026-12-09/README.md:1-11`](../../evidence/audiohorn_followon_2026-12-09/README.md).
The parent already has 8-11 deg plane wobble (the long variant reaches 16.7 deg); the roll variants
change the lip radius/wrap and the
extents (515/534 mm, oversize under the soft penalty) but do **not** fix the wobble. The README
itself says "Do NOT automatically dispatch conditional_cma.yaml" and "8 kHz screens do not
establish 16 kHz" (`:9`). This is a **cosmetic/diagnostic** lane for Home, not a promising
freeform-hybrid arm. The `c1x_*` configs under `rev55_append` are not audiohorn; they are
`fav008_roll_v2` (see §8.4).

---

## 8. Q6 — Ranked next arms for a freeform-hybrid night

The ranking below assumes the live night has finished or been paused by the owner; it does not
authorize a launch. Every arm needs a **new config identity**; none may reuse a stored score,
brief or run identity. Use the Home steady brief
(`examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml`), objective
v11, size5 soft, and `search.fitness: home_w1_v1` for CMA arms. Fixed single solves report W1 and
J separately; never rank F against J (`home_fitness.py:1-24`; `SUCCESSOR_MANIFEST:13-15`).

### 8.1 Arm A — Home-size `osse_rollback` body/termination (new identity)

- **Generator:** `grid` / `rows.type: osse_rollback`, quarter, `n_phi=49`, `n_s=96` (or 128),
  `wall_thickness_mm=3.0`.
- **Seed:** a Home-scaled FAV-001 cousin: L 220, a_h 36.0, a_v 23.5, k 1.05, s 0.38, n 2.2,
  q 0.996, r_lip 18, wrap 110, sf_m 4, sf_n1 1.8, sf_n2 7, sf_ab 0.9, sf_amt 0.0, sf_start 0.25.
  Our CPU check gives ~511 x 383 x 220 mm for L 220 / a_v 23.5 (the L 220 / a_v 24 row is
  511.1 x 390.3 x 220.3); the seed is near the Home envelope (511 is 2 % over the 500 width, so it
  pays the soft size penalty), not the current 346 x 248 compact variant. [measured]
- **Bounds (proposed, not approved):** L 200-260; a_h 34-42; a_v 20-28; k 0.8-1.6; s 0.2-0.55;
  n 1.8-3.0; r_lip 10-30; wrap 90-150; sf_amt 0.0-0.25 (or fix 0 for a clean body); q 0.99-1.0
  fixed; sf_m 4 fixed; sf_ab 0.85-1.0; sf_start 0.25 fixed. Every endpoint must pass
  `grid.py:2247-2269` (single-valued wall, positive radius) and the stop must be
  `end + wrap > 180` for a true return; a 90-deg wrap at an 80-deg end is not a return.
- **Why:** the current `crowe_x_fit` is a compact 346 x 248 x 180 variant with the lip, wrap and X
  frozen; the FAV-001 cousin is a 500-class CD-throat body with measured home-900 J 2.607
  (`favl_canonical.md:107-110`) and a 592.7 x 411.6 x 260.0 seed [measured]. This arm tests the
  actual body/termination at Home size instead of another compact micro-variant.
- **Source grounding:** OS-SE is published (Batík; `PRIMARY_GEOMETRY.md:12,29`); the wall formula is
  external (`_osse_radius`); Gielis is published math (`grid.py:2023-2025`); the lip is our
  `[inferred]` construction (`grid.py:2371-2373`); FAV-001 is a protected CD benchmark, not a
  published Crowe replica (`favl_canonical.md:3-20`). **[our hypothesis]**.
- **Expected cost:** 40 valid CMA x ~65 s ~= 45 min GPU + 2 verifies (~10-15 min) + CPU preflight.
  Stop after 30 valid if W1 has not moved by >= 0.10 deg.
- **Preflight/provenance:** `shape_check` on seed and 64 preflight samples; `search_preflight`
  sigma sweep (sigma0 ~0.08-0.10); `campaign_size_policy --config`; a neutral control at
  `sf_amt=0`, `r_lip=0`; a same-geometry clone in the previous identity to check the source/mesh;
  record the generator string, knobs, brief content hash, objective version, mesh hash, EPW, DOF,
  run/design hash, source, symmetry, and the W1/J split.

### 8.2 Arm B — Re-bounded Keele power-series biradial (new identity)

- **Generator:** `typology`, `profile_h.type: biradial`, `profile_v.type: biradial`,
  `mouth: rounded_rectangle` (patent fidelity) or `mouth: superellipse` (labeled variant),
  `n_anchors=16`, `max_wall_deg=80`, quarter.
- **Seed:** L 200, h_a 36, v_a 24, h_rm 185, v_rm 162, h_n 5, v_n 4.5, h/v throat blend 25 mm,
  mouth corner 20 mm (rounded rectangle) or exponent 3.0 (superellipse). This is a 370 x 324 mm
  full mouth (radii 185/162), inside the Home envelope; check `c>=0` and `end_slope>0` at every
  endpoint. [our construction; the underlying law is published]
- **Bounds (proposed):** L 170-240; h_a 30-38; v_a 20-30; h_rm 170-200; v_rm 145-185; h_n/v_n 4-7;
  mouth exponent 2.5-4.0 (if superellipse); blend 25 fixed; `c>=0` coupled. The current
  `biradial_fit` box is h_rm 175-190 / v_rm 130-180; this box re-centers it on the corridor and
  adds a little H/V margin. **Do not** widen to 250/195 (the 500 x 390 envelope): a 500 mm full
  width would narrow the H beam below 75 deg at 900 under the Keele planning rule.
- **Why:** the current r3 seed is 364 x 310 x 175 and V-marginal at 1600 Hz; the box's H upper
  edge (380 mm) is just below the 75-deg corridor edge. The re-bounded box tests whether the
  construction can hold the corridor with more margin and whether the rounded-rectangle mouth
  changes the result, without changing the published V-plane law.
- **Source grounding:** US4308932A; `BIRADIAL_IWATA_300_RESEARCH_2026-10-25.md:145-196,198-238`;
  `profiles.py:257-328`; the pinned V reference case `tests/test_design_generators_biradial.py:36-39`.
  The H pair is the axial-frame alternative, not the patent's swept pair; the 25 mm blend and
  superellipse/rounded-rectangle mouth are ours. Label **"Keele power-series per-plane (partial)"**,
  not "patent biradial". **[our construction around a published law]**.
- **Expected cost:** 40 valid x ~65 s ~= 45 min + 2 verifies; stop after 30 if no W1 gain.
- **Preflight/provenance:** `biradial_contour` corner checks (`c>=0`, end slope >0, monotone);
  `shape_check`; `search_preflight`; `campaign_size_policy`; the pinned V reference case; a
  neutral control at the seed and at the `c=0` edge; record the construction label, mouth type,
  `c`, end angles, mesh hash, DOF, W1/J.

### 8.3 Arm C — v2p termination/rollback bracket on the W1 leader (grounded improvement)

- **Generator:** `sculpted_rosse_dir_v2p`, the current leader identity (`04d3561b8b20`,
  479.17 x 317.08 x 271.84, W1 2.18; `home_integrated/READOUT.md:14`). New config name; **do not
  edit the running config**.
- **Seed:** the leader's 13 knobs, including `g_tmax=0.9299796804`,
  `g_apex_shift=0.7349585529`, `g_apex_shift_v=0.789860751`, `g_exponent=4.2`
  (`hyb_ab_fit.yaml:43-56`). Keep width/height/angles/apex/k/q at the leader.
- **Bounds (proposed):** `g_tmax` 0.90-0.98; `g_apex_shift` 0.66-0.88 (includes the pre-registered
  0.705/0.855 controls); `g_apex_shift_v` 0.70-0.88; optionally `g_exponent` 3.6-5.0. Keep
  `tmax - m` in [0.06, 0.26]; if independent
  boxes can produce a window outside that range, add a `search.links` linear link or pin one
  coordinate. Use the existing budget-1 rev55 controls as the first bracket: `r55_rollH_deep`
  (tmax-m 0.225), `r55_rollH_short` (0.075), `r55_rollV_deep` (0.225), all at fixed aperture
  (`r55_rollH_deep.yaml:4-6,46-59`).
- **Why:** every fit arm freezes `g_tmax` and `g_exponent`; the rev55 pre-registration identifies
  the rollback window as the remaining termination lever. The leader is already at 2.18; another
  11-D local re-search is low-information, while a 3-4 knob termination bracket is a targeted
  test. This is the required grounded improvement to the current parent/termination.
- **Source grounding:** R-OSSE rev7 and `_sculpted_rosse_v1.py:114-126`; the family card's v2p
  lineage `sculpted_rosse_crowe.md:126-144`; the rev55 composition-A pre-registration
  (`r55_rollH_deep.yaml:4-6`). **[our hypothesis around a published law]**. The separate
  `rows_bb_v1` "C2 body/termination hybrid" disposition (`HORNFAB_SCIENTIFIC_AI_REV53:56`) is a
  different recipe and is not this arm.
- **Expected cost:** 3 budget-1 controls (~3 x 65 s) + 30-40 valid (~35-45 min) + 2 verifies.
  If the controls show no W1 movement >= 0.10 deg, stop and do not run the CMA.
- **Preflight/provenance:** clone the leader run identity `20261210T081511Z-screen-cb8e6f` for the
  controls; same brief/objective/mesh/solve; W1 fitness; check that `r55_rollH_deep` reproduces the
  leader at `g_apex_shift=0.7349585529` and changes only the H rollback window; `shape_check`;
  `search_preflight`; `campaign_size_policy`; record the window `tmax-m`, H/V angles and W1.

### 8.4 Arm D — FAV008 2x2 `h_exit`/`v_entry` ready package (cheap different family)

- **Generator:** `fav008_roll_v2` (or the v1 500 x 390 parent), quarter, fixed sampling 73 x 257,
  3 mm shell, `report_only` (`fav008_roll_v2_family.py:25-39`). 8 knobs.
- **Seed/levels:** the two FAV008 parents; `g_h_exit_frac` in {0.30, 0.49} x `g_v_entry_frac` in
  {0.30, 0.49}, plus the centre, all other knobs at the parent centre: 10 screen candidates
  (`HORNFAB_SCIENTIFIC_AI_REV53_2026-12-11.md:63-64`). The production-visible subset is
  `rev55_append/c1x_A/B_hx0.300|0.490_ve0.395.yaml` (`:1-33,276-284`).
- **Why:** cheap (10 screens); a genuinely different family from the v2p; the current disposition
  is "FAV h_exit/h_entry optima CONTINUE" (`HORNFAB_SCIENTIFIC_AI_REV53:51`); the offline
  PySR/GP structural fit puts an interior `h_exit` optimum at 0.3949/0.3941 and a weaker
  `h_entry` optimum at ~0.42-0.45 (`:22-24`), and the 2x2 brackets that region. The exact
  FAV008 neutral is 500 x 390 x 280 with W1 3.00
  (`home_integrated_2026-12-10/README.md:4,13`), so the test is
  whether the h_exit/v_entry contrast moves W1 toward the 2.18 leader.
- **Source grounding:** FAV008 is **our own hypothesis** (no FAMILY_LAWS card, no published
  construction; `ISSUES.md:404`). The 2x2 is grounded in an offline scratch study, marked
  **[unverified]** until the screen reproduces it. Do not present it as a published shape law.
- **Expected cost:** 10 screens x ~65 s ~= 11 min + 2-4 verifies (~10-20 min). This is the
  cheapest arm and the best use of a short GPU window.
- **Preflight/provenance:** the 10/10 dry-run and preflight receipt already exists
  (`HORNFAB_SCIENTIFIC_AI_REV53:63-64`); re-check the resolved configs, brief, size policy,
  5295-5552 DOF cap 8900, and the parent identity. Fixed screens report W1/J; no CMA F claim.

### 8.5 Deferred / rejected for Home (do not rank)

- **`rows_bb_v1` on Le Cleac'h/Iwata:** `cd_variants_2026-11-25` says no variant passed all six
  rules (14 solves); 8 kHz H tops 59.9 deg; the hypothesis is rejected
  (`cd_backbone.md:103-104`). The `lcar_bb_*` rev55 configs are a different identity on the old
  600 x 480 brief; do not run them for Home 80x50.
- **`rolled_family_rect_cd_v1` + backbone:** best rolled `bb_h` candidate J 5.407, H 65.7 deg at
  8 kHz, still below the 75-deg corridor (`cd_backbone.md:99-101`). Not a Home 80x50 contender
  without a new mouth/roll.
- **`directional_throat_v5gd` audiohorn:** 11-17 deg worst RMS and 6-16 deg plane wobble; the roll
  variants are cosmetic lip changes (`home_integrated/READOUT.md:16-20`). Do not re-queue until the
  parent wobble is fixed.
- **`rim_beak`:** no acoustic evidence; a mouth-plane tilt, not a coverage lever
  (`rim_beak.md:84-89`). Keep as a separate hypothesis.
- **`v2a_fit`:** non-CD by construction, held; the V width is ~8 deg in the archived evidence
  (`MANIFEST.md:33-34`; `SUCCESSOR_MANIFEST:59-60`). Do not use for Home.

---

## 9. Q7 — What to stop doing

The following are **micro-variations of the same `sculpted_rosse_dir_v2p` body**, not new
typologies. Further solves are low-information because the search is re-sampling a small
neighbourhood of the same 11-D box, with the termination/section knobs frozen.

| Stop / de-prioritize | Numerical reason |
|---|---|
| `n420_d5f6_fit`, `n400_748a_fit`, `n420_2964_fit` continuation | Pairwise mean normalized distance 0.046-0.083 over the 11 common searched keys; they are the same basin, not three independent basins. The seeds sit at 0.909/0.992/0.989 of their width bounds; the box can only shrink. The P1 80-valid arms plus the P2 continuation to 160 valid are ~480 valid solves across the three compact arms (160 each) for a local re-search. |
| `hyb_ab_fit` / `hyb_ba_fit` 150 each (r3) | Same generator and body law; 0.221 mean normalized distance apart; 11 active knobs; `g_exponent`/`g_tmax` frozen; the 04d3 leader is already W1 2.18 and the 0.10-deg r4 gate is the only promotion threshold. The r3 budget 150+150 is ~5.4 h at ~65 s/eval, before verifies. Run the crowe/biradial first (already ordered) and use the hyb budget only if a re-seeded/termination arm is not more informative. |
| `home_refill_2026-12-11/hyb_ab`, `hyb_ba` | Duplicates of the same two seeds/identities; a refill does not change the physics. |
| `rev55_append/r55_leader_replica` | Budget-1 clone check; keep as a control, not as a search arm. |
| `qd_n420_d5f6` / `_w1` as a "topology" arm | CMA-ME descriptor diversity on the same `n420_d5f6` seed; it is an archive/coverage experiment, not a new shape. The legacy `qd_n420_d5f6` is archived and not run (`SUCCESSOR_MANIFEST:46-52`). |
| `n420_d5f6_v11` as a new design | It is the matched v11 J control for `n420_d5f6`; keep one control, do not multiply it. |
| `audiohorn` `roll24_only`, `long_roll24`, `long_roll32` | Budget-1 lip changes; the parent already has 8-17 deg plane wobble and the variants do not fix it; 515/534 mm extents pay the soft size penalty. Diagnostic only (`audiohorn_followon README:7-11`). |
| Chanterelle 90x90 v4 re-scores | Wrong brief and mesh; v4 J is not v11 J or W1. A Home run needs a new identity and seed, not a re-score. |
| `crowe_x_fit` / `biradial_fit` extension beyond the current 120 | These are different generators, so keep the **first** 120 as a learning run; do not extend the current compact/V-marginal seeds without re-seeding. Extending a V-mouth-limited seed is the same micro-variation problem in a different family. |

The live r3 YAML is frozen; this table is advice for the owner/parent after the night. Do not edit
`runs/nights/campaign_home_2026-12-11_r3.yaml` or any running config.

---

## 10. Validation plan

### 10.1 Stage 0 — CPU-only admission (safe during a night)

For every new identity:

1. `shape_check.py <config> --brief <home brief>`: seed and bound corners mesh, fit the DOF cap,
   fit the size policy, couple round to the 18 mm/2 deg source, and keep quarter symmetry.
2. `search_preflight.py <config> --samples 64`: bound feasibility, seed baseline, sigma sweep;
   pick `sigma0` for >= 20 % expected in-basin hits (the AGENTS sigma0 rule).
3. `python -m hornlab_search.search.campaign_size_policy --config <config>`: resolved size5
   admission; confirm `enforce: false`, `max_utilization: 1.3`, `sanity_max_mm: 1200`,
   `soft_penalty: {weight: 1.0, tolerance: 0.05}`. No hard product-box refusal.
4. Generator-specific reference checks:
   - v2p: `calculate_rosse(0)[1]=r0`, `calculate_rosse(1)[1]=R`, and the realized mouth equals
     `g_width_mm`/`g_height_mm` at `tmax` (our five-seed check passed).
   - osse_rollback: `_osse_radius(0)=r0`; `r_lip=0` identity; `sf_amt=0` identity; `a_h=a_v`
     axisymmetric identity; the stop `end+wrap` is stated; the wall is single-valued.
   - biradial: the V reference case `c~=2.28e-10`, `r(516)=208.2`, end 39.3 deg; the H axial
     march is refused; every bound endpoint has `c>=0` and `end_slope>0`.
   - FAV008: the 10/10 dry-run and DOF cap; the parent identity.
5. A neutral control/same-geometry clone in the previous identity where a family allows it.
6. Exact CPU-only reference tests (standard thread caps; no GPU):
   - `.venv\Scripts\python.exe -m pytest tests/test_design_generators_biradial.py tests/test_design_generators_grid_osse_rollback.py tests/test_design_generators_profiles.py -q`
     — includes the V reference case (`:36-39`) and the H-pair refusal (`:54`).
   - `.venv\Scripts\python.exe -m pytest tests/test_v2p_throat_family.py tests/test_v2p_entry_family.py tests/test_v2p_midbody_family.py tests/test_search_preflight_ab.py -q`
     — the v2p base is exercised through the v2p child/parity and preflight-identity tests; there
     is no separate base-v2p test module.
   - `.venv\Scripts\python.exe -m pytest tests/test_family_registry_and_directional_throat.py -q`
     — includes the FAV008 v1/v2/v3 identity and geometry tests.
   These are offline tests; they do not prove the new config's mesh. The new config still needs
   `shape_check` and a native mesh/solve preflight.

### 10.2 Stage 1 — short screen (one GPU solve per seed)

Run 2-4 seeds per new identity at the Home brief, EPW 8, 73 angles, 1024 (v2p) or 4096
(osse_rollback/biradial) balloon points, matching the family's reference settings. Report:
- W1 H/V mean and RMS about the horn's own angle, W1 miss, load deficit, size penalty;
- J v11 separately (never rank F against J);
- the achieved H/V angles and wobble, per the owner's one-constant-angle rule;
- solve/refusal/time and VRAM baseline/peak.

### 10.3 Stage 2 — bounded CMA (only if Stage 1 is informative)

- 30-40 valid for the v2p termination arm; 40 for the osse_rollback/biradial arms; 10 fixed screens
  for FAV008. No BO, no new solver, no queue YAML edit during the live night.
- One seed first; add a second seed only if the first is informative (>= 0.10 deg W1 movement).
- Verify the top 2 at 8900 DOF (`hornlab-search verify --run <dir> --top 2`); the verify response
  is the evidence, not the screen.
- Cross-family ranking is refused: the balloon counts, mesh caps and family identities differ.
  Compare within-family and against a same-family control only.

### 10.4 Acceptance / stop

- Accept only if the worst-plane W1 RMS is <= the 2.18 leader, or one plane improves without the
  other degrading, with the H/V means inside 75-85/45-55 and no size violation.
- Stop if W1 does not move by >= 0.10 deg after 30 valid, if refusals exceed 50 %, if the geometry
  is invalid, or if the run is mouth-limited in the same way as the seed.
- Record a typed null/negative result as evidence; do not "rescue" a family by widening boxes.

---

## 11. Contradictions, risks and open gaps

1. **`finish_start` is inert in v2p.** Parsed at
   `sculpted_rosse_dir_v2p_family.py:74`, not used at `:101`; the docstring's "finish inherited"
   (`:20-21`) is false. No current geometry change because all amplitudes are zero; a latent
   provenance defect. Route to NOTES/senior; do not edit during the freeze.
2. **`parent_id: FAV-010` overstates lineage.** Only `bend` is inherited; the immediate seeds are
   the descriptions' hashes. A new config should record the immediate seed and the base body
   separately.
3. **`g_exponent`/`g_tmax` frozen** in every v2p fit arm; the search does not vary the section or
   the returned lip. `hyb_ab` differs in the fixed values (4.2/0.92998), so its "hybrid" identity
   is partly a fixed termination/section, not only a seed.
4. **One-sided width boxes** for the compact arms (0.909/0.992/0.989 of the upper bound); the
   search can only shrink. Deliberate compactness, but it is the H-limiting plane
   (`MANIFEST.md:25-26`).
5. **`feasibility` cross-family heuristic**: `f0_v_hz=900` vs the brief's V corridor 1600, and the
   Keele rule applied to non-biradial families. Informational only; do not use as a pass/fail.
6. **`rear_res_factor=1.5`** vs the v2p lineage default 4.0; a 31 % solve-time cost, not a physics
   defect (`sculpted_rosse_crowe.md:126-133`).
7. **`crowe_x_fit` name/description** says "Crowe-X"; the code label says no published name and
   not a Crowe replica (`grid.py:2059-2063`; `crowe_v2a_and_crowe_x_osse.md:104-123`). Neutralize
   the config name before a publication claim. The X, lip, wrap and n/q are frozen; the seed is
   V-mouth-limited (248 mm vs ~317 mm planning at 1600).
8. **`biradial_fit` "patent" description** over-claims the partial construction: no swept H pair,
   no 18 mm gap, no exponential connector, superellipse not rectangular mouth
   (`BIRADIAL...:165-175,211,219-221`). Use "Keele power-series per-plane (partial)".
9. **Biradial seed is V-marginal**: 310 mm -> ~51.2 deg at 1600; the H upper box edge (380 mm) is
   just below 75 deg. The box is a compact corridor box, not the 500 mm envelope.
10. **Chanterelle v4 J is not comparable** to Home: different briefs (90x90/60x40), different
    mesh (25x40), v4 objective. `osse_flare_curl` 1.11 is a within-brief result only.
11. **AudioHorn v5gd is diagnostic**: 8-17 deg parent wobble, 11-17 deg worst RMS, roll variants
    cosmetic; no W1 search evidence; the `cma_long` arms are v11 J, not W1. The c1x configs have
    `brief_file: null` and an embedded brief; the `rev55` clones are v11 J, not W1.
12. **Cross-family balloon mismatch**: v2p Home configs use 1024 balloon points; crowe_x and
    biradial use 4096 (`n420_d5f6_fit.yaml:123-124`; `crowe_x_fit.yaml:104-105`;
    `biradial_fit.yaml:73-74`). Do not rank J/F across these without matching the solver and
    reporting the difference.
13. **OS-SE attribution**: the code label says "Magnus's profile_points"; the audit attributes the
    formula to Batík OS-SE (`PRIMARY_GEOMETRY.md:12,29`; `crowe_v2a_and_crowe_x_osse.md:120`).
    This is a docs/label issue, not a geometry change.
14. **`sf_mean` is global**, not per-row; the mouth size shifts with `sf_amt`
    (`crowe_v2a_and_crowe_x_osse.md:142-144`). Any X-strength search must report the mouth size
    change; do not compare it as a pure shape change.
15. **Wrap cap semantics**: `wrap_deg` is capped at 200; the total stop `end+wrap` can exceed 200
    (`crowe_x_fit` H stop 200.22). The "270 deg Crowe roll" is not reproduced; do not claim it.
16. **`rows_bb_v1` Le Cleac'h/Iwata is a negative result** for Home (8 kHz H tops 59.9 deg;
    `cd_backbone.md:103-104`); do not re-open it as a "new topology" without a new mouth/roll.
17. **FAV008 is unanchored**: no FAMILY_LAWS card, no published construction (`ISSUES.md:404`);
    the 2x2 is an offline scratch hypothesis, not a validated law. Label it our hypothesis.
18. **Live-night freeze**: the r3 YAML runs `crowe_x_fit` 120, `biradial_fit` 120,
    `hyb_ba`/`hyb_ab` 150 each (`r3.yaml:25-152`). Any change to caps/order is an owner/parent
    decision after the current run; no edit to the running YAML or imported code.

---

## 12. Routing

- **Proposed INDEX line** (parent integrator to add if accepted; I did not edit shared
  `docs/INDEX.md` during the live night):
  `- [Freeform-hybrid portfolio 2026-12-11](research/typologies/freeform_hybrid_portfolio_2026-12-11.md) — source table, generator truth table, seed/bounds and realized-geometry audit, Crowe-X/osse_rollback and biradial checks, chanterelle/audiohorn inventory, ranked next arms, stop list.`
- **No code/config/queue edit** was made by this audit; no GPU solve, no queue, no new solver
  route, no new causal label. The live `campaign_home_2026-12-11_r2` chain is untouched.
- **Parent/senior follow-up:** record the v2p `finish_start` inertness and the `parent_id`
  overreach in `NOTES_FOR_SENIOR.md` if the parent wants a durable code-lane note; the exact
  citations are §4.1-4.2 and §11.1-11.2. I did not append to that shared file to avoid a
  live-doc conflict.
- **Re-check before any launch:** current `night_status`, GPU lock/VRAM, disk, the actual
  queue state, and whether r3/r4 have already run the arms above. A dossier is not an admission
  receipt and not a launch authorization.
