# Optimizer and applied-math audit, 2026-12-08

For a reviewer who wants to check the math. Every row says how to re-run it. `<bayes>` is the Bayesian
environment's Python (`hornlab-search doctor` prints it).

| Question | Answer | Check it |
|---|---|---|
| Is the GP's uncertainty honest? | Yes at the median: over 14 real searches, 95% of the next 20 solves fell inside its 95% range (z rms 1.02), rank correlation 0.81 | `<bayes> tools/analysis/gp_calibration.py --runs 14 --out <file>` |
| Where does it fail? | Two nearly converged, low-dimensional searches: z rms 4.9 and 22. The model assumes noise of 1e-6 of the variance | `gp_calibration.json` |
| Do CMA-ES and TuRBO work? | On two 8-D functions with known minima, 80 evaluations: TuRBO best in 6 of 6, then CMA-ES, then Sobol | `<bayes> -m pytest tests/test_two_way_library.py` (small version) |
| Do they beat random search on real horns? | **Running overnight.** 4 matched replicates on 2 horn problems | `tools/analysis/optimizer_benchmark.py report` |
| Does the fast score rank horns correctly? | **Running overnight** (`verify`), with numerical noise (`noise`) | same |
| Does the BEM solver match physics? | Pulsating-sphere and cross-solver checks exist; not re-run in this audit | `hornlab-search selftest` |
| Does our GPU path agree with Boundary Lab on horn + cabinet? | Yes. Throat level within 0.25 dB at 6 of 7 frequencies. Our cone, port and throat fields combine to match its field within 0.5% at all 7 | `tools/system/two_way_library.py compare-bl` |

## Findings

1. **The earlier "TuRBO beats CMA in 6 of 6" was not a fair test.** In the matched night of 2026-11-15 all three CMA
   arms started at a converged design and returned it unchanged (J 3.23278), while TuRBO was given 185 earlier solves.
2. **Frequency-grid error dominates J.** Screen against verify differs by 0.13-0.49 J depending on the objective version;
   mesh refinement moves J by at most 0.025 ([B1](../b1_mesh_2026-11-18/README.md)). Do not rank on smaller gaps.
3. **The GP noise floor should come from tonight's measurement.** The scalar policy is a locked protocol, so it was not changed.
4. **Restarts are not global.** IPOP/BIPOP restart from the same start point; only the population or step size changes.
5. **`surrogate: lq` learns from penalties.** A refused shape enters the quadratic model as J = 1000. No stored example
   uses the option. Fix it before anyone does.
6. **`beamwidth_deg` edge case.** Two -6 dB crossings on the same side of the axis (asymmetric pattern) return the gap
   between them, not the beam width. Symmetric horns cannot trigger it. The metric is a frozen contract, so it is recorded only.

Findings 4-6 come from reading the code; they have no dedicated test.
