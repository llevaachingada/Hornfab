"""PROBE. Does Boundary Lab keep a HornFab identity in a saved project, even when our plugin is not installed?"""
from blab.project.model import generator_document_to_payload, generator_document_from_payload
import inspect
from blab.generators.base import GeneratorDocument
src = {"family": "OSSE", "params": {"a_deg": 37.5}, "hornfab": {"design_hash": "8443a5763be5", "brief": "osse_75x45", "run": "x", "J": 14.2}}
d = GeneratorDocument(id="hf1", name="HornFab horn", provider_id="hornfab.horns", provider_schema_version=1, source=src, mesh_scale_factor=1.0)
print(inspect.signature(generator_document_to_payload)); p = generator_document_to_payload(d, **({"absolute_paths": True} if "absolute_paths" in inspect.signature(generator_document_to_payload).parameters else {}))
b = generator_document_from_payload(p); print("identity survives save and load without the plugin installed:", b.source["hornfab"] == src["hornfab"], "| provider", b.provider_id)
