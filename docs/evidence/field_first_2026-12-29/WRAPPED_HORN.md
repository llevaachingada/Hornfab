# The wrapped speaker horn: two better versions

2026-12-29. Second horn of the ["send the wave back"](FINDINGS.md) method, started on the owner's word ("Start wrap051"). Simulation on CPU, checked against the archive and the GPU solver as listed below. The new horns themselves have not run on the GPU yet. No print, no measurement. Labels: **M** measured in our own solves, **I** inferred. Record: [ledger L29 on](LEDGER.md).

## Answer

1. **A, short horn: beats `wrap051` by December's own score, 1.80 against 2.03.** Same size, same place, steadier beam. Its loading stays as weak as before.
2. **B, long throat: the one I would build.** Throat resistance at 826 Hz 0.39 instead of 0.13 to 0.16. At the same diaphragm motion it plays 5.5 / 6.3 / 7.2 dB louder at 850 / 900 / 1,000 Hz, so for the same loudness the diaphragm travels about half as far at the crossover. It also has the best home score of all, 0.98 (`wrap051` 2.43), and the steadiest vertical. The driver moves 40 mm back above the box, the mouth stays where it was.
3. **December's score puts B behind,** 2.48. That score allows one shared EQ of at most +-6 dB for the whole speaker, so extra output around 1 kHz counts as an error ([ledger L33](LEDGER.md)). With the horn channel on its own EQ, as in any active speaker, B leads: 1.91 against 1.98 for A and 2.30 for the parent.

![Side view](figures/wrap_side.png)
![Beam and loading](figures/wrap_beam.png)
![Slices](figures/wrap_slices.png)

## Numbers (M)

| | `wrap051` (archive) | its parent | **A, short horn** | **B, long throat** |
|---|---:|---:|---:|---:|
| **Complete speaker, December score** | 2.03 | 2.21 | **1.80** | **2.48** |
| Complete speaker, horn channel on its own EQ | not known | 2.30 | **1.98** | **1.91** |
| Crossover loss at 833 / 882 / 980 Hz, December score | 1.44 / 1.62 / 2.07 | 1.43 / 1.63 / 2.01 | **1.40 / 1.56 / 1.92** | **2.06 / 2.29 / 2.88** |
| Beam penalty | 0.40 | 0.58 | **0.23** | **0.16** |
| Horn alone, home score | 2.43 | 2.42 | **1.60** | **0.98** |
| Side to side, 1.6 kHz up | 79 ± 2.0 | 80.3 ± 2.9 | **76.6 ± 0.8** | **76.2 ± 1.2** |
| Up and down, 1.6 kHz up | 56 ± 5.0 | 55.1 ± 6.3 | **54.6 ± 3.8** | **54.1 ± 3.2** |
| Side to side at 12.7 kHz | 77 | 78 | **78** | **70** |
| Worst of 13 directions around the axis | not known | ± 6.4 | **± 3.5** | **± 3.4** |
| **Throat resistance at 826 Hz** | 0.16 | 0.13 | **0.12** | **0.39** |
| Highest throat resistance | not known | 1.19 | **1.27** | **1.60** |
| Output at the same diaphragm motion, 850 / 900 / 1,000 Hz, dB against the parent | not known | +0.0 / +0.0 / -0.0 | **-0.2 / -0.2 / -0.2** | **+5.5 / +6.3 / +7.2** |
| Size, W x H x D, mm | 466 x 293 x 186 | 475 x 290 x 188 | **475 x 290 x 191** | **475 x 290 x 238** |
| Deepest dent, first 120 mm, mm | not known | 5.6 | **4.0** | **4.1** |

`wrap051` numbers are December's, from the GPU archive. The best wrapped horn alone in the archive is `wrap034`: home score 1.64, but larger, 502 x 318 x 207 mm.

**What is not better:**

- **B at 12.7 kHz** is 70 degrees wide, `wrap051` 77. The longer throat costs that.
- **Up and down below 2 kHz** both horns widen like every 290 mm high mouth: about 63 to 65 degrees at 1.76 kHz.
- **Waves.** The free steps leave gentle waves along the top and bottom line, up to 0.8 mm in B and 0.5 mm in A (parent 0.1). Removing them completely would cost the beam.
- **B has a loading hump** of 1.6 at 1.2 to 1.4 kHz.

