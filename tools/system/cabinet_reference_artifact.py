"""Convert the solved 10in_28L cabinet-only reference into the component artifact registry.

The raw solve is `system_runs/cabinet_reference_10in_28L` (cone tag 3 + port tag 4, prescribed
unit axial acceleration, exact cabinet mesh and installed observation frame/grid).  This tool
uses the core `component_from_cabinet_fields` seam (one-time acceleration->velocity conjugation,
cone channel as the woofer pressure, port preserved in provenance only) and writes the
`hornfab-component-artifact-v1` manifest + NPZ under `system_runs/component_artifacts/`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
DEFAULT_RAW = REPO / "system_runs" / "cabinet_reference_10in_28L"
DEFAULT_DIR = REPO / "system_runs" / "component_artifacts"
ARTIFACT_NAME = "cabinet_10in_28L_reference"


def build(raw_dir: Path, out_dir: Path) -> dict:
    from hornlab_search.system import component_assembly as CA

    raw_dir = Path(raw_dir).resolve()
    out_dir = Path(out_dir).resolve()
    record = json.loads((raw_dir / "case.json").read_text(encoding="utf-8"))
    if record.get("status") != "solved":
        raise SystemExit("raw cabinet reference is not solved")
    z = np.load(raw_dir / "fields.npz")
    fields = {k: z[k] for k in z.files if k != "meta"}
    meta = json.loads(str(z["meta"].item())) if "meta" in z.files else {}
    fields["meta"] = meta
    observation = {
        "distance_m": float(record["distance_m"]),
        "n_angles": int(record["mesh"].get("angle_count", 73)),
        "balloon_n": int(record["balloon_points"]),
        "balloon_layout": meta.get("balloon_layout"),
        "angle_convention": meta.get("angle_convention"),
        "frame_origin_m": list(record["frame_origin_m"]),
        "grid_id": record.get("grid_id"),
        "angles_deg": [int(73)],
    }
    component = CA.component_from_cabinet_fields(
        fields=fields,
        box=str(record["box"]),
        box_parameters=record["box_parameters"],
        cone_channel_tag=int(record["component_channel_tag"]),
        port_channel_tag=int(record["port_channel_tag"]),
        source_tags=record["source_tags"],
        source_motion=str(record["source_motion"]),
        termination=CA.CABINET_TERMINATION_PRESCRIBED,
        cabinet_mesh_sha256=str(record["cabinet_mesh_sha256"]),
        stored_native=True,
        grid_id=record.get("grid_id"),
        n_frequencies=int(record["n_frequencies"]),
        frequency_grid_sha256=record.get("frequencies_sha256"),
        observation=observation,
        frame_origin_policy="frozen_nominal",
        origin_xyz_m=record["frame_origin_m"],
        origin_kind=CA.ORIGIN_KIND_ASSEMBLY,
        design_hash=None,
        driver_id=None,
        distance_m=float(record["distance_m"]),
        warnings=[
            "matching-source cabinet-only BEM reference: exact 10in_28L exterior mesh, cone tag 3 "
            "and port tag 4 prescribed unit axial acceleration, no horn geometry",
            "cone channel 3 is the woofer trace; port channel 4 is preserved in provenance only "
            "and is not added to the cone trace",
            "converted once from solver-native unit acceleration exp(-iwt) to canonical exp(+jwt) "
            "velocity basis; relative preview only, not calibrated electrical sensitivity",
        ],
    )
    manifest = CA.write_component_artifact(out_dir, component=component, name=ARTIFACT_NAME)
    manifest_payload = json.loads(Path(manifest).read_text(encoding="utf-8"))
    return {
        "ok": True,
        "manifest": str(manifest),
        "component_id": component.get("component_id"),
        "field_sha256": manifest_payload["field"]["sha256"],
        "cabinet_identity": component["artifact"].get("cabinet_identity"),
        "origin_xyz_m": record["frame_origin_m"],
        "origin_kind": CA.ORIGIN_KIND_ASSEMBLY,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", default=str(DEFAULT_RAW))
    ap.add_argument("--out", default=str(DEFAULT_DIR))
    ap.add_argument("--name", default=ARTIFACT_NAME)
    args = ap.parse_args(argv)
    print(json.dumps(build(Path(args.raw), Path(args.out)), indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
