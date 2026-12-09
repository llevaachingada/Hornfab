# DI knob effects with 4x larger steps (DI7b), written before any solve

2026-12-08. In [DI7a](../di7_first_pairs_2026-12-08/PREREGISTRATION.md) none of the 10 treatments moved its
primary metric past the 1 degree margin. DI limits its steps by how far the surface moves, so the question here is whether
the suggested knobs work at a useful size.

- **Arms:** the same 10 treatments with 4x the step, clipped to the knob's search bounds, and the same three controls.
- **Metrics, bands, margins:** unchanged from DI7a. A failed solve is reported, not replaced.
- **Reading:** if a knob passes here in the predicted direction, DI's step limit is too tight. If it does not, DI is
  suggesting a knob that does not control that metric.
- **Not claimed:** results for any other horn.
