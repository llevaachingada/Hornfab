"""Does the search's own L_spk (v2: matched LR, fixed in-phase delay, five corners) rank solved 10-inch cases like the equal-budget best?"""
from best220 import *
if __name__ == "__main__":
    for n in ("X08 nominal", "X08 220/+70", "X08 220/+80", "X08 220/+90", "X04 nominal", "X04 220/+80", "X04 220/+120", "dd78 10in compact"):
        s = ss.score_case(MAIN[n]); c = s.choice; print(f"{n:20s} search L_spk {s.l_spk:.3f} at {c.xo_hz:.0f} {c.crossover_type} delay {c.relative_delay_ms:+.3f}", {k: v for k, v in s.diagnostics.items() if "sys18" in k.lower() and not isinstance(v, (dict, list))})
