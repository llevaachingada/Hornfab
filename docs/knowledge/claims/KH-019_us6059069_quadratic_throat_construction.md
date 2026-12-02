---
id: KH-019
short_title: US6059069 Peavey/Hughes defines quadratic-throat construction; no measured HF beamwidth claim
status: supported_with_scope
kind: heuristic
statement: >
  US6059069 (*Loudspeaker waveguide design*, Peavey / C. E. Hughes II, prio 1999-03-05, granted 
  2000-05-09) defines a Quadratic Throat construction as: per principal plane (H and V), a straight 
  wall at the coverage half-angle, joined to the throat entrance by a circular arc of radius r_H / r_V 
  that is perpendicular to the throat plane (zero flare at the throat) and tangent to the straight wall. 
  Both planes share one geometric apex in the throat-entrance plane. Corners transition through elliptical 
  portions. The patent gives **no diagonal interpolation law**, no aspect-progression model, and 
  **no measured HF beamwidth widening**. It addresses smoothness and astigmatism, not 16 kHz directivity gain.
scope:
  families: []
  sources: [SRC-HUGHES-US6059069A]
  mounting: [free_standing]
  band_hz: [1000, 10000]
  units: "geometric construction (arc radius, common apex); 1/3-octave beamwidth (degrees)"
  contexts:
    - "patent-disclosed construction geometry for a waveguide throat"
    - "smoothness heuristic for horn design"
    - "comparison to conical throats"
  conditions:
    - "per-plane circular arc definition from patent claim 1 and eq. 3"
    - "measured 0.875-inch and larger throat examples; confounded by entry size changes"
    - "no measured directivity data showing HF beamwidth advantage over conical"
    - "no controlled comparison to baseline or to alternative continuous-entry constructions"
does_not_apply_when:
  contexts:
    - assuming QT offers a measured 16 kHz directivity gain over conical or smooth-entry horns
    - treating "Quadratic Throat" as a synonym for "smooth continuous-arc entry"
    - applying the arc+common-apex rule to non-circular or non-round exits
    - implementing the patent's construction without verifying that arc radius and common-apex geometry are reproduced
evidence:
  - relation: supports
    ref: SRC-HUGHES-US6059069A
    locator: "claim 1; eq. 3; construction description"
    note: "Patent text verifies per-plane circular arc, perpendicular flare at throat, common apex in throat plane, elliptical corners"
  - relation: contradicts
    ref: docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md
    locator: "sec. 3; sec. 2b row 1"
    note: "Patent does NOT tie top-end frequency limit to phase-plug coupling; claims address smoothness only. Correction: incorrect transfer in rx_freestanding_2026-11-28/19_HANDOFF and v04_hthroat_2026-12-01 README ~L65"
  - relation: qualifies
    ref: docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md
    locator: "sec. 3; example examples (0.875 in., large throat)"
    note: "Measured H and V beamwidth reported in patent figures; no isolation of arc-geometry effect from overall horn design; confounded by entry size and mouth area"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors: []
supersedes: []
---

# KH-019: Quadratic-Throat construction (Peavey/Hughes US6059069) is a smoothness heuristic, not a measured HF-directivity gain

**CORRECTION NOTE:** A prior version of this codebase incorrectly attributed US6059069 to JBL and 
stated that it ties the top-end frequency limit to phase-plug coupling. **This is wrong.** The patent 
is *Peavey / C. E. Hughes II, Loudspeaker waveguide design* (US Pat. 6,059,069 B1). It does not mention 
phase plugs or frequency limits. The error appears in:
- `rx_freestanding_2026-11-28/19_HANDOFF...md` sec. 5, row "12–16 kHz"
- `docs/evidence/v04_hthroat_2026-12-01/README.md` (~L65)

Both should be corrected to cite Makarski/Behler for the driver-transition-frequency limit (KH-017) 
and to remove the false JBL/phase-plug attribution.

## What US6059069 actually specifies

**Construction (Claim 1; verified patent text):**

1. **Per principal plane (H and V):** a straight wall at the coverage half-angle θ_H / θ_V.
2. **Arc entry:** a circular arc of radius r_H / r_V, perpendicular to the throat entrance (zero 
   flare at the throat plane) and tangent to the straight wall.
3. **Common geometric apex:** both planes (H and V) share a single apex point in the throat-entrance plane.
4. **Corners:** elliptical transition portions (Claim 11: "truncated elliptical cross section").

**What it does NOT specify:**
- No diagonal interpolation law or aspect-progression model
- No measured HF-beamwidth data
- No top-end frequency limit or phase-plug coupling
- No claim of beamwidth advantage over conical or other continuous-entry throats

**Measured examples (from patent):**
- 0.875-inch throat: H beamwidth "about the same" as a reference design; V beamwidth "closer to 
  target"; 2nd/3rd harmonic distortion lower
- Large throat: more output and narrower H above 5 kHz; **confounded by a smaller 1.6-inch entry** 
  (the patent itself notes the confound)

## Consequence for HornFab: naming and re-use

A HornFab variant may **only** be called a "Quadratic Throat" if:
- The per-plane circular arc (not spline, not piecewise linear) is reproduced exactly
- The arc is perpendicular to the throat plane (zero flare at the throat)
- The arc is tangent to the wall at the join station
- Both planes share a common geometric apex in the throat-entrance plane

If any of these are modified or omitted (e.g., different apex per plane, diagonal interpolation law, 
offset flare transition), **use the neutral name `qt_style_entry`** to avoid false attribution to 
the patent or false claims of equivalence.

## Why this matters

- Calling a modified continuous-entry construction "Quadratic Throat" implies it reproduces the 
  patent's geometry and therefore its smoothness properties.
- The patent makes no claim about HF beamwidth, so marketing or design language attributing a 
  16 kHz directivity gain to "Quadratic Throat" is unfounded.
- The smoothness benefit is real (lower harmonic distortion, more consistent coverage), but it is 
  not a "mode-launching" mechanism or a frequency-limit controller.

## Transfer rule (WP3)

A variant that improves smoothness or astigmatism by using per-plane arcs may be called a 
"qt_style_entry" and should be tested for its own smoothness/directivity trade-offs. Its results 
are not automatically comparable to the patent examples (which are confounded) or to unrelated 
conical designs.

## References

- Full patent: https://patents.google.com/patent/US6059069B1/en
- Peavey / C. E. Hughes II, *Loudspeaker waveguide design*, US 6,059,069 B1, prio 1999-03-05, 
  granted 2000-05-09
- Correction context: `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md` 
  sec. 2b (corrections table) and sec. 3
- Driver transition frequency (the actual HF limit): KH-017, citing Makarski/Behler
