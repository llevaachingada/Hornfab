# Senior request / authorization — matching-source 10in_28L cabinet-only reference (2026-12-16)

**Authority:** user closeout request 2026-12-16: "Coordinate the matching-source reference cabinet
solve through the existing GPU scheduling authority. Preserve active campaigns and other agents'
work." This is one bounded GPU solve, not a campaign.

**Source reference:** `system_runs/campaign_home_2026-12-11_epw8/cases/40a696512195__10in_28L__spacing220_p80/case`
(X04 p80; design `40a696512195`, box `10in_28L`, grid `g51_a7aba877`, 51 freqs, 73 angles,
2048-point balloon, 10 m, frame origin `[0, 0.4159185199198483, 0]`).

**Matching-source definition:** exact cabinet-only mesh `system_runs/two_way_library/cabinets/10in_28L/exterior.msh`
(sha256 `195bd73ea3c6f3848d9c4f3f47ead633f7b30b320c27cec4ab740345e25cadb6`, same as the installed
case `cabinet_mesh_sha256`), closed/oriented, box_parameters identical to the case/speaker_solve
BOXES, source tags `[3 cone, 4 port]` with `source_motion="axial"` and prescribed unit axial
acceleration (tag 2 in this mesh is the outer wall and is never driven), same observation frame
origin/distance/grid/angles/balloon as the installed reference. The horn mesh is deliberately
absent: this is the independent cabinet field for the missing-installation-physics test.

**Output (not a production score/campaign):** `system_runs/cabinet_reference_10in_28L/`
(`mesh.msh`, `mesh_meta.json`, `case.json`, `fields.npz`). After solve, parent converts the
cone channel (tag 3) once to `hornfab-component-artifact-v1` canonical velocity basis with exact
identity metadata and records the port channel separately in provenance.

**CPU preflight:** `python tools/system/cabinet_reference.py` → `ok=true`:
cabinet mesh sha matches case; box_parameters match `speaker_solve.BOXES['10in_28L']`; mesh
closed; positive signed volume; tag 3/4 areas match the installed case; source tags exclude wall
tag 2; source_motion axial; grid g51.

**GPU scheduling:** one solve via existing `solve.beat`/`solve.worker` and `gpu_lock(policy='refuse')`;
no second concurrent job; stop if busy. The active reference-speaker queue is not altered; the
parent waits for the GPU lock to be free and runs only this single bounded job. No scheduler or
engine change.
