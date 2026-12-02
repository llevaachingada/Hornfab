# 06 – Primary references: a0 convention, BLD parameter block, meridians, CWS (2026-12-01)

Companion to `05_SENIOR_PLAN_DIRECTIONAL_CONSTRUCTION_AND_DRIVER_INTERFACE.md` sec. 6.
Label key: [primary] = peer-reviewed or author-released text; [author-forum] = ATH author (Marcel Batík /
mabat) post on diyAudio; [vendor claim] = unverified ATH / AudioHorn marketing; [measured-here] = parsed
this session from local CAD/formula; [inferred] = derived / interpolated without independent verification.

---

## 0. Conflict resolution: BLD CAD geometry — real contraction or area-only delay? {#conflict}

**Two local measurements appeared to conflict:**

| Source | File | Quantity | Finding |
|---|---|---|---|
| `throat_sculpting_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md` sec 2.2 | ST260-BLD-mres.stl (STL) | H-plane meridian radius | r_min=**4.80 mm** at z=25.5 mm; contraction ratio 0.378 of r0=12.7 mm |
| `ath_reference_benchmark_2026-11-30/13_*` sec 5B | ST260-BLD-v1.step (STEP) | section area | "no actual radial contraction"; monotone area throughout |

**Resolution: both are correct; they measure different quantities.** [measured-here, KH-021]

The H-plane meridian (ψ=0 in cos⁴ form; p=90° in STL frame with p=0 at V) genuinely contracts
from r0=12.7 mm to r_min=4.80 mm at z=25.5 mm. Meanwhile the V plane (p=0, a0=+8°) expands,
keeping total section area ≥ A0 throughout. The doc-13 phrase "no actual radial contraction"
refers to section-area behavior (area never below A0), not to individual meridian radii.

Verification: R-OSSE formula with BLD params reproduces STL wall to 0.082 mm RMS (sec 2.3);
analytic waist: 4.56 mm at z=26.5 mm [measured-here]. The formula c2 = 2·k·r0·tan(a0_H) < 0 at
H forces an initially convergent wall; no separate recovery term exists (KH-023 hypothesis).

**phi/azimuth convention in CAD files:** in the STL (02_REFERENCE_AND_REPO_AUDIT.md sec 2.3):
p=0 is +x, **pinch is at p=90°** = +y axis. In BLD formula (sin⁴ form): p=0 → a0=+8° (diverges),
p=90° → a0=−27° (converges). Thus STL p=0 = formula's V direction; STL p=90° = formula's H direction.
In the cos⁴ form (ψ=0 at H): ψ corresponds to STL (90°−p), so ψ=0 is at STL p=90° (y-axis in CAD).

**BLD r0=12.7 vs landscape r0=18:** the original CAD is r0=12.7 mm (1-inch driver). The
landscape study (R4_entry, 2026-11-29) rescaled to r0=18 mm; pinch ratio (r_min/r0=0.359) is
preserved. All absolute-mm realised descriptors from the landscape do NOT apply to the original CAD.
(KH-022)

---

## 1. Local sources and what they establish {#local-sources}

