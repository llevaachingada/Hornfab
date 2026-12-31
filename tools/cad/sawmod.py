"""JW Sound SAWMOD Rev 1.03: verified download, and the current cabinet as a Boundary Lab project.

The design is John White's (JW Sound, https://www.jwsound.live/designs/sawmod), "free of charge for
personal use". This repo is public, so NONE of his files and no mesh made from them are committed.
``fetch`` downloads them from his own links to ``third_party/sawmod_v103/`` (git-ignored) and checks
every sha256. ``build`` writes a Boundary Lab project there; ``all`` does both.

    .venv\\Scripts\\python.exe tools/cad/sawmod.py all

Boundary Lab ships an example, ``Multi_region_SAWMOD``. Its waveguide and mid chambers are the current
module, but its cabinet is an earlier one (636 x 291 x 401 mm, 31 l). ``build`` keeps the example's
throat mesh byte for byte and its drivers and channels, and remakes the cabinet, the side bays with
their six slots, and the sealed chamber from the Rev 1.03 cabinet CAD.

Frame: mm, throat at z = 0, +z to the listener, x horizontal, quarter model x >= 0 and y >= 0.
Simplifications are listed in ``ASSUMPTIONS`` and written into the build report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "third_party" / "sawmod_v103"
DRIVE = "https://drive.usercontent.google.com/download?export=download&confirm=t&id="
BL = ("https://raw.githubusercontent.com/JWSound/boundary-lab/"
      "5033c9d7c7e3ce043c4af630a890a633dd7b162e/examples/Multi_region_SAWMOD/")
PACK = "SAWMOD DIY Package.zip"
STEP = "cad/CNC/SAWMOD Enclosure.step"
#: local name -> (url, sha256). Checked 2026-12-27 against the links on the official page.
FILES = {
    PACK: (DRIVE + "1LZ5Qo83wlRy8gRrR7YkI-TXzBsbF3UQI",
           "3e7fcbfdf5922c57870362a9e118fec302b4a54e1523798e916e72745d14e5e2"),
    "SAWMOD DIY Guide.pdf": (DRIVE + "1Ex5cfAYY8Ds5GMl_9DkNllJ58RA-AOMk",
                             "eef3fca4fe49e62fa86f7eb8dbce506fc236df0d0720c5980d4b0af9b7ceeaa2"),
    "bl_example/Multi_region_SAWMOD.blab.json": (
        BL + "Multi_region_SAWMOD.blab.json",
        "041f68e0c55cdec4764bfa92193c926e82458637b07e273af1aa598ce35a107a"),
    "bl_example/exteriorBEM_interface_conformed.msh": (
        BL + "exteriorBEM_interface_conformed.msh",
        "440ec1d4bba858c21da63271fad2bb99c5a5e83182a9216c797c38bd566ebe7c"),
    "bl_example/waveguidthroatFEM.msh": (
        BL + "waveguidthroatFEM.msh",
        "7ca27849eedf06a90a10a0edcb929cefaaf8b30c906b2af6d7c639f5e6bec561"),
}
SEALED_L = 22.0          # guide p.2 and p.24 (Vrc)
FRONT_Z = 115.0          # the example's waveguide rim plane; the CAD baffle face is at z = 114
SLOT_R = 10.0            # corner radius of the six slots, from the CAD
ENCLOSURE_GROUP = "SAWMOD BEM:1:enclosure (1) (1)"
FEM_NAMES = {"frontinterface": "Frontinterface", "sideinterface": "SideInterface", "rearinterface": "Rearinterface"}
ASSUMPTIONS = [
    "Cabinet CAD moved 1 mm forward so its front meets the waveguide rim of the Boundary Lab example.",
    "Quarter model: feet, pole mount, handle roundovers, grille, screws and the input cup are left out.",
    "The back of the waveguide module in the sealed chamber is a wedge (the example's own outline); its "
    "height is solved so the net volume is the published 22 litres.",
    "Woofer cone, dust cap and magnet block have the example's dimensions (10RS430), centred on the "
    "Rev 1.03 baffle hole. Basket arms are left out.",
    "Driver values and channel settings are the example's, except the woofer polarity, which is reversed: with "
    "the example's setting woofers and mids are 153-172 degrees apart at 300-400 Hz in this box and cancel. "
    "Delays, levels and EQ are not tuned.",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(dest: Path) -> None:
    """Download what is missing, refuse anything that is not the pinned revision, unpack the CAD."""
    for name, (url, want) in FILES.items():
        path = dest / name
        if not (path.exists() and sha256(path) == want):
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_name(path.name + ".part")
            print(f"downloading {name}", flush=True)
            with urllib.request.urlopen(url, timeout=120) as r, open(part, "wb") as f:
                while block := r.read(1 << 20):
                    f.write(block)
            got = sha256(part)
            if got != want:
                raise SystemExit(f"{name}: sha256 {got}, expected {want}.\nThe file at the source changed "
                                 f"(a newer SAWMOD revision?) or the download broke. Kept as {part}.")
            part.replace(path)
        print(f"ok {name}")
    cad = (dest / "cad").resolve()
    with zipfile.ZipFile(dest / PACK) as z:
        for info in z.infolist():
            if not (cad / info.filename).resolve().is_relative_to(cad):
                raise SystemExit(f"unsafe path in the zip: {info.filename}")
        z.extractall(cad)


def read_cabinet(step: Path) -> dict:
    """Panel positions, woofer hole and slots of the assembled cabinet, from the CAD (mm, CAD frame)."""
    import gmsh

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        solids = occ.importShapes(str(step))
        occ.synchronize()
        panels, faces = {}, {}
        for dim, tag in solids:
            box = occ.getBoundingBox(dim, tag)
            if max(map(abs, box)) > 340:      # the cut sheets lie beside the assembly
                continue
            name = gmsh.model.getEntityName(dim, tag).split("/")[-1]
            panels[name] = [round(v, 2) for v in box]
            faces[name] = [(gmsh.model.getType(2, f), occ.getBoundingBox(2, f))
                           for _, f in gmsh.model.getBoundary([(dim, tag)], oriented=False)]
    finally:
        gmsh.finalize()
    hole = max((b for t, b in faces["Right Baffle"] if t == "Cylinder"), key=lambda b: b[4] - b[1])

    def slots(panel, axis, keep):
        """Rounded cut-outs through ``panel``: bounding boxes built from their round and flat walls."""
        thick = panels[panel][axis + 3] - panels[panel][axis]
        outer = panels[panel]
        walls = []
        for _, b in faces[panel]:
            through = abs(b[axis + 3] - b[axis] - thick) < 0.1
            rim = any(abs(b[i] - outer[i]) < 0.1 or abs(b[i + 3] - outer[i + 3]) < 0.1
                      for i in range(3) if i != axis)
            if through and not rim and keep(b):
                walls.append(list(b))
        groups: list[list[float]] = []
        for b in walls:                       # join walls that touch
            hit = [g for g in groups if all(b[i] <= g[i + 3] + .1 and g[i] <= b[i + 3] + .1 for i in range(3))]
            for g in hit:
                groups.remove(g)
                b = [min(b[i], g[i]) for i in range(3)] + [max(b[i + 3], g[i + 3]) for i in range(3)]
            groups.append(b)
        return [[round(v, 2) for v in g] for g in groups]

    return {"panels": panels, "hole": [round(v, 2) for v in hole],
            "side_slots": slots("Right Side", 0, lambda b: True),
            "rear_slots": slots("Rear Panel", 2, lambda b: b[0] > 200)}


def _groups(mesh) -> dict:
    import numpy as np

    out: dict = {}
    names = {(int(t), int(d)): n for n, (t, d) in mesh.field_data.items()}
    for cells, tags in zip(mesh.cells, mesh.cell_data["gmsh:physical"]):
        dim = {"triangle": 2, "tetra": 3}.get(cells.type)
        for t in np.unique(tags) if dim else ():
            out.setdefault((dim, names[int(t), dim]), []).append(cells.data[tags == t])
    return {k: np.vstack(v) for k, v in out.items()}


def _write(path: Path, points, groups: list) -> None:
    """Gmsh 2.2 text, the example's format for the outside: ``groups`` is [(dim, name, cells)]."""
    import numpy as np

    used = np.unique(np.concatenate([c.ravel() for _, _, c in groups]))
    new = np.zeros(len(points), int)
    new[used] = np.arange(1, len(used) + 1)
    lines = ["$MeshFormat", "2.2 0 8", "$EndMeshFormat", "$PhysicalNames", str(len(groups))]
    lines += [f'{d} {i} "{n}"' for i, (d, n, _) in enumerate(groups, 1)]
    lines += ["$EndPhysicalNames", "$Nodes", str(len(used))]
    lines += [f"{i} {p[0]:.12g} {p[1]:.12g} {p[2]:.12g}" for i, p in enumerate(points[used], 1)]
    lines += ["$EndNodes", "$Elements", str(sum(len(c) for *_, c in groups))]
    e = 0
    for i, (d, _, cells) in enumerate(groups, 1):
        for c in new[cells]:
            e += 1
            lines.append(f"{e} {2 * d - 2} 2 {i} {i} " + " ".join(map(str, c)))
    path.write_text("\n".join(lines + ["$EndElements", ""]), encoding="ascii", newline="\n")


