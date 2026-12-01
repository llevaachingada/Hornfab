# ATH reference benchmark — program state (2026-11-30)

Research lane. **No production change, no new objective weight, no GPU solve without explicit
owner approval.** Source spec: `Downloads/HornFab_ATH_Reference_Benchmark/ath_benchmark/`
(`IMPLEMENTATION_PLAN.md`, `sources.json`). Routing: `AGENTS.md`, `docs/START_HERE.md`.

## Question

Not "clone ATH". Three separable questions, kept on separate identities:

1. Does our pinned mesher/importer reproduce Ath's actual surface? (geometry parity)
2. Which ATH construction mechanisms does our vocabulary *not* represent? (adapter gaps)
3. Which mechanisms could transfer to existing HornFab typologies? (mechanism matrix, then
   bounded acoustic arms only after geometry-only evidence)

## Identities (never mix)

| Identity | Meaning | J allowed |
|---|---|---|
| `ATH_ORIG` | author script bytes, run by the designer's Ath | only with a compatible explicit brief, original mounting |
| `ATH_DERIVED` | our mapping of author parameters to a syntax/build we can run (e.g. legacy 4.9 → 2026 block syntax, or roundover/rear removed) | only as a labelled derived identity |
| `ATH_RECON` | our own generator configured to approximate the Ath surface (inverse fit) | only as native/reconstructed identity |
| `NATIVE` | existing HornFab designs, unchanged | yes, within their own brief/objective |

An `ATH_DERIVED` or `ATH_RECON` result is never reported as "the author's horn".

## Verified toolchain facts (2026-11-30)

- Ath `V2026-09a`, SHA256 `4795B08E9B03F83489EC390CBBA8ABE0FA900AFF2D87862F8FCA5F014D003D8D`
  (identical copy in `Downloads/ath-2026-09a/` and `Github/boundary-lab/ath/ath202608.exe`).
  Noncommercial freeware; never redistribute.
- Invocation (reverse-engineered, no fabricated flags): working dir must contain the script as
  `ath.cfg`; `ath.exe <case>.cfg` also requires `<case>.cfg` to exist; output goes to `<case>/`
  (`bem_mesh.geo`, `ath.msh` after gmsh, `config.txt` = resolved script, ABEC project files).
  A bare `<case>` without a dot crashes (0xC0000005) — use a dotted name. The stderr line
  `<name>: No such file or directory` about the *destination* dir is normal.
- Legacy Ath 4.9 syntax (Tritonia as published) is **refused** by V2026-09a:
  `Parsing NULL expression!`. As-published bytes preserved; a modern-block-syntax mapping is a
  derived artefact (`ATH_DERIVED`), not the 2021 geometry.
- Pinned importer `hornlab-waveguide-mesher` 0.2.4 @ `55da4f46`:
  - parses `OSSE{}` incl. `s1/s2`, expressions in `a/n/s`, Morph, `Slot.Length`, `Scale`;
  - **refuses** `Throat.Ext.Ctrl`, `Mesh.Roundover`, `Mesh.RearShape 3`, `trunc`, `arcterm`,
    `Horn.Part`, `Scale.Z`, `Profile`, `Plan`, `Dim`, `BEE`, `Source.Array`, `NAC`;
  - **cannot evaluate `sf(...)`** in a parameter expression (`unknown function 'sf'`);
  - therefore ATH CORE (2026) is *not representable*: `sf` wall-angle law + roundover 42 mm +
    rear shape 3. Preserve Ath as authoritative; never approximate silently.
- Tritonia (legacy parameters) *is* representable: importer resolves `r0=18, a0=4.2, L=135,
  a=48.5-7cos(2p)^5-16sin(p)^12, n=3.7, q=0.995, s=0.7+0.2cos²p`, Morph 1/0/3/18.

## Artifacts