| Local file | Section / anchor | Content established |
|---|---|---|
| `docs/evidence/directional_sculpt_bld_landscape_2026-11-29/README.md` | Full | BLD full param block CAD-verified; H waist at r0=18 mm [measured-here] |
| `docs/research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md` | sec 2.2–2.3 | BLD STL sections (H/V/D at 20 stations); formula-vs-CAD check; area(z); phi convention |
| `docs/evidence/throat_sculpting_2026-11-25/bld_stl_summary.json` | whole | r_min=4.80 mm at z=25.5; pinch_ratio=0.378; global bbox |
| `docs/research/typologies/sculpted_throat_2026-11-25/01_SOURCE_VERIFICATION.md` | sec 1 | Paper ST260 example params vs BLD; STL confirms forum recipe; Cloudflare block note |
| `docs/research/typologies/ath_reference_benchmark_2026-11-30/13_GEOMETRY_INTELLIGENCE_AND_NATIVE_TRANSFER.md` | sec 2 (bank), sec 3 (atlas), sec 5B (conflict) | STEP sections; onset table; "no area contraction" statement; H onset=50.3 mm, V onset=6.7 mm |
| `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/05_SENIOR_PLAN_...md` | sec 1 | a0 convention statement (ψ=0 at H; cos⁴≡sin⁴ from V); "constriction is native"; area dip 3.2% |
| `docs/research/typologies/rx_freestanding_2026-11-28/02_AUDIOHORN_RX_AND_CROSS_WAVEFRONT_RESEARCH.md` | A02, A03, A13 | CWS definition [vendor claim]; FEA "fix" claim; Batík vs NicoB exchange |
| `docs/research/typologies/X_SHAPE_AUDIOHORN_RESEARCH_2026-10-25.md` | sec 2–3 | X-Shape product dims; CWS claim verbatim; X40 diagonal polar exists |
| `docs/research/typologies/rx_freestanding_2026-11-28/04_SOURCE_REGISTER.md` | P02 | BLD STEP/STL download URLs; noted as "prior local measured CAD audit" |
| `docs/knowledge/claims/KH-002, KH-003` | whole | Pre-existing R-OSSE notes (excerpt_seen; equations noted as not retrieved in KH-003) |
| `docs/evidence/anchor_st260_2026-11-18/README.md` | Full | Standard (non-BLD) ST260 refit: a0=9.45, k=2.13; throat r=12.70 mm confirmed |
| `docs/research/typologies/ANCHOR_ST260_RESEARCH_2026-11-18.md` | sec ref | Anchor pick rationale; R-OSSE ST260 as reference anchor |

Forum source directory `reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/source/` contains
pages 326, 513, 522, 614, 701, 702, 807, 808, 810, 913–915, 919, 1001, 1019, 1035, 1075 and
individual posts. **Pages 545, 547, 549 are NOT present locally.** (confirmed `ls` 2026-12-01)

---

## 2. R-OSSE rev7 PDF — full parameter block and angle convention {#rosse-rev7}

**Source:** `SRC-BATIK-ROSSE` — `https://at-horns.eu/release/R-OSSE%20Waveguide%20rev7.pdf`
(Marcel Batík, December 2022, 28 pp.) Full text read this session via jina.ai proxy. [primary]

### 2.1 Parameter table (from PDF p. 4) [primary]

| Symbol | Description | Unit | Note |
|--------|-------------|------|------|
| R  | Waveguide outer radius | mm | |
| a  | Nominal coverage angle (\*0.5) | deg | **half-angle** |
| r0 | Throat radius | mm | |
| a0 | Throat opening angle (\*0.5) | deg | **half-angle; negative = converging** |
| k  | Throat expansion factor | — | k=1 gives exact OS throat |
| r  | Apex radius factor | — | |
| m  | Apex shift factor | — | |
| b  | Bending factor | — | |
| q  | Throat shape factor | — | |

PDF p. 10: "In the above example the value is 7.5°, giving a total opening angle of 15°." — confirms
a0 is a half-angle. [primary]

### 2.2 Formulae (from PDF p. 4) [primary]

```
c1 = (k·r0)²
c2 = 2·k·r0·tan(a0)
c3 = tan²(a)
L  = [sqrt(c2² − 4·c3·(c1 − (R + r0·(k−1))²)) − c2] / (2·c3)

x(t) = L·[sqrt(r²+m²) − sqrt(r²+(t−m)²)] + b·L·[sqrt(r²+(1−m)²) − sqrt(r²+m²)]·t²
y(t) = (1−t^q)·[sqrt(c1 + c2·L·t + c3·L²·t²) + r0·(1−k)] + t^q·[R + L·(1 − sqrt(1+c3·(t−1)²))]
```

