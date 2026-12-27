# Handoff: design horns that stop narrowing at high frequency

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

2026-12-14 ET. For a reviewing/design agent. CPU review of existing solves. **Nothing here authorises GPU work, a queue, a new
scorer, a commit or a push.** Labels: [measured] = read from stored solves, [inferred] = reasoning to test.

## 1. Your job

1. Check the findings in section 3 against the raw solves.
2. Propose horn designs that hold **one** constant angle per plane up to **12.7 kHz** (owner gate, 2026-12-14; 16 kHz is
   reported only). Target: H 75-85 deg, V 45-55 deg. Wobble inside that window still counts against a design.
3. Return the deliverable in section 7. Do not launch solves.

Read first: `AGENTS.md`, `docs/knowledge/README.md`, `docs/knowledge/FAMILY_MAP.md`,
[acoustic adjudication](../evidence/acoustic_audit_senior_review_2026-12-14/ADJUDICATION.md) sections 8-10 and its
[handback](../evidence/acoustic_audit_senior_review_2026-12-14/HANDBACK_TO_PARENT.md).
Load skills: `hornlab-acoustic-grounding`, `hornlab-typology-research`, `hornlab-shape-check`, `hornlab-acoustic-integrity`.

**Avoid duplicate work.** The [installed-system plan](../plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md)
already assigns a CPU-only "Crowe-X 25.4 mm exit loading study". Find out who holds it and join up before starting idea A.

## 2. Results on one basis [measured]

![H and V width against frequency](../evidence/hf_narrowing_review_2026-12-14/widths.png)

Widths are first-connected -6 dB, in degrees. F is `home_w1_12k7_v1` (lower is better). Re z is throat resistance; the score
penalises values under 0.5 from 900 to 5600 Hz.

| Horn | H at 5 / 8 / 10 / 12.7 kHz | V at 5 / 8 / 10 / 12.7 kHz | F | Re z 900 / 1200 Hz |
|---|---|---|---:|---|
| `e914` finalist, 36 mm | 77 / 70 / 53 / 48 | 51 / 46 / 37 / 44 | 2.94 | 0.88 / 1.31 |
| Roll V2, 36 mm | 79 / 75 / 67 / 48 | 58 / 55 / 53 / 43 | 2.32 | 1.27 / 2.14 |
| Crowe-X `7432`, 36 mm | 72 / 73 / 70 / 63 | 54 / 57 / 54 / 59 | 1.30 | 0.36 / 0.62 |
| **Crowe-X body, 25.4 mm exit** | **74 / 75 / 76 / 75** | 55 / 59 / 59 / 56 | 1.33 | **0.16 / 0.30** |
| FAV-001, 36 mm | 69 / 69 / 66 / 63 | 58 / 57 / 53 / 59 | not covered | not solved here |
| Waist p65, 36 mm | 82 / 85 / 85 / 76 | 52 / 67 / 67 / 59 | 3.48 | 0.71 / 1.94 |

- All 21 designs of the Dec 13 audit fail the same way (H about 71 -> 48 deg from 8 to 12.7 kHz). They are near-copies of one
  shape, so count them as **one** failure, not 21.
- Of 8 more horns checked on Dec 14, only the two Crowe-X designs (`7432736f593c`, `9d499c9cbb71`) hold up.
- Every horn here that covers both bands still misses something: **no design yet holds both angles and loads properly.**
- Waist horns keep H wide, but V swings from 37 deg near 6.7 kHz to 67 at 8 kHz. Useful mechanism, not a winner.

## 3. What seems to cause the narrowing

**A. Throat size sets a ceiling [measured on one body].** Same Crowe-X knobs, only the exit changed: 36 mm falls to 63 deg at
12.7 kHz, 25.4 mm holds 75. Exit angle (2 / 7 / 14.5 deg) is minor, and wider was slightly worse.

**B. A straight tube after the throat makes it collapse early [measured geometry, inferred cause].** All have 36 mm exits except
the last row. H wall half-angle by distance from the throat:

| Horn | 5-10 mm | 10-20 mm | 20-30 mm | 30-120 mm | Width at HF |
|---|---:|---:|---:|---|---|
| `e914` | 2 | 6 | 25 | 31 -> 49, keeps flaring | collapses from 8 kHz |
| v04 (Dec 1) | 2 | 5 | 25 | 30 -> 49 | collapses from 8 kHz |
| Roll V2 | 2 | 5 | 9 | 17 -> 41 | collapses from 10 kHz |
| Track B neutral | 13 | 21 | 28 | 33 -> 56 | narrows from 8 kHz |
| FAV-001 | 11 | 21 | 28 | 28 -> 38, nearly straight | holds to about 11 kHz |
| Crowe-X | 16 | 24 | 30 | 31 -> 41, nearly straight | holds to about 11 kHz |
| Crowe-X, 25.4 mm | 20 | 27 | 32 | 35 -> 44 | holds to 12.7 kHz |

Reading: the best horns **open straight away and then keep an almost constant wall angle**. Track B neutral opens early but keeps
flaring, and it still narrows, so early opening alone is not enough. Owner's own Nov 20 note on FAV-001 says the same: "Flares
immediately at the throat". This is a pattern across seven shapes that differ in many ways, **not a controlled test**.

