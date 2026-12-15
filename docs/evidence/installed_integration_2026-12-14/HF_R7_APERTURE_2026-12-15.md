# R7, the one-inch aperture, and HF16K integrity (2026-12-15)

## 1. R7 native HF results (verified from the tool outputs)

The three planned designs completed bands A+B with `hf_report_status=hf_ok`; all A/B seams pass
(δH/δV well inside the seam rule; peak VRAM ≤ 1.13 GB). The 16 kHz widths are:

| design | H 16 kHz | V 16 kHz | A DOF | B DOF | A+B solve |
|---|---:|---:|---:|---:|---:|
| `f9e06f122c15` | 42.6° | 41.8° | 5,563 | 10,815 | 35.5 s |
| `c9c87b86c8b7` | 42.6° | 41.6° | 5,846 | 11,516 | 38.6 s |
| `b8675f98dee6` | 43.0° | 41.8° | 5,382 | 10,495 | 32.0 s |

Source/exit/mesh identity: each `RESULT.jsonl` records the source run, design hash, config path,
EPW 6, band mesh paths, response paths and DOF; the legacy response is loaded read-only; the design
hash is the identity. These are native 36 mm / 2° horn-only HF results, not installed scores and not
a product claim. Evidence: `runs/analysis/reference_speaker_2026-12-14/hf_portfolio/`.

## 2. The 2e92 one-inch aperture result

`runs/analysis/reference_speaker_2026-12-14/hf16k_aperture_bandB/2e92fec2ee09` is `hf_ok` band B:
12,457 DOF, 24,477 triangles, 34.1 s, `throat_radius_mm = 12.7`; source run
`20261214T175112Z-screen-310ddd`; legacy response 28 points to 12.7 kHz. The `hf_report` is
`hf_not_evaluated` **only** because a band-B-only run does not bracket the 8 kHz lower edge; the raw
band B response is present. Claude's H 74.9 / V 56.3 at 12.7 kHz and H 69.3 / V 55.8 at 16 kHz are
the result to use, not a report-status pass. This is the first stored 25.4 mm / 2° architecture and
the new HF priority.

**Smallest supported installed comparison (requested from Claude).** Engineering proposes the
2e92 Crowe-X body on the `10in_28L` compact box (10PR320, 29.74 L, 10.5 mm land), full 51-freq
`g51_a7aba877`, `speaker_v1`, exact 25.4 mm / 2° source; Claude to confirm the exact smallest
box/driver/crossover and whether the 10in_28L or the historical 10in is the correct matched
control. No product or HF-pass claim.

## 3. c9c87 and the running 12C

The 12C f9e06 is running from rev6i v3 (first eval speaker 3.073538 / L_spk 2.602151, 12in box); it
is not interrupted. Its 16 kHz H42.6 / V41.8 is effectively identical to c9c87's H42.6 / V41.6, so
c9c87 has no HF advantage; it is a conditional filler after the 10C. The 253d v2 best (2.937924,
L_spk 2.465443, H84.17/2.85 V54.49/2.81) is not pooled with v3; a 253d v3 continuation is a proposal.

## 4. HF16K calibration integrity

The 9-design job wrote **5 `hf_ok`**, **3 band-B `hf_band_refused_dof`** (`7f8f6b53cf36`,
`633fd6ee2f61`, `1a98dfdd578f`) and **1 `hf_band_refused_mesh`** (`560560538705`). These are typed
tool/limit outcomes, not acoustic failures:

- **560560**: `grid rows: unknown key(s) ['driver','implementation_sha256','schema']` — the run's
  `config.yaml` is a grid route carrying a record-body row; the current grid validator rejects the
  record-only keys. The legitimate alternative is a **per-design record/config route** built from
  the design's own `params.grid.rows` (no numerical change), then bands A+B; price ~1–2 min plus the
  config fix. Not an acoustic verdict.
- **7f8f6b / 633fd6 / 1a98df**: band B exceeds the effective mesh cap at the same EPW 6
  (83,584 / 61,037 triangles vs 54,118; 23,803 vs 23,000 DOF). The legitimate alternative is a
  **larger mesh at the same EPW 6** (raise the DOF/triangle cap or explicitly allow the large mesh);
  the resolution is unchanged. Price from the measured A/B seconds/DOF: ~1.2–1.6× the normal band B,
  roughly 2–4 min per design, ~10 min for the three, subject to the owner's HF allocation. Do not
  lower EPW and call it a result.
- The first accepted tranche is 5/9 full A+B + 1 band-B-only aperture; per-design acceptance counts
  will be reported in every queue summary. The 30–40 design archive enrichment remains a proposal.

## 5. R6/R4 and the queue

- R6 final: 29.74 L (labelled), 10.5 mm land, round-equivalent port; full-model dd78 case built
  (`0665e6a8…10d2`, mesh `f666ab92…8f4`); solve in the live chain.
- R4 half-span route implemented (43 tests); the D = 0 neutral oracle needs Claude's explicit
  parent quarter arrays and the D=80 E1 construction; parity solve priced, not launched.
- Live: 12C f9e06 → R1 `_r1b` → R6 → 10C f9e06 28L → c9c87 (conditional). Actual coverage after
  the running segment ≈6.3 h, total ≈8.8 h; not 24 h. The one-inch installed comparison, the 253d
  v3 and the HF archive enrichment are proposed/blocked, not counted.
