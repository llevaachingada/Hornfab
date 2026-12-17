"""How far forward each wall reaches (real mm from the throat): side wall, diagonal, top/bottom wall. Positive 'lead' = top/bottom reach further forward than the sides (owner 2026-12-16 10:02)."""
import sys, json, numpy as np; from pathlib import Path
R = Path(__file__).resolve().parents[1]
def lip(I):
    z = I[..., 2].max(1)-I[0, 0, 2]; p = I[np.arange(len(I)), I[..., 2].argmax(1)]; a = np.degrees(np.arctan2(p[:, 1], p[:, 0])); return a, z, p
if __name__ == "__main__":
    for f in sorted((R/"geometry_pinch/v25").glob("*.npz")):
        I = np.load(f)["inner"]; a, z, p = lip(I); g = np.interp([0, 15, 30, 45, 60, 75, 90], a, z); print(f"{f.stem:22s}", g.round(0).astype(int), "lead", round(float(z[-1]-z[0]), 1), "shape", I.shape)
