# Directional throat expansion: archive study and 1-inch check, 2026-12-16

1. **Archive study** (owner research lane, 2,217 horns, 36 mm exit, to 8 kHz): [report](../../handoffs/THROAT_ARCHIVE_EMPIRICAL_LEARNING_2026-12-16.md). Slower top/bottom expansion goes with better loading and a wider horizontal at 8 kHz; slower sides load but narrow it. `study.py`, `postprocess.py`, `matched_pairs.csv`, `sensitivity.json` are copies; run them from `scratch/throat_archive_learning_2026-12-16/`, where the paths resolve.
2. **Check on 1-inch horns solved to 12.7 kHz** (acoustics lead): `expand_desc.py` reads the length to 1.5 x throat radius from saved meshes, `expand_fit.py` fits and pairs. Both are copies of `runs/analysis/` tools; their input table is local.

| Matched pairs, top/bottom slower | pairs | longer by | L | R 830 Hz | H at 12.7 kHz |
|---|---:|---:|---:|---:|---:|
| P50 (P1 body) | 88 | 7.2 mm | -.002 | -.002 | +1.4 |
| P60 (P1 body) | 129 | 5.8 mm | -.004 | +.005 | +0.4 |
| P3 search | 20 | 7.4 mm | -.040 | +.001 | -11.0 |
| wide search | 8 | 10.8 mm | -.038 | +.157 | -7.0 |

- The width gain has the same sign on the P1 body but is small at 12.7 kHz. Loading hardly changes there.
- The last two rows are **not a fair test**: those families can only slow the top by stretching the whole throat, which narrows the horizontal by itself.
- The sides behave as the archive says: slower sides load and narrow on the P1 body.
- Length to 1.5 x radius: P3 28 mm top, P1 33-38 mm, the archive's best four 42 mm after scaling to a 1-inch exit. So P3 opens fast at the top.

**Next:** six direct solves with only the top/bottom slowed or sped up (`delay21_*`), then searches with that knob. [delay_v.py](../reference_speaker_2026-12-14/scripts/delay_v.py), [load21d.py](../reference_speaker_2026-12-14/scripts/load21d.py) (`read` prints the results).
