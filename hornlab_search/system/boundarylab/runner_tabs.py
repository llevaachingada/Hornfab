"""Run by Boundary Lab's own Python: draw several generator tabs into one project, with their channels, and save it.

    <Boundary Lab's python> runner_tabs.py <spec.json>

``spec.json``: ``out`` (the .blab.json to write), ``folder`` (for the meshes), ``plugins`` (the plugin folder), ``tabs`` (id, name,
provider_id, source, translation_mm), ``channels`` (name -> settings), ``component_channels``, ``component_parameters``, ``sources``
(component -> prescribed-source parameters), ``region_loss`` (region -> material), ``preferences`` and ``box_air``. With ``box_air`` false the box is only its outside: the
cone moves as an ideal stiff piston and the port is shut, which is how HornFab models a woofer.

Uses the same calls Boundary Lab's window makes when Generate is pressed. The answer is one JSON line. Standard library and blab only.
"""
import json
import sys
import traceback
from dataclasses import replace
from pathlib import Path


def outside_only(payload: dict, box: str) -> dict:
    """The compiled system without the air inside the box ``box``. Returns the changed physical system."""
    system = payload
    inner = {r["id"] for r in system["regions"] if r["kind"] == "bounded_air"}
    gone = {b["id"] for b in system["boundaries"] if b["region_id"] in inner}
    used = {m for r in system["regions"] if r["id"] not in inner for m in r["mesh_ids"]}
    system["regions"] = [r for r in system["regions"] if r["id"] not in inner]
    system["meshes"] = [m for m in system["meshes"] if m["id"] in used]
    system["interfaces"] = []
    system["boundaries"] = [{**b, "kind": "rigid"} if b["kind"] == "interface" else b for b in system["boundaries"] if b["id"] not in gone]
    for c in system["components"]:
        if c["id"] == box + "/driver":
            cone = next(b for b in c["boundary_ids"] if b not in gone)
            c.update(kind="ideal_velocity_source", boundary_ids=[cone], parameters={"motion_profile": "rigid_translation", "motion_axis": [0, 0, 1]})
    for p in system["excitation_ports"]:
        if p["component_id"] == box + "/driver":
            p["kind"] = "normal_velocity"
    return system


def main(spec: dict) -> dict:
    from blab.generators import GenerationRequest
    from blab.generators.application import stage_generation
    from blab.generators.base import complete_generation
    from blab.generators.catalog import ProviderCatalog
    from blab.generators.configuration import configuration_snapshot
    from blab.physical_compiler import PhysicalSystemCompiler
    from blab.physical_model import physical_system_from_dict, physical_system_to_dict
    from blab.project.io import PROJECT_SCHEMA_VERSION, write_project_file
    from blab.project.model import ProjectDocument, generator_document_to_payload, new_generator_document

    catalog = ProviderCatalog([spec["plugins"]], enabled=sorted({t["provider_id"] for t in spec["tabs"]}))
    catalog.scan()
    project, generated = None, {}
    for tab in spec["tabs"]:
        manifest = catalog.package(tab["provider_id"]).manifest
        document = replace(new_generator_document(tab["name"], provider_id=tab["provider_id"], provider_schema_version=manifest.source_schema_version,
                                                  source=dict(tab["source"])),
                           id=tab["id"], mesh_scale_factor=float(manifest.mesh_scale_factor), mesh_translation_mm=tuple(float(x) for x in tab["translation_mm"]))
        project = ProjectDocument((document,), document.id) if project is None else replace(
            project, generator_documents=(*project.generator_documents, document))
        request = GenerationRequest(provider_id=tab["provider_id"], document_id=document.id, mesh_name=tab["name"], source=document.source,
                                    run_root=Path(spec["folder"]), case_name=tab["name"], configuration=configuration_snapshot(project))
        response = catalog.factory(tab["provider_id"], "backend")().create_session(request).generate()
        done = complete_generation(request, response)
        project = stage_generation(project, generated, done)
        generated[document.id] = done.result
    system = physical_system_to_dict(project.physical_system)
    for c in system["components"]:
        c["parameters"] = {**(c.get("parameters") or {}), **(spec.get("component_parameters") or {}).get(c["id"], {})}
        c["parameters"] = (spec.get("sources") or {}).get(c["id"], c["parameters"])
    for r in system["regions"]:
        r["loss_model"] = (spec.get("region_loss") or {}).get(r["id"], r.get("loss_model") or {})
    if not spec.get("box_air", True):
        system = outside_only(system, spec["box"])
    compiled = PhysicalSystemCompiler().compile(physical_system_from_dict(system), symmetry_mode=project.symmetry)
    path = write_project_file(Path(spec["out"]), {
        "schema_version": PROJECT_SCHEMA_VERSION, "active_generator_document_id": spec["tabs"][0]["id"],
        "generator_documents": [generator_document_to_payload(d, absolute_paths=True) for d in project.generator_documents],
        "imported_meshes": [], "stitch_exterior_meshes": False, "symmetry": project.symmetry, "physical_system": system,
        "channel_config_by_name": spec["channels"], "component_channel_by_id": {**project.component_channel_by_id, **spec["component_channels"]},
        "project_preferences": spec["preferences"]})
    return {"ok": True, "project": str(path), "meshes": {m.id: str(m.file) for m in compiled.meshes}, "ports": [p.id for p in compiled.excitation_ports]}


if __name__ == "__main__":
    try:
        answer = main(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    except Exception as exc:  # noqa: BLE001 - HornFab shows the reason
        answer = {"ok": False, "message": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1500:]}
    print("ANSWER " + json.dumps(answer), flush=True)
