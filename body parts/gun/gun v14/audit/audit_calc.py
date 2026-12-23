"""Numbers behind audit.md for the v14.1 concept. Prints every result; needs numpy only.

Frame (mm): x from muzzle (0) to butt, y up from the flame barrel axis, z to the gun's left.
"""
import math

import numpy as np

LY = 93.0                                   # launcher axis height


def tank_litres(r, length, floor_y, slot_half=15.0, wall=0.0):
    """Confetti volume above the 60 degree V-walls inside a tube of inner radius r."""
    n = 1200
    z, y = np.meshgrid(np.linspace(-r, r, n), np.linspace(-r, r, n))
    k = math.tan(math.radians(60))
    lift = wall / math.cos(math.radians(60))
    above = y > np.maximum(floor_y, floor_y + k * (np.abs(z) - slot_half) + np.where(np.abs(z) > slot_half, lift, 0))
    area = ((z**2 + y**2 < r * r) & above).sum() * (2 * r / (n - 1)) ** 2
    return area, area * length / 1e6


def segment(r, d):
    """Area of the circle part lying more than d below the centre."""
    a = math.acos(d / r)
    return r * r * (a - math.sin(a) * math.cos(a))


def fin(k, od, idia, dist, h=15.0):
    """Share of the tip temperature rise left at dist (mm) along a long tube that is heated at its tip."""
    p, a = math.pi * od / 1e3, math.pi / 4 * (od**2 - idia**2) / 1e6
    return math.exp(-math.sqrt(h * p / (k * a)) * dist / 1e3)


def liquid_limit(fill, inlet_y, r=32.5, length=180.0):
    """Nose-down angle where liquid reaches the vapour inlet at the head end of a level can."""
    ys = np.linspace(-r, r, 4001)
    frac = np.cumsum(np.sqrt(np.maximum(r * r - ys**2, 0)))
    level = ys[np.searchsorted(frac / frac[-1], fill)]
    return math.degrees(math.atan2(inlet_y - level, length / 2))


if __name__ == "__main__":
    for r, w, tag in ((38.0, 0.0, "concept, 4 mm wall, no wall thickness on the V"), (39.4, 2.0, "CAD, 2.6 mm wall, 2 mm V-walls")):
        a, v = tank_litres(r, 273, -14.7 if r == 38 else -13.3, wall=w)
        print(f"tank {tag}: {a:.0f} mm2 x 273 = {v:.3f} L")
    print(f"air channel r38: {segment(38, 15.7):.0f} mm2, r39.4: {segment(39.4, 15.7):.0f} mm2")
    print(f"intake: 7 slots x 2 sides x 5 x 18 = {7*2*5*18}, x 28 = {7*2*5*28}; fan mouth {math.pi*24**2:.0f} mm2")
    for name, k in (("mild steel", 50), ("stainless 304", 16)):
        for part, d in (("front sight", 92), ("gas block", 186), ("handguard", 230)):
            f = fin(k, 25, 22, d)
            print(f"{name}: {part} at {d} mm keeps {f*100:.0f}% of tip rise -> {35+f*300:.0f} C if the tip stays at 335 C")
    for fill in (0.82, 0.5, 0.25):
        print(f"can {fill*100:.0f}% full: liquid reaches the head at {liquid_limit(fill, 25):.0f} deg nose-down")
    for y in (51, 135):
        print(f"flame tip to launcher nose at y {y}: plume touches when nose-down angle > {math.degrees(math.atan2(210, y)):.0f} deg")
    print("can side exit height for door edge at 75 deg, bore r 37.1:", round(37.1 * (1 + math.sin(math.radians(75))), 1))
    print("valve 76 tall in receiver, inside height -36.5..42.5 =", 79.0, "-> spare", 3.0)
    print("battery bay depth", 59.5 - 5 - 50, "mm spare; width", 36 - 5 - 20)
