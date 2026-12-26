"""PROBE. Puts a solve HornFab stored overnight (solved by HornFab's OWN engine) into a Boundary Lab project file, so it opens there with its plots and nothing to re-solve.
Uses Boundary Lab's own reader and writer. The donor file supplies the horn tab and the record layout only: every sound value is replaced by the stored one.
usage: night_to_blab.py DONOR.blab RESPONSE.npz OUT.blab"""
import copy, sys, dataclasses as dc
from types import SimpleNamespace
import numpy as np
from blab.project.package import read_package, write_package
donor, night, out = sys.argv[1:4]; project, _, ses = read_package(donor, with_results=True); z = np.load(night, allow_pickle=True); f, a = z["freqs_hz"].astype(float), z["h_angles_deg"].astype(float)
S, L = ses["solved_system"], ses["live_dataset"]; HP, VP, SP = ("acoustic:pressure:horizontal-polar", "acoustic:pressure:vertical-polar", "acoustic:pressure:sphere")
bl = lambda p: (np.conj(p) * (2j*np.pi*f[:, None]))                                       # contracts section 4, turned around: unit acceleration to unit velocity, other time sign
new = {HP: bl(z["p_h"]), VP: bl(z["p_v"]), SP: bl(z["p_balloon"])}; d = z["balloon_dirs"]; th, ph = np.arccos(np.clip(d[:, 2], -1, 1)), np.arctan2(d[:, 1], d[:, 0])
def report():                                                                               # check the conversion where donor and night overlap
    for i, hz in enumerate(S.frequencies_hz):
        j = int(np.argmin(np.abs(f - hz)))
        if abs(f[j]/hz - 1) > 1e-4: continue
        A = S.domains["observation:horizontal-polar"].coordinates["angle_deg"]; k = [int(np.argmin(np.abs(A - x))) for x in a]; q = S.quantities[HP].values[i, 0, k]/new[HP][j]; print(f"{hz:7.1f} Hz  donor over stored: level {20*np.log10(np.abs(q)).mean():+.4f} dB, spread {np.ptp(20*np.log10(np.abs(q))):.4f} dB, phase {np.degrees(np.angle(q.mean())):+.3f} deg")
report(); r0 = next(iter(L.results.values())); print("live record:", {k.name: (getattr(r0, k.name).shape if hasattr(getattr(r0, k.name), "shape") else type(getattr(r0, k.name)).__name__) for k in dc.fields(r0)}); i0 = float(r0.freq_hz); n0 = int(np.argmin(np.abs(S.frequencies_hz - i0))); ratio = r0.horizontal_pressure[0]/S.quantities[HP].values[n0, 0]; print("plot record over raw record:", np.round(ratio[:3], 6), "conj?", np.allclose(np.abs(ratio), 1, atol=1e-4))
air, c, area = 1.2041, 343.0, float(ses["acoustic_impedance_effective_areas_m2"][0]); Z = np.conj(z["z_throat"])*air*c*area; RAD = "acoustic:radiation-impedance"; n1 = int(np.argmin(np.abs(S.frequencies_hz - f[0]))); print("throat load at", f[0], "Hz: donor", np.round(S.quantities[RAD].values[n1, 0], 4), "stored", np.round(Z[0], 4))
rad, one = np.radians(a), np.ones(len(f), bool); R = float(L.polar_observation_distance_m); line = {"horizontal": np.c_[np.sin(rad), 0*rad, np.cos(rad)]*R, "vertical": np.c_[0*rad, np.sin(rad), np.cos(rad)]*R}; dom = dict(S.domains)
for p in line: k = f"observation:{p}-polar"; dom[k] = dc.replace(dom[k], coordinates={"points_m": line[p], "angle_deg": a})
dom["observation:sphere"] = dc.replace(dom["observation:sphere"], coordinates={"points_m": d*R, "r_distance_m": np.full(len(d), R), "theta_polar_rad": th, "phi_azimuth_rad": ph})
q = {k: dc.replace(v, values=(Z[:, None] if k == RAD else new[k][:, None, :]).astype(np.complex64), available_frequency_mask=one) for k, v in S.quantities.items()}
ses["solved_system"] = dc.replace(S, run_id="hornfab-" + night.split("/")[-2], provenance=dc.replace(S.provenance, backend_id="hornfab_archive", solver_options={"source": "solved overnight by HornFab's own engine"}, engine_runs=()), frequencies_hz=f, domains=dom, quantities=q, completion_mask=one, diagnostics_by_frequency=tuple({} for _ in f))
blank = lambda i: dc.replace(r0, freq_hz=float(f[i]), horizontal_spl_norm_db=np.zeros(len(a), "f4"), vertical_spl_norm_db=np.zeros(len(a), "f4"), horizontal_spl_db=np.zeros(len(a), "f4"), vertical_spl_db=np.zeros(len(a), "f4"), impedance=np.array([[Z[i].real, Z[i].imag]], "f4"), horizontal_pressure=new[HP][i][None].astype("c8"), vertical_pressure=new[VP][i][None].astype("c8"), sphere_pressure=new[SP][i][None].astype("c8"))
ses["live_dataset"] = dc.replace(L, polar_angle_deg=a.astype("f4"), sphere_r_distance_m=np.full(len(d), R, "f4"), sphere_theta_polar_rad=th.astype("f4"), sphere_phi_azimuth_rad=ph.astype("f4"), results={float(f[i]): blank(i) for i in range(len(f))})
project["project_preferences"] |= {"freq_min_hz": int(round(f[0])), "freq_max_hz": int(round(f[-1])), "freq_count": len(f)}
import os
write_package(out, project, True, SimpleNamespace(**ses)); print("wrote", out.split("/")[-1], f"{os.path.getsize(out)/1024:.0f} KB,", len(f), "frequencies, front half only: that is what HornFab stores")
