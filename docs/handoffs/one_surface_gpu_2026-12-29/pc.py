"""Run sheet for the one-surface speaker on the owner's PC. Every step prints its own verdict against the numbers found in the cloud. Read README.md first.

    .venv\\Scripts\\python.exe docs\\handoffs\\one_surface_gpu_2026-12-29\\pc.py check            no graphics card: tools, files, bodies
    ... pc.py gate                 1 wall map of the tuned "tuck" on the card, compared with the cloud's map. PASS or stop
    ... pc.py fine tuck [--bands=low,mid,high,top]      the cloud's tuned body on finer meshes, 200 Hz to 12.7 kHz, against the untuned one
    ... pc.py tune tuck [--steps=2] [--mesh=14] [--from=cloud] [--hf=2] [--worst=0] [--fx=800] [--slope=48] [--name=NAME]      wall steps on the card
    ... pc.py layouts tuck235 B115 B A [--steps=3]      tune several layouts the same way, table at the end
    ... pc.py speaker NAME [--fx=800]      plain crossover (no FIR) for the steadiest beam, beam maps 250 Hz to 4 kHz
    ... pc.py report                everything found so far as one table

NAME = a layout of layouts.json, or a --name you gave. Work goes to runs\\one_surface_2026-12-29 (ignored by git), small results to results\\ next to this file.
Tuning hears the horn up to 8 kHz on a second, finer mesh. --fine=0 switches that off: then the top octaves drift. --hf = how much those top octaves count (2 = twice).
Options for every step: --backend=beat_cuda|beat_cpu   --blab="path of blab"   --julia=PATH   --threads=4
Never changes a solver, a score or an installed tool. One solve at a time, with the project's own card lock."""
import sys, json, time, subprocess, os; from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; SC = ROOT/"docs/evidence/one_surface_2026-12-27/scripts"; EV = ROOT/"docs/evidence/one_surface_tuning_2026-12-29"; WORK = ROOT/"runs/one_surface_2026-12-29"; OUT = HERE/"results"; sys.path[:0] = [str(SC), str(ROOT)]
A = [a for a in sys.argv[1:] if not a.startswith("--")]; O = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[1:] if a.startswith("--")); BACK = O.get("backend", "beat_cuda"); LAY = json.loads((HERE/"layouts.json").read_text(encoding="utf-8")); GOAL = EV/"goal.npz"; EXP = json.loads((HERE/"expected.json").read_text(encoding="utf-8")) if (HERE/"expected.json").exists() else {}
LOW = [200., 280., 400., 500., 600., 650., 700., 750., 800., 850., 900., 950., 1000., 1070., 1130., 1200.]; MID = [1350., 1500., 1700., 2000., 2300., 2600., 3000., 3400., 4000.]; HIGH = [4600., 5300., 6100., 7000., 8000.]; TOP = [9000., 10000., 11300., 12700.]
def blab():
    """command that starts Boundary Lab's command line, and the folder to start it in"""
    if "blab" in O: return O["blab"].split("|"), None
    p = ROOT/"runs/.boundary_lab/install.json"
    if p.exists(): q = json.loads(p.read_text(encoding="utf-8")); c = q["command"]; return (c[:-1] if c[-1] == "gui" else c), q.get("cwd")
    sys.exit("Boundary Lab not found. Run integrations\\boundary_lab\\install.py once, or add --blab=\"C:\\path\\python.exe|-m|blab.cli\"")
