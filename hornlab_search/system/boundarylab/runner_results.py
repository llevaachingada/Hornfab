"""Run by Boundary Lab's own Python: write solves HornFab already has into Boundary Lab files that open with their plots drawn.

    <Boundary Lab's python> runner_results.py <list.json>

``list.json`` names jobs, each with ``spec`` (see runner_tabs.py), ``solve`` (.npz: f, h, v, angles, sphere, dirs, impedance, distance_m, all
already in Boundary Lab's own terms) and ``out`` (.blab). The numbers go through Boundary Lab's own result builder, one frequency at a
time, the way its window takes them from the engine. Only angles that were solved are written: HornFab keeps the front half of its arcs.
"""
import json
import sys
import traceback
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner_tabs  # noqa: E402


def session(project: dict, z, prepared, engine: str):
    """Boundary Lab's own record of a finished solve, filled with the stored numbers."""
    from blab.live import LiveSolveDataset
    from blab.solve_results.live_projection import LiveResultProjector
    from blab.solve_results.model import SolvedSystemBuilder, SolveProvenance
    from blab.channel_synthesis import channel_configs_from_payload
    from blab.project.result_io import SESSION_FIELDS
    from blab.system_contract import QuantityResult, SystemFrequencyResult

    f, ang, R = z["f"].astype(float), z["angles"].astype(np.float32), float(z["distance_m"])
    t, d = np.radians(ang.astype(float)), z["dirs"].astype(float)
    line = {"horizontal": np.c_[np.sin(t), 0 * t, np.cos(t)] * R, "vertical": np.c_[0 * t, np.sin(t), np.cos(t)] * R}
    sphere = {"r_distance_m": np.full(len(d), R, np.float32), "theta_polar_rad": np.arccos(np.clip(d[:, 2], -1, 1)).astype(np.float32),
              "phi_azimuth_rad": np.arctan2(d[:, 1], d[:, 0]).astype(np.float32)}
    domains = {x.id: x for x in (prepared.result_domains.values() if isinstance(prepared.result_domains, dict) else prepared.result_domains)}
    for k, points in line.items():
        key = f"observation:{k}-polar"
        domains[key] = replace(domains[key], coordinates={"points_m": points, "angle_deg": ang})
    domains["observation:sphere"] = replace(domains["observation:sphere"], coordinates={"points_m": d * R, **sphere})
    prepared = replace(prepared, polar_angle_deg=ang)
    ports = tuple(prepared.request.excitation_port_ids)
    build = SolvedSystemBuilder(frequencies_hz=f, excitation_ids=ports, domains=tuple(domains.values()), compiled_system=prepared.request.compiled_system,
                                provenance=SolveProvenance(backend_id="hornfab_archive", solve_kind=prepared.solve_kind.value,
                                                           solver_options={**dict(prepared.request.solver_options), "source": engine}))
    show = LiveResultProjector(prepared)
    preferences = project["project_preferences"]
    areas = domains["components:radiators"].coordinates.get("effective_area_m2")
    live = LiveSolveDataset(polar_angle_deg=ang, radiator_names=np.asarray(prepared.excitation_component_names),
                            channel_configs=channel_configs_from_payload(project["channel_config_by_name"]),
                            flat_target_normalization_enabled=False, flat_target_reference_angle_deg=float(preferences["horizontal_normalization_angle"]),
                            polar_observation_distance_m=R, exterior_sound_speed_m_per_s=343.0,
                            acoustic_impedance_effective_area_m2=None if areas is None else np.asarray(areas, float), acoustic_impedance_density_kg_per_m3=1.21,
                            sphere_r_distance_m=sphere["r_distance_m"], sphere_theta_polar_rad=sphere["theta_polar_rad"], sphere_phi_azimuth_rad=sphere["phi_azimuth_rad"])
    pressure = lambda name, v: QuantityResult(f"acoustic:pressure:{name}", "exterior_pressure", "Pa", np.asarray(v, np.complex64)[None],  # noqa: E731
                                              f"observation:{name}", ("excitation", "observation"))
    for i, hz in enumerate(f):
        got = [pressure("horizontal-polar", z["h"][i]), pressure("vertical-polar", z["v"][i]), pressure("sphere", z["sphere"][i])]
        if "impedance" in z.files:
            got.append(QuantityResult("acoustic:radiation-impedance", "radiation_impedance", "N s/m", np.asarray([z["impedance"][i]], np.complex64),
                                      "components:radiators", ("component",)))
        result = SystemFrequencyResult(float(hz), tuple(got), ports, {"phasor_convention": "exp(+i omega t)"})
        live.add(show.project(result))
        build.add(result)
    kept = {k: None for k in SESSION_FIELDS} | {
        "solved_system": build.finalize(status="completed"), "live_dataset": live, "voltage_channel_names": frozenset(),
        "acoustic_impedance_effective_areas_m2": None if areas is None else tuple(float(x) for x in areas), "acoustic_impedance_density_kg_per_m3": 1.21,
        "acoustic_impedance_sound_speed_m_per_s": 343.0, "use_final_isobar_resolution": True}
    return SimpleNamespace(**kept)


def one(job: dict) -> dict:
    from blab.headless import load_headless_project
    from blab.project.package import write_package
    from blab.system_solve import prepare_system_solve
    done = runner_tabs.main(job["spec"])
    project = load_headless_project(Path(done["project"]))
    with np.load(job["solve"], allow_pickle=False) as z:
        prepared = prepare_system_solve(project.physical_system, freq_min_hz=float(z["f"].min()), freq_max_hz=float(z["f"].max()), freq_count=len(z["f"]),
                                        observation_distance_m=float(z["distance_m"]), polar_angle_step_deg=2.5, spherical_sampling_enabled=True,
                                        spherical_sampling_points=len(z["dirs"]), component_channel_by_id=project.component_channel_by_id,
                                        backend_id="beat_cpu", symmetry_mode=project.symmetry)
        payload = json.loads(Path(done["project"]).read_text(encoding="utf-8"))
        base = Path(done["project"]).parent
        for record in (*payload["physical_system"]["meshes"], *(m for d in payload["generator_documents"] for m in d["artifact"]["meshes"])):
            for key in ("file", "mesh_path"):              # written relative to the project; the package wants to find them
                if record.get(key):
                    record[key] = str((base / record[key]).resolve())
        write_package(job["out"], payload, True, session(payload, z, prepared, job["engine"]))
    return {"ok": True, "out": job["out"]}


if __name__ == "__main__":
    answers = []
    for work in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")):
        try:
            answers.append(one(work))
        except Exception as exc:  # noqa: BLE001 - one bad horn doesn't stop the others
            answers.append({"ok": False, "out": work["out"], "message": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1800:]})
    print("ANSWER " + json.dumps(answers), flush=True)