- Raw sources (gitignored): `reference/ath_benchmark_2026-11-30/` — `manifest.json`, saved HTML,
  extracted verbatim scripts (`*/scripts/*.ath`), derived scripts (`*/derived/*.ath`),
  `*/ath_runs/<case>/` (Ath run + `surface.npz` + `surface.json`).
- Tools (new, this lane): `tools/ath_benchmark/`
  - `extract_core_scripts.py`, `extract_post_scripts.py` — verbatim block extraction + hashes
  - `mesher_probe.py`, `inspect_config.py` — importer support probe (read-only)
  - `export_surface.py` — Ath `.geo` → gmsh MSH → `surface.npz` (mm, mirrored, tagged)
- Docs (this directory): source manifest, Ath geometry readout, parity, atlas, cohort, J,
  P1/P2 request.
- Evidence namespace when GPU runs are approved: `docs/evidence/ath_reference_benchmark_YYYY-MM-DD/`.

### `surface.npz` schema (mm)

`xyz_mm (n,3) float64`, `tri (m,3) int64`, `phys (m,) int64`, `tag_ids`, `tag_names`.
Companion `surface.json`: source geo sha256, quadrants, bbox, radius min/max, per-tag triangle
count and area. Ath CORE free-standing default: 8592 vertices / 16380 triangles, bbox
`[-318.10,-219.04,-10.41] .. [318.10,219.04,352.63]` mm; tag 1 `SD1G0` = wall (911 292 mm²),
tag 2 `SD1D1001` = source cap (1947 mm² ≈ π·25²).

## Status

- WP0: CORE free-standing + enclosure scripts acquired byte-exact from the author page (CC BY 4.0).
  Tritonia #12,088 acquired from diyAudio (CC BY-NC-SA 4.0). Other diyAudio pages hit the
  bot-guard when opened in rapid succession — treated as blocked, retried paced, never bypassed.
  Sheeple/TwinRay CAD archives saved and listed, not extracted into the tree.
- WP1: Ath 2026 runs CORE free-standing (device envelope 635.8 × 437.7 mm, realised length
  352.63 mm = 260 mm after the author's `s1/s2` stretch; mouth-plane envelope ≈591 × 407 mm).
  Tritonia modern-syntax mapping runs and gives 422.0 × 364.0 mm — matching the 422 × 364 mm
  device dimension in the adjacent author post. **Parity**: our importer reproduces Ath's Tritonia
  surface to RMS ≤0.016 mm / max ≤0.058 mm at converged sampling. CORE is refused by the importer
  (roundover, rear shape 3, NAC, `sf`); the gap chain is recorded, not approximated.
- WP2: frozen 10-design cohort on one v11 brief with audited term breakdowns; stored J replayed
  exactly for two designs. P1/P2 requests written, nothing launched.
- Documents: `01_SOURCE_MANIFEST.md`, `02_ATH_GEOMETRY.md`, `03_PARITY.md`, `04_ATLAS.md`,
  `05_COHORT.md`, `06_J_COMPARISON.md`, `07_MECHANISM_MATRIX.md`, `08_P1_P2_REQUESTS.md`.

## 2026-12-01 replication pass

The exact-replication and cross-solver pass is in `11_EXACT_REPLICATION_AND_ACOUSTIC_BENCHMARK.md`.
Corrected tooling: `notes/WP0_TOOL_VALIDATION.md`. Reference bank (private, gitignored):
`reference/ath_benchmark_2026-11-30/replication_2026-12-01/` (`INVENTORY.json`, `README.md`).
Executed Ath 2025-08 runs for Tritonia-X/-S/-F/-M Rev2 and Asymmetric #488; measured wall parity;
mechanism attribution (`notes/MECHANISM_ATTRIBUTION.md`); ABEC M1/M2 cross-solver results
(`notes/ABEC_M1_M2_PLAN.md`); improvement blueprint (`notes/IMPROVEMENT_BLUEPRINT.md`).
