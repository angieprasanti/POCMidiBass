"""Stand-in shapes for the bought parts, used by the enclosure renders (not printed).
Sizes from the Deltron 651 and Premier Cable C12984 drawings; the USB body thickness is a guess (8 mm)."""
import enclosure_parts as E
from csg import *

BLUE, BLACK, GOLDC, GREEN = (0.30, 0.45, 0.85), (0.15, 0.15, 0.17), (0.90, 0.70, 0.25), (0.35, 0.65, 0.35)


def ghosts(M, standoff_h, pcb_x0):
    w, f = E.wall, E.floor_t
    yc, zc = w + E.usbp_y, f + E.usbp_z
    out = []
    # USB-C panel cable: flange outside, body inside, then a loop of cable (just a stub here)
    out.append((cube(2.0, E.usbp_flange_w, E.usbp_flange_h, -2.0, yc - E.usbp_flange_w / 2, zc - E.usbp_flange_h / 2), BLUE))
    out.append((cube(E.usbp_body_l, 13.0, 8.0, w, yc - 6.5, zc - 4.0), BLUE))
    # DIN: flange outside, body inside
    dy, dz = w + E.din_y, f + E.din_z
    out.append((xf(cylinder(1.6, d=E.din_flange_d, fn=40), T(-1.6, dy, dz), R(0, 90, 0)), BLACK))
    out.append((xf(cylinder(E.din_depth, d=16.0, fn=40), T(w, dy, dz), R(0, 90, 0)), BLACK))
    # perfboard and the micro-B plug going into the Teensy (its socket faces the bay)
    bz = f + standoff_h
    out.append((cube(E.pcb_l, E.pcb_w, 1.6, w + pcb_x0, w + E.pcb_y0, bz), GREEN))
    tz = bz + 1.6 + 2.5 + 1.6 + 1.3
    out.append((cube(34.0, 10.0, 10.0, w + pcb_x0 - 34.0, w + 30 - 5, tz - 5), GOLDC))
    return out
