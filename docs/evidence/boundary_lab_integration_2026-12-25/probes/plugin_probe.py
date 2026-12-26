"""Runs in Boundary Lab's interpreter. Loads the HornFab probe plugin through BL's real catalog/host path, headless."""
import json, sys, time
from pathlib import Path
from blab.generators import GenerationRequest
from blab.generators.application import stage_generation
from blab.generators.base import GeneratorDocument, complete_generation
from blab.generators.catalog import ProviderCatalog
from blab.generators.configuration import configuration_snapshot, project_revision
from blab.physical_compiler import PhysicalSystemCompiler
from blab.project.model import ProjectDocument
root, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
cat = ProviderCatalog([root], enabled={"hornfab.horns"}); pk = cat.scan()
print("catalog:", [(p.manifest.id if p.manifest else None, cat.status(p) if p.manifest else p.error) for p in pk])
backend = cat.factory("hornfab.horns", "backend")()
def generate(src):
    doc = GeneratorDocument(id="hf1", name="HornFab horn", provider_id="hornfab.horns", provider_schema_version=1, source=src, mesh_scale_factor=1.0)
    import inspect
    proj = ProjectDocument(**{k: v for k, v in dict(generator_documents=[doc], active_generator_document_id="hf1").items() if k in inspect.signature(ProjectDocument).parameters})
    req = GenerationRequest(provider_id="hornfab.horns", document_id="hf1", mesh_name="HornFab horn", source=src, run_root=out, case_name="probe", project_revision=project_revision(proj), configuration=configuration_snapshot(proj))
    t = time.time(); done = complete_generation(req, backend.create_session(req).generate(status_callback=lambda m: print("  status:", m)))
    staged = stage_generation(proj, {}, done); return staged, done, time.time() - t
src = cat.source_defaults("hornfab.horns")
staged, done, dt = generate(src)
ps = staged.physical_system
print(f"generated + staged in {dt:.1f} s; meshes {[m.name for m in ps.meshes]}; boundaries {[(b.group.name, b.kind.value) for b in ps.boundaries]}; components {[c.kind.value for c in ps.components]}")
sysm = PhysicalSystemCompiler().compile(ps); print("compiled:", type(sysm).__name__, "| solve kind", getattr(sysm, "solve_kind", None))
bad = json.loads(json.dumps(src)); bad["params"]["r0_mm"] = -5.0
try: generate(bad); print("bad shape was NOT refused")
except Exception as e: print("bad shape refused in-app with:", type(e).__name__, "-", str(e)[:200])