### 2.3 Standard ST260 example (from PDF p. 7, Ath script) [primary]

```
R=130  r0=12.7  a0=7.5  a=39  k=1.8  r=0.3  b=0.3  m=0.8  q=3.7
```

This is a plain (non-BLD, scalar a0) approximation of the ST260. The BLD formula (a0 as an azimuth
expression) is forum-only content (`SRC-DIYAUDIO-ATH4-BLD`) and differs from the paper example in k,
q and the a0 expression (see §4 below). [primary vs author-forum distinction]

---

## 3. a0 angle convention — definitive statement {#a0-convention}

**Claim KH-020. Sources: SRC-BATIK-ROSSE (PDF p.4+10), SRC-DIYAUDIO-ATH4-BLD (p.545),
`05_SENIOR_PLAN` sec. 1 [inferred from cos⁴≡sin⁴ equivalence], `02_REFERENCE_AND_REPO_AUDIT.md`
sec 2.3 [measured-here from STL frame check].**

| Form | ψ or φ = 0 at | Formula | a0 at H | a0 at V | a0 at D (45°) |
|------|----------------|---------|---------|---------|---------------|
| `a0 = 8 − 35·cos⁴(ψ)` | ψ=0 at **H** (converging) | cos⁴ | **−27 deg** | +8 deg | −0.75 deg |
| `a0 = 8 − 35·sin⁴(φ)` | φ=0 at **V** (diverging) | sin⁴ | **−27 deg** | +8 deg | −0.75 deg |

Both forms are equivalent (ψ = 90°−φ). **State the convention in every config.** The convention used
in the HornLab codebase: `a0 = 8 − 35·cos⁴(ψ)`, ψ=0 at H. The in-STL frame has p=0 at V
(diverging axis, a0=+8°) and p=90° at H (converging axis, a0=−27°).

Diagonal a0_D = 8 − 35·(cos 45°)⁴ = 8 − 35·0.25 = **−0.75 deg** [measured-here, KH-020]

---

## 4. BLD parameter block (CAD-verified) {#bld-params}

**Primary source:** `docs/evidence/directional_sculpt_bld_landscape_2026-11-29/README.md` (CPU
geometry, R4_entry build, 2026-11-29). [measured-here]
**Corroborating source:** `docs/research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md`
sec 2.3 (STL-to-formula RMS 0.082 mm at r0=12.7 mm). [measured-here]
**Forum origin:** `SRC-DIYAUDIO-ATH4-BLD` pages 545/547 (Chrome browser retrieval 2026-12-01). [author-forum]

```
a0(ψ) = 8 − 35·cos⁴(ψ)   [ψ=0 at H; identical to 8 − 35·sin⁴(φ) with φ=0 at V]
k = 3     q = 4.5     r = 0.25     m = 0.82     b = 0.29     a = 39.5 deg
r0 = 12.7 mm (original 1-inch CAD);  R = 130 mm (original CAD)
```

Contrast with paper ST260 example (non-BLD): k=1.8, q=3.7, a0=7.5 (scalar). The BLD recipe has
substantially different k and q; the azimuth-expression a0 is the defining feature [author-forum].

---

## 5. Realised H/V/D meridians and area(z) {#bld-cad}

**Source:** `docs/research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md`
sec 2.2 — ST260-BLD-mres.stl, inner bore (r < 110 mm), 20 stations. [measured-here]
r0=12.7 mm (1-inch throat). phi=0 = V direction (a0=+8), phi=90 = H direction (a0=−27).

