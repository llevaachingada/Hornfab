# Deferred lanes (WP6 R0 boundary)

This lane implements **WP6 R0 retrospective reflection diagnostics only**, plus a bounded WP5
verification proposal. The lanes below are recorded so they are not mistaken for delivered work.
Nothing here is implemented, authorized or queued.

| Lane | Prerequisite | What is deferred |
|---|---|---|
| WP5 solves | Owner compute authorization, WP0–WP2 validated | Dense LF, mesh/backend convergence, exit geometry BEM, measurement pilot |
| WP6 R1 | Owner solve authorization, WP5 LF grid | 91-bin linear LF, resonance Q/delay |
| WP6 R2 | R1 pass, budget/mesh assessment | 471-bin broadband transient, impulse/ETC/CSD, return-time claims |
| WP7 | WP1 basis/medium, WP2 interface, WP3 complex coupling, calibrated system data | Installed horn, coherent crossover, ER/SPDI, CTA-2034-style metrics |
| WP8 | WP7 calibrated transfer | First-order room image paths, boundary feedback, GUI room tab |
| Optimization | Held-out physical discrimination, fixed-budget comparison, owner decision | New score/gate/CMA/BO constraints |

## Notes

- R0 is a plane-wave reference proxy over stored, sparse grids. It is not measured reflectance,
  not a port-mode verification and not an impulse/ETC/CSD result.
- The WP5 verification grids, counts and diagnostics live in `VERIFICATION_PROPOSAL.md` and are a
  proposal only.
- WP6 R1 and R2 are not started. No impulse, group delay, causal localization or "first bounce"
  claim exists in this lane.
