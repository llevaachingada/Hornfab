# Every assumption, and how to test it

2026-12-31. For an agent who has seen nothing else. If one of these is wrong, the last column says what falls. Start page: [README](README.md). Claims about MacDonald's method have their own tests in [06](06_VERIFY_AND_CONTINUE.md#what-is-claimed-and-how-to-test-it-without-my-code).

**How sure:** **Owner** said so. **Published** by others. **Solved** in our own simulation. **Calculated** from those. **Judgement** or **guess** is mine, so test those first.

## Test these five first

1. **A7**, the load without plates. It decides whether the plates stay.
2. **A3**, the nose. Everything after it assumes an even push.
3. **B1**, spacing from another horn's beam.
4. **A9**, 16 kHz. The makers stop at 12 to 13.
5. **B6**, the woofer model is wider than real 12-inch cones.

## The waveguide

| # | Assumption | How sure | Test | If wrong |
|---|---|---|---|---|
| A1 | Two parts, waveshaper and plates, joined at a slot | Published: patent, paper, photos | Compare [our drawing with theirs](figures/assembly_next_to_celestion.png) | The whole concept |
| A2 | Slot curved to 50 degrees, 95 mm tall, 9 mm wide | **Judgement.** The owner has seen it drawn, no yes on record | Ask. Solve a flat one of the same size | Waveshaper, plates and mouth change |
| A3 | The driver pushes the ring evenly | **Guess.** The nose is drawn by hand | Model driver exit to ring, 36 mm to 40 mm ring, up to 16 kHz. First ring mode is at 11.6 kHz | Top octave, first pass void |
| A4 | The two halves of the passage may be treated as closed at the top and bottom seam | **Guess.** Ripples cut into each other there, the drawing holds them 0.4 mm apart | Solve the full ring with a real seam | Evenness at the slot ends, can it be built |
| A5 | First pass: 3.5 dB and 1.8 mm uneven to 16 kHz | Solved, one code, 121 frequencies | Mesh it in another program | Step 2 starts lower |
| A6 | Plate ripples can come from a flat one-channel model | Calculated. For a 9 mm slot the smooth plate is already even: 0.1 dB at 16 kHz, rippled 0.3 | One channel in 3D with its real 4.6 to 7.6 mm gap | Ripples may be useless here, or needed after all |
| A7 | Without plates the driver is badly loaded near the crossover | **One rough run:** 0.10 at 800 Hz, at the slot, no fine mesh check. Published for a 150 degree cone | One-dimensional model first, then 3D with and without plates | "No plates" becomes the simple winner |
| A8 | 17 channels, gap 8 mm or less, 5.4 where rippled | Calculated: under half a wavelength at 16 kHz, plus the corner-cutting rule KH-065 | One channel at 16 kHz | More or thinner plates |
| A9 | Steady to 16 kHz is possible | **Judgement.** Nobody has shown it. Makers' simulation: 12 to 13 kHz | Steps 2 and 3 of the [workflow](07_TWO_WAY.md#workflow) | Aim for 13 kHz, still the published best |
| A10 | Losses in thin gaps can wait | Calculated, about 0.7 dB at 16 kHz over the 88 mm passage | Add wall losses to the last 3D run | A little less treble, no change of shape |
| A11 | Rigid walls, no distortion | **Judgement** | Print and measure, 1.5 mm walls or more | Ringing, level limits |
| A12 | Goals of 2 dB, 1 mm, 0.75 load, 700 mm² | **Judgement** | See what each costs in beam at 12.7 and 16 kHz | Effort goes to the wrong place |
| A13 | Walls 80 x 50 with a 105 mm side roll, mouth about 460 x 310 mm | **Guess.** Meets the shape rule, never solved | Step 4 | Mouth shape, spacing |

## The two-way

| # | Assumption | How sure | Test | If wrong |
|---|---|---|---|---|
| B1 | 300 to 340 mm works for **our** horn | Calculated with horn B1's beam, not ours | Run [spacing_sweep.py](scripts/spacing_sweep.py) with our own field after step 4 | Spacing, mouth height |
| B2 | Moving a solved woofer on paper is good enough | PR 99 checked 250 to 280 mm: off by 0.3 dB at 800 Hz, 0.6 at 1000. We move it 50 mm | Solve one speaker at 330 mm, flush | The spacing table, by a few tenths |
| B3 | Horn edge flush instead of 60 mm ahead changes little | Calculated for travel time only. **Edge reflections and the box top are not in it** | Same solve as B2 | Beam near the crossover |
| B4 | Woofer delay = path inside the horn, minus 0.03 ms | Solved on five speakers, 0.02 to 0.04 ms less than the drawing. Published principle | [delay_check.py](scripts/delay_check.py). For ours: phase of the finished solve | Sum on axis, tilt |
| B5 | The path inside the real driver is a fixed extra | Published principle, size unknown | Measure the driver on a plane tube or on the print | Delay off by up to about 0.1 ms, a guess |
| B6 | The 12-inch acts as an ideal piston in our solves | **Known to be too wide.** Three lab tests: 900 to 1000 Hz against 1360 | Use `quick_two_way` with the lab factor, or a measured polar | Match side to side, likely better than shown |
| B7 | Cross near 700 Hz | Calculated for the up-and-down beam. Owner wants 700 to 1500. **The whole-speaker score says 440** | Report both yardsticks for the final horn | Driver, spacing |
| B8 | A 1.4-inch driver survives 700 Hz at home level | Published rating of the HF1440, one published failure at 750 Hz and high level | Driver travel from the real load, then measure distortion | Coaxial driver, or cross higher |
| B9 | Box 420 x 620 x 420 mm, cone axis 170 mm below its top | Taken from the solved speakers, not a wish of the owner | Ask, or let `quick_two_way.bass` size it | Spacing moves with the box top |
| B10 | "Not ahead of the box" means flush or behind, for every new shape of this speaker | Owner, my reading | Ask if an older layout comes up | Positions |
| B11 | Listening distance 3 m, ears level with the horn | **Guess** | Ask | 0.04 ms, a few degrees of tilt |

## The next steps themselves

| # | Assumption | Why | What would change it |
|---|---|---|---|
| C1 | Load before beam | Beam has a known fix (walls, plates). Load decides plates, slot width and crossover | A7 turns out harmless |
| C2 | Split at slot and plate ends | One model of everything is too large | Strong reflections between the pieces. Compare one joined case at 2 to 6 kHz |
| C3 | B1 is the one to beat | Best solved horn here | Its CPU and GPU results differ at 12.7 kHz, 61 against 70 degrees, unexplained. **Do not rank against it above 11 kHz** |
| C4 | Work continues on `main` (was: old PR 98 branch) | Pull requests 95 to 99 merged into `main` on 2026-12-31 | Branch directly from `origin/main`, no unpacking |

## If you are the verifier

Give each row PASS, FAIL or NOT TESTED, your number and one line why. Do not use [sheet.py](../../evidence/macdonald_method_checks_2026-12-30/scripts/sheet.py) as proof of A5 or A6. Do not fix things quietly. The prompt is in [06](06_VERIFY_AND_CONTINUE.md#paste-this-to-a-verifying-agent). Completed independent verification report: [09_VERIFICATION_2026-12-31.md](09_VERIFICATION_2026-12-31.md).
