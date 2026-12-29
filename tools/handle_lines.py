"""How many lines (meridians) a horn needs for shape handles, and at which angles around the axis. CPU only, advice only.

    .venv\\Scripts\\python.exe tools/handle_lines.py --h 80 --v 50
    .venv\\Scripts\\python.exe tools/handle_lines.py --h 80 --v 50 --mouth 414 280 --corners tight --fmax 16000
    .venv\\Scripts\\python.exe tools/handle_lines.py --h 80 --v 50 --symmetry half --v-up 25 --v-down 35

Angles are measured around the horn axis: 0 = side (H), 90 = top (V). Guide, reasons and sources:
docs/knowledge/typologies/handle_lines_guide.md. Generators can import ``corner_angle``, ``line_angles`` and ``weights``.
"""
from __future__ import annotations

import argparse

import numpy as np

SOUND_MM_S = 343e3
SYMMETRY = ("axi", "square", "quarter", "half", "none")


def corner_angle(h_deg: float, v_deg: float) -> float:
    """Corner of a rectangular H x V coverage window (full angles), degrees around the axis."""
    return float(np.degrees(np.arctan2(np.tan(np.radians(v_deg) / 2), np.tan(np.radians(h_deg) / 2))))


def mouth_corner(width_mm: float, height_mm: float) -> float:
    """Corner of the mouth's bounding box. Prefer this once the horn exists."""
    return float(np.degrees(np.arctan2(height_mm, width_mm)))


def corner_along(share, corner_deg: float):
    """Angle of the diagonal at ``share`` of the wall length: 45 at the round driver exit, the corner from half way on."""
    t = np.clip(np.asarray(share, float) / 0.5, 0.0, 1.0)
    return 45.0 + (corner_deg - 45.0) * t * t * (3 - 2 * t)


def section_angle(phi, corner_deg):
    """Stretched angle (radians): 0 at H, 45 degrees exactly at the corner, 90 degrees at V."""
    return np.arctan2(np.sin(phi), np.tan(np.radians(corner_deg)) * np.cos(phi))


def line_angles(n: int, corner_deg: float) -> list[float]:
    """``n`` lines from H to V. Odd n puts one exactly on the corner."""
    if n < 1:
        raise ValueError("need at least one line")
    if n == 1:
        return [0.0]
    psi = np.linspace(0, np.pi / 2, n)
    out = np.degrees(np.arctan2(np.sin(psi) * np.tan(np.radians(corner_deg)), np.cos(psi)))
    return [float(x) for x in out]


def weights(phi, n: int, corner_deg):
    """Blend of ``n`` lines at angle ``phi`` (radians), shape phi.shape + (n,). Smooth, mirror-symmetric at H and V, sums to one,
    1 on its own line and 0 on the others. With n = 3 and corner 45 it is the law of record_handles_v1."""
    psi = section_angle(np.asarray(phi, float), corner_deg)
    if n == 1:
        return np.ones(psi.shape + (1,))
    nodes, order = np.linspace(0, np.pi / 2, n), 2 * np.arange(n)
    return np.cos(psi[..., None] * order) @ np.linalg.inv(np.cos(nodes[:, None] * order))


def lines_heard(radius_mm: float, f_hz: float) -> int:
    """Most lines per quarter whose finest pattern still travels as sound in a round duct of this radius.
    A pattern with m lobes around the axis needs k x radius above the first zero of J_m'; n lines carry m up to 2 (n - 1)."""
    from scipy.special import jnp_zeros
    kr, n = 2 * np.pi * f_hz / SOUND_MM_S * radius_mm, 1
    while n < 20 and jnp_zeros(2 * n, 1)[0] <= kr:
        n += 1
    return n


def radius_for(n: int, f_hz: float) -> float:
    """Smallest mean radius (mm) at which ``n`` lines per quarter are worth having."""
    from scipy.special import jnp_zeros
    return 0.0 if n < 2 else float(jnp_zeros(2 * (n - 1), 1)[0] * SOUND_MM_S / (2 * np.pi * f_hz))


def recommend(h: float, v: float, *, symmetry="quarter", corners="round", mouth=None, v_up=None, v_down=None) -> dict:
    """Lines and angles for the outer half of the horn. ``v_up`` / ``v_down`` are half angles for a horn without top-bottom symmetry."""
    if symmetry not in SYMMETRY:
        raise ValueError(f"symmetry must be one of {SYMMETRY}")
    if symmetry == "axi":
        return dict(lines=1, angles=[0.0], corner=None, why="same shape all the way round")
    if symmetry == "square":
        n = 2 if corners == "round" else 3
        return dict(lines=n, angles=[float(x) for x in np.linspace(0, 45, n)], corner=45.0, why="H and V alike: by symmetry the diagonal is exactly 45")
    per = 3 if corners == "round" else 5
    if symmetry == "quarter":
        c = mouth_corner(*mouth) if mouth else corner_angle(h, v)
        return dict(lines=per, angles=line_angles(per, c), corner=c, why="corner from the " + ("mouth" if mouth else "H and V goals"))
    up, down = corner_angle(h, 2 * (v_up or v / 2)), corner_angle(h, 2 * (v_down or v / 2))
    half = [-x for x in line_angles(per, down)[:0:-1]] + line_angles(per, up)
    if symmetry == "half":
        return dict(lines=len(half), angles=half, corner=(up, down), why="top and bottom differ: each has its own corner")
    full = sorted({round(x % 360, 6) for x in half} | {round((180 - x) % 360, 6) for x in half})
    return dict(lines=len(full), angles=full, corner=(up, down), why="no symmetry: lines all the way round")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--h", type=float, required=True, help="horizontal coverage goal, full angle")
    ap.add_argument("--v", type=float, required=True, help="vertical coverage goal, full angle")
    ap.add_argument("--mouth", type=float, nargs=2, metavar=("WIDTH", "HEIGHT"), help="mm; used instead of the goals once known")
    ap.add_argument("--symmetry", choices=SYMMETRY, default="quarter", help="quarter = left-right and top-bottom alike")
    ap.add_argument("--corners", choices=("round", "tight"), default="round", help="tight = superellipse exponent above about 3.5")
    ap.add_argument("--v-up", type=float, help="half angle above the axis")
    ap.add_argument("--v-down", type=float, help="half angle below the axis")
    ap.add_argument("--fmax", type=float, default=12700.0)
    a = ap.parse_args(argv)
    r = recommend(a.h, a.v, symmetry=a.symmetry, corners=a.corners, mouth=a.mouth, v_up=a.v_up, v_down=a.v_down)
    print(f"{r['lines']} lines at " + ", ".join(f"{x:.0f}" for x in r["angles"]) + f" degrees around the axis ({r['why']})")
    if a.symmetry in ("quarter", "half", "none"):
        cs = r["corner"] if isinstance(r["corner"], tuple) else (r["corner"],)
        print("diagonal along the wall (0, 25, 50 % and more of its length): " + " | ".join(", ".join(f"{float(corner_along(s, c)):.0f}" for s in (0, .25, .5)) for c in cs))
        print(f"up to {a.fmax:.0f} Hz the sound can use " + ", ".join(f"{n} lines per quarter from {radius_for(n, a.fmax):.0f} mm mean radius" for n in (2, 3, 5)))
        print("listen (score or guard) at the same angles, not only at 0 and 90")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
