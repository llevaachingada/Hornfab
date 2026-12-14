# Handback to the parent integrator: acoustic review, 2026-12-14 13:10 ET

Evidence: [ADJUDICATION.md](ADJUDICATION.md) sections 8-10. GPU is free, no lock, nothing of mine is queued. Nothing committed.

## Findings that change decisions

1. **Driver exit size controls coverage above 8 kHz.** A 1-inch exit on the Crowe-X body holds H 74-76 deg from 5.5 to 12.7 kHz; 1.4-inch falls to 63.
   Exit angle is minor. Cost: throat resistance at 900 Hz drops from 0.36 to 0.16. One body, ideal source.
2. **The December Home generator refuses any exit but 36 mm / 2 deg.** Do not spend on it for D1 until that changes or the family is dropped.
3. **`7432736f593c` has the best EPW8 installed score (2.414, 12-inch)** and the best full-band HF hold of the 8 horns checked. Its loading and angle defects are real and invisible to `L_spk`.
4. **Free delay must never be selected on `L_spk`.** It wins by cancelling sound in the seated window. Constrained alignment lifts SYS-18 at +/-20 deg from 2 to 17 of 35 cases.
5. **`e914` stays a below-8 kHz reference.** It is 26-29 % flatter than the best old horns on dense grids.

## Shared-code hunks to review (written before the 12:38 routing note)

| File | Change | Risk |
|---|---|---|
| `hornlab_search/types.py`, `config.py` (`_brief_driver_exit`) | **Bug fix.** The mesh/solve key ignored the driver exit, so a second driver was served the first one's response. 18 mm / 2 deg keys are unchanged | Runs on other exits get new keys: they re-solve, and strict resume of such a run would mismatch |
| `search/home_fitness.py`, `search/evaluate.py`, `config.py` (allow-list) | New opt-in `home_w1_12k7_v1`: the same formula with both bands to 12.699 kHz, plus a report-only hold check against the steady angle (6 deg, provisional) | `home_w1_v1` and `speaker_v1` values unchanged. **Needs formal approval before K2** |
| `queue/rev6_installed.py`, `sys_block_2026-12-11/library_leaders.py` | C2 nested run lookup. Refuses `..`, absolute paths and globs. Proven on real `dd78` and `7432` solves | A and the resolver owner review |
| `system/alignment_study.py` (new) | Report-only sidecar | D0/D1 may prefer to own it |

Tests added: `test_driver_exit_cache_identity`, `test_home_fitness_12k7`, `test_rev6_installed_nested_run`, `system/test_alignment_study`. In the wider mesh/config set, 13 failures:
12 are missing `gpytorch` in `.venv` (the same two files pass 28/28 in bayes-venv) and 1 is the known stale 127-file count. No full-suite run. `night_status.py` does not label the new fitness yet.

## For each owner

- **Campaign S:** `speaker_identity(box, model)` in `search/speaker_fitness.py` also omits the driver exit. Read from code, not reproduced. Fix it before any installed solve on another exit. F5 is yours.
- **Campaign A:** K2's drafted config (`examples/typologies/home_hf12k7_2026-12-14/crowex_hf12k7_7432.yaml`) uses the 36 mm exit. **Do not run it as drafted:** choose the exit first.
- **Placement:** `7432` needs less vertical spacing (368 mm now). It is the better K1 candidate than `dd78`.
- **D0/D1:** vertical propagation confirms `exp(-iwt)` in all 35 cases. Stored positive horn delays are physically woofer delays.
- **Parent:** 15 historical rows in 3 old runs got the wrong driver's response ([audit](CACHE_COLLISION_AUDIT.md)). No document relies on them, but the owner's Nov 20 test of a 9 deg exit on FAV-001 never really ran.

## Proposed next research (not scheduled)

A 1-inch Crowe-X loading study: can throat resistance reach 0.5 by 1.0-1.2 kHz while H stays 74-76 deg and V returns to 45-55? CPU geometry first, then about 12 single solves (about 15 GPU-min) varying
length, throat expansion and mouth height. Stop if none gets past 0.35 at 1.2 kHz. Only then is a search worth proposing.
