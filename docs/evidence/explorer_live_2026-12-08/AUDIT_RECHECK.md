# Independent re-check of the 2026-12-08 Explorer audit numbers

The handoff said results in files 08-13 "have not been independently checked". This note re-runs
the two scripts behind the owner-facing claims and records what reproduces, what is a different
definition, and what changed since the files were written.

Command (read-only; the scripts read the main checkout's `runs/`, `system_runs/` and the pinned
generation `20261208T232653Z-d7439f7996`; nothing is written there):

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornlab-search"
.venv\Scripts\python.exe docs/evidence/explorer_alignment_2026-12-08/10_height.py
.venv\Scripts\python.exe docs/evidence/explorer_alignment_2026-12-08/09_woofer.py
.venv\Scripts\python.exe docs/evidence/explorer_alignment_2026-12-08/08_steadiness.py
```

Raw output: `10_height_rerun.txt`, `09_woofer_rerun.txt`, `08_steadiness_rerun.txt` in this folder.

## Reproduces exactly

**Mouth height sets the vertical knee** (10_height, knee = frequency where V is 10 degrees wider than
the horn's own angle; designs with V 45-57, V wobble ≤ 4.5, H wobble ≤ 8):

| Mouth height | designs | knee 10/50/90 % |
|---|---:|---|
| 280-320 mm | 59 | 1438 / **1564** / 1674 Hz |
| 380-400 mm | 632 | 1068 / **1198** / 1367 Hz |
| 430-455 mm | 810 | 1001 / **1046** / 1244 Hz |

The handoff's 1564 / 1198 / 1046 are the medians of these bins. Reproduced.

**Vertical ripple is mostly spacing and phase** (10_height, installed fields, 12-inch cases, rms
residual about a log-f line over fc/2..2fc): real sum 2.52 dB in ±25°, coincident (phase dropped)
0.55 dB; 30/45° pair 2.77 vs 0.97 dB. The handoff's "2.5 dB real, 0.5 dB with phase dropped"
reproduces.

## Reproduces with a caveat

**Spacing null** (10_height analytic, 343 m/s). At 900 Hz the handoff's 37 / 32 / 29 degrees at
300 / 390 / 450 mm are the **"tight 12-inch"** layout (157.5 mm frame + 10 mm + mouth/2). The stored
12-inch case geometry (mouth/2 + 20 mm + 170 mm below the box top) gives 34 / 30 / 27 degrees at the
same mouths. Quote which layout the number belongs to; they differ by 2-3 degrees.

**Installed 12-inch cone** (09_woofer): the rerun has **11** cases, not 10 — all eleven favourites
have a solved 12-inch case now. At 900 Hz the cone is H 106° / V **122°** (handoff: 106 / 121), and at
1600 Hz H/V 74 / 74 (handoff: 73 / 74). The 1-degree differences are the added case or stored-bin
interpolation, not a method change.

**The box widens the horn's V by about 5 degrees at 900 Hz** is true only near 75 degrees. From the
same table: +4, +5, +7, +5, +4, **+16**, **+11**, +3, **+15**, +4, **+13** degrees for FAV-001..011.
A 5-degree rule of thumb understates the wide horns (FAV-006, 009, 011) by 8-11 degrees.

## Different definition - do not mix

`08_steadiness.py` prints its own "knee" (lowest bin from which V stays within 5 degrees of the
horn's own angle up to 2.6 kHz). That gives 1763 / 2269 / 2573 Hz quartiles, not 1564 / 1198 / 1046.
Both are legitimate; a document must say which rule it used. The handoff's numbers are 10_height's.

`08_steadiness.py` also reports 98 screen/verify pairs at 10 m: home-fit shift median -0.04, sd 1.04,
p90 |d| 1.85 **degrees**. The Explorer plan's "median +0.38, sd 0.54, 90 % ≤ 1.1" is a **J** shift on
a 10-design ledger sample. Degrees and J are not the same measure, so neither confirms the other, and
the 1.1 J tie margin still has no measured value (WP5, needs GPU solves; not done here).

## Not checked here

- Files 11-13 (the full-library score and its results). The full-library score needs the paused
  production scoring run; the live index now provides its own state table but not yet per-goal J.
- Any acoustic interpretation of the numbers. These are stored-snapshot descriptors with an ideal
  source; nothing here was measured on hardware.
