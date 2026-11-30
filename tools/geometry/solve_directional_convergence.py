r"""Mesh-convergence solves for the photo-throat screen: refined meshes of E6 and V_channel_H_round.

Reuses the shared screen runner (``solve_directional_vneck_screen.main``: same brief, screen solve hash, 18
frequencies, 16x32 balloon at 10 m, yz+xz, BEAT CUDA, GPU lock ``refuse``, traced backend, v11 scoring) and swaps
ONLY its admission for the refinement ladder built by ``tools.geometry.directional_convergence_meshes``. The
admission still pins full mesh SHA256s, the saved parent rows, physical tags, the CUDA mesh budget and records the
source-cap tessellation (refined meshes necessarily retessellate the cap).

    .venv\Scripts\python.exe -B -m tools.geometry.solve_directional_convergence E6_replay__epw8 --check
    ... add --hf-sweep for the report-only 4-12 kHz sweep (output runs/directional_sculpt_hf_sweep_2026-11-28)
"""
import json

import numpy as np

from hornlab_search.mesh.build import read_msh_summary
from hornlab_search.mesh.throat_check import throat_shape
from tools.geometry import solve_directional_vneck_screen as runner
from tools.geometry.solve_sculpted_v11 import FMAX_MESH_DOFS, digest, physical_mesh

LADDER = runner.RUNS / "directional_sculpt_convergence_2026-11-28"
OUTPUT = runner.RUNS / "directional_sculpt_convergence_screen_2026-11-28"
ADMITTED = {
    "E6_replay__epw8": "765ec37c7048ec40",
    "E6_replay__epw10_ts0.75": "fab913fa1d9482b3",
    "V_channel_H_round__epw8": "cca4b37f20c7807c",
    "V_channel_H_round__epw10_ts0.75": "2cd2ac373f268195",
}
PARENT_SCREEN_MESH = {
    "E6_replay": "483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a",
    "V_channel_H_round": "cf997ef9618bc173ac2f0491a2127deeced2316ee58aaa9611634677f4dab84e",
}


def _full_hashes():
    out = {}
    for case, prefix in ADMITTED.items():
        row = json.loads((LADDER / case / "case.json").read_text(encoding="utf-8"))
        if row["status"] != "meshed" or not row["mesh_sha256"].startswith(prefix):
            raise ValueError(f"{case}: ladder manifest does not carry the admitted mesh")
        out[case] = row["mesh_sha256"]
    return out


def admission(case, cfg, *, variant_root=LADDER, mesh_hashes=None):
    manifest = variant_root / case / "case.json"
    row = json.loads(manifest.read_text(encoding="utf-8"))
    parent = row["parent_case"]
    rung0 = json.loads((variant_root / f"{parent}__epw6" / "case.json").read_text(encoding="utf-8"))
    expected_parent = PARENT_SCREEN_MESH.get(parent) or rung0["mesh_sha256"]
    if (row["id"] != case or row["status"] != "meshed" or row["mesh_sha256"] != mesh_hashes[case]
            or row["parent_mesh_sha256"] != expected_parent or row["mesh_f_max_hz"] != 8000.0):
        raise ValueError(f"{case}: not the admitted refinement of the pinned screen mesh")
    if (rung0.get("identical_to_screen_mesh") is not True or rung0["mesh_sha256"] != expected_parent
            or rung0["parent_rows_sha256"] != row["parent_rows_sha256"]):
        raise ValueError(f"{case}: the EPW 6 rebuild of {parent} did not reproduce the screen mesh byte-for-byte")
    path = variant_root / case / "mesh/mesh.msh"
    mesh = physical_mesh(path, row, cfg)
    info = read_msh_summary(path)
    if set(info["tags"]) != {1, 2} or info["n_nodes_used"] > FMAX_MESH_DOFS:
        raise ValueError(f"{case}: unexpected tags or more than {FMAX_MESH_DOFS} P1 nodes")
    mesh.res_mm = row["achieved_res_mm"]
    cap = throat_shape(path)
    screen_cap = throat_shape(runner.CONTROL_DIR / "mesh/mesh.msh")
    cap.update(n_triangles=info["tags"][2], area_delta_from_E6_screen_mm2=cap["area_mm2"] - screen_cap["area_mm2"])
    return mesh, {"input_manifest": str(manifest), "input_manifest_sha256": digest(manifest),
                  "input_mesh_sha256": mesh_hashes[case], "mesh_f_max_hz": 8000.0, "mesh_epw": row["mesh_epw"],
                  "throat_res_scale": row["throat_res_scale"], "mesh_summary": info, "parent_case": parent,
                  "parent_screen_mesh_sha256": row["parent_mesh_sha256"], "parent_rows_sha256": row["parent_rows_sha256"],
                  "source_tessellation": cap, "tier": "convergence_ladder"}


HF_OUTPUT = runner.RUNS / "directional_sculpt_hf_sweep_2026-11-28"
# ~1/12 octave 4-12 kHz (geomspace, 20 points) plus the three screen samples it would otherwise straddle
HF_FREQS = sorted(set(np.round(np.geomspace(4000.0, 12000.0, 20), 2).tolist()) | {4832.36, 6217.63, 8000.0})


if __name__ == "__main__":
    import sys
    runner.admission = admission
    hashes = _full_hashes()
    if "--hf-sweep" in sys.argv:
        sys.argv.remove("--hf-sweep")
        raise SystemExit(runner.main(variant_root=LADDER, output=HF_OUTPUT, mesh_hashes=hashes, freqs_hz=HF_FREQS,
                                     score=False))
    raise SystemExit(runner.main(variant_root=LADDER, output=OUTPUT, mesh_hashes=hashes))
