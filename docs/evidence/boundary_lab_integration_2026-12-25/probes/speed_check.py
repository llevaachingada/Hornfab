import json,sys; from pathlib import Path; import numpy as np
def rd(run):
    run=Path(run); man=json.loads((run/"manifest.json").read_text()); o={}
    for r in man["results"]:
        md=json.loads((run/r["metadata_file"]).read_text()); az=np.load(run/r["arrays_file"]); d=md["diagnostics"]
        o[round(md["freq_hz"],2)]=(d["burton_miller_assembly"],d["cpu_singular_kernel"],d["timings"]["assembly_s"],d["timings"]["solve_s"],{i["id"]:az[i["key"]] for i in md["quantities"]})
    return o
a,b=rd(sys.argv[1]),rd(sys.argv[2])
for f in a:
    x,y=a[f],b[f]; k="acoustic:pressure:horizontal-polar"
    print(f"{f:8.1f} Hz | {x[0]} assembly {x[2]:.2f} s | {y[0]} assembly {y[2]:.2f} s ({x[2]/y[2]:.1f}x) | max H-cut change {np.max(abs(20*np.log10(abs(y[4][k])/abs(x[4][k])))):.5f} dB")
