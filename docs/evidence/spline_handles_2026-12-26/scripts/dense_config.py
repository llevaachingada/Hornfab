"""dense_config.py NAME [SOLVE_NO] [CONFIG_NAME]: host and best (or that solve) of a run as one-solve configs, 1/12-octave points to 12.7 kHz, mesh 8 elements per wavelength instead of 6."""
import json, sys
from pathlib import Path
import numpy as np, yaml
ROOT = Path(__file__).resolve().parents[4]; name = sys.argv[1]; pick = int(sys.argv[2]) if len(sys.argv) > 2 else None; conf = sys.argv[3] if len(sys.argv) > 3 else name
E = ROOT / "docs/evidence/spline_handles_2026-12-26/configs"
raw = yaml.safe_load((E / f"{conf}.yaml").read_text(encoding="utf8"))
keys = json.loads((ROOT / "runs/spline_handles_2026-12-26" / name / "keys.json").read_text())
rows = [json.loads(l) for l in (ROOT / "runs/spline_handles_2026-12-26" / name / "ledger.jsonl").read_text().splitlines()]
ok = [r for r in rows if r["ok"]]; best = min(ok, key=lambda r: r["F"]) if pick is None else rows[pick]
f = 12699.21 * 2 ** (-np.arange(0, 51) / 12); f = sorted({round(float(x), 2) for x in f if x > 700} | {250., 400., 560., 900.})
raw["solve"]["screen_grid"] = {"freqs_hz": f}; raw["mesh"]["epw"] = 8.0
out = ROOT / "runs/spline_handles_2026-12-26/dense"; out.mkdir(exist_ok=True)
brief = next(p for p in (E / raw["brief_file"], ROOT / raw["brief_file"]) if p.exists()).resolve()
for tag, r in (("host", ok[0]), ("best", best)):
    c = dict(raw, name=f"{name}_dense_{tag}", seed_params={**raw["seed_params"], **dict(zip(keys, r["x"]))}, brief_file=str(brief))
    (out / f"{name}_{tag}.yaml").write_text(json.dumps(c), encoding="utf8"); print(tag, r["hash"], len(f), "freqs")