def body(name, size=20., rear=2., reach=None):
    """mesh of a layout, built once. 20 mm comes ready-made for the layouts solved in the cloud"""
    d = WORK/"bodies"/f"{name}_{size:g}"; ready = EV/"bodies"/name
    if (d/"mesh.msh").exists(): return d
    import numpy as np, one_body as ob
    if size == 20. and (ready/"faces.npz").exists(): z = np.load(ready/"faces.npz"); ob.save(d, z["X"], z["T"], z["g"].astype(str), json.loads((ready/"body.json").read_text(encoding="utf-8"))); return d
    q = LAY[name]; src = ROOT/q["horn"] if "horn" in q else ob.HOST; I, horn = ob.horn_grid(src, q.get("horn_scale", 1.)); b = ob.Body(dict(q["p"]), I); X, T, g = ob.build(b, size, rear=rear, reach=reach); c = ob.check(X, T, g, b, I); p = dict(b.p); p.pop("cap", None)
    assert c["closed"] and c["crossing_pairs"] == 0, c; f = b.facts(); assert not f.get("printed_wall_behind_the_nose_mm") or f["printed_wall_behind_the_nose_mm"] >= 8, f; assert f["basket_to_horn_air_side_mm"] >= 8, f
    ob.save(d, X, T, g, dict(shape=name, horn=horn, horn_scale=q.get("horn_scale", 1.), horn_src=str(src), size_mm=size, p=p, facts=f, throat_radius_mm=float(np.hypot(*I[:, 0, :2].T).mean()), check=c)); print(f"built {name} at {size:g} mm: {len(X)} points, wall behind the nose {f.get('printed_wall_behind_the_nose_mm')} mm, opening behind the lip {f.get('opening_behind_the_lip_mm')} mm"); return d
def loop(name, layout, size=20., steps=0, start=None, fx=800., mm=10., fine=True):
    """wall steps. fine: the horn alone is also heard from 4 to 8 kHz on a 7 mm mesh, so its top octaves stay put (--fine=0 switches it off, --fine=5 --ff=4000,5000,6300,8000,10000,12500 goes higher)"""
    import numpy as np, tune_surface as TS; cmd, cwd = blab(); ref = body(layout, size); out = WORK/"tune"/name; out.mkdir(parents=True, exist_ok=True); F = [float(v) for v in O["f"].split(",")] if "f" in O else (TS.FREQ if size > 15 or fine else TS.FREQ+[4000.]); L = TS.Loop(ref, out, GOAL, cmd, O.get("julia"), freqs=F, backend=BACK, threads=int(O.get("threads", 4)), fx=fx, slope=float(O.get("slope", 48)), mm=mm, cwd=cwd, fine=hf(layout) if fine else None, centres=TS.Body(body(layout)).c if size != 20. else None, extra=dict(fair=float(O.get("fair", .1)), calm=float(O.get("calm", .12)), worst=float(O.get("worst", 0)), hf=float(O.get("hf", 2))))
    return L.run(steps, start), out
def hf(layout):
    mm = float(O.get("fine", 7)); return (body(layout, mm, 3.5 if mm > 6 else 5., 300. if LAY[layout].get("horn_scale", 1) > 1 else 250.), [float(v) for v in O.get("ff", "4000,5000,6300,8000").split(",")]) if mm else None
def summary(q): return f"V {q['V_800_2000']:.2f}  H {q['H_800_2000']:.2f}  D {q['D_800_2000']:.2f} dB"
def moves(name):
    """layout and finished move of a name: tuned here, else the cloud's"""
    import numpy as np; m = WORK/"tune"/name/"best.json"
    if m.exists(): q = json.loads(m.read_text()); return q["layout"], np.load(WORK/"tune"/name/q["step"]/"x.npy")
    p = EV/"bodies"/name/"x.npy"; assert p.exists(), f"no finished move for {name}: tune it first"; return name, np.load(p)
