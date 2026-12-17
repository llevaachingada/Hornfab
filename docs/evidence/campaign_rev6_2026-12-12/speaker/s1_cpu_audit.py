"""S1 CPU acceptance evidence: full-model hash parity and half-mesh audit (no GPU, no solve).

Run:
    $env:OMP_NUM_THREADS="1"; ... ; .venv\\Scripts\\python.exe docs/evidence/campaign_rev6_2026-12-12/speaker/s1_cpu_audit.py

It rebuilds both stored full cases through ``hornlab_search.system.speaker_solve.build_installed``
(``half=False``) and prints the stored-vs-rebuilt ``mesh.msh`` sha256, then builds the half model
for both boxes and prints the recorded audit quantities.  Nothing here launches a solver.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np

from hornlab_search.system import speaker_solve as ss

LIB = ROOT / "system_runs" / "two_way_library"
CAMPAIGN = ROOT / "system_runs" / "campaign_home_2026-12-11_epw8"
CASES = {
    "FAV-001__12in": (LIB / "cases" / "FAV-001__12in" / "case.json", "12in"),
    "LEAD-500__12in": (CAMPAIGN / "cases" / "LEAD-500__12in" / "case.json", "12in"),
}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="s1_cpu_audit_"))
    print(f"work_dir {work}")
    freqs = ss.installed_frequencies()
    print(f"installed_frequencies count={len(freqs)}")
    print("installed_frequencies =", [float(f) for f in freqs])
    print("stored_frequencies   count=", len(ss.frequencies()),
          "last=", float(ss.frequencies()[-1]))
    print("half_quadrants", ss.HALF_QUADRANTS, "half_symmetry", ss.HALF_SYMMETRY_PLANE,
          "snap_m", ss.HALF_CABINET_SNAP_M)

    for box in ("12in", "10in"):
        p, t, g = ss.read_mesh(LIB / "cabinets" / box / "exterior.msh")
        hp, ht, hg = ss.halve(p, t, g)
        audit = ss.half_surface_audit(hp, ht, full_area_m2=float(ss.triangle_area(p, t).sum()))
        print(f"cabinet {box}: full {len(p)} nodes/{len(t)} tris -> half {len(hp)}/{len(ht)}; "
              f"min_quality={audit['min_quality']:.6f} area_error_pct={audit['area_error_pct']:.6f} "
              f"free_edges={audit['free_edges']} free_max_abs_x={audit['free_edge_max_abs_x']:.1e} "
              f"non_manifold={audit['non_manifold_edges']} "
              f"boundary_degree_two={audit['boundary_node_degree_two']} "
              f"duplicate_plane_nodes={audit['duplicate_symmetry_nodes']} "
              f"signed_volume={audit['signed_volume_m3']:.9f}")

    for name, (case_json, box) in CASES.items():
        resolved = ss.resolve_case(case_json, box)
        record = json.loads(case_json.read_text(encoding="utf-8"))
        full = ss.build_installed(resolved.design, resolved.cfg, box, work / name / "full", half=False,
                                  reference_mesh=resolved.stored_mesh, expected_hash=resolved.design_hash,
                                  cabinet_path=resolved.cabinet_mesh, label=resolved.label)
        stored_sha = sha(case_json.parent / "mesh.msh")
        print(f"{name}: resolved {resolved.run_name}/{resolved.design_hash} epw={float(resolved.cfg.mesh.epw):g}")
        print(f"  full rebuild: points={full.info['points']} triangles={full.info['triangles']} "
              f"sha={full.info['sha256']} stored_sha={stored_sha} MATCH={full.info['sha256'] == stored_sha}")
        half = ss.build_installed(resolved.design, resolved.cfg, box, work / name / "half", half=True,
                                  reference_mesh=resolved.stored_mesh, expected_hash=resolved.design_hash,
                                  cabinet_path=resolved.cabinet_mesh, label=resolved.label)
        ca, ha = half.info["cabinet_audit"], half.info["horn_audit"]
        print(f"  half: points={half.info['points']} (full {record['mesh']['points']}, "
              f"ratio {record['mesh']['points'] / half.info['points']:.3f}x) "
              f"triangles={half.info['triangles']} (full {record['mesh']['triangles']}, "
              f"ratio {record['mesh']['triangles'] / half.info['triangles']:.3f}x) "
              f"quadrants={half.quadrants} symmetry={half.symmetry_plane}")
        print(f"  half tags {half.info['tags']}")
        print(f"  half horn audit: nodes={ha['nodes']} tris={ha['triangles']} "
              f"free_edges={ha['free_edges']} free_max_abs_x={ha['free_edge_max_abs_x']:.1e} "
              f"non_manifold={ha['non_manifold_edges']} boundary_degree_two={ha['boundary_node_degree_two']} "
              f"min_quality={ha['min_quality']:.6f} signed_volume={ha['signed_volume_m3']:.9f}")
        print(f"  half cabinet audit: nodes={ca['nodes']} tris={ca['triangles']} "
              f"min_quality={ca['min_quality']:.6f} area_error_pct={ca['area_error_pct']:.6f} "
              f"free_edges={ca['free_edges']} free_max_abs_x={ca['free_edge_max_abs_x']:.1e} "
              f"non_manifold={ca['non_manifold_edges']} boundary_degree_two={ca['boundary_node_degree_two']} "
              f"duplicate_plane_nodes={ca['duplicate_symmetry_nodes']} "
              f"signed_volume={ca['signed_volume_m3']:.9f}")
        print(f"  expected unknowns before/after: {record['mesh']['points']} -> {half.info['points']} "
              f"(dof reduction {record['mesh']['points'] / half.info['points']:.3f}x)")

    fav = ss.resolve_case(LIB / "cases" / "FAV-001__12in" / "case.json", "12in")
    for box in ("10in",):
        half = ss.build_installed(fav.design, fav.cfg, box, work / f"FAV-001__{box}", half=True,
                                  reference_mesh=fav.stored_mesh, expected_hash=fav.design_hash,
                                  label=fav.label)
        ca = half.info["cabinet_audit"]
        print(f"FAV-001__{box}: half points={half.info['points']} triangles={half.info['triangles']} "
              f"cabinet nodes={ca['nodes']} tris={ca['triangles']} area_error_pct={ca['area_error_pct']:.6f} "
              f"free_max_abs_x={ca['free_edge_max_abs_x']:.1e} non_manifold={ca['non_manifold_edges']}")
    print("GPU: NOT RUN (S1 books a GPU slot with A; no solve was started by this audit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
