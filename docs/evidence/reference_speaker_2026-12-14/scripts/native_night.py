"""True-constriction arms (BLD-type native pinch) to 16 kHz, same runner, stop rules and speaker checks as cma_night. Goes first: the 60 deg search is paused between chunks and released at the end."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import cma_night as N
if __name__ == "__main__":
    P = N.W/"PAUSE"; N.W = N.ROOT/"runs/native_pinch_2026-12-16"; N.SL.W = N.W; N.ARMS = ("TB_native_bld", "TC_native_late"); N.NMIN = 300
    try: N.main()
    finally: N.log("native finished"); P.unlink(missing_ok=True)
