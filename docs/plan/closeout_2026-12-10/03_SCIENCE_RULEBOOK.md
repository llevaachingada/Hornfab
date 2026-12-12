# 03 - Science rulebook (R-01..R-16)

Rules the executor applies without re-deriving them. Each rule cites its basis (`06_SOURCES.md`
IDs, repo claims `KH-xxx`, or repo evidence). If a rule and a dated owner amendment disagree, the
amendment wins. Labels: **[law]** physics, **[std]** standard/definition, **[heur]** empirical
heuristic with a scope, **[repo]** project decision or measured repo fact.

## Directivity and scoring

**R-01 One constant angle [repo, OWNER RULE].** Each plane holds one angle. "Within 5 degrees"
locates that angle (H 75-85, V 45-55); it is not a range to wander in. Measure wobble about the
horn's own mean angle, never about 80 or 50. Report each plane's angle **and** RMS wobble. H and V
count equally.

**R-02 Beamwidth definition [std].** Headline width = angle between the first -6 dB points on each
side of the on-axis reference at each frequency, linear-in-dB interpolation between stored angles
(W1 `first_connected_signed_side`) [E6, E19]. Outermost width and island count are diagnostics
only [E7]. With every number state: plane, definition id, frequency grid density, angular step,
smoothing, island flag, simulated vs measured, source model (ideal piston or driver-informed),
mounting (unbaffled shell, baffle, cabinet; KH-039).

**R-03 Ranking order [repo].** `(max(rms_H, rms_V), sqrt((rms_H^2 + rms_V^2)/2), artifact)`, then
angle miss. No tie-break by closeness to 80/50. J is a search fitness, not a ranking across
campaigns. Show the per-term J breakdown and CD metrics beside any J (owner reads directivity
plots; one term can dominate J).

**R-04 Bands and pattern-control limits [heur + repo].** H 900-8000 Hz, V 1600-8000 Hz. The Keele
relation f ~ 25 000 / (theta_deg x mouth_m) estimates the lowest frequency a CD horn mouth holds
`theta` [E20]; it is a scoped empirical heuristic (KH-001), useful as a *starting estimate* and a
sanity check, never a refusal rule or a feasibility gate. For 50 deg: 313 mm -> ~1.6 kHz, 390 mm
-> ~1.3 kHz.

**R-05 Identity hygiene [repo].** Never rank J across objective versions or briefs. Never pool
rows from runs whose `provenance.json`/`lib_shas.hornlab_search` show different generator
implementations. A score claim names its profile digest (W3) and brief content hash (path-free).

**R-06 Claim scope [repo + std].** BEM results are simulated, ideal-source unless stated, and
unbaffled for shell meshes (KH-039). No compliance wording for CTA-2034-B, IEC 60268-21, AES56 or
AES-5id (no normative text held) [E6, E8, E9]. DI from cuts is `cuts_estimate`, never balloon DI.

## Numerics

**R-07 Mesh density [repo + std].** Search at the repo's calibrated screen tier (V4 calibration:
EPW8 + rear 1.5 passed the frozen criteria against EPW12, `runs/dt_A4_calib_2026-11-30/README.md`).
A winner is re-solved at the verify tier before any claim. The ~6 elements per wavelength rule of
thumb for low-order BEM is a floor, not a guarantee; check convergence by refinement [E29, E30].

**R-08 Frequency support [repo + std].** Stored screen grids are about 3 points per octave, so
wobble between points is unseen. W1 refuses a band with fewer than 3 real bins or a raw gap over
0.5 octave. AES-5id presentation is far finer (1/12 octave or finer) [E6]; therefore screen RMS
is a screening statistic and verify RMS is the reported statistic.

**R-09 Mouth and edge [heur + law].** The mouth-to-baffle blend (`aperture_blend_mm`) and the
cabinet-edge rounding (`edge_mm`) are different mechanisms acting at different frequencies; never
reuse one for the other. Practitioner rule: mouth roll-back radius about lambda/4 at the lowest
controlled frequency [E25, experiential]. Diffraction from enclosure edges is part of the field
[E11]. Only a matched BEM A/B establishes a benefit.

