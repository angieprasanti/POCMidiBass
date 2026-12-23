"""BassMIDI: makes the bobbin and control-box STL files (the pickup bar and feet are in enclosed_parts.py).
Run:  python3 parts.py                      makes every part listed in PARTS
      python3 parts.py .. pickup_bobbins    makes only the parts you name, in the folder given first"""
import math, os, sys, time
import numpy as np
from csg import *

FN = 64

# ======================================================== bobbins
coil_d, coil_h = 12.0, 6.2                      # must match enclosed_parts.py
magnet_d, magnet_tol, num_bobbins = 4.0, 0.5, 8   # magnet hole = 4.0 + 0.5 mm
core_wall, flange_t = 0.5, 0.6
notch_angles = (0, 180)                         # bottom-flange lead notches: one to the front, one to the back


def bobbin():
    core_od = magnet_d + magnet_tol + 2 * core_wall
    ri, rc, rf = (magnet_d + magnet_tol) / 2, core_od / 2, coil_d / 2
    prof = [(ri, 0), (rf, 0), (rf, flange_t), (rc, flange_t), (rc, coil_h - flange_t),
            (rf, coil_h - flange_t), (rf, coil_h), (ri, coil_h)]
    b = revolve(prof, FN)
    notches = concat([xf(cube(coil_d, 0.7, flange_t + 1.01, core_od / 2 - 0.2, -0.35, -1), R(0, 0, a))
                      for a in notch_angles])
    return subtract(b, notches)


def bobbins():
    b = bobbin()
    return concat([xf(b, T((i % 4) * (coil_d + 4), (i // 4) * (coil_d + 4), 0)) for i in range(num_bobbins)])


PARTS = {
    "pickup_bobbin_single": bobbin,
    "pickup_bobbins": bobbins,
}

import enclosure_parts                  # the clamp
import enclosure_slim_parts             # the box and its lids
PARTS.update({
    "enclosure_slim_box": enclosure_slim_parts.box,
    "enclosure_slim_lid": enclosure_slim_parts.lid,
    "enclosure_slim_lid_raised": enclosure_slim_parts.lid_raised,
    "enclosure_slim_cable_clamp": enclosure_slim_parts.cable_clamp,
    "enclosure_holder_a": enclosure_parts.holder_a,
    "enclosure_holder_b": enclosure_parts.holder_b,
})

if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    names = sys.argv[2:] or list(PARTS)
    for n in names:
        t = time.time()
        ps = PARTS[n]()
        U, F = to_mesh(ps)
        bad, vol = check_mesh(U, F)
        lo, hi = U.min(0), U.max(0)
        write_stl(f"{outdir}/{n}.stl", U, F, n)
        print(f"{n:16s} tris={len(F):7d} bad_edges={bad} vol={vol:9.1f} mm3  "
              f"bbox=({lo[0]:.2f},{lo[1]:.2f},{lo[2]:.2f})..({hi[0]:.2f},{hi[1]:.2f},{hi[2]:.2f})  {time.time()-t:.1f}s",
              flush=True)
