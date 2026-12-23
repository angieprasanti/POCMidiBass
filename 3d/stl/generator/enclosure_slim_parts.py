"""Control box that clamps to the back of the bass -> STL. The clamp (holder A / holder B), the connector
cut-outs and the cable cleat come from enclosure_parts.py.

Connectors at the USB end:
  - USB-C panel-mount cable (Premier Cable C12984): 28 x 8.5 mm flange, 2 x M3, 300 mm cable to the
    Teensy's micro-USB
  - 5-pin DIN MIDI OUT (Deltron 651-0500)
  - the outside cable cleat (USB + MIDI cables snap in, ribs grip them)
Both connectors need more height than the low section has, so the USB end is a short RAISED BAY
(29.4 mm with its lid); everything else stays 17.9 mm. The pickup cable comes straight in through a
round hole in the far end wall and is held by a screwed CRIMP CLAMP (saddle + ribbed bar) with a
cable-tie stop just inside it.

The perfboard sits on 2.0 mm standoffs and the low section is 13.5 mm tall inside. Height limit on the perfboard: about 9.5 mm above the board.

Frame (assembled), as in enclosure_parts.py: x along the box from the USB end, z = 0 is the back of the bass. The
rim-side wall (flush with the edge of the body, where the clamp goes) is y = out_w, so the sockets point at the tail
strap button when the box is clamped to the lower edge. The cable cleat is on the other long wall, y = 0.

Parts
  enclosure_slim_box          open box
  enclosure_slim_lid_raised   lid over the connector bay (with the short wall that closes the step)
  enclosure_slim_lid          lid over the perfboard
  enclosure_slim_cable_clamp  the bar of the pickup-cable crimp clamp, 2 x M3x8
  enclosure_holder_a, enclosure_holder_b   the clamp, from enclosure_parts.py

Run from 3d/stl/generator:
  python3 parts.py .. enclosure_slim_box enclosure_slim_lid enclosure_slim_lid_raised enclosure_slim_cable_clamp
"""
import math
import numpy as np
from csg import *
import enclosure_parts as E
from enclosure_parts import rbox, ycyl, xcyl, _to_bed

FN = 64
wall, floor_t, lid_t, lip_h = E.wall, E.floor_t, E.lid_t, E.lip_h
fit, hole_tol, corner_r = E.fit, E.hole_tol, E.corner_r
in_w, out_w = E.in_w, E.out_w

# ------------------------------------------------------------ heights
standoff_h = 2.0                    # perfboard standoffs (enough for the solder joints underneath)
in_h = 13.5                         # inside height of the low section
in_h2 = E.in_h2                     # raised connector bay (25): DIN nut + USB cable loop
H, H2 = floor_t + in_h, floor_t + in_h2
# ------------------------------------------------------------ length
bay_l = E.bay_l                     # connector bay at the USB end (inner x 0 .. 46)
pcb_x0, pcb_y0, pcb_l, pcb_w, pcb_inset, pcb_hole_d = bay_l + 0.5, E.pcb_y0, E.pcb_l, E.pcb_w, E.pcb_inset, E.pcb_hole_d
# pickup cable: enters through the far end wall, crimp clamp just inside, cable-tie stop inside the clamp
cable_d = 4.2                       # MEASURE YOUR CABLE (same cable as in enclosed_parts.py)
cable_y, cable_zc = 15.0, 4.5       # inner y from the inboard wall; centre height above the floor
hole_clear, flare, flare_l = 0.5, 1.0, 1.2
cc_l, cc_hw, cc_bar_t = 8.0, 10.0, 4.0           # clamp length (x), half width (y), bar thickness
cc_screw_dy, cc_pilot_d = 6.5, 2.6              # M3x8 self-tapping, through the bar into the saddle
cc_squeeze = 0.4                                # groove = cable_d - squeeze (clamped)
cc_rib_h, cc_rib_w, cc_ribs = 0.35, 1.0, 3      # crimp ribs in both grooves: they bite into the jacket
tie_l = 5.0                                     # room for the cable tie between the clamp and the board
cc_gap_wall = 3.0                               # clamp to end wall (keeps the screw heads clear of the lid lip)
in_l = pcb_x0 + pcb_l + tie_l + cc_l + cc_gap_wall
out_l = in_l + 2 * wall
X_s = wall + bay_l                              # outer x of the step
cc_x0 = in_l - cc_gap_wall - cc_l              # inner x where the clamp starts (board side)
inner_r = max(0.5, corner_r - wall)
# lid screws (inner x), on both long walls; clear of the nut posts for holder A
# holder A is centred on the box and turned half round, on the y = out_w wall
HOLDER = (T(out_l / 2, out_w, 0), R(0, 0, 180), T(-E.cx_mid, 0, 0))
a_screw_x = tuple(out_l / 2 - wall - r for r in E.a_screw_rel)
boss_x2 = E.boss_x2                             # raised lid (10, 28)
boss_x1 = (62.0, 87.2, in_l - 8.0)              # low lid (holder A's nut posts are at 48.3, 77.3, 97.3)


