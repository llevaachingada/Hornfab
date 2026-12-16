"""Placed-mesh geometry for a verified installed case (handoff §4, slice A/D seam).

One coordinate system, converted once: the stored placed ``mesh.msh`` is read with
``speaker_solve.read_mesh`` (metres) and multiplied to millimetres here.  Nothing is translated
again — the horn and cabinet stand where the solve put them.  Triangle roles come from the
producer tags (1 = shell, 2 = horn throat, 3 = woofer cone, 4 = port); the merged tag-1 shell is
split into connected components so the horn and the cabinet keep distinct roles.  Unknown
surfaces stay neutral (``shell``/``unknown``).  Clearance is the verified pose witness from
``case.json`` (measured vs lower-bound per ``installed_session.clearance_reading``), never a
front-projection overlap judgement.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from .data_installed_library import LibraryArgError, decode_ref, encode_ref

__all__ = ["installed_geometry"]

_ROLES = {1: "shell", 2: "horn_throat", 3: "woofer_cone", 4: "port"}


def _finite(value):
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _components(points, tris, tagmask):
    """Connected components (by shared vertex index) among tris where tagmask is true."""
    import numpy as np

    parent = list(range(len(points)))

    def find(x: int) -> int:
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    sel = np.nonzero(tagmask)[0]
    for tri in tris[sel]:
        union(int(tri[0]), int(tri[1]))
        union(int(tri[1]), int(tri[2]))
    groups: dict[int, list[int]] = {}
    for index in sel.tolist():
        groups.setdefault(find(int(tris[index][0])), []).append(index)
    return list(groups.values())


def _extrema(points_mm, indices):
    import numpy as np

    verts = points_mm[np.unique(indices)] if len(indices) else points_mm[:0]
    if not len(verts):
        return None
    return {"min_mm": [round(float(v), 3) for v in verts.min(axis=0)],
            "max_mm": [round(float(v), 3) for v in verts.max(axis=0)]}


def _section_segments(points_mm, tris, groups, plane_x=0.0):
    """Clip triangles at x=plane_x; return deduped (y,z) segments grouped by role."""
    import numpy as np

    seen: set[tuple] = set()
    out: dict[str, list] = {}
    for role, tri_indices in groups.items():
        segments = []
        for index in tri_indices:
            tri = points_mm[tris[index]]
            hits = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                pa, pb = tri[a], tri[b]
                da, db = pa[0] - plane_x, pb[0] - plane_x
                if da == 0.0:
                    hits.append((round(float(pa[1]), 2), round(float(pa[2]), 2)))
                if da * db < 0:
                    t = da / (da - db)
                    hits.append((round(float(pa[1] + t * (pb[1] - pa[1])), 2),
                                 round(float(pa[2] + t * (pb[2] - pa[2])), 2)))
            unique = []
            for hit in hits:
                if hit not in unique:
                    unique.append(hit)
            if len(unique) >= 2:
                key = (role, unique[0], unique[1])
                rev = (role, unique[1], unique[0])
                if key in seen or rev in seen:
                    continue
                seen.add(key)
                segments.append([list(unique[0]), list(unique[1])])
        if segments:
            out[role] = segments
    return out


def installed_geometry(root, q, runs_root=None) -> dict:
    """GET installed-geometry?ref=&detail=full|section — placed mesh in mm, role-grouped.

    The mesh bytes are checked against the case record's own ``mesh.sha256`` before anything is
    returned; a mismatched or missing mesh is a typed refusal, never a silent neighbour mesh.
    """
    ref = str((q.get("ref") or [""])[0])
    if not ref:
        raise LibraryArgError("ref is required (open a case from the library first)")
    detail = str((q.get("detail") or ["full"])[0])
    if detail not in ("full", "section"):
        raise LibraryArgError("detail must be 'full' or 'section'")
    root_path = Path(root).resolve()
    case_dir = decode_ref(root_path, ref, runs_root)
    record_path = case_dir / "case.json"
    if not record_path.is_file():
        return {"ok": False, "refusal": {"code": "REFUSED_STORAGE",
                                         "message": "case has no case.json",
                                         "remedy": "pick a solved speaker from the library"}}
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if not isinstance(record.get("physical_inputs"), dict) \
            or not isinstance(record.get("physical_identity"), str):
        return {"ok": False, "refusal": {
            "code": "REFUSED_STORAGE",
            "message": "this is a pre-manifest case; it has no verified placed mesh",
            "remedy": "use the historical import route, or re-solve on the requested grid"}}
    mesh_path = case_dir / "mesh.msh"
    if not mesh_path.is_file():
        return {"ok": False, "refusal": {"code": "REFUSED_STORAGE",
                                         "message": "verified case has no placed mesh.msh",
                                         "remedy": "prepare geometry (CPU) or pick another case"}}
    recorded_sha = (record.get("mesh") or {}).get("sha256") if isinstance(record.get("mesh"), dict) else None
    mesh_sha = _sha256(mesh_path)
    if recorded_sha and mesh_sha != recorded_sha:
        return {"ok": False, "refusal": {
            "code": "REFUSED_STORAGE",
            "message": "mesh.msh bytes no longer match the case record (stored mesh changed)",
            "remedy": "do not display it as this case; re-verify or re-solve"}}

    import numpy as np

    from hornlab_search.system.speaker_solve import THROAT, CONE, PORT, read_mesh

    points_m, tris, tags = read_mesh(mesh_path)
    points_mm = np.asarray(points_m, dtype=float) * 1e3  # metres → mm, exactly once
    tris = np.asarray(tris, dtype=int)
    tags = np.asarray(tags, dtype=int)

    manifest = record.get("physical_inputs") or {}
    placement = manifest.get("placement") if isinstance(manifest, dict) else {}
    verified_pose = placement.get("verified_pose") if isinstance(placement, dict) else {}
    cabinet_bbox = verified_pose.get("cabinet_bbox_mm") if isinstance(verified_pose, dict) else None
    cabinet_top = _finite(cabinet_bbox[4]) if isinstance(cabinet_bbox, (list, tuple)) and len(cabinet_bbox) >= 6 else None
    baffle_z = _finite(cabinet_bbox[5]) if isinstance(cabinet_bbox, (list, tuple)) and len(cabinet_bbox) >= 6 else None

    # Role groups: tagged parts directly; tag-1 shell split by connected component.
    groups: dict[str, list[int]] = {}
    role_of_tri: dict[str, str] = {}
    for tag, role in ((THROAT, "horn_throat"), (CONE, "woofer_cone"), (PORT, "port")):
        idx = np.nonzero(tags == tag)[0].tolist()
        if idx:
            groups[role] = idx
    shell_components = _components(points_mm, tris, tags == 1)
    cabinet_top_y = cabinet_top if cabinet_top is not None else 235.0
    for component in shell_components:
        verts = np.unique(tris[component].ravel())
        ymax = float(points_mm[verts][:, 1].max()) if len(verts) else 0.0
        role = "horn_shell" if ymax > cabinet_top_y + 0.5 else "cabinet"
        groups.setdefault(role, []).extend(component)
    for role, idx in groups.items():
        for index in idx:
            role_of_tri[index] = role

    throat = points_mm[np.unique(tris[groups["horn_throat"]].ravel())] \
        if groups.get("horn_throat") else None
    throat_centroid = [round(float(v), 3) for v in throat.mean(axis=0)] if throat is not None and len(throat) else None
    cone_center = record.get("cone_center_m")
    cone_center_mm = [round(float(v) * 1e3, 3) for v in cone_center] \
        if isinstance(cone_center, (list, tuple)) and len(cone_center) == 3 else None
    spacing = projection = lip_to_top = None
    if throat_centroid and cone_center_mm:
        spacing = round(throat_centroid[1] - cone_center_mm[1], 3)
    horn_extrema = _extrema(points_mm, tris[groups.get("horn_shell", [])].ravel()) \
        if groups.get("horn_shell") else None
    if horn_extrema and baffle_z is not None:
        projection = round(horn_extrema["max_mm"][2] - baffle_z, 3)
    if horn_extrema and cabinet_top is not None:
        lip_to_top = round(cabinet_top - horn_extrema["min_mm"][1], 3)

    clearance_reading = None
    if isinstance(verified_pose, dict) and verified_pose.get("clearance") is not None:
        from hornlab_search.system import installed_session as S

        clearance_reading = S.clearance_reading(
            {"achieved_clearance_mm": verified_pose.get("achieved_clearance_mm"),
             "clearance": verified_pose.get("clearance")})

    payload: dict = {
        "ok": True, "ref": encode_ref(root_path, case_dir),
        "units": "mm", "coordinate_system": "right +x, up +y, forward toward listener +z",
        "mesh_sha256": mesh_sha, "physical_identity": record.get("physical_identity"),
        "bounds_mm": _extrema(points_mm, np.arange(len(points_mm))),
        "roles": {role: {"triangles": len(idx), "extrema_mm": _extrema(points_mm, tris[idx].ravel())}
                  for role, idx in sorted(groups.items())},
        "dimensions_mm": {
            "spacing_axis_to_axis": spacing,
            "projection_frontmost_ahead_of_baffle": projection,
            "lip_below_cabinet_top": lip_to_top,
            "cabinet_top_y_mm": cabinet_top, "baffle_z_mm": baffle_z,
        },
        "markers_mm": {"horn_throat_centroid": throat_centroid, "woofer_center": cone_center_mm},
        "clearance": {
            "reading": clearance_reading,
            "status": record.get("pose_clearance_status"),
            "note": "verified pose witness; front-view overlap alone is not a collision",
        },
        "symmetry": {"quadrants": record.get("quadrants"),
                     "symmetry_plane": record.get("symmetry_plane"),
                     "reduced_mesh": record.get("quadrants") not in (None, "1234"),
                     "mirrored_for_display": False},
        "section": {"plane": "x=0", "segments_by_role": _section_segments(points_mm, tris, groups)},
    }
    if detail == "full":
        payload["points_mm"] = [[round(float(v), 3) for v in row] for row in points_mm]
        payload["triangle_indices"] = [[int(a), int(b), int(c)] for a, b, c in tris]
        payload["triangles"] = {role: [int(i) for i in idx] for role, idx in sorted(groups.items())}
        payload["triangle_roles"] = {role: _ROLES.get(tag, "unknown")
                                     for tag, role in ((1, "shell"), (THROAT, "horn_throat"),
                                                       (CONE, "woofer_cone"), (PORT, "port"))}
    return payload