def solve(d, freqs, tags=(2, 3)):
    """arcs and sphere of every driver, HornFab's own engine"""
    import numpy as np, solve_cpu as sc; from hornlab_search.system import speaker_solve as ss
    if (d/"fields.npz").exists(): return
    if BACK == "beat_cpu": be = sc.solve(d/"mesh.msh", d/"fields.npz", 0., freqs, tags=tags, threads=int(O.get("threads", 4)), balloon=512); be is not None and sc.close(); return
    r, s = ss.solve_installed(d/"mesh.msh", sc.info_of(d/"mesh.msh"), freqs, [0., 0., 0.]); np.savez_compressed(d/"fields.npz", freqs_hz=r.freqs_hz, angles_deg=r.h_angles_deg, channel_tags=np.array(r.channel_tags), pressure=r.channel_pressure.astype(np.complex64), balloon_dirs=r.balloon_dirs, balloon_pressure=r.channel_sphere_pressure.astype(np.complex64), impedance=r.impedance_matrix, tag_areas_m2=np.array([r.tag_areas_m2[t] for t in r.channel_tags]), seconds=np.full(len(freqs), s/len(freqs)), dofs=np.full(len(freqs), r.n_dof)); print(f"{d.parent.name}/{d.name}: {r.n_dof} unknowns, {len(freqs)} frequencies, {s:.0f} s", flush=True)
def fields(name, layout, x, bands=("low", "mid")):
    """a body with its move, solved band by band with a mesh that suits each"""
    import apply_move as AM, tune_surface as TS, one_body as ob, numpy as np; B = dict(low=(20., 2., None, LOW, (2, 3)), mid=(14., 2., None, MID, (2, 3)), high=(7., 3.5, 300., HIGH, (2,)), top=(5., 5., 260., TOP, (2,))); D = WORK/"speakers"/name
    for b in bands:
        size, rear, reach, F, tags = B[b]; d = D/b
        if not (d/"mesh.msh").exists():
            o = body(layout, size, rear, reach); z = np.load(o/"faces.npz"); m = json.loads((o/"body.json").read_text(encoding="utf-8")); X = z["X"] if x is None else TS.move_mesh(body(layout), o, x)[0]; q = AM.quality(X, z["T"], z["X"]); q["wall_behind_nose_mm"] = AM.thickness(X, z["T"], z["g"].astype(str)); assert q["crossing_pairs"] == 0, q; m["moved"] = q; ob.save(d, X, z["T"], z["g"].astype(str), m); print(f"{name} {b}: {len(X)} points, {q}")
        solve(d, F, tags)
    return D
def horn_table(D):
    """the horn's own beam above the crossover: angle and wobble side to side and up and down, per band"""
    import numpy as np, judge as J, blend as B; F = J.fields(D); a = F["a"]; i0 = int(np.argmin(abs(a))); o = {}
    for q, k in ((0, "H"), (1, "V")): L = 20*np.log10(abs(F["p"][:, 0, q])/abs(F["p"][:, 0, q][:, [i0]])+1e-9); d, u = B.edges(a, L); o[k] = d+u
    return F["f"], o["H"], o["V"]
