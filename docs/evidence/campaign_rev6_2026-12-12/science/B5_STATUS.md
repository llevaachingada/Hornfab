# B5 - split-plane parity (WO-B2) and alternate-angle replay (A.6)

Lane B, 2026-12-12. CPU only; no solve launched. Files:
`science/SPLIT_PLANE_PARITY.md` / `.json`, `science/ALT_PROFILE_REPLAY.md` / `.json`.

## WO-B2 - split-plane neutral parity, Crowe-X parent recipe

Tool: `tools/analysis/rev6_split_plane_parity.py`. The archived absent-key config
(`xx_r55_sV_absent_check.yaml`) still carries a `g_s_v` *bound*; `DesignSpace` would fill the
missing seed knob with the bound midpoint. The tool strips that bound so "absent" is really absent.
The neutral arm sets `g_s_v = g_s`; a second independent load+generate+mesh call tests determinism.

| quantity | absent | neutral (g_s_v = g_s) | neutral, 2nd call |
|---|---|---|---|
| g_s_v in knobs | no | yes, equals g_s | yes |
| mouth W x H | 484.7990 x 330.1968 mm | same | same |
| x span | 207.7731 mm | same | same |
| inner arrays sha (16) | `df4c96eed5057641` | `32d3a1782dad58ae` | `32d3a1782dad58ae` |
| inner arrays vs absent | - | differ: max |d| 3.7e-13 mm, 13 ULP, 501/1025 samples | - |
| mesh sha256 | `e17b56289aa8237e...` | `465c50d40994ebe3...` | `465c50d40994ebe3...` (identical) |
| triangles / z extent | 5768 / 210.765 mm | 5800 / 210.773 mm | 5800 / 210.773 mm |

**Classification: A.4 outcome (ii)** by the letter - the arrays are not bit-identical, so the split
path is a separate geometry/discretisation identity and no equality fast path belongs in
`grid.py`. The magnitude is 13 ULP (3.7e-13 mm) on the inner surface, with an identical mouth and
span: algebraically the split law is a no-op when `s_v = s`, but floating-point reassociation
(s cos^2 + s sin^2 instead of s) perturbs the mesh by 32 triangles / 0.008 mm. The mesher is
deterministic (same neutral twice -> byte-identical `mesh.msh`), so outcome (i) is excluded.

Consequence: the archived 0.324 vs 0.396 load gap cannot be called a cohort artefact (that would
need outcome iii) and cannot be blamed on a physically different law either. Any split-path design
is compared only within the split path, control carried - exactly the Rev 5.5 practice. No GPU
solve is required under outcome (ii); a matched re-solve would be a new predeclaration.

## A.6 - alternate-angle replay of compact responses (report-only)

Tool: `tools/analysis/rev6_alt_profile_replay.py`. Pool: 839 compact occurrences (outer width
<= 355.6 mm) from the Explorer DB with raw cuts, tiers 822 screen + 17 verify, briefs matching the
compact / 80x50 campaign family plus every compact verify row. P0 is official; P1-P5 change no
stored result.

| profile | W1 valid | in-window | worst RMS median / p90 | <=285 | 285-325 | 325-355.6 |
|---|---:|---:|---|---:|---:|---:|
| P0 80x50 | 787 | 13 | 9.53 / 20.05 | 1/228 | 2/185 | 10/426 |
| P1 80x60 matched band | 787 | 43 | 13.94 / 33.06 | 16/228 | 9/185 | 18/426 |
| P2 80x60 onset | 825 | 30 | 16.24 / 30.65 | 11/228 | 4/185 | 15/426 |
| P3 90x60 | 825 | 9 | 7.46 / 24.74 | 2/228 | 2/185 | 5/426 |
| P4 90x70 | 838 | 15 | 20.10 / 22.36 | 1/228 | 3/185 | 11/426 |
| P5 100x70 | 838 | 2 | 9.30 / 9.42 | 0/228 | 2/185 | 0/426 |

Contrasts: P1 vs P0 (same 900/1600 Hz onsets, V window 45-55 -> 55-65) admits 43 instead of 13
in-window designs - the pure angle effect is large in this census. P2 vs P1 (later onsets at the
fixed 55-65 target) drops 43 -> 30 - the onset effect is also real. P3-P5 find almost nothing
in-window in this compact census at their stricter angles.

Reading for OD-2: the compact census contains **no meaningful 100x70 cohort** (2 in-window at
P5, none at <=285 mm) and only a thin 90x60 cohort (9 at P3). The 80x60 target has the largest
support (43 at P1) but its worst-plane RMS median is 13.9 deg - these are old wandering designs,
not promotion candidates. No causal claim is made across bands; the profiles are different
measurements of the same arrays. Censor counts are in the JSON (H/V censored: P0 and P1 50/5,
P2 and P3 13/1, P4 0/1, P5 0/1; no missing planes).

## Status

| item | status |
|---|---|
| WO-B2 array/mesh comparison | done (CPU), outcome (ii) |
| WO-B2 GPU matched solve | not required (outcome ii) |
| A.6 replay | done (CPU, 839 responses x 6 profiles) |
| A.6 target change | none - report-only |
