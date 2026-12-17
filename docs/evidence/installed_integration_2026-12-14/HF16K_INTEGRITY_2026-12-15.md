# HF16K integrity: 560560 and the three band-B refusals (2026-12-15)

**Status: typed outcomes priced; no numerical limit lowered; no launch without the owner's HF
allocation.** The 9-design calibration wrote 5 `hf_ok`, 3 `hf_band_refused_dof` and 1
`hf_band_refused_mesh`. None is an acoustic result.

## 1. `560560538705` — grid-rows/config route, not a solver limit

`runs/20261116T145634Z-screen-e4c778/designs/560560538705/design.json` has
`params.grid.rows.type = "rosse_rect"` with `driver`, `implementation_sha256` and `schema` beside
the rect knobs. The run's `config.yaml` is a `grid` recipe; the current `FREEFORM.grid` rows
validator rejects those record-only keys:

```
GeometryInvalidError: FREEFORM.grid: grid rows: unknown key(s)
['driver','implementation_sha256','schema']
```

The legitimate route is a **per-design config/reviewed adapter** that preserves the rect rows and
their recorded metadata (or a `canonical_record_v2` route if the stored points are the authority),
then rerun bands A+B at the same EPW 6. That is a CPU/config change, not a mesh-resolution change.
Price: the config route plus one design's A+B, roughly 1–2 min, subject to a reviewed route and the
owner's allocation.

## 2. The three band-B `hf_band_refused_dof` designs

`7f8f6b53cf36`, `633fd6ee2f61`, `1a98dfdd578f` exceed the effective band-B cap at the same EPW 6:

| design | band-B triangles | effective cap |
|---|---:|---:|
| `7f8f6b53cf36` | 83,584 | 54,118 |
| `633fd6ee2f61` | 61,037 | 54,118 |
| `1a98dfdd578f` | 23,803 DOF / 46,671 tri | 23,000 DOF |

The legitimate alternative is a **same-EPW 6 larger mesh** (raise the DOF/triangle cap or explicitly
allow the large mesh), not a coarser EPW. Price from the measured A/B receipts (band B 24–91 s at
5–21 k DOF, and each design's own A/B seconds): approximately **1.2–1.6×** the normal band-B solve,
about **2–4 min per design**, ~**10 min for the three**. The resolution is unchanged; the owner's
HF allocation is the gate.

## 3. Acceptance accounting

The first calibration tranche is **5/9 full A+B**, **3/9 band-B DOF-refused** and **1/9
config-refused**, plus one separate band-B-only aperture (`2e92fec2ee09`, `hf_ok`). Every queue
summary will carry that per-design count; refusals stay "unknown", never "acoustic failure". The
30–40 design archive enrichment remains a proposal, not queued.