def main():
    import numpy as np; w = A[0] if A else ""; OUT.mkdir(exist_ok=True); note = lambda n, q: (OUT/f"{n}.json").write_text(json.dumps(q, indent=1), encoding="utf-8")
    if w == "check":
        cmd, cwd = blab(); v = subprocess.run([*cmd, "project", "solve", "--help"], capture_output=True, text=True, cwd=cwd); ok = v.returncode == 0 and "--request" in v.stdout; print("Boundary Lab answers:" if ok else "Boundary Lab FAILS: "+(v.stderr or v.stdout)[-400:], *cmd); import tune_surface, one_body, blend, isobars, gmsh, meshio; print("scripts load"); [print(f"{n:6s} {'ready' if (EV/'bodies'/n/'faces.npz').exists() else 'will be built'}, {'tuned in the cloud' if (EV/'bodies'/n/'x.npy').exists() else 'not tuned yet'}: {q['say']}") for n, q in LAY.items()]; print("engine", BACK, "| CHECK OK" if ok else "| STOP")
    elif w == "gate":
        t = time.time(); log, _ = loop("gate", "tuck", steps=0, start=np.load(EV/"bodies/tuck/x.npy"), fine=False); q, e = log[-1], EXP["tuck"]["tuned"]; d = max(abs(q[k]-e[k]) for k in ("V_800_2000", "H_800_2000", "D_800_2000")); print(f"cloud {summary(e)} | here {summary(q)} | largest difference {d:.3f} | map took {q['seconds_solve']:.0f} s, in the cloud {e['seconds_solve']:.0f} s"); note("gate", dict(difference=d, here=q)); print("GATE PASS" if d <= .03 else "GATE FAIL: stop and report")
    elif w == "tune":
        n = O.get("name", A[1]+("_fine" if float(O.get("mesh", 20)) != 20 else "")); st = moves(A[1])[1] if O.get("from") == "cloud" else None; log, out = loop(n, A[1], float(O.get("mesh", 20)), int(O.get("steps", 3)), st, float(O.get("fx", 800)), float(O.get("mm", 10))); pick(n, A[1], log, out, note)
    elif w == "layouts":
        for n in A[1:]: log, out = loop(n, n, 20., int(O.get("steps", 3)), None, float(O.get("fx", 800))); pick(n, n, log, out, note)
        report()
    elif w == "fine":
        l, x = moves(A[1]); bands = O.get("bands", "low,mid,high,top").split(","); T = {}
        for tag, y in (("as built", None), ("tuned", x)): D = fields(f"{l}_as_built" if y is None else f"{A[1]}_tuned", l, y, bands); f, H, V = horn_table(D); T[tag] = dict(f=f.tolist(), H=H.round(1).tolist(), V=V.round(1).tolist())
        for lo, hi in ((1500, 4000), (4000, 8000), (8000, 12800)):
            for tag in T:
                k = [i for i, f in enumerate(T[tag]["f"]) if lo <= f <= hi]
                if not k: continue
                h, v = np.array(T[tag]["H"])[k], np.array(T[tag]["V"])[k]; print(f"horn alone {lo}-{hi} Hz, {tag:9s}: H {h.mean():.0f} +-{h.std():.1f}  V {v.mean():.0f} +-{v.std():.1f} degrees")
        note(f"fine_{A[1]}", T)
    elif w == "speaker":
        l, x = moves(A[1]); D = fields(A[1], l, x); fx = O.get("fx", "800"); subprocess.run([sys.executable, str(SC/"blend.py"), str(D), f"--fx={fx}"], check=True); png = OUT/f"beam_{A[1]}_{fx}.png"; subprocess.run([sys.executable, str(SC/"isobars.py"), "one", str(png), str(D)], check=True); q = json.loads((D/"blend.json").read_text()); note(f"speaker_{A[1]}_{fx}", {k: v for k, v in q.items() if not isinstance(v, list)}); print("beam maps:", png)
    elif w == "report": report()
    else: print(__doc__)
def pick(n, layout, log, out, note):
    """best solved step: smallest error, up and down counts most, the horn's own beam above 2.2 kHz counts too"""
    i = min(range(len(log)), key=lambda k: log[k]["V_800_2000"]+.7*log[k]["H_800_2000"]+.4*log[k]["D_800_2000"]+.3*(log[k].get("V_horn", 0)+log[k].get("H_horn", 0))); (out/"best.json").write_text(json.dumps(dict(layout=layout, step=f"step{i:02d}"))); note(f"tune_{n}", dict(layout=layout, best_step=i, steps=log)); print(f"{n}: start {summary(log[0])} | best is step {i}: {summary(log[i])}")
def report():
    print(f"{'name':10s} {'start':34s} {'best':34s} moved   from the cloud")
    for p in sorted(OUT.glob("tune_*.json")): q = json.loads(p.read_text()); n = p.stem[5:]; s, b = q["steps"][0], q["steps"][q["best_step"]]; e = EXP.get(n, {}).get("tuned") if (EV/"bodies"/n/"x.npy").exists() else None; print(f"{n:10s} {summary(s):34s} {summary(b):34s} {b['largest_move_mm']:4.0f} mm {summary(e) if e else ''}")
if __name__ == "__main__": main()
