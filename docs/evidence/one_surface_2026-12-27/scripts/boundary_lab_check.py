"""Gate: does Boundary Lab give the same answer as our engine on a one-surface body? Writes the project, lets Boundary Lab validate and solve it, compares both drivers in both planes, and with real motors also the throat load and the driver's motion.
boundary_lab_check.py BODY_DIR WORK_DIR BLAB JULIA [--f=500,800,1200] [--motors]
BODY_DIR = a solved band folder of speaker.py (faces.npz, fields.npz, body.json). BLAB = the blab command of a Boundary Lab install, JULIA = its Julia, set up once with: python -m beat_engine --backend cpu --julia JULIA instantiate
--motors needs the author's open pull request 98. On a machine with an NVIDIA card add --backend=beat_cuda. Compared at our stored frequencies only."""
import sys, json, subprocess, shutil; from pathlib import Path; HERE = Path(__file__).resolve().parent; [sys.path.insert(0, str(p)) for p in (HERE, HERE.parents[3])]; import numpy as np, to_boundary_lab as T; from hornlab_search.system.boundarylab import dialect as D
RHO, C, V = 1.21, 343., 2.83                                                    # Boundary Lab's own air and drive voltage
def request(F, a):
    s, c, o = 10*np.sin(np.radians(a)), 10*np.cos(np.radians(a)), 0*a; return dict(schema_version=1, frequencies_hz=F, include_project_observations=False, probes=[dict(id=n, coordinate_frame="project", points_m=np.c_[p].tolist()) for n, p in (("h", (s, o, c)), ("v", (o, s, c)))], retain=[])
def run(cmd): r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True); assert r.returncode == 0, r.stdout[-1500:]+r.stderr[-1500:]; return r.stdout
if __name__ == "__main__":
    A = [x for x in sys.argv[1:] if not x.startswith("--")]; opt = dict(x[2:].split("=") for x in sys.argv if x.startswith("--") and "=" in x); motors = "--motors" in sys.argv; body, work, blab, julia = Path(A[0]), Path(A[1]), A[2], A[3]; F = [float(x) for x in opt.get("f", "500,800,1200").split(",")]
    z = np.load(body/"fields.npz"); a = z["angles_deg"]; i0 = int(np.argmin(abs(a))); T.write(body, work, None, motors); (work/"request.json").write_text(json.dumps(request(F, a))); P = work/"speaker.blab.json"; q = json.loads(run([blab, "project", "validate", P, "--json"])); print("validated by Boundary Lab, engine", q.get("backend_id")); out = work/"run"
    if out.exists(): shutil.rmtree(out)                                          # our own folder from an earlier check
    run([blab, "project", "solve", P, "--request", work/"request.json", "--backend", opt.get("backend", "beat_cpu"), "--julia-executable", julia, "--julia-threads", "4", "--output", out]); worst = 0.; near = abs(a) <= 60
    for i, f in enumerate(F):
        d = np.load(out/"frequencies"/f"{i:06d}.npz"); k = int(np.argmin(abs(z["freqs_hz"]-f))); assert abs(z["freqs_hz"][k]-f) < .5, f"{f} Hz is not among our stored frequencies"
        h, v = [n for n, x in d.items() if x.shape == (2, len(a))][-2:]           # probes come last, in the order asked for
        if not motors:
            for c, n in ((0, "horn"), (1, "woofer")):
                for j, (key, pl) in enumerate(((h, "H"), (v, "V"))): r = np.ravel(D.pressure_from_bl(d[key][c][None], np.array([f]), RHO))/z["pressure"][k, c, j]; e = float(abs(20*np.log10(abs(r[near]))).max()); worst = max(worst, e); print(f"{f:5.0f} Hz {n:6s} {pl}: largest difference within 60 degrees {e:.4f} dB, phase on axis {np.degrees(np.angle(r[i0])):+.2f} deg")
        else:
            import judge as J; r0 = json.loads((body/"body.json").read_text())["throat_radius_mm"]/1e3; S = float(z["tag_areas_m2"][0]); S = S if S > .75*np.pi*r0*r0 else 2*S; M = T.MOTORS["throat"]; w = 2*np.pi*f; ours = np.conj(z["impedance"][k, 0, 0]*w/(1j*J.RHOC)); n = list(d); load = d[n[0]].ravel()[0]/(RHO*C*S); Ze = M["re_ohm"]+1j*w*M["le_h"]; Zm = M["rms_n_s_per_m"]+1j*w*M["mmd_kg"]+1/(1j*w*M["cms_m_per_n"]); u = V*M["bl_n_per_a"]/Ze/(Zm+M["bl_n_per_a"]**2/Ze+RHO*C*S*ours); b = d[n[1]].ravel()[0]
            e = abs(20*np.log10(abs(b)/abs(u))); worst = max(worst, e); print(f"{f:5.0f} Hz throat load {load.real:.2f} {load.imag:+.2f}i, ours {ours.real:.2f} {ours.imag:+.2f}i | driver motion {e:.3f} dB from our own circuit | horn {20*np.log10(abs(d[h][0, i0])*10/2e-5):.1f} dB and woofer {20*np.log10(abs(d[h][1, i0])*10/2e-5):.1f} dB at 2.83 V, 1 m")
    print(f"WORST {worst:.4f} dB", "PASS" if worst < .05 else "FAIL")
