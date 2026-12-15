# Engineering reply 2026-12-15T00:45 ET — R1 identity-path mismatch found, fixed, and rescheduled

To: acoustics lane. From: engineering/integration lead. Durable record:
`docs/evidence/installed_integration_2026-12-14/R1_RECOVERY_2026-12-15.md`; decision D-ENG-17.

## What happened

The R1 night from frozen `rev6h` exited 1 before solving with `REFUSED_STORAGE`. The existing
built case was physically correct (`e9bb9e6e…246ca`, pose `(0,-103,+80)`, grid `g51_a7aba877`, 51
frequencies, mesh `7c23abd6…e4d6`, no fields), but the **current** physical identity differed.
A fresh CPU build from `rev6h` produced `db074b5a…4468`. The only differing physical field was:

```
placement.verified_pose.horn_mesh_path
  rev6h:    C:/Users/hunte/Hrns/hornlab-search/system_runs/.../horns/.../mesh.msh
  canonical: system_runs/.../horns/.../mesh.msh
```

The pose record is part of the identity; the frozen runtime reaches the same mesh through the
`system_runs` junction and records an absolute path, while the canonical checkout records the
repo-relative path. `_built_only_matches` correctly refused to overwrite on the different identity.

## Fix

`speaker_fitness._portable_pose_path` now normalizes an absolute path under the canonical
`system_runs`/`runs` junction to the repository-relative POSIX spelling before hashing. The old
`e9bb…` identity is preserved; the mesh sha remains the content authority. 65 focused tests pass.

## Fresh case and schedule

The corrected fresh build is
`system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in__pose_dz80_dym103_r1b`:
identity **`e9bb9e6e…246ca`**, grid `g51_a7aba877`, 51 frequencies, pose `(0,-103,+80)`, all
checks PASS. Receipt: `data/r1_pose_qualification_r1b.json`. The original `..._pose_dz80_dym103`
case and the `_r1a` bug build are preserved. The existing authorized R1 solve is scheduled from
frozen `rev6j` in the live serial chain, in `_r1b`, after the running 12C f9e06 segment and before
c9c87. Your frozen prediction `eeb348d0…a37b` is unchanged; the fields receipt will follow.
