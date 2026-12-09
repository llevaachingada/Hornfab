"""Which briefs/objective versions/distances the archive holds, and how many rows each the default ranks."""
import json
from collections import Counter, defaultdict
from common import *
s = snap(); c = descriptors(s)
T = {t["tier_root"]: t for t in s.tiers}
print("tier keys", list(s.tiers[0].keys()))
can = s._cols["canonical_j"]
tab = defaultdict(lambda: [0, 0, 0, "", "9"]); byday = defaultdict(lambda: [0, 0]); ver = defaultdict(lambda: [0, 0]); sup=defaultdict(lambda:[0,0])
for i, o in enumerate(s.obs):
    if o.get("dup_of") or o.get("exclusion"): continue
    t = T.get(o["run"]) or {}
    v = t.get("objective_version"); b = t.get("brief") or "(none)"
    d = (o.get("features") or {}).get("distance_m")
    r = tab[(str(v), str(b), d)]; r[0] += 1; r[1] += np.isfinite(can[i]); r[2] += np.isfinite(c["h_mean"][i])
    day = o["run"].replace("runs/", "")[:8]; r[3] = max(r[3], day); r[4] = min(r[4], day)
    byday[day if day.isdigit() else "named"][0] += 1; byday[day if day.isdigit() else "named"][1] += np.isfinite(can[i])
    ver[str(v)][0] += 1; ver[str(v)][1] += np.isfinite(can[i])
    sup[str(d)][0]+=1; sup[str(d)][1]+=np.isfinite(c["h_mean"][i])
L = ["version | brief | dist | eligible | ranked by default | supports 700-8k | first-last"]
for k, r in sorted(tab.items(), key=lambda x: -x[1][0]):
    L.append(f"{k[0]} | {k[1]} | {k[2]} | {r[0]} | {r[1]} | {r[2]} | {r[4]}-{r[3]}")
(HERE / "02_coverage.txt").write_text("\n".join(L), encoding="utf-8")
print("by version eligible/ranked", dict(ver)); print("support by distance", dict(sup))
print("since 1130", {k: v for k, v in sorted(byday.items()) if k >= "20261128"})
print("\n".join([l for l in L if l.startswith("11")][:45]))