| z mm | r(phi=0°, V) | r(45°) | r(phi=90°, H) | area/source | A/A_hull |
|---:|---:|---:|---:|---:|---:|
| 0 | 12.70 | 12.70 | 12.70 | 0.994 | 1.000 |
| 1 | 12.88 | 12.73 | 12.16 | 0.987 | 0.998 |
| 3 | 13.24 | 12.79 | 11.11 | 0.972 | 1.000 |
| 5 | 13.69 | 12.93 | 10.13 | 0.972 | 0.994 |
| 7.5 | 14.35 | 13.18 | 9.02 | 0.986 | 0.978 |
| 10 | 15.13 | 13.54 | 8.02 | 1.024 | 0.956 |
| 15 | 17.02 | 14.70 | 6.36 | 1.179 | 0.917 |
| 20 | 19.29 | 16.36 | 5.24 | 1.439 | 0.892 |
| **25.5** | 22.25 | 18.70 | **4.80 (minimum)** | 1.868 | 0.878 |
| 30 | 25.01 | 21.00 | 5.10 | 2.352 | 0.876 |
| 40 | 31.90 | 26.99 | 7.31 | 3.888 | 0.883 |
| 50 | 40.23 | 34.59 | 11.98 | 6.420 | 0.899 |
| 60 | 49.92 | 43.68 | 19.29 | 10.34 | 0.921 |

**Correction 2026-12-01 (senior WP0.6 - BLD area vs hull ratio).** This table previously printed the `A / A_hull` column under the header `area/A0`, while its own note claimed the opposite; the two are different quantities and the original CAD contradicts only the misreading. What the ST260-BLD CAD actually shows: the **H meridian contracts** (r_H 4.80 mm at z 25.5 mm = 0.378 r0), the **section area never contracts meaningfully** (0.972-0.994 of the source disk to z ~9 mm, then it grows to 1.87x at the waist station), and the **section becomes non-convex** (A/A_hull 0.876 at z 30 mm). So "BLD contracts" is true for the H meridian and false for the section area; "area >= A0" is true for the original CAD but **not** for our landscape reconstructions (L0-L4b: min area/source 0.968, hull ratio 0.875). Never quote a hull ratio as an area ratio, and label the object (original r0=12.7 vs landscape r0=18) with every number. Numbers and method: `docs/research/typologies/sculpted_throat_2026-11-25/02_REFERENCE_AND_REPO_AUDIT.md` sec. 2.2 (same STL pass); CAD present locally at `runs/throat_sculpt_2026-11-25/reference/bld_step_render/original.step` and `reference/ath_st260_bld/ST260-BLD-mres.zip` (gitignored).

**Landscape rescale to r0=18 mm** (`docs/evidence/directional_sculpt_bld_landscape_2026-11-29/README.md`):
H waist z=36.9 mm, rH/r0=0.359, orth/waist=4.94, area dip 3.2% at z≈7-8 mm. Same ratios, different
absolute values. [measured-here, KH-022]

---

## 6. Cross Wavefront Syndrome (CWS) {#cws}

**Primary local sources:** [sources established in the repo 2026-11-28, confirmed current]
- `docs/research/typologies/rx_freestanding_2026-11-28/02_AUDIOHORN_RX_AND_CROSS_WAVEFRONT_RESEARCH.md` — full CWS documentation: [A02] defines CWS, [A03] smoother transitions claim, [A13] Batík vs NicoB forum exchange.
- `docs/research/typologies/X_SHAPE_AUDIOHORN_RESEARCH_2026-10-25.md` — X-Shape published dimensions; CWS verbatim claim; diagonal polar image exists for X40.
- `docs/research/typologies/rx_freestanding_2026-11-28/04_SOURCE_REGISTER.md` — full AudioHorn source register (A01–A21, P01–P23).

**CWS summary** [vendor claim]: AudioHorn's term for rapid round-to-rectangular transition effects
in diagonal measurements. The vendor proposes a "specific diagonal profile" as a fix and claims
support from in-house FEA. CWS is **not** an IEC/AES standard term. Batík's exchange with NicoB
([A13] page 775) shows direct designer disagreement about CWS, diagonal response, true DI and
measurement smoothing. Four competing explanations exist in the literature: internal shape,
termination, source wavefront, and reporting/measurement choice. No external measurement
reproducing the vendor's CWS signature has been retrieved.

