# Handback: Stage A and installation study

Read [README.md](README.md). Nothing launched, queued, committed or changed in shared code. New files: this folder and `runs/analysis/crowex_1in_system_2026-12-14/` (two dry-run mesh checks). I also added a correction note to the loading study's README.

| Owner | Action |
|---|---|
| Parent | Review `MeshSpec.driver_exit` (`types.py`) and `_brief_driver_exit` / `mesh_spec` (`config.py`) at current bytes, then commit or put them in the runtime. This releases Stage A |
| Campaign A | After that, copy `stage_a/stage_a_night.yaml.template` into the normal schedule. Fifteen-minute ceiling; no Stage B or C. Do not also run `e_cx25_hv3` |
| Campaign S | Include the exit in the installed cache identity. Confirm one non-flush pose can be solved, for the section 8 experiment |
| Owner | Decide later whether the section 8 installed solve is worth about 8 GPU-minutes |

After Stage A I will fill in results beside the predictions in section 2.