def _bosses(xs, top):
    out = []
    for x in xs:
        for y in (0, in_w):
            c = circle(E.boss_d / 2, FN, wall + x, wall + y)
            c = clip_halfplane(c, 0, -1, -0.01)
            c = clip_halfplane(c, 0, 1, out_w - 0.01)
            out.append(prism2d(c, floor_t - 0.5, top - 0.01))
    return out


def _rib_rings(x0, d_in):
    """thin rings (along x) that stand proud of a groove of diameter d_in by cc_rib_h: the crimp teeth."""
    out = []
    for k in range(cc_ribs):
        xr = x0 + (cc_l - cc_ribs * cc_rib_w) / (cc_ribs + 1) * (k + 1) + cc_rib_w * k
        ring = subtract(xcyl(d_in + 0.02, xr, xr + cc_rib_w, wall + cable_y, floor_t + cable_zc, 40),
                        xcyl(d_in - 2 * cc_rib_h, xr - 1, xr + cc_rib_w + 1, wall + cable_y, floor_t + cable_zc, 40))
        out.append(ring)
    return out


def _groove(x0, x1):
    return xcyl(cable_d - cc_squeeze, x0, x1, wall + cable_y, floor_t + cable_zc, 40)


def box():
    outer = intersect(rbox(out_l, out_w, H2, corner_r),
                      union(cube(X_s + 1.01, out_w + 2, H2 + 2, -1, -1, -1),   # overlaps the low block: no slot
                            cube(out_l - X_s + 1, out_w + 2, H + 1, X_s, -1, -1)))
    shell = subtract(outer, rbox(in_l, in_w, in_h2 + 1, inner_r, wall, wall, floor_t))
    feats = _bosses(boss_x2, H2) + _bosses(boss_x1, H)
    for dx in (pcb_inset, pcb_l - pcb_inset):                  # perfboard standoffs
        for dy in (pcb_inset, pcb_w - pcb_inset):
            feats.append(xf(cylinder(standoff_h + 0.5, d=5.5, fn=FN),
                            T(wall + pcb_x0 + dx, wall + pcb_y0 + dy, floor_t - 0.5)))
    # crimp-clamp saddle: a block on the floor, its top at the cable centre
    feats.append(cube(cc_l, 2 * cc_hw, cable_zc + 0.5, wall + cc_x0, wall + cable_y - cc_hw, floor_t - 0.5))
    feats += E.nut_posts(a_screw_x)
    body = union(shell, concat(feats))
    body = union(body, xf(E.cleat(0), T(2 * E.cleat_x0 + E.cleat_l, 0, 0), R(0, 0, 180)))    # on the y = 0 wall

    cut = []
    for xs, top in ((boss_x2, H2), (boss_x1, H)):
        for x in xs:
            for y in (0, in_w):
                cut.append(xf(cylinder(13, d=E.boss_hole_d, fn=FN), T(wall + x, wall + y, top - 12)))
    for dx in (pcb_inset, pcb_l - pcb_inset):
        for dy in (pcb_inset, pcb_w - pcb_inset):
            cut.append(xf(cylinder(standoff_h + 1, d=pcb_hole_d, fn=FN),
                          T(wall + pcb_x0 + dx, wall + pcb_y0 + dy, floor_t - 0.5)))
    cut += E.usbp_cutter(0.0)
    cut.append(E.din_cutter(0.0))
    # pickup cable: round hole through the far end wall, flared on the outside (no sharp edge to bend over)
    yc, zc = wall + cable_y, floor_t + cable_zc
    hole = union(xcyl(cable_d + hole_clear, out_l - wall - 1, out_l + 1, yc, zc, 48),
                 xf(cylinder(flare_l + 0.01, d1=cable_d + hole_clear, d2=cable_d + hole_clear + 2 * flare, fn=48),
                    T(out_l - flare_l, yc, zc), R(0, 90, 0)))
    cut.append(hole)
    cut.append(_groove(wall + cc_x0 - 1, wall + cc_x0 + cc_l + 1))
    cut += [xf(cylinder(cable_zc + 1, d=cc_pilot_d, fn=20), T(wall + cc_x0 + cc_l / 2, yc + s * cc_screw_dy, floor_t + 0.01))
            for s in (-1, 1)]
    cut += E.nut_post_cutters(a_screw_x)                       # holder A screws (M3, from outside)
    t2 = text_solid("PICKUP", 3.0, 0.61, "center", "bottom", z0=-0.6)
    cut.append(xf(t2, T(out_l + 0.01, yc, zc + cable_d / 2 + 1.6), R(90, 0, 90)))
    body = subtract(body, concat(cut))
    ribs = [intersect(r, cube(cc_l + 2, 2 * cc_hw, cable_zc + 0.01, wall + cc_x0 - 1, yc - cc_hw, floor_t - 0.01))
            for r in _rib_rings(wall + cc_x0, cable_d - cc_squeeze)]
    return union(body, concat(ribs))