A smoother B exists (`data/walls/wrap_b4_wall.npy`, horn alone solved): waves down to 0.5 mm, home score 1.03 instead of 0.98, V 48 instead of 53 at 12.7 kHz.

## Which horn this is

- `wrap051`, the horn in the best complete speaker, exists only on the owner's PC. This work starts from its **parent**, rebuilt exactly from `wrap_speakers.py`: X08 body, 25.4 mm exit, lower lip wrapped 60 % round the 10-inch woofer, top and bottom centreline pinched 15 %, 220 mm between horn axis and woofer.
- The two are near twins: 475 x 290 x 188 mm against 466 x 293 x 186, speaker score 2.22 against 2.03, home score 2.42 against 2.43.
- Rules inside every step: same mouth outline, 11.5 mm to the box, 31.5 mm in front of the cone, top and bottom edge ahead of the sides, corners not ahead, no trench, dents at most 4 mm except where the lip follows the woofer, H 75 to 85, V 45 to 55.

## What we learned

1. **Loading needs length, not a cleverer wall.** In the short body one step could gain at most 0.05 in throat resistance. A throat 40 mm longer tripled it.
2. **The longer throat closes the top octave** (side to side 78 to 52 degrees at 12.7 kHz), wherever the length is added. December saw the same with the 30 mm longer throat of N04.
3. **The free wall pays that back.** This is the new part: 126 wall movements, three steps, and the loading stays.
4. **One map covers the whole speaker.** It predicted the complete speaker, woofer and crossover refit included: 1.978 predicted, 1.967 solved; 1.927 and 1.915; 1.809 and 1.796. A bigger first step of 7 mm missed by 0.06 (1.818 and 1.879). This is the tool a one-surface speaker needs.
5. **The December ranking has a hidden cost on loading.** All 60 speakers were judged that way. Nothing was changed; the owner decides.

## Can we trust it? (M)

| Check | Result |
|---|---|
| Parent horn, this CPU model against the December GPU archive | H 80.3 +-2.9 against 80 +-3.0, V 55.1 +-6.3 against 55 +-6.3, throat resistance 0.13 against 0.13 |
| Parent as a complete speaker | score 2.205 against 2.22, losses 1.43 / 1.63 / 2.01 against 1.44 / 1.63 / 2.01 |
| CPU against GPU on one identical speaker mesh, 504 Hz to 4 kHz | horn within 0.15 dB, woofer within 0.55 dB, phase within 0.5 degrees ([numbers](data/gpu_vs_cpu_speaker.txt)) |
| Speaker score code, same input | equal to six decimals |
| Fine check on 45 frequencies, horn alone | A 1.57 (1.60 on the tuning points), B 0.95 (0.98 on the tuning points) |
| Finer mesh at 12.7 kHz, B | side to side 69.9 against 69.8, up and down 53.5 against 53.5 degrees |
| Project checks on both configs | dry run, size policy, sections and shape check pass, no warning |

## Try it on the GPU

Paste into a Claude session on the PC with the GPU:

```text
Fetch branch claude/eloquent-mendel-inyaoo. With no other GPU job running, from the repo root:
1. .venv\Scripts\hornlab-search.exe run --config docs\evidence\field_first_2026-12-29\configs\wr_long_throat_dense.yaml --mode screen
2. .venv\Scripts\python.exe -B docs\evidence\field_first_2026-12-29\scripts\wrap\pc_speaker.py wr_long_throat wr_short
Write home score, H, V, lowest throat resistance and both speaker scores J into docs\evidence\field_first_2026-12-29\LEDGER.md.
Also copy runs\wrap_speakers_2026-12-17\spec\wrap051.json into docs\evidence\field_first_2026-12-29\data\. Commit and push.
```

Expected from the CPU: J 2.48 for the long throat, 1.80 for the short horn. Pass: within 0.1 of both, and throat resistance above 0.35 for the long throat.

## Not proven

- A real driver at 850 to 900 Hz, box air, the port, a crossover on hardware, a print.
- The second score (horn channel flat) is a scratch script (`scripts/wrap/spk_eq.py`), not part of the project.
- One start each. The exact `wrap051` has not been touched.
