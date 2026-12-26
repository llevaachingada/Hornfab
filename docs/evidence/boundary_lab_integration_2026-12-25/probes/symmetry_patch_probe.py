"""PROBE. Runs in Boundary Lab's interpreter. Can a plugin ask for quarter symmetry by itself, through BL's real acceptance path?"""
import sys, time
from dataclasses import replace
from pathlib import Path
import meshio
from blab.generators import GenerationRequest
from blab.generators.application import stage_generation
from blab.generators.base import GeneratorDocument, complete_generation
from blab.generators.catalog import ProviderCatalog
from blab.generators.configuration import configuration_snapshot, project_revision
from blab.generators.resources import generated_mesh_entries
from blab.project.model import ProjectDocument, ProjectPreferencesState
root, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
cat = ProviderCatalog([root], enabled={"hornfab.horns"}); cat.scan(); src = cat.source_defaults("hornfab.horns"); backend = cat.factory("hornfab.horns", "backend")()
doc = GeneratorDocument(id="hf1", name="HornFab horn", provider_id="hornfab.horns", provider_schema_version=1, source=src, mesh_scale_factor=1.0)
proj = ProjectDocument(generator_documents=(doc,), active_generator_document_id="hf1", project_preferences=ProjectPreferencesState())
req = GenerationRequest(provider_id="hornfab.horns", document_id="hf1", mesh_name="HornFab horn", source=src, run_root=out, case_name="probe", project_revision=project_revision(proj), configuration=configuration_snapshot(proj))
plain = backend.create_session(req).generate()
def tris(path): return sum(len(c.data) for c in meshio.read(path).cells if c.type == "triangle")
for label, patch in (("no request", {}), ("asks for quarter symmetry", {"symmetry_config": {"mode": "xy"}}), ("asks for its own frequencies", {"frequency": {"freq_count": 12}}), ("asks for sphere samples", {"project_preferences": {"spherical_sampling_enabled": True}})):
    try:
        done = complete_generation(req, replace(plain, configuration_patch=patch)); got = stage_generation(proj, {}, done)
        entry = [e for e in generated_mesh_entries(got.generator_documents[0], done.result, got.symmetry)][0]
        print(f"{label:30s} accepted | project symmetry now {got.symmetry!r} | mesh the solver gets: {tris(entry.source_file)} triangles")
    except Exception as e: print(f"{label:30s} refused  | {type(e).__name__}: {str(e)[:150]}")
