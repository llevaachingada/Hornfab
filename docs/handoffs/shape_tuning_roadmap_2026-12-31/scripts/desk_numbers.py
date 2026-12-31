"""The arithmetic behind this folder. Textbook formulas and slices of a stored wall, no solver.
    python desk_numbers.py [WALL.npy]        (needs numpy)
WALL.npy = a quarter wall as points in mm, for instance docs/evidence/field_first_2026-12-29/data/walls/w29_wall.npy
(horn B1, branch claude/eloquent-mendel-inyaoo at 8d9062ab)."""
import math, sys
import numpy as np
C, RHO = 343.0, 1.2
CONES = {"5 in": 85, "6.5 in": 132, "8 in": 215, "10 in": 345, "12 in": 530}                       # cone area, cm2


def entry():
    print("Where may a woofer enter?  quarter wave from the diaphragm, and largest horn section (circle one wavelength round)")
    for f in (475, 600, 700, 750, 1000, 1200, 1500): print(f"  {f:5d} Hz  {C / f / 4 * 1e3:4.0f} mm  {(C / f) ** 2 / 4 / math.pi * 1e4:4.0f} cm2")


def modes():
    print("First sideways mode of a flat round chamber as wide as the cone, 1.841 c / (2 pi a)")
    for n, s in CONES.items(): a = math.sqrt(s / math.pi) / 100; f = 1.8412 * C / 2 / math.pi / a; print(f"  {n:7s} {f:5.0f} Hz   over the crossover: " + ", ".join(f"{x} Hz {f / x:.2f} x" for x in (475, 600, 750, 1000, 1200, 1500)))


def port_corner(litres, cm2, n=2, wall=.012):
    """n equal ports on one chamber; end correction 0.85 r at both ends"""
    s = cm2 * 1e-4 / n; r = math.sqrt(s / math.pi); return C / 2 / math.pi * math.sqrt(n * s / (litres * 1e-3 * (wall + 1.7 * r)))


def corners():
    print("Port corner, two ports per cone, 12 mm wall")
    for n, s in CONES.items(): print(f"  {n:7s} " + " | ".join(f"gap {g} mm: " + ", ".join(f"{int(k * 100)} % {port_corner(s * g / 1e4, k * s):.0f} Hz" for k in (.07, .10, .15)) for g in (8, 12)))


def traps():
    print("A canal seen from the horn: quarter-wave trap for the treble, c / 4 L, no end correction"); print("  " + ", ".join(f"{L} mm {C / 4 / L * 1e3:.0f} Hz" for L in (8, 12, 20, 30, 50)))
    print("Air layer that rubs on a wall, sqrt(2 nu / w): " + ", ".join(f"{f} Hz {math.sqrt(2 * 1.51e-5 / 2 / math.pi / f) * 1e3:.2f} mm" for f in (100, 475, 2000)))


def air():
    print("Level at which the port air reaches 17 m/s peak, 1 m, half space")
    for n, s, m in (("2 x 8 in", 215, 2), ("2 x 10 in", 345, 2)):
        for k in (.07, .10, .15): S = m * s * k * 1e-4; print(f"  {n:9s} {int(k * 100):2d} % = {S * 1e4:3.0f} cm2: " + ", ".join(f"{f} Hz {20 * math.log10(17 / math.sqrt(2) * S * RHO * f / 2e-5):.0f} dB" for f in (50, 60, 80)))


def mouth():
    print("Beam a flat mouth can hold at most, full angle, 2 asin(3.79 / (k d))")
    for d in (281, 311, 365, 540): print(f"  {d} mm: " + ", ".join(f"{f} Hz {2 * math.degrees(math.asin(min(1, 3.79 * C / (2 * math.pi * f * d * 1e-3)))):.0f}" for f in (650, 826, 1000, 1200, 1570)))


def spacing():
    print("Woofer in the open: smallest spacing = horn B1 half height to its lip 143 mm + opening radius + strip. Null = first angle below the axis where equal, in-step sources cancel")
    for n, r in (("12 in", 141.5), ("10 in", 115.0)): print(f"  {n}: " + ", ".join(f"strip {t} mm {143 + r + t:.0f} mm" for t in (15, 35, 55)))
    print("  spacing of 0.6 to 0.75 wavelengths: " + ", ".join(f"{f} Hz {.6 * C / f * 1e3:.0f} to {.75 * C / f * 1e3:.0f} mm" for f in (700, 750, 800, 900, 1000, 1200, 1500)))
    for S in (250, 275, 300, 310, 340): print(f"  {S} mm, half a wavelength at {C / 2 / S * 1e3:.0f} Hz: " + ", ".join(f"{f} Hz " + (f"{math.degrees(math.asin(C / f / 2 / S * 1e3)):.0f} deg" if C / f / 2 / S * 1e3 < 1 else "none") for f in (475, 500, 550, 600, 700, 800)))
    print(f"  recess of 20 mm at 475 Hz: 1/{C / 475 / .02:.0f} of a wavelength; 57 mm at 1500 Hz: 1/{C / 1500 / .057:.0f}")


def steps():
    print("Wall step in wave terms, k x move")
    for f in (2000, 8000, 12699): print(f"  {f:5d} Hz: " + ", ".join(f"{m} mm {2 * math.pi * f / C * m / 1e3:.2f}" for m in (.5, 1, 1.5, 3, 10, 26)))


def section(path):
    P = np.load(path); z = P[..., 2]; tip = z.argmax(1); print("Full section of the horn, quarter wall", path.split("/")[-1])
    for zz in (60, 80, 95, 100, 120, 135, 140, 145, 150, 160, 170, 180):
        q = []
        for i, t in enumerate(tip):
            j = int(np.argmax(z[i, :t + 1] >= zz))
            if z[i, :t + 1].max() < zz or j == 0: q = None; break
            u = (zz - z[i, j - 1]) / (z[i, j] - z[i, j - 1]); q.append(P[i, j - 1, :2] + u * (P[i, j, :2] - P[i, j - 1, :2]))
        if q is None: print(f"  {zz} mm: past the shortest edge"); continue
        q = np.array(q); print(f"  {zz:3d} mm: {4 * .5 * abs(np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1])) / 100:4.0f} cm2, {2 * q[:, 0].max():.0f} wide, {2 * q[:, 1].max():.0f} high")


def openings():
    print("Horn section 60 mm from the exit: a plain 75 x 60 degree cone from a 1-inch throat " + f"{(25.4 + 120 * math.tan(math.radians(37.5))) * (25.4 + 120 * math.tan(math.radians(30))) / 100:.0f} cm2 (B1: see the last table)")


if __name__ == "__main__":
    for part in (entry, modes, corners, traps, air, mouth, spacing, openings, steps): part(); print()
    if len(sys.argv) > 1: section(sys.argv[1])
