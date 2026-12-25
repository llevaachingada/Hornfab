"""Independent check: read both raw result files directly, no HornFab comparison code."""
import json, sys
from pathlib import Path
import numpy as np
ws = Path(sys.argv[1])
bl = ws/"results_from_friend"/"headless_run"; hf = ws/"hornfab_reference"/"response.npz"
man = json.loads((bl/"manifest.json").read_text())
native = json.loads((ws/"bl_handoff"/"handoff.json").read_text())["mesh"]["native"]["sha256"]
print("BL mesh sha == our native quarter mesh sha:", man["meshes"][0]["sha256"] == native)
er = man["engine_runs"][0]; w = man["worker"]
print("BL engine:", {k: er[k] for k in er if k in ("engine_version","source_revision","backend","julia_version","package_version")} or list(er)[:12])
print("BL worker keys:", {k: w[k] for k in w if "version" in k.lower() or "thread" in k.lower() or "precision" in k.lower()})
z = np.load(hf, allow_pickle=False)
f = z["freqs_hz"]; ang = z["h_angles_deg"]
meta = json.loads((hf.parent/"reference_meta.json").read_text())
print("our reference meta:", {k: meta[k] for k in list(meta)[:14]})
dm = {d["id"]: d for d in json.loads((bl/"domains.json").read_text())["domains"]}
dz = np.load(bl/"domains.npz")
al = dz[dm["observation:horizontal-polar"]["coordinates"]["angle_deg"]]
rows = []
for r in sorted(man["results"], key=lambda r: r["freq_hz"]):
    md = json.loads((bl/r["metadata_file"]).read_text()); az = np.load(bl/r["arrays_file"])
    q = {i["id"]: az[i["key"]] for i in md["quantities"]}
    i = int(np.argmin(abs(f - md["freq_hz"]))); w_ = 2*np.pi*f[i]
    out = [f[i]]
    for qid, key in (("acoustic:pressure:horizontal-polar","p_h"),("acoustic:pressure:vertical-polar","p_v")):
        b = q[qid][0]; mine = np.conj(z[key][i]*(-1j*w_))         # our unit-acceleration, exp(-iwt) -> 1 m/s, exp(+iwt)
        idx = [int(np.argmin(abs(al - a))) for a in ang]; b = b[idx]
        assert np.allclose(al[idx], ang, atol=1e-6)
        out += [np.max(abs(b-mine))/np.max(abs(b)), np.max(abs(20*np.log10(abs(b)/abs(mine)))), bool(np.array_equal(b.astype(np.complex64), mine.astype(np.complex64)))]
    rows.append(out)
print(f"{'Hz':>8} | H max rel err  H max dB  identical? | V max rel err  V max dB  identical?")
for r in rows: print(f"{r[0]:8.1f} | {r[1]:.2e}      {r[2]:.4f}    {r[3]}      | {r[4]:.2e}      {r[5]:.4f}    {r[6]}")
R = np.array([[r[1],r[2],r[4],r[5]] for r in rows]); print("worst over all:", R.max(0))
