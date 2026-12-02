r"""P2 add-on (owner direction 2026-12-01 00:20: "rear ~4x more coarse, as long as no inner/outer collisions").

Rear-shell coarsening calibration on the 3 mm v2p shell (the family refuses any other thickness; the mesher's
outer-wall clearance cap limits rear elements where the outer wall curves tightly, which is the collision guard).
Arms: rear 4.0 at EPW8 (screen tier, the throughput case) and EPW12, for v04 and q10; each compared with rear 1.5 at
the same EPW (native EPW8 / P2 EPW12) under the frozen criteria. Spliced into the LIVE night before the first HF job
(byte-preserving; started jobs untouched), env HORNLAB_GPU_LOCK=refuse, default runs root.

    .venv\Scripts\python.exe -B docs/evidence/p2_v11_finalists_2026-12-01/add_rear4.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_p2 as M  # noqa: E402

NF = M.ROOT / "runs" / "nights" / "p2_v11_finalists_2026-12-01.yaml"
STATE = M.ROOT / "runs" / "nights" / "p2_v11_finalists_2026-12-01" / "queue_state.json"
ANCHOR = "p2_v04__hf16_e6"
ARMS = [("v04", "e8_r4", 8.0), ("v04", "e12_r4", 12.0), ("q10", "e8_r4", 8.0), ("q10", "e12_r4", 12.0)]


def main() -> None:
    st = json.loads(STATE.read_text())
    started = set(st["done"]) | ({st["running"]} if st.get("running") else set())
    if ANCHOR in started:
        raise SystemExit(f"{ANCHOR} already started; splice point gone")
    base = M.BASE.relative_to(M.ROOT).as_posix()
    jobs, man = [], yaml.safe_load((M.BASE / "manifest.yaml").read_text())
    for case, arm, epw in ARMS:
        p = M.make(case, arm, epw, False, rear=4.0)
        rel = p.relative_to(M.ROOT).as_posix()
        man[f"p2_{case}__{arm}"] = {"config": rel, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                                    "native_hash": M.CASES[case][1], "native_run": M.CASES[case][2], "epw": epw,
                                    "rear": 4.0, "hf": False}
        jobs.append({"id": f"p2_{case}__{arm}", "kind": "command", "timeout_s": 5400, "watchdog": False,
                     "env": {"HORNLAB_GPU_LOCK": "refuse"},
                     "argv": [".venv/Scripts/hornlab-search.exe", "run", "--config", rel, "--mode", "screen",
                              "--cache-dir", f"{base}/cache", "--dataset-dir", f"{base}/dataset",
                              "--size-policy-exception", M.CASES[case][3]]})
    text = NF.read_text(encoding="utf-8")
    old = yaml.safe_load(text)
    marker = f"- id: {ANCHOR}\n"
    assert text.count(marker) == 1, "anchor not unique"
    ins = yaml.safe_dump(jobs, sort_keys=False)
    new = text.replace(marker, ins + marker)
    chk = yaml.safe_load(new)
    assert len(chk["jobs"]) == len(old["jobs"]) + len(jobs)
    assert {j["id"] for j in old["jobs"]} <= {j["id"] for j in chk["jobs"]}
    NF.write_text(new, encoding="utf-8", newline="\n")
    (M.BASE / "manifest.yaml").write_text(yaml.safe_dump(man, sort_keys=False), encoding="utf-8", newline="\n")
    print(f"{len(old['jobs'])} -> {len(chk['jobs'])} jobs; inserted before {ANCHOR}")


if __name__ == "__main__":
    main()
