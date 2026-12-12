# 60-horn crossover archive screening: retained derived evidence
2026-12-11 | CPU-only exploratory screen, not an installed-system study or canonical W1 ranking.
Source checkout task/rev55-sci-2026-12-11, HEAD 1118023c; Explorer snapshot 20261211T140811Z-95790024b1. 70,057 observations, 27,067 preliminary eligible observations, 60 selected design hashes across 13 config-name groups (54 screen / 6 verify), not independent families. 720 modeled combinations (60 × 3 woofer models × 4 crossover choices). CSV stores the 900 Hz baseline and heuristic-lowest-cost tested case per horn/woofer (360 rows), not all 720 outcomes. Two pairs identical at output precision. No new BEM or physical measurements.

## Files and provenance
| File | Original local path | SHA-256 |
|---|---|---|
| [CSV](crossover_audit_60horns.csv) | scratch/crossover_audit_60horns_2026-12-11.csv | 5bc2b2846d908bb025233972a96c1a45526b30e9b63e1eb0d2221626a7dc6bd8 |
| [Interactive dashboard](crossover_audit_dashboard.html) | scratch/crossover_audit_dashboard_2026-12-11.html | 91f28db23887c6b177df5150632ca5e752eca502118c183cf61ca9c3ed3c329f |
| [Audit stdout / rows](crossover_audit_results.txt) | scratch/crossover_audit_2026-12-11.txt | 103b68b954113afe278394fa33213e73ef04fe950e56e4e8bf54bb1145b773c6 |

Copies verified byte-identical on HAL. Derived tabulation/report artifacts, not raw simulation fields; underlying response.npz files remain in runs/. Dashboard previously syntax checked, not visually tested. CSV includes run paths and design hashes; exact original executable was not persisted as a repository script in this pass. The original screen calculation is therefore not fully independently reproducible from this packet alone. Reimplement/replay through existing system kernels before relying on ranks; retain these outputs as historical evidence.

## Assumptions and interpretation
Spacing = (horn outer height + nominal frame OD)/2 + 10 mm (261/315/390 mm frames); Sd 320/522/850 cm², 12-inch beam calibrated with existing TWELVE_INCH_FACTOR, 10/15 ideal piston proxies. Horn pressure normalized to on-axis, complex interpolation in log frequency; LR4 ideal acoustic summation over one octave centered on 800/900/1000/1100 Hz, worst of both orientation signs. RMS H mismatch across ±10–40°, V across ±10–25°; worst combined V level inside ±10° and ±25°; raw normalized Re z, no absolute SPL. Actual source basis, cabinet, phase reference, physical setback, cone breakup, distortion, clearance and driver-specific crossover safety not verified. Dimensions are stored solve-domain descriptors, not guaranteed outside-shell dimensions. No censor/endpoint support proof equivalent to canonical W1; use canonical measurement before product ranking.

| 900 Hz summary | 10 in | 12 in | 15 in |
|---|---:|---:|---:|
| Both plane mismatch ≤3 dB | 42 | 60 | 59 |
| Worst ±10° ≥−3 dB | 60 | 60 | 57 |
| Worst ±25° ≥−10 dB | 6 | 2 | 0 |
| All provisional checks | 4 | 1 | 0 |
| Median H/V mismatch dB | 2.5 / 0.8 | 1.0 / 0.3 | 1.2 / 0.2 |
| Median worst ±25° dB | −14.2 | −15.8 | −22.0 |

All provisional checks: mismatch each ≤3 dB, near ≥−3 dB, wide ≥−10 dB, Re z ≥0.7, as rounded in original screen. These are not product acceptance criteria. 20 meet exploratory home mean angles / ≤4° RMS / width ≤500 mm; none pass all provisional system checks at 900 or lowest-cost candidate. Four Klangfilm variants are the promising compact outliers, not certified designs. Best cost is not synonymous with best admissible case; do not interpret absent sweep rows as absent failures. For installed comparison, see [22 cases](../home_next_2026-12-09/SNAPSHOT.md), [system block plan](../sys_block_2026-12-11/PLAN.md), and [KH-038](../../knowledge/claims/KH-038_crossover_raw_vs_masked_and_same_case_null.md).

Read [design rationale](../../research/home_system_synthesis_2026-12-11/README.md) and [full crossover dossier](../../research/home_system_synthesis_2026-12-11/HornFab_Crossover_System_Optimization_Opus_Handoff_2026-12-11.md) for selected candidates, source references and study proposal. Authorization: none.
