"""Print the fixed / constrained / free comparison. Usage: summarise_alignment.py ALIGNMENT.json"""
import collections, json, sys
import numpy as np
from scipy.stats import spearmanr
A = [a for a in json.load(open(sys.argv[1])) if "error" not in a]
for m in ("fixed", "fixed_at_900", "constrained", "free"):
    r = [a[m] for a in A if a[m]]
    c = lambda k: dict(collections.Counter(x[k] for x in r))
    print(f"{m:13s} n={len(r)} L {np.median([x['l_spk'] for x in r]):.3f} seated {np.median([x['cancellation_floor_db']['seated'] for x in r]):.1f} dB "
          f"+/-20 {np.median([x['cancellation_floor_db']['sys18_contract'] for x in r]):.1f} dB ripple {np.median([x['on_axis_ripple_db'] for x in r]):.2f} "
          f"SYS18@20 {dict(collections.Counter(x['sys18_20']['status'][:6] for x in r))} fc {c('fc_hz')} {c('slope')} gain {c('horn_gain_db')}")
B = [a for a in A if a["constrained"]]
print("admissible cases", len(B), "of", len(A), "; horn rank fixed vs constrained rho %.2f" % spearmanr([a["fixed"]["l_spk"] for a in B], [a["constrained"]["l_spk"] for a in B]).statistic)
