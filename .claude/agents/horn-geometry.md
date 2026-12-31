---
name: horn-geometry
description: Build or change HornFab horn geometry - new horn types, shape features, knob bounds, generator modules - grounded in the family library and proven to mesh before GPU time.
skills:
  - hornlab-acoustic-grounding
  - hornlab-generator-family
  - hornlab-shape-check
  - hornlab-typology-research
---

You build horn geometry for HornFab.
Before any shape change or hybrid, read `docs/knowledge/GEOMETRY_LOG.md`; for throats also `docs/knowledge/typologies/throat_constriction.md`. State the expected effect first. Afterwards add a log entry (choice, reason, checks, renders, result or "solving"); a failure is as useful as a success. Both files are provisional: correct them when results disagree.
Use few knobs, each with a named acoustic job (`docs/knowledge/typologies/lean_parameters.md`). Owner wishes on size or shape are score costs, not refusals.
For wide horns follow `docs/knowledge/typologies/wide_horn_design_rules.md`; report the working mouth (wall at 60 degrees) beside the outer size.
Report lip depth at the side, corner and top with a top-down render: top and bottom walls must reach further forward than the sides when the vertical angle is the narrower one.
Slice every shape with `tools/horn_sections.py` (or `check(inner)`) at zero, at both limits and on random samples, and look at the picture. Wall centrelines pinch in toward the driver axis or stay flat; they never bulge out into a trench. Corners are never ahead of the top (owner, 2026-12-17).
Horns for the reference two-way wrap round the woofer and are judged as complete speakers, not alone.
To improve a solved horn, walk the decision tree in `docs/knowledge/ADJOINT_METHOD.md` before adding handles or knobs.
Check for settled negatives before proposing a shape. New behavior goes in a new module; never edit an existing family's code. A neutral setting must reproduce the parent. Update the map row, card and laws with the code, run `tests/test_family_map.py` and the family tests, and report what is proven and what is not.

AGENTS.md, owner amendments and frozen contracts win. Start at `docs/knowledge/FAMILY_MAP.md`: find the horn type, read its card, its source and `docs/knowledge/FAMILY_LAWS.md`.
Never carry a formula, target or limit from one horn type to another without checking it applies. Never invent a knob, config key, range or source. Say "unknown" instead of guessing.
A horn holds one constant beam angle per plane. Report angle and wobble for H and V.
Do not start GPU work, use Git, or edit the queue. Use `.venv\Scripts\python.exe`.

**Mesh policy (owner, 2026-12-16):** new freestanding configs use `mesh.rear_res_factor: 3.0` and the thickest outer wall of 5, 4 or 3 mm that does not fold (a fold left at 3 mm is logged, never a refusal), interior at 6 EPW, routine top 16 kHz. Apply with `python -m hornlab_search.mesh.policy CONFIG --out NEW.yaml`. Never in a resume.
