"""V-10/V-11: canonical record and Jacobian cost on FAV-001 (read-only)."""
import time
from pathlib import Path

from hornlab_search.config import load_config
from hornlab_search.design.space import DesignSpace
from hornlab_search.geometry.record import record_for_design
from hornlab_search.geometry import sensitivity
from hornlab_search.explorer import launchpad as L
from hornlab_search.explorer import query as Q

KEY = "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0"

t0 = time.perf_counter()
snap = Q.load_snapshot(Path("."))
src = L._source(Path("."), snap, KEY)
cfg = load_config(src[1])
t1 = time.perf_counter()
space = DesignSpace.from_config(cfg)
design = space.seed
t2 = time.perf_counter()
rec = record_for_design(design, cfg)
t3 = time.perf_counter()
x0 = sensitivity.seed_unit(space)
jac = sensitivity.jacobian(space, cfg, x0)
t4 = time.perf_counter()
steps = sensitivity.feasible_steps(space, cfg, x0)
t5 = time.perf_counter()

print("cfg_source:", src[1])
print("snap+source+load_config_s:", round(t1 - t0, 3))
print("space+design_s:", round(t2 - t1, 3))
print("record_s:", round(t3 - t2, 3), "record type:", type(rec).__name__)
print("jacobian_s:", round(t4 - t3, 3), "knobs:", len(space.keys()))
print("feasible_steps_s:", round(t5 - t4, 3))
print("jacobian attrs:", sorted(a for a in dir(jac) if not a.startswith("_")))
print("design hash:", getattr(design, "design_hash", None) or getattr(design, "hash", None))