**C. The catch is loading [measured].** Horns with the slow throat (`e914`, Roll V2) load well. The ones that hold their angle
load weakly, and the 1-inch exit roughly halves Re z again. **The real design problem is getting both.**

**D. A side waist can widen H** (KH-024, KH-042): about 60-65 % width near 55 mm from the throat. Placed early, at 39 mm, it fails.
Its V swing is unsolved (KH-025, KH-029, KH-043).

## 4. Design ideas to develop

| # | Idea | Why | Main risk |
|---|---|---|---|
| A | 25.4 mm Crowe-X, retuned for loading (length, throat opening rate, mouth height) | Only shape proven flat in H to 12.7 kHz | Re z 0.16 at 900 Hz; may need a 1.0-1.2 kHz crossover; V must drop from 56 to about 50 |
| B | 36 mm Crowe-X with V retuned and H angle raised a little | Keeps the current driver class | H probably still falls past 11 kHz |
| C | Controlled test of finding B: one body, with a 0 / 5 / 10 / 20 mm straight section | Proves or kills the main hypothesis cheaply | Changes length too; hold length or report it |
| D | Controlled test of wall curvature: straight wall against progressive flare, same throat and mouth | Separates "opens early" from "stays straight" | Mouth termination can hide the effect |
| E | Two-stage throat: opens at once in H, slower in V | Area growth for loading, wall angle for H coverage | Cross-plane effects (KH-029) |
| F | Mild waist (75-85 %) on Crowe-X near 55 mm | Extra H width above 10 kHz on 36 mm | V swing near 6-9 kHz |

My order: **C and D first** (they decide where the search should look), **A alongside**, then B. Treat E and F as follow-ups.
Vanes or a phase plug are outside this list; they need their own typology research.

## 5. Traps

- **Ignore the first five exit runs** (`20261214T173425Z` to `T173746Z`). Four of them carry the 25.4 mm / 2 deg response under
  other names. Use `T174429Z`, `T174608Z`, `T174746Z`, `T174926Z`, `T175112Z`. Cause and fix:
  [cache audit](../evidence/acoustic_audit_senior_review_2026-12-14/CACHE_COLLISION_AUDIT.md). The fix is still uncommitted.
- The `e914` generator (`sculpted_rosse_dir_v2p`) refuses any exit but 36 mm / 2 deg. Crowe-X (`osse_rollback`) accepts others.
- Do not run `examples/typologies/home_hf12k7_2026-12-14/crowex_hf12k7_7432.yaml` as a 1-inch test: it uses 36 mm.
- All solves assume an ideal piston. Above about 11.6 kHz (36 mm) or 16.5 kHz (25.4 mm) the real driver matters. Earlier source
  tests moved 12.7-16 kHz widths by about +/-10 deg. An apparent gain from a wide entry angle with a flat source cap was false (KH-028).
- Never rank `home_w1_12k7_v1` against `home_w1_v1`, J or `L_spk`. It is new, uncommitted and not yet formally approved.
- Dec 1 runs mostly start at 4 kHz, so they say nothing about loading or the 900 Hz-4 kHz angle.

## 6. Where the data is

| What | Path |
|---|---|
| This comparison: script, numbers, wall profiles, 85 archived HF rows | `docs/evidence/hf_narrowing_review_2026-12-14/` |
| Dec 13 audit, 21 horns to 18 kHz | `.claude/worktrees/hf-research/research_runs/hf_speed_2026-12-11/laneA/A10/` |
| Dec 14 check, 8 horns to 18 kHz | `runs/analysis/senior_review_2026-12-14/hf/f1/` |
| Exit study configs | `examples/typologies/home_hf12k7_2026-12-14/exit_study/` |
| Dec 1 throat and waist program | `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/`, `docs/evidence/hf16k_*` |
| Claims | `docs/knowledge/claims/KH-018, 024, 025, 028, 029, 031, 042, 043` |

Some of this is untracked or git-ignored and exists only on this PC. Reproduce on CPU:

```powershell
$env:OMP_NUM_THREADS="1"; $env:PYTHONPATH="."
.venv\Scripts\python.exe docs\evidence\hf_narrowing_review_2026-12-14\compare.py
.venv\Scripts\python.exe docs\evidence\hf_narrowing_review_2026-12-14\wall_profiles.py
```

**Cheap solves later:** on four test horns, a mesh at 4 elements per wavelength changed beamwidth by 0.45 deg at most from 8 to
12.7 kHz. Expect about 15-20 s per horn to 12.7 kHz [inferred]. Confirm any leader at 6. The 20-horn ranking test has not been run.

## 7. Return this

1. Each finding in section 3: agree, disagree or unproven, with the evidence.
2. Six to twelve concrete designs: exact family and knobs, exit size, the one thing each tests, expected H/V and Re z, and what
   result would prove it wrong. Include unchanged 36 mm and 25.4 mm Crowe-X controls.
3. Proof that each one meshes (CPU only), with size, realised wall profile and vertical spacing impact.
4. A GPU cost and stop rule for owner approval. Suggested stop: no design reaches Re z 0.35 at 1.2 kHz while holding H within 3 deg RMS.
5. Two questions for the owner, with your recommendation: **1-inch or 1.4-inch driver**, and **may the crossover move up from 900 Hz?**