def cable_clamp_assembled():
    """The bar: sits on the saddle, groove + ribs underneath, two M3x8 down into the saddle."""
    yc, zc = wall + cable_y, floor_t + cable_zc
    bar = rbox(cc_l, 2 * cc_hw, cc_bar_t, 1.0, wall + cc_x0, yc - cc_hw, zc)
    bar = subtract(bar, concat([_groove(wall + cc_x0 - 1, wall + cc_x0 + cc_l + 1)]
                               + [xf(cylinder(cc_bar_t + 2, d=3.4, fn=24), T(wall + cc_x0 + cc_l / 2, yc + s * cc_screw_dy, zc - 1))
                                  for s in (-1, 1)]))
    ribs = [intersect(r, cube(cc_l + 2, 2 * cc_hw, cable_d, wall + cc_x0 - 1, yc - cc_hw, zc - 0.01))
            for r in _rib_rings(wall + cc_x0, cable_d - cc_squeeze)]
    return union(bar, concat(ribs))


def cable_clamp():
    """print: flat top face down, groove up."""
    M = np.eye(4); M[1, 1] = -1; M[2, 2] = -1
    return _to_bed(xf(cable_clamp_assembled(), M))


def lid_raised_assembled():
    body, cut = E._lid(0, X_s, H2, [], boss_x2, [("USB", 3, 6, E.usbp_y), ("MIDI", 3, 6, E.din_y)], True, False,
                       box_l=out_l, extra_cuts=[E.din_lip_notch(H2)])
    skirt = cube(wall - fit, in_w - 2 * fit, H2 - H + 0.01, X_s - (wall - fit), wall + fit, H)
    return subtract(union(body, skirt), concat(cut))


def lid_assembled():
    body, cut = E._lid(X_s, out_l, H, [], boss_x1, [("BassMIDI", 7, (bay_l + in_l) / 2, in_w / 2)], False, True,
                       box_l=out_l, extra_cuts=[E.step_lip_cut(H)])
    return subtract(body, concat(cut))


def _flip(ps):
    M = np.eye(4); M[0, 0] = -1; M[2, 2] = -1                # top face on the plate
    return _to_bed(xf(ps, M))


def lid():
    return _flip(lid_assembled())


def lid_raised():
    return _flip(lid_raised_assembled())


if __name__ == "__main__":
    print(f"box outside {out_l:.1f} x {out_w:.1f} mm, {H + lid_t:.1f} mm tall with the lid, "
          f"{H2 + lid_t:.1f} mm over the connector bay ({X_s:.1f} mm long)")
    print(f"inside {in_l:.1f} x {in_w:.1f} x {in_h:.1f}; board top {standoff_h + 1.6:.1f} above the floor, "
          f"room above the board {in_h - standoff_h - 1.6:.1f} mm")
    print(f"crimp clamp x {cc_x0:.1f}..{cc_x0 + cc_l:.1f} (inner), tie zone {cc_x0 - tie_l:.1f}..{cc_x0:.1f}; "
          f"holder A M3s at {tuple(round(x, 1) for x in a_screw_x)}; lid bosses {boss_x2} / {boss_x1}")
