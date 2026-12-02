# H mid-body wall-angle mechanism study (2026-12-01) - result: hypothesis NOT supported for the dip core

Family `sculpted_rosse_dir_v2p_midbody_v1` (C2 zero-net radial bulge in the H half; knobs signed peak H wall-angle change,
centre, span; recipe `apex_margin_mm` 10-40, default 20). Parents frozen: v04 / v07 + z22/e50/r17.5 throat waist. All arms:
rear 4.0, 1/12-oct grid 300-8000 Hz (58 pts; 16 in 1-2.5 kHz), scored with the 80x50 H-priority brief; each parent has a
neutral control on the same grid/mesh. Research before the A/B arms: `RESEARCH_NOTE.md` (Keele mouth flare; rolled-CD
precedent; sign negative). Owner: "try both" windows. Tests: `tests/test_v2p_midbody_family.py` (12). Sections:
`sections_midbody.png`. Numbers: `analyze_mb.py` -> `RESULTS.json`.

| arm | window | H 1.26 / 1.42 / 1.59 kHz (core) | H 1.78 / 2.0 / 2.25 kHz (flank) | H 4.0 kHz | H 6.3 / 8 kHz | V max dev | acceptance |
|---|---|---|---|---|---|---|---|
| v04 control C1 | - | 67 65 65 | 70 76 76 | 75 | 81 / 81 | - | - |
| M1 +4 | 60-120 | 67 65 65 | 68 73 75 | 77 | 82 / 81 | 1.1 | fail (core) |
| A1 -8 | 60-120 | 67 66 67 | 73 80 80 | 69 | 80 / 78 | 1.8 | fail (core, H 8k) |
| A2 -12 | 60-120 | 67 66 67 | 75 82 82 | 65 | 80 / 76 | 3.1 | fail (core, 4-8k, V) |
| B1 -8 | 80-130 | 68 66 67 | 73 78 77 | 77 | 79 / 79 | 4.1 | fail (core, 6.3k, V) |
| B2 -12 | 80-130 | 68 67 69 | 75 79 77 | 79 | 76 / 78 | 6.0 | fail (core, HF, V) |
| v07 control C2 | - | 68 66 67 | 72 76 76 | - | 80 / 80 | - | - |
| M5 -8 (A on v07) | 60-120 | 68 67 68 | 76 80 80 | - | 79 / 78 | 1.8 | fail (core) |
| M6 -8 (B on v07) | 80-130 | 68 67 69 | 76 78 76 | - | 78 / 79 | 4.1 | fail (core, V) |

Findings (both bodies agree):
1. The dip core (1.26-1.6 kHz, 65-68 deg) is insensitive to the H wall angle anywhere in z 60-130 mm, for either sign and
   up to 12 deg. The leading hypothesis is not supported for the core.
2. The same wall-angle change does control the upper flank (1.7-2.25 kHz, +5..+7 deg with the research sign) - so the mode
   has real authority, just not over the dip; the dip effectively narrows (upper edge fixed), it does not disappear.
3. Costs match the rolled-CD precedent: 3-4 kHz H drop (A2: 65 deg at 4 kHz) and V drift with the late window (4-6 deg).
4. No arm meets the experimental acceptance targets; none promoted; no 16 kHz verification needed.

Interpretation (hypothesis, for the next step): the core sits at ~1.6x Keele's pattern-control limit for a 371 mm mouth
(25 400 / (80 x 0.371) = 856 Hz) - mouth-size waistbanding. Remaining levers inside the research-B box: mouth width
(371 -> up to 400 mm; Keele predicts the waistband ~7 % lower), and the H termination itself (rollback position/radius),
which this study deliberately did not touch.

GPU: 9 screen solves (C1, M1, A1, A2, B1, B2, C2, M5, M6), ~1 min each, all exit 0. Note: C1/M1 were solved before the
`apex_margin_mm` field was added; the code edit changed the family digest, so those two recipes cannot be regenerated from
the current module (their stored responses remain valid; C1 geometry is bit-identical to the parent).
