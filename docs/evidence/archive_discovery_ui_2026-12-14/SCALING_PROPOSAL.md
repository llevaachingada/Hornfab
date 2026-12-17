# Archive scaling: measured proposal, not an implementation (2026-12-14)

The shipping slice keeps the hard cap at **24 observations**. This note is the measured case for a
later 64-observation decision; nothing in the library or UI was raised.

## Measured cost of `portfolio.archive_discovery` (current bytes)

Two calls per cohort, same checkout, thread caps 1, `HORNLAB_GPU_LOCK=refuse`, committed spec
`examples/systems/two_way_80x50_700_research.yaml`, freestanding profile, `limit=8`, `batch_size=3`.

| n | wall (s) | groups | pairs | front rows |
|---|---|---|---|---|
| 8 | 15.6, 14.3 | 22 | 2,772 | 615 |
| 12 | 15.6, 15.6 | 22 | 4,284 | 771 |
| 24 | 20.9, 21.0 | 26 | 8,820 | 1,115 |

Two facts follow from the shape:

- The **200-run inventory scan is the fixed cost** (~13 s). It is paid once per call and dominates
  the small cohorts; the marginal preview cost is about **0.37 s per observation** here.
- The archive content grows with `n` (26 groups / 8,820 pairs at 24 versus 22 / 2,772 at 8), so a
  larger cohort buys coverage, not depth per group.

## Projection to 64 (extrapolated, labelled)

| quantity | value | basis |
|---|---|---|
| wall | ~36 s | 13 s fixed + 0.37 s x 56 (measured marginal, linear) |
| working set | ~0.8 GiB | 309 MiB at 24 in the pilot's recorded peak, linear in observations |

Both stay inside the function's 120 s GUI budget and the pilot's 4 GiB envelope.

## What a 64-observation decision would change

1. `preview_archive`'s `1..24` guard becomes `1..64`; a test pins the refusal at 65. The checkpoint
   key already contains the explicit observation list, so no identity semantics change.
2. One 64-observation receipt (explicit list, pinned digests) with wall/peak working set measured,
   not extrapolated.
3. The GUI keeps its **8 / 12 / 24 presets**; 64 is CLI-only until the measured receipt exists.
   The 120 s budget and the single-flight lock stay.

## Stop conditions

- 64 exceeds 60 s or 1.5 GiB on the measured receipt: keep 24 and report the actual bound.
- Any change to group counts that cannot be explained by the added observations: stop, the cohort
  selection or the evaluator moved and the receipt is not comparable.

## Why not now

The current 24-observation slice is accepted on its own evidence; widening it before a consumer
needs 64 would add runtime and reviewer surface without changing any shipping claim. The first real
consumer should arrive with its own question (for example a full-archive coverage census), and that
question sets the size.