def _to_msh41(paths) -> None:
    """The solver reads air volumes as Gmsh 4.1 text only (Boundary Lab's own check does not say so)."""
    import gmsh

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        for path in paths:
            gmsh.clear()
            gmsh.open(str(path))
            gmsh.option.setNumber("Mesh.MshFileVersion", 4.1)
            gmsh.option.setNumber("Mesh.Binary", 0)
            gmsh.write(str(path))
    finally:
        gmsh.finalize()


def build(dest: Path, out: Path, h_box: float = 22.0, h_air: float = 22.0) -> dict:
    """Make the Rev 1.03 project in ``out`` and return the measured report."""
    import gmsh
    import meshio
    import numpy as np

    cab = read_cabinet(dest / STEP)
    P, dz = cab["panels"], FRONT_Z - cab["panels"]["Front Baffle"][5]
    W, H = P["Top"][3], P["Top"][4]
    z_back, z_in = P["Rear Panel"][2] + dz, P["Rear Panel"][5] + dz
    bay0, bay1 = P["Right Baffle"][3], P["Right Side"][0]
    cham = P["Right Baffle"][0]
    y_in = P["Bottom Panel"][4] * -1
    z_front = P["Front Baffle Rear"][2] + dz
    hole_r = (cab["hole"][4] - cab["hole"][1]) / 2
    zc = (cab["hole"][2] + cab["hole"][5]) / 2 + dz

    ex = meshio.read(dest / "bl_example/exteriorBEM_interface_conformed.msh")
    old = _groups(ex)
    X = ex.points.copy()
    front = old[2, "Front"]
    flare = front[(X[front][:, :, 2] < FRONT_Z - 1e-3).any(1)]
    e = np.sort(np.vstack([flare[:, [0, 1]], flare[:, [1, 2]], flare[:, [2, 0]]]), 1)
    e, n = np.unique(e, axis=0, return_counts=True)
    rim_edges = [tuple(q) for q in e[n == 1] if (abs(X[q][:, 2] - FRONT_Z) < 1e-3).all()]
    nxt: dict = {}
    for a, b in rim_edges:
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    rim = [next(i for i, v in nxt.items() if len(v) == 1 and abs(X[i][1]) < 1e-3)]
    while len(rim) < len(nxt):
        rim.append(next(j for j in nxt[rim[-1]] if j not in rim))
    # the example's mouth edge is a coarse polygon; keep every node so both parts share it exactly

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ, model = gmsh.model.occ, gmsh.model

        def poly(pts):
            t = [occ.addPoint(*p) for p in pts]
            return occ.addPlaneSurface([occ.addCurveLoop([occ.addLine(a, b) for a, b in zip(t, t[1:] + t[:1])])])

        def disc(profile, dome=None):
            """Solid of revolution about the woofer axis from (x, radius) points, upper half kept."""
            t = [occ.addPoint(x, r, zc) for x, r in profile]
            curves = [occ.addLine(a, b) for a, b in zip(t, t[1:])]
            if dome is not None:              # last point to first through ``dome``: the dust cap
                x_c, x_t = profile[-1][0], dome
                r = profile[-1][1]
                rad = (r * r + (x_c - x_t) ** 2) / (2 * (x_c - x_t))
                centre, tip = occ.addPoint(x_t + rad, 0, zc), occ.addPoint(x_t, 0, zc)
                curves += [occ.addCircleArc(t[-1], centre, tip), occ.addLine(tip, t[0])]
            else:
                curves.append(occ.addLine(t[-1], t[0]))
            face = occ.addPlaneSurface([occ.addCurveLoop(curves)])
            return [q for q in occ.revolve([(2, face)], cham, 0, zc, 1, 0, 0, math.pi) if q[0] == 3]

        def upper(shapes):
            """Whatever half the revolve gave, turn it to y >= 0."""
            occ.synchronize()
            b = np.array([occ.getBoundingBox(*s) for s in shapes])
            if b[:, 1].min() < -1:
                occ.rotate(shapes, cham, 0, zc, 1, 0, 0, math.pi / 2 if b[:, 2].min() < zc - 1 else -math.pi / 2)
            return shapes

        def stub(b, axis):
            """Quarter of a rounded slot (``SLOT_R`` corners) as a solid through its panel."""
            b = [v + (dz if i % 3 == 2 else 0) for i, v in enumerate(b)]
            size = [b[i + 3] - b[i] for i in range(3)]
            u, v = [i for i in range(3) if i != axis]
            parts = []
            for i in (u, v):                  # a cross of two boxes and four corner cylinders
                lo, d = b[:3], list(size)
                lo[i] += SLOT_R
                d[i] -= 2 * SLOT_R
                parts.append((3, occ.addBox(*lo, *d)))
            for cu in (b[u] + SLOT_R, b[u + 3] - SLOT_R):
                for cv in (b[v] + SLOT_R, b[v + 3] - SLOT_R):
                    c, d = b[:3], [0.0] * 3
                    c[u], c[v], d[axis] = cu, cv, size[axis]
                    parts.append((3, occ.addCylinder(*c, *d, SLOT_R)))
            solid = occ.fuse(parts[:1], parts[1:])[0]
            return occ.intersect(solid, [(3, occ.addBox(-1, 0, -999, 2000, 999, 2000))])[0]

        # woofer: the example's own cone, cap and magnet, on the Rev 1.03 hole
        x_cone, r_cone, x_neck, r_neck, x_cap = 202.0, 111.0, 225.5, 36.3, 213.1
        woofer = upper(disc([(cham, 0), (cham, hole_r), (x_cone, hole_r), (x_cone, r_cone), (x_neck, r_neck)], x_cap))
        magnet = upper(disc([(247.0, 0), (247.0, 90.5), (287.0, 90.5), (297.0, 62.8), (297.0, 0)]))

        bay = [(3, occ.addBox(bay0, 0, z_in, bay1 - bay0, y_in, FRONT_Z - z_in))]
        stubs = [s for b in cab["side_slots"] for s in stub(b, 0)] + [s for b in cab["rear_slots"] for s in stub(b, 2)]
        bay = occ.fuse(bay, stubs)[0]
        bay = occ.cut(bay, woofer, removeTool=False)[0]
        bay = occ.cut(bay, magnet)[0]

        # sealed chamber between the woofer baffles, less braces, rear plate and waveguide module
        room = [(3, occ.addBox(0, 0, z_in, cham, y_in, z_front - z_in))]
        plate, brace = P["Rear Speakon Plate"], P["Right Rear Brace"]
        room = occ.cut(room, [
            (3, occ.addBox(-1, -1, z_in - 1, plate[3] + 1, y_in + 2, plate[5] + dz - z_in + 1)),
            (3, occ.addBox(brace[0], -1, brace[2] + dz, brace[3] - brace[0], y_in + 2, brace[5] - brace[2]))])[0]
        room = occ.fuse(room, woofer)[0]
        wedge = [(-1, -63.8), (0, -63.8), (84.8, -41.6), (131.7, 103.0), (131.7, 120.0), (-1, 120.0)]
        gross = sum(occ.getMass(*s) for s in room)
        probe = occ.extrude([(2, poly([(x, 0, z) for x, z in wedge]))], 0, 1, 0)
        probe = [s for s in probe if s[0] == 3]
        per_mm = sum(occ.getMass(*s) for s in occ.intersect(occ.copy(room), probe)[0])
        y_w = (gross - SEALED_L * 1e6 / 4) / per_mm
        if not 60 < y_w < y_in:
            raise SystemExit(f"module height {y_w:.1f} mm is not physical; the cabinet CAD was misread")
        occ.synchronize()
        occ.remove([s for s in occ.getEntities(3) if s not in room + bay], recursive=True)
        module = [s for s in occ.extrude([(2, poly([(x, 0, z) for x, z in wedge]))], 0, y_w, 0) if s[0] == 3]
        room = occ.cut(room, module)[0]
        occ.synchronize()

        # outside skin, sharing the slot faces of the bay
        flat = [poly([(W, 0, z_back), (W, H, z_back), (W, H, FRONT_Z), (W, 0, FRONT_Z)]),
                poly([(0, H, z_back), (W, H, z_back), (W, H, FRONT_Z), (0, H, FRONT_Z)]),
                poly([(0, 0, z_back), (W, 0, z_back), (W, H, z_back), (0, H, z_back)]),
                poly([tuple(X[i][:2]) + (FRONT_Z,) for i in rim]
                     + [(0, H, FRONT_Z), (W, H, FRONT_Z), (W, 0, FRONT_Z)])]
        n_bay = len(bay)                      # the two chambers share the cone, so they are cut together
        _, fmap = occ.fragment([(2, f) for f in flat], bay + room)
        bay = [s for m in fmap[4:4 + n_bay] for s in m if s[0] == 3]
        room = [s for m in fmap[4 + n_bay:] for s in m if s[0] == 3]
        skin = sorted({s[1] for m in fmap[:4] for s in m if s[0] == 2})
        occ.synchronize()

        def box(f):
            return occ.getBoundingBox(2, f)

        def on(f, axis, value):
            b = box(f)
            return abs(b[axis] - value) < .01 and abs(b[axis + 3] - value) < .01

        def shell(vol):
            return [f for _, f in model.getBoundary(vol, oriented=False)]

        bay_f, room_f = shell(bay), shell(room)
        shared = set(bay_f) & set(skin)
        iface = {"frontinterface": [f for f in shared if on(f, 2, FRONT_Z)],
                 "sideinterface": [f for f in shared if on(f, 0, W)],
                 "rearinterface": [f for f in shared if on(f, 2, z_back)]}

        def moving(f):                        # cone, cap and surround: x between 202 and the neck
            b = box(f)
            r_max = max(b[4], b[5] - zc, zc - b[2])
            return b[0] > x_cone - .01 and b[3] < x_neck + .01 and r_max <= hole_r + .01

        lf_bay = [f for f in bay_f if moving(f)]
        lf_room = [f for f in room_f if moving(f)]

        gmsh.option.setNumber("Mesh.MeshSizeMax", max(h_box, h_air))
        gmsh.option.setNumber("Mesh.MeshSizeMin", 2)
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1)
        gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 1)
        model.mesh.setSize(model.getEntities(0), h_air)
        slot_pts = [p for f in iface["sideinterface"] + iface["rearinterface"]
                    for p in model.getBoundary([(2, f)], recursive=True)]
        cone_pts = [p for f in lf_bay + lf_room for p in model.getBoundary([(2, f)], recursive=True)]
        model.mesh.setSize(slot_pts, 11)
        model.mesh.setSize(cone_pts, 15)
        rim_xyz = X[rim]
        for _, c in model.getEntities(1):     # one element per rim edge keeps the example's nodes
            ends = [np.array(model.getValue(0, p, [])) for _, p in model.getBoundary([(1, c)], oriented=False)]
            if len(ends) == 2:
                k = [np.where(np.linalg.norm(rim_xyz - q, axis=1) < 1e-4)[0] for q in ends]
                if len(k[0]) and len(k[1]) and abs(int(k[0][0]) - int(k[1][0])) == 1:
                    model.mesh.setTransfiniteCurve(c, 2)
        model.mesh.generate(3)
        tags, xyz, _ = model.mesh.getNodes()
        idx = np.full(int(tags.max()) + 1, -1)
        idx[tags.astype(int)] = np.arange(len(tags))
        Q = xyz.reshape(-1, 3)

        def cells(dim, ents):
            k = {2: 2, 3: 4}[dim]
            return np.vstack([idx[model.mesh.getElementsByType(k, t)[1].astype(int)].reshape(-1, dim + 1) for t in ents])

        def outward(tri, vol):
            """Orient a volume's boundary triangles away from the tetrahedron behind each one."""
            owner = {}
            for t in vol:
                for skip in range(4):
                    f = tuple(sorted(np.delete(t, skip)))
                    owner[f] = t[skip]
            tri = tri.copy()
            apex = Q[[owner[tuple(sorted(t))] for t in tri]]
            a, b, c = Q[tri[:, 0]], Q[tri[:, 1]], Q[tri[:, 2]]
            flip = np.einsum("ij,ij->i", np.cross(b - a, c - a), apex - a) > 0
            tri[flip] = tri[flip][:, ::-1]
            return tri

        def facing(tri, axis, sign):
            tri = tri.copy()
            a, b, c = Q[tri[:, 0]], Q[tri[:, 1]], Q[tri[:, 2]]
            flip = np.cross(b - a, c - a)[:, axis] * sign < 0
            tri[flip] = tri[flip][:, ::-1]
            return tri

        bay_v, room_v = cells(3, [t for _, t in bay]), cells(3, [t for _, t in room])
        rest = [f for f in bay_f if f not in lf_bay and f not in shared]
        side = [(2, "LF", outward(cells(2, lf_bay), bay_v))]
        side += [(2, FEM_NAMES[n], outward(cells(2, f), bay_v)) for n, f in iface.items()]
        side += [(2, "SidePort_boundary", outward(cells(2, rest), bay_v)), (3, "SidePort", bay_v)]
        sealed = [(2, "LF", outward(cells(2, lf_room), room_v)),
                  (2, "Sealedvolume_boundary", outward(cells(2, [f for f in room_f if f not in lf_room]), room_v)),
                  (3, "Sealedvolume", room_v)]
        axis = {f: (0, 1) if on(f, 0, W) else (1, 1) if on(f, 1, H) else (2, 1 if on(f, 2, FRONT_Z) else -1) for f in skin}
        panel = {f: facing(cells(2, [f]), *axis[f]) for f in skin}
    finally:
        gmsh.finalize()

    # join the new box to the example's flare and its interface dome
    off = len(X)
    Y = np.vstack([X, Q])
    swap = np.arange(len(Y))
    for i in rim:
        d = np.linalg.norm(Q - X[i], axis=1)
        if d.min() > 1e-4:
            raise SystemExit("the new front does not meet the waveguide rim node for node")
        swap[off + int(d.argmin())] = i

    def new(fs):
        return swap[np.vstack([panel[f] for f in fs]) + off]

    outside = [(2, "wginterface", old[2, "wginterface"]),
               (2, "Front", np.vstack([flare, new([f for f in skin if on_front(panel[f], Q) and f not in shared])]))]
    outside += [(2, n, new(f)) for n, f in iface.items()]
    outside += [(2, ENCLOSURE_GROUP, new([f for f in skin if not on_front(panel[f], Q) and f not in shared]))]

    out.mkdir(parents=True, exist_ok=True)
    _write(out / "exteriorBEM.msh", Y, outside)
    _write(out / "sideportFEM.msh", Q, side)
    _write(out / "SealedVolumeFEM.msh", Q, sealed)
    _to_msh41([out / "sideportFEM.msh", out / "SealedVolumeFEM.msh"])
    (out / "waveguidthroatFEM.msh").write_bytes((dest / "bl_example/waveguidthroatFEM.msh").read_bytes())
    project = make_project(json.loads((dest / "bl_example/Multi_region_SAWMOD.blab.json").read_text(encoding="utf-8")))
    (out / "SAWMOD_Rev103.blab.json").write_text(json.dumps(project, indent=2) + "\n", encoding="utf-8")

    report = measure(out)
    report.update(module_height_mm=round(2 * y_w, 1), side_slots=cab["side_slots"], rear_slots=cab["rear_slots"],
                  woofer_hole_r_mm=hole_r, woofer_axis_z_mm=round(zc, 2), assumptions=ASSUMPTIONS)
    (out / "build_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def on_front(tri, points) -> bool:
    return bool((abs(points[tri][:, :, 2] - FRONT_Z) < 1e-6).all())


def make_project(project: dict) -> dict:
    """The example's project on the new meshes: the top slot is gone, a rear slot is new, woofers reversed."""
    text = json.dumps(project)
    text = text.replace("exteriorBEM_interface_conformed.msh", "exteriorBEM.msh")
    text = text.replace("topinterface", "rearinterface").replace("Topinterface", "Rearinterface")
    project = json.loads(text)
    for mesh in project["imported_meshes"]:
        mesh["cleaned_file"] = None
    project["channel_config_by_name"]["LF"]["polarity"] *= -1      # see ASSUMPTIONS
    project["physical_system"]["name"] = "SAWMOD Rev 1.03"
    return project


def measure(out: Path) -> dict:
    """Size, volume and join checks on the written files, not on the intent."""
    import meshio
    import numpy as np

    M = {n: meshio.read(out / f"{n}.msh") for n in
         ("exteriorBEM", "sideportFEM", "SealedVolumeFEM", "waveguidthroatFEM")}
    G = {n: _groups(m) for n, m in M.items()}

    def volume(n):
        q = M[n].points[np.vstack([c for (d, _), c in G[n].items() if d == 3])]
        v = np.einsum("ij,ij->i", q[:, 1] - q[:, 0], np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 0])) / 6
        return float(abs(v).sum()) * 4e-6

    def keys(n, g):
        return {frozenset(map(tuple, t)) for t in np.round(M[n].points[G[n][2, g]], 5)}

    skin = np.vstack(list(G["exteriorBEM"].values()))
    e = np.vstack([skin[:, [0, 1]], skin[:, [1, 2]], skin[:, [2, 0]]])
    _, inv, n = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True)
    free = M["exteriorBEM"].points[e[n[inv.ravel()] == 1]]
    open_edges = int((~((abs(free[:, :, 0]) < 1e-3).all(1) | (abs(free[:, :, 1]) < 1e-3).all(1))).sum())
    _, same = np.unique(e, axis=0, return_counts=True)    # a directed edge used twice = a flipped triangle
    p = M["exteriorBEM"].points[np.unique(np.vstack([c for (_, g), c in G["exteriorBEM"].items() if g != "wginterface"]))]
    joins = {g: keys("exteriorBEM", g) == keys("sideportFEM", h) for g, h in FEM_NAMES.items()}
    joins["wginterface"] = keys("exteriorBEM", "wginterface") == keys("waveguidthroatFEM", "INTERFACE")
    return {"width_mm": round(2 * float(p[:, 0].max()), 1), "height_mm": round(2 * float(p[:, 1].max()), 1),
            "depth_mm": round(float(np.ptp(p[:, 2])), 1), "sealed_litres": round(volume("SealedVolumeFEM"), 2),
            "side_bays_litres": round(volume("sideportFEM"), 2), "open_edges": open_edges,
            "nonmanifold_edges": int((n > 2).sum()), "flipped_edges": int((same > 1).sum()),
            "joins_exact": joins, "triangles": len(skin),
            "air_files_msh41": all((out / f"{n}.msh").read_text(encoding="ascii", errors="replace").split()[1] == "4.1"
                                   for n in ("sideportFEM", "SealedVolumeFEM", "waveguidthroatFEM"))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("fetch", "build", "all"))
    ap.add_argument("--dir", type=Path, default=DEST)
    a = ap.parse_args(argv)
    if a.action != "build":
        fetch(a.dir)
    if a.action != "fetch":
        r = build(a.dir, a.dir / "boundary_lab")
        print(json.dumps(r, indent=2))
        bad = r["open_edges"] or r["nonmanifold_edges"] or r["flipped_edges"] or not all(r["joins_exact"].values()) \
            or not r["air_files_msh41"]
        print("FAILED: the mesh is not sound" if bad else
              f"OK. In Boundary Lab: File > Open > {a.dir / 'boundary_lab' / 'SAWMOD_Rev103.blab.json'}")
        return int(bool(bad))
    return 0


if __name__ == "__main__":
    sys.exit(main())
