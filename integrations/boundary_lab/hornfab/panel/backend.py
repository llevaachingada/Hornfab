"""Builds the horn: HornFab's own mesher makes the mesh, this hands it to Boundary Lab with the parts it needs to solve it.

The answer is a named assembly, the same kind Boundary Lab's own box plugin gives, so a horn can join a project that already
holds a box, in any order.
"""
import subprocess
from threading import Event
from uuid import uuid4

from blab.generators import GeneratedGeometry, GeneratedMesh, GenerationResponse, generated_mesh_id
from blab.generators.base import GenerationCancelledError

from . import shared

#: Since 2026-12-07 Boundary Lab takes a quarter or half horn from a plugin. Older ones need the full horn, about 4x slower.
TAKES_REDUCED = "reduced" in getattr(GeneratedGeometry, "__dataclass_fields__", {})
#: What each project symmetry lets in without a change: a mesh cut along at least the same planes.
FITS = {"off": ("off", "x", "xy"), "x": ("x", "xy"), "xy": ("xy",)}
#: A tiny quarter piece with our two surface names. See ``Session._pick``.
STEP = ("$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$PhysicalNames\n2\n2 1 \"SD1D1001\"\n2 2 \"SD1G0\"\n$EndPhysicalNames\n$Nodes\n4\n"
        "1 0 0 0\n2 .01 0 0\n3 0 .01 0\n4 .01 .01 .01\n$EndNodes\n$Elements\n2\n1 2 2 1 1 1 2 3\n2 2 2 2 2 2 4 3\n$EndElements\n")


def _parts(request, symmetry):
    """The physical side of one closed horn: rigid wall, driven throat, one velocity source, and air if there is none yet."""
    me, mesh = request.document_id + "/", generated_mesh_id(request.document_id, "horn")
    system = (request.configuration or {}).get("physical_system") or {}
    air = next((r["id"] for r in system.get("regions", []) if r["kind"] == "unbounded_air"), None)
    region, name = air or me + "exterior", request.mesh_name
    first = not any(c["id"] == me + "source" for c in system.get("components", []))

    def side(key, group, kind):
        return {"id": me + key, "name": f"{name} {key}", "region_id": region, "kind": kind,
                "group": {"mesh_id": mesh, "dimension": 2, "name": group}}

    source = {"id": me + "source", "name": f"{name} throat", "kind": "ideal_velocity_source", "boundary_ids": [me + "throat"]}
    if first:
        source["parameters"] = {"boundary_motion_weights": {me + "throat": 1.0}, "motion_profile": "uniform"}
    out = {
        "surface_assignments": {"upsert": [side("wall", "SD1G0", "rigid"), side("throat", "SD1D1001", "moving")]},
        "component_assignments": {"upsert": [source]},
        "excitation_ports": {"upsert": [{"id": me + "velocity", "name": f"{name} throat velocity",
                                         "component_id": me + "source", "kind": "normal_velocity"}]},
        "stitching_config": {"enabled": False},          # a HornFab horn is a closed body, there is no edge to sew
        "symmetry_config": {"mode": symmetry},
    }
    if first:
        # Its own channel from the start: a woofer added later needs a different crossover, and shared channels get no
        # impedance or max SPL plot.
        out["channel_config"] = {"upsert": [{"name": "horn"}]}
        out["component_channels"] = {"upsert": [{"id": me + "source", "channel": "horn"}]}
    if air is None:
        # Boundary Lab's own air on purpose. A box brings the same, and all air must match. HornFab converts exactly.
        out["regions"] = {"upsert": [{"id": region, "name": "Exterior air", "kind": "unbounded_air", "mesh_ids": [mesh]}]}
    return out


class Session:
    def __init__(self, request):
        self.request, self.stopped, self.process = request, Event(), None

    def stop(self):
        self.stopped.set()
        if self.process and self.process.poll() is None:
            self.process.terminate()

    def generate(self, *, status_callback=None, stop_requested=None):
        out = self.request.run_root.resolve() / ("hornfab_" + uuid4().hex)
        out.mkdir(parents=True)
        shared.write(out / "recipe.json", shared.recipe(dict(self.request.source)))
        if status_callback:
            status_callback("HornFab is drawing the horn")
        self.process = shared.start("mesh", out, out / "hornfab.log")
        while True:
            if self.stopped.is_set() or (stop_requested and stop_requested()):
                self.stop()
                raise GenerationCancelledError("Stopped")
            try:
                self.process.wait(0.1)
                break
            except subprocess.TimeoutExpired:
                continue
        built = shared.read(out / "built.json")
        if not built:
            raise ValueError("HornFab stopped while drawing the horn: " + shared.last_line(out / "hornfab.log"))
        if built.get("ok") is False:
            raise ValueError(built["message"])
        which, symmetry = self._pick("off" if self.request.source.get("whole") else built["symmetry"])
        if which == "step":
            (out / "step.msh").write_text(STEP, encoding="utf-8", newline="\n")
            shared.draw_again.add(self.request.document_id)
        extra = {"reduced": True} if which != "full" else {}
        geometry = GeneratedGeometry(self.request.provider_id, out, None, (), source_path=out / "recipe.json",
                                     meshes=(GeneratedMesh("horn", "bem_surface", mesh_path=out / f"{which}.msh"),),
                                     provider_metadata={"hornfab": built}, **extra)
        return GenerationResponse(self.request.request_id, geometry, _parts(self.request, symmetry))

    def _pick(self, own):
        """(mesh to hand over, project symmetry). Alone, a horn solves as small as it can. Beside other parts, their setting wins."""
        config = self.request.configuration or {}
        mine = self.request.document_id + "/"
        meshes = (config.get("physical_system") or {}).get("meshes", [])
        now = (config.get("symmetry_config") or {}).get("mode", "off")
        if not any(not str(m["id"]).startswith(mine) for m in meshes):
            reduced = TAKES_REDUCED and own != "off"
            if (own if reduced else "off") not in FITS.get(now, ()):
                # Boundary Lab checks a new mesh against the symmetry the project still has, so a half horn can't replace a
                # quarter one directly. A small piece that fits both switches the project to Off, then the panel draws again.
                return "step", "off"
            return ("reduced", own) if reduced else ("full", "off")
        if now == "off":
            return "full", "off"
        if now == own and TAKES_REDUCED:
            return "reduced", own
        raise ValueError("This horn can't join the other parts with the project's symmetry setting. Tick Whole horn in "
                         "the HornFab panel, press Meshes, set Symmetry to Off, then press Generate.")


class Backend:
    def create_session(self, request):
        return Session(request)

    def restore(self, document):
        return None                                      # Boundary Lab reopens its own saved copy without running us


def create_backend(**_options):
    return Backend()
