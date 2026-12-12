# B5 / WO-B2 - split-plane neutral parity (Crowe-X parent recipe)

Outcome: **ii: different arrays -> the split path is a different law/discretisation; keep it a separate identity, no equality fast path in grid.py**

- absent knob set has g_s_v: False; neutral g_s_v == g_s: True
- inner arrays absent vs neutral: exact=False max|d|=3.694822225952521e-13 max_ulp=13.0 n_diff=501
- inner arrays neutral vs neutral (second call): exact=True max|d|=0.0
- mouth absent 484.7990 x 330.1968 mm, neutral 484.7990 x 330.1968 mm
- x_span absent 207.7731 vs neutral 207.7731 mm
- mesh sha absent `e17b56289aa8237e` neutral `465c50d40994ebe3` repeat `465c50d40994ebe3`
- mesh triangles 5768 / 5800, z extent 210.765 / 210.773 mm
- rows_deterministic (same neutral twice): True

No GPU solve was run; WO-B2 needs one only under outcome (i).
