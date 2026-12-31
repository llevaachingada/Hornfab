"""One of our one-surface bodies as a Boundary Lab project: ONE closed outside mesh with a named group per zone, left-right half model, horn and woofer as two sources on their own channels with the crossover from blend.json.
to_boundary_lab.py BODY_DIR OUT_DIR [blend.json]      BODY_DIR holds faces.npz (one_body.save). Writes OUT_DIR/speaker.msh and OUT_DIR/speaker.blab.json, both open in Boundary Lab as they are
Then:  blab project validate OUT_DIR/speaker.blab.json --json
       blab project solve OUT_DIR/speaker.blab.json --request REQUEST.json --backend beat_cuda --output NEW_DIR
Outside only: ideal stiff pistons, port shut, no box air. Project schema 10, Boundary Lab 5033c9d.
--motors: real motors on both drivers and a sealed box behind the cone. Needs the author's open pull request 98 (b4d5aa3, BEAT 0.10.0), not in a release on 2026-12-27. Woofer = maker's 12PR300 values. Horn driver = middle of our guessed 36 mm drivers, NOT a real one."""
import sys, json; from pathlib import Path; import numpy as np
SOURCES = {"throat": ("Horn driver", "horn"), "cone": ("Woofer", "woofer")}
def at_throat(sd_cm2, mmd_g, bl, fs, qms, re, le_mh, throat_mm=36.):
    """a compression driver seen from its exit: motor and moving parts scaled to a piston the size of the throat (no chamber behind the phase plug). Same trick as the DH450-8 in Boundary Lab's Multi_region_SAWMOD example [scaling inferred]"""
    n = np.pi*(throat_mm/20)**2/sd_cm2; w = 2*np.pi*fs; m = mmd_g/1e3; return dict(re_ohm=re, le_h=le_mh/1e3, bl_n_per_a=bl*n, mmd_kg=m*n*n, cms_m_per_n=1/(w*w*m)/n/n, rms_n_s_per_m=w*m/qms*n*n)
MOTORS = dict(throat=at_throat(37., 2.2, 15., 570., 3., 6.8, .05), cone=dict(re_ohm=5.4, le_h=.42e-3, bl_n_per_a=14.1, mmd_kg=.0295, cms_m_per_n=.23e-3, rms_n_s_per_m=1.4, lumped_sealed_rear_chamber=dict(enabled=True, volume_m3=.06, projected_area_m2=.0533)))
def write_msh(path, X, T, g):
    """meshio's own Gmsh 2.2 writer, metres, one named surface group per zone"""
    import meshio; N = sorted(set(g)); t = {n: i+1 for i, n in enumerate(N)}; q = np.array([t[k] for k in g], np.int32); meshio.write(path, meshio.Mesh(X, [("triangle", T)], cell_data={"gmsh:physical": [q], "gmsh:geometrical": [q]}, field_data={n: np.array([t[n], 2]) for n in N}), file_format="gmsh22", binary=False); return N
def channel(level=0., pol=1, delay=0., hp=None, lp=None):
    f = lambda kind, q: {} if not q else dict(type=kind, filter="linkwitz_riley", frequency_hz=float(q[0]), order=int(q[1])); return dict(level_db=float(level), polarity=int(pol), delay_ms=float(delay), hpf=f("highpass", hp), lpf=f("lowpass", lp))
def project(names, flt=None, name="speaker", motors=False):
    ext, mid = "region:exterior-air", "mesh:speaker"; B = [dict(id=f"boundary:{n}", name=n, region_id=ext, group=dict(mesh_id=mid, dimension=2, name=n, tag=None), kind="moving" if n in SOURCES else "rigid", parameters={}) for n in names]
    C = [dict(id=f"component:{n}", name=SOURCES[n][0], kind="electrodynamic_transducer" if motors else "ideal_velocity_source", boundary_ids=[f"boundary:{n}"], parameters=dict(motion_profile="rigid_translation", motion_axis=[0., 0., 1.], **(MOTORS[n] if motors else {}))) for n in SOURCES]
    f = flt or dict(fh=800., sh="LR4", fw=800., sw="LR4", gain=0., pol=1., delay=0.); o = lambda s: int(s[2:])
    return dict(schema_version=10, symmetry="x", stitch_exterior_meshes=False, active_generator_document_id=None, generator_documents=[], imported_meshes=[dict(name=name, source_file=f"{name}.msh", cleaned_file=None, enabled=True, scale_factor=1., translation_mm=[0, 0, 0])],
        channel_config_by_name=dict(horn=channel(f["gain"], hp=(f["fh"], o(f["sh"]))), woofer=channel(0., int(f["pol"]), f["delay"], lp=(f["fw"], o(f["sw"])))), component_channel_by_id={f"component:{n}": SOURCES[n][1] for n in SOURCES},
        project_preferences=dict(freq_min_hz=250., freq_max_hz=4000., freq_count=48, polar_angle_step_deg=5., polar_observation_distance_m=10., spherical_sampling_enabled=False),
        physical_system=dict(id="system:one-surface", name="One-surface speaker", model_version=1, metadata={}, meshes=[dict(id=mid, name=name, file=f"{name}.msh", purpose="bem_surface", scale_to_m=1., translation_m=[0., 0., 0.])], regions=[dict(id=ext, name="Exterior Air", kind="unbounded_air", density_kg_per_m3=1.21, sound_speed_m_per_s=343., mesh_ids=[mid], volume_groups=[], loss_model={})], boundaries=B, interfaces=[], components=C, excitation_ports=[dict(id=f"excitation:{n}", name=SOURCES[n][0], component_id=f"component:{n}", kind="voltage" if motors else "normal_velocity") for n in SOURCES]))
def write(body, out, blend=None, motors=False):
    z = np.load(Path(body)/"faces.npz", allow_pickle=True); out = Path(out); out.mkdir(parents=True, exist_ok=True); N = write_msh(out/"speaker.msh", z["X"], z["T"], list(map(str, z["g"]))); f = json.loads(Path(blend).read_text())["filter"] if blend else None; (out/"speaker.blab.json").write_text(json.dumps(project(N, f, motors=motors), indent=1)); return N
if __name__ == "__main__": a = [x for x in sys.argv[1:] if x != "--motors"]; print("zones:", ", ".join(write(a[0], a[1], a[2] if len(a) > 2 else None, "--motors" in sys.argv)))
