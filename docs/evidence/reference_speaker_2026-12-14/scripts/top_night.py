"""Top-octave arms T50/T60 (16 kHz), same runner and stop rules as cma_night; waits until the position batch has finished."""
import sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import cma_night as N
if __name__ == "__main__":
    P = N.W/"positions.log"; N.W = N.ROOT/"runs/topoctave_cma_2026-12-16"; N.SL.W = N.W; N.ARMS = ("T50_topoctave_cma", "T60_topoctave_cma"); end = float((N.W/"deadline.txt").read_text())
    while time.time() < end and "positions finished" not in P.read_text(encoding="utf8", errors="replace") and not (N.W/"STOP").exists(): time.sleep(15)
    N.main()