## Selection and optimisation

**R-10 Promotion of a search winner [repo + E3].** A candidate is promoted only when all hold:
1. re-solved at the verify tier with the same source, mount and brief as its competitors;
2. W1 status `valid` in both planes; mean angle inside the windows; worst-plane RMS <= 3.0 deg
   (goal) or the gate the night README declares before launch;
3. it beats the next candidate by more than the frozen tie margin (D-19), else it is reported as a
   tie group;
4. its geometry meshes, its size is reported against the size5 soft policy, and its provenance
   sidecar shows a clean tree or names the dirty paths;
5. it is rendered (design card with H and V dispersion maps, `hornlab-render`) for the owner.
Selection on the screen grid and evaluation on the verify grid are separate steps; never report
the screen value as the result [E3].

**R-11 Optimiser hygiene [repo + E31, E32].** CMA-ES is the workhorse. Sigma0 and bounds are one
measured decision (AGENTS sigma0 rule; `tools/search_preflight.py`). A run that stops on a bound
pin has not converged; widen a bound only if the generator's legal range allows it. Extend a run by
60-100 valid evaluations per checkpoint only while the best worst-plane RMS improves by more than
the observed screen/verify uncertainty; otherwise restart in a different basin (IPOP-style larger
population) [E31]. TuRBO is a local-refinement candidate for the matched benchmark only [E32]; a
TuRBO job must pass a CPU dry-run that normalises its warm start and fits its GP once before it is
queued (D-17). No autonomous optimiser switching.

## Placement and system

**R-12 Hard predicates [repo].** F1 clearance, F2 keep-outs, F3 support, F4 excursion each return
PASS / VIOLATION / UNPROVEN with a witness. Missing data is UNPROVEN, never PASS. A missing phase is
not zero. Fixed-pose cases are controls, never optimised products.

**R-13 Spacing and lobing [law + heur].** Two in-phase sources spaced `d` (acoustic centres) give a
first vertical null at `asin(c / (2 d f))`. Report `d / lambda` at the crossover; <= 1 lambda is the
common practitioner limit [E22, E23]. Delay sign: `phi = arg(Q_h conj(Q_w))`; tau > 0 means the
horn leads and is delayed (`DspPoint.relative_delay_ms` applies to the horn). The acoustic centre is
frequency dependent [E33]; estimate tau across the crossover band, not at one sample.

**R-14 Exact clearance [std/alg].** Minimum distance between a triangle mesh and a convex solid
(box, prism) must consider every feature pair: solid vertex vs triangle face, solid edge vs
triangle (including an edge crossing the triangle interior = distance 0), triangle edge vs solid,
triangle vertex vs solid face. Cross-check zero distance against the 13-axis separating-axis
overlap test (3 box axes, triangle normal, 9 edge cross products) [E24]. Mandatory adversarial
tests: (1) box vertex piercing a triangle face, (2) box edge crossing a triangle interior with all
triangle vertices outside the box, (3) coplanar triangle and box face at distance 0 and at
`c_req - 1e-6`, (4) sliver triangle, (5) tiny box inside a large triangle's slab, (6) a sampled
reference: sampled distance >= exact distance - 1e-9 everywhere.

**R-15 Field conventions [repo].** Combine only channels with `time_convention ==
exp(+jomega_t)` and the same source basis. Native HornFab fields are `exp(-i omega t)`, unit
acceleration: conjugate once at import, and apply the acceleration-to-velocity factor to both
channels or neither. A missing convention is a refusal.

## Data

**R-16 Data safety [std].** A backup counts only after a tested restore with matching SHA-256
fixity [E15, E26]. Manifests list every file. No deletion, move or upload without an owner yes in
chat. The 3-2-1 rule is common practice, not a standard.