---

## 7. Gaps — material not in local files, fetched from web {#gaps}

The following items were not in the repo at session start and required web access:

| Gap | Source used | Method | Status |
|---|---|---|---|
| diyAudio p.545 BLD formula and STEP URL | Chrome browser MCP | Direct browser fetch 2026-12-01 | Partial — formula confirmed [author-forum]; p.549 bot-blocked |
| diyAudio p.547 (BLD discussion) | Chrome browser MCP | Partial retrieval 2026-12-01 | Excerpt only; JS blocked |
| diyAudio p.549 (further BLD discussion) | — | Bot guard blocked | No content retrieved |
| R-OSSE PDF full text (formulae p.4, example p.7, half-angle p.10) | jina.ai proxy | Web fetch 2026-12-01 | Full text read; `SRC-BATIK-ROSSE` upgraded from metadata_only to relevant_sections_read |

The forum HTML archive at `reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/source/` does NOT
contain pages 545, 547, 549. All other material in this document was derived from local repo files.

---

## 8. Local vs web provenance {#provenance-table}

| Item | Local file (path) | Web-only addition |
|---|---|---|
| BLD full param block (k/q/r/m/b/a) | `directional_sculpt_bld_landscape_2026-11-29/README.md` | — |
| BLD formula a0=8−35cos⁴ψ | partially in `05_SENIOR_PLAN` sec.1 | p.545 confirmation [author-forum] |
| R-OSSE formulae (c1/c2/c3/L/x(t)/y(t)) | not in repo before this session | jina.ai PDF read [primary] |
| Standard ST260 paper params | `anchor_st260_2026-11-18/README.md` sec refit | p.7 verbatim Ath script |
| Half-angle confirmation | `01_SOURCE_VERIFICATION.md` sec 1 (inferred) | p.10 explicit quote [primary] |
| H/V/D meridians at r0=12.7 | `02_REFERENCE_AND_REPO_AUDIT.md` sec 2.2 [measured-here] | — |
| Area(z) table | `02_REFERENCE_AND_REPO_AUDIT.md` sec 2.2 + `bld_stl_summary.json` | — |
| CWS definition and AudioHorn sources | `rx_freestanding_2026-11-28/02_*` and `04_SOURCE_REGISTER.md` | — |
| Conflict resolution (area vs meridian) | `ath_reference_benchmark_2026-11-30/13_*` sec 3+5B + `02_*` | — |

---

## 9. Knowledge layer records created this session {#knowledge-layer}

Claims: KH-020 (a0 convention), KH-021 (BLD CAD contraction verdict), KH-022 (r0 scale),
KH-023 (pinch continues per native formula — hypothesis).
Sources updated: `SRC-BATIK-ROSSE` upgraded to relevant_sections_read; `SRC-BATIK-BLD` added;
`SRC-DIYAUDIO-ATH4-BLD` added.
Vocabulary: `signed_start_angle_a0` and `native_continuous_constriction` added.

---

## 10. Validation output {#validation}

```
# literature doctor --strict (2026-12-01, worktree mode)
doctor: ok (1 warning(s), 3 legacy label(s); bridge: 25/25 edge(s) checked)
errors: []
counts: claims=23, concepts=33, metrics=15, routes=18, sources=81

# pytest tests/test_research_literature.py tests/test_research_provenance.py tests/test_research_routing.py
78 passed in 8.49s

# literature query "BLD a0 convention" (stale index — new KH-020..023 not yet indexed)
Returns: 06_PRIMARY_REFERENCES.md, rx_freestanding_2026-11-28/07_OWNER_PROGRAM_BRIEF,
         rx_freestanding_2026-11-28/13_PROGRAM_STATE_2026-11-30, 01_RESEARCH_RECONCILIATION.
NOTE: index stale (10 paths changed since build); rebuild with `literature build` to index new claims.
```
