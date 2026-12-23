"""Pieces the control box is built from: the USB-C and DIN cut-outs, the outside cable cleat, the lid maker, and the
clamp that holds the box on the BACK of the bass (holder A + holder B). enclosure_slim_parts.py makes the box itself.

Frame (assembled): x along the box length from the USB end, z = 0 is the back face of the bass; the box sits on it
(z >= 0), the body is z in [-t, 0]. The box's rim-side wall (flush with the edge of the bass body, where the clamp
goes) is y = out_w; the cable cleat is on the inboard wall, y = 0. That way the sockets point at the tail strap
button when the box is clamped to the lower edge. The clamp parts are drawn against y = 0 and turned half round by
HOLDER in enclosure_slim_parts.py. Lid lettering reads the right way up from the rim side.

Parts
  enclosure_holder_a   side plate screwed to the box's rim wall (3 x M3x10 from OUTSIDE, into nuts in the
                       box, so it comes off without opening the lids); it hangs
                       down past the box floor along the side of the body and carries two M4 nuts
  enclosure_holder_b   L-shaped jaw: its foot hooks under the FRONT face of the body, its leg slides
                       up holder A (two slots, two M4x12), matching serrations lock the height

Body thickness the clamp covers: t_min .. t_max (about 31-51 mm, 1.5 mm steps),
including any felt you put on the jaw.
"""
import math
import numpy as np
from csg import *

FN = 64

# ------------------------------------------------------------ connectors
# USB-C panel-mount cable (Premier Cable C12984 drawing). The flange lies with its 28 mm side along the
# wall (y), so it's only 8.5 mm tall. MEASURE the body just behind the flange and set usbp_cut_* to it
# + about 0.4 mm: the drawing doesn't give its thickness.
usbp_flange_w, usbp_flange_h = 28.0, 8.5
usbp_screw_dy, usbp_screw_d = 10.0, 3.4      # M3 x 12 screws, 20 mm apart, M3 nuts inside
usbp_cut_w, usbp_cut_h, usbp_cut_r = 13.6, 8.6, 1.5   # body cut-out (body is 13 mm wide)
usbp_body_l = 37.5                           # body + overmold + boot inside the wall (40.5 overall)
usbp_y, usbp_z = 14.0, 6.0                   # centre: inner y from the inboard wall, height above the floor
# 5-pin DIN (Deltron 651-0500): 16 mm hole + 3.2 mm key, 17.3 mm over the key; flange 17.85 mm;
# 18.6 mm deep behind the panel; 5/8" UNF brass hex nut (assumed up to ~21 mm across the flats)
din_y, din_z, din_tol, din_hole_d, din_key_w, din_key_reach = 47.0, 12.5, 0.2, 16.0, 3.2, 17.3
din_flange_d, din_depth = 17.85, 18.6
# outside cable cleat on the inboard long wall (y = 0), next to the connectors: two snap-in channels
# with crimp ribs. MEASURE YOUR CABLES.
cleat_usb_d, cleat_midi_d = 4.0, 6.0        # outside diameter of your USB-C cable / MIDI cable
cleat_x0, cleat_l = 12.0, 14.0               # outer x where the cleat starts, its length
cleat_z_usb, cleat_z_midi = 6.0, 16.5        # channel centres above z = 0
cleat_grip, cleat_rib_h, cleat_ribs = 0.4, 0.4, 3   # channel = cable - grip; ribs stand proud by rib_h
cleat_slot = 0.72                            # mouth width as a fraction of the channel: it snaps in
cleat_back = 1.4                             # plastic between the wall and the channels

# ------------------------------------------------------------ box
# Inner coords: x from the USB end wall, y from the inboard wall, z from the floor.
bay_l = 46.0                          # raised connector bay at the USB end (inner x 0 .. bay_l)
in_w = 60
in_h2 = 25                            # inner height of the raised bay
wall, floor_t, lid_t, lip_h = 2.2, 2.0, 2.4, 3.0
fit, hole_tol, corner_r = 0.35, 0.15, 4
pcb_l, pcb_w, pcb_inset, pcb_hole_d = 70, 50, 2.5, 1.6   # 1.6 mm pilot: M2 self-tapping
pcb_y0 = 5
x_step = bay_l                        # inner x where the raised bay ends
lid_screw_d, boss_hole_d, boss_d = 3.4, 2.6, 7
boss_x2 = (10, 28)                    # raised-lid screws (inner x)
out_w = in_w + 2 * wall
holder_h = 18.0                       # holder A reaches 0.5 mm below this height
H2 = floor_t + in_h2                  # wall top of the raised bay
X_s = wall + x_step                                          # outer x of the step
inner_r = max(0.5, corner_r - wall)

# ------------------------------------------------------------ clamp
a_t, a_w, a_bot, a_cham = 7.0, 90.0, -30.0, 3.0              # holder A: thickness, width, bottom z
a_screw_rel = (-31.0, -11.0, 18.0)                           # holder A's 3 M3s, from the box centre (x)
nut_z, nut_dx, m4_d, nut_af, nut_depth = -24.0, 16.0, 4.4, 7.3, 4.0
serr_pitch, serr_depth, serr_ridge = 1.5, 0.75, 0.7
b_t, b_w, leg_l, foot_t, foot_reach = 5.0, 56.0, 32.0, 5.0, 20.0
slot_lo, slot_hi = 5.0, 30.0                                  # slot centre range above the foot top
t_nom = 41.0                                                  # body thickness used for previews
t_min = -nut_z + slot_lo + m4_d / 2
t_max = -nut_z + slot_hi - m4_d / 2
cx_mid = 71.45                                                # holder A is drawn centred on this x
a_screw_x = tuple(cx_mid - wall + r for r in a_screw_rel)     # inner x (enclosure_slim_parts.py works out its own)
a_screw_z = 9.0                                              # clear of holder B, so the screws are always in reach
a_head_d, a_head_h = 6.6, 3.2                                # counterbore for the M3 heads
# M3 nuts in the box: slot width and thickness, post side walls, depth of the post, its top (just under the lid's lip)
nut3_w, nut3_t, nut3_side, nut3_post, nut3_top = 5.7, 2.7, 1.2, 4.0, 12.3


def rbox(l, w, h, r, x=0, y=0, z=0):
    return prism2d(rrect(l, w, r, x, y, FN), z, z + h)


def ycyl(d, y0, y1, x, z, fn=FN):
    """cylinder along +y from y0 to y1."""
    return xf(cylinder(y1 - y0, d=d, fn=fn), T(x, y1, z), R(90, 0, 0))


def xcyl(d, x0, x1, y, z, fn=FN):
    """cylinder along +x from x0 to x1."""
    return xf(cylinder(x1 - x0, d=d, fn=fn), T(x0, y, z), R(0, 90, 0))


# ------------------------------------------------------------ nuts for holder A's screws, inside the rim-side wall
def nut_posts(xs):
    """one post per screw (inner x), on the floor against the y = out_w wall. An M3 nut drops into it from above, so
    holder A goes on and off from the outside, with the lids on."""
    w = nut3_w + 2 * nut3_side
    return [cube(w, nut3_post + 0.5, nut3_top - floor_t + 0.5, wall + x - w / 2, out_w - wall - nut3_post, floor_t - 0.5)
            for x in xs]


def nut_post_cutters(xs):
    """screw hole through the wall and the post, and the nut's slot (open at the top)."""
    y = out_w - wall                                 # inside face of the wall
    z0 = a_screw_z - nut3_w / 2 / math.cos(math.pi / 6)      # the nut stands on a point, two flats against the sides
    return [union(ycyl(3.4, y - nut3_post - 1, out_w + 1, wall + x, a_screw_z),
                  cube(nut3_w, nut3_t, nut3_top - z0 + 1, wall + x - nut3_w / 2, y + 0.2 - nut3_t, z0)) for x in xs]


# ------------------------------------------------------------ connector cut-outs (USB end wall, x = 0)
def din_cutter(x_wall=0.0):
    """16 mm hole with the key slot pointing up, through the end wall at x_wall .. x_wall + wall."""
    c = cylinder(wall + 2, d=din_hole_d + din_tol, fn=FN)
    L = din_key_reach - din_hole_d / 2 + din_tol / 2
    k = cube(L, din_key_w + din_tol, wall + 2, -L, -(din_key_w + din_tol) / 2, 0)
    return xf(union(c, k), T(x_wall - 1, wall + din_y, floor_t + din_z), R(0, 90, 0))


def usbp_cutter(x_wall=0.0):
    """body cut-out (rounded rectangle, 13.6 along y x 8.6 tall) + the two M3 screw holes."""
    yc, zc = wall + usbp_y, floor_t + usbp_z
    body = xf(prism2d(rrect(usbp_cut_w, usbp_cut_h, usbp_cut_r, -usbp_cut_w / 2, -usbp_cut_h / 2, FN), 0, wall + 2),
              T(x_wall - 1, yc, zc), R(90, 0, 90))
    screws = [xcyl(usbp_screw_d, x_wall - 1, x_wall + wall + 1, yc + s * usbp_screw_dy, zc, 24) for s in (-1, 1)]
    return [body] + screws


# ------------------------------------------------------------ outside cable cleat
def _cleat_channels(x0, yw, d, z):
    """(channel cutter, rib rings) for one snap-in channel along x, mouth facing +y."""
    dch = d - cleat_grip
    yc = yw + cleat_back + dch / 2
    ch = union(xcyl(dch, x0 - 1, x0 + cleat_l + 1, yc, z, 40),
               cube(cleat_l + 2, dch, cleat_slot * dch, x0 - 1, yc, z - cleat_slot * dch / 2))
    ribs = []
    for k in range(cleat_ribs):
        xr = x0 + cleat_l * (k + 1) / (cleat_ribs + 1) - 0.5
        ring = subtract(xcyl(dch + 0.02, xr, xr + 1.0, yc, z, 40), xcyl(dch - 2 * cleat_rib_h, xr - 1, xr + 2, yc, z, 40))
        ribs.append(subtract(ring, cube(3, dch, cleat_slot * dch, xr - 1, yc, z - cleat_slot * dch / 2)))
    return ch, ribs


def cleat_depth():
    return cleat_back + max(cleat_usb_d, cleat_midi_d) - cleat_grip + 1.2


def cleat(yw, x0=None):
    """solid block on the outside of the wall at y = yw (outer face), from z = 0 up past the MIDI channel.
    Its underside sits on z = 0, so it prints with the box (open side up) with no supports."""
    x0 = cleat_x0 if x0 is None else x0
    top = cleat_z_midi + (cleat_midi_d - cleat_grip) / 2 + 2.0
    blk = rbox(cleat_l, cleat_depth() + 1.0, top, 1.0, x0, yw - 1.0, 0)
    c1, r1 = _cleat_channels(x0, yw, cleat_usb_d, cleat_z_usb)
    c2, r2 = _cleat_channels(x0, yw, cleat_midi_d, cleat_z_midi)
    blk = subtract(blk, c1)
    blk = subtract(blk, c2)
    return union(blk, concat(r1 + r2))


def _lid(x0, x1, top, holes, boss_xs, labels, round_lo, round_hi, box_l, extra_cuts=()):
    """Lid in the assembled frame (underside at z = top); x0..x1 outer extent."""
    L = x1 - x0
    plate = rbox(L, out_w, lid_t, corner_r, x0, 0, top)
    if not round_lo:
        plate = union(plate, cube(2 * corner_r, out_w, lid_t, x0, 0, top))
    if not round_hi:
        plate = union(plate, cube(2 * corner_r, out_w, lid_t, x1 - 2 * corner_r, 0, top))
    lx0 = max(x0, wall) + fit
    lx1 = min(x1, box_l - wall) - fit
    lw, ww = lx1 - lx0, in_w - 2 * fit
    lip = subtract(rbox(lw, ww, lip_h, inner_r, lx0, wall + fit, top - lip_h),
                   rbox(lw - 3.2, ww - 3.2, lip_h + 2, 0.5, lx0 + 1.6, wall + fit + 1.6, top - lip_h - 1))
    lip = subtract(lip, concat(list(extra_cuts))) if extra_cuts else lip
    body = union(plate, xf(lip, T(0, 0, 0.01)))
    cut = []
    for x in boss_xs:
        for y in (0, in_w):
            cx, cy = wall + x, wall + y
            c = union(xf(cylinder(lip_h + 1, d=boss_d + 1.2, fn=FN), T(cx, cy, top - lip_h - 0.5)),
                      xf(cylinder(lid_t + 2, d=lid_screw_d + hole_tol, fn=FN), T(cx, cy, top - 1)))
            k = (6.4 - lid_screw_d) / 1.6                     # countersink: 6.4 mm at the top face
            c = union(c, xf(cylinder(2.6, d1=lid_screw_d, d2=lid_screw_d + 2.6 * k, fn=FN),
                            T(cx, cy, top + lid_t - 1.6)))
            cut.append(c)
    for (px, py), d in holes:
        cut.append(xf(cylinder(lid_t + 2, d=d + hole_tol, fn=FN), T(wall + px, wall + py, top - 1)))
    for txt, size, x, y in labels:
        cut.append(xf(text_solid(txt, size, 0.6, "center", "center"), T(wall + x, wall + y, top + lid_t - 0.5), R(0, 0, 180)))
    return body, cut


din_nut_c = 24.5                       # DIN nut across the corners (assumed): the lid lip is notched over it


def din_lip_notch(top):
    """cut-out in the raised lid's lip where the DIN nut sits against the USB end wall."""
    return cube(6.0, din_nut_c + 1.0, lip_h + 2, wall - 1.0, wall + din_y - (din_nut_c + 1.0) / 2, top - lip_h - 1)


def step_lip_cut(top):
    """removes the low lid's lip along the step (the side lips stay): it hung over the board's edge, right
    where the Teensy's USB plug goes."""
    return cube(fit + 1.6 + 1.0, in_w - 2 * fit - 3.2, lip_h + 2, X_s - 0.5, wall + fit + 1.6, top - lip_h - 1)


# ------------------------------------------------------------ clamp parts (assembled frame)
band = 9.0     # serration-free band round each M4 screw (keeps the slots and holes off the slopes)


def _a_profile(serrated=True):
    """(y, z) outline of holder A; V-grooves on the outer face y = -a_t.
    serrated=False: the band round the M4 holes, set back to the groove bottoms."""
    top = holder_h - 0.5
    p = [(0, a_bot), (0, top), (-a_t + 1, top), (-a_t, top - 1)]
    z = 2.0
    zb = z - serr_pitch * int((z - (a_bot + a_cham + 1)) // serr_pitch)
    if serrated:
        while z - serr_pitch >= a_bot + a_cham + 1:
            p += [(-a_t, z), (-a_t + serr_depth, z - serr_pitch / 2)]
            z -= serr_pitch
        p += [(-a_t, z)]
    else:
        p += [(-a_t, z), (-a_t + serr_depth, z - serr_pitch / 2), (-a_t + serr_depth, zb + serr_pitch / 2), (-a_t, zb)]
    p += [(-a_t, a_bot + a_cham), (-a_t + a_cham, a_bot)]
    return p


def _x_bands(x0, x1):
    """[(xa, xb, serrated)] covering x0..x1, flat bands round the two M4 screws."""
    cuts = sorted([cx_mid + s * nut_dx + d for s in (-1, 1) for d in (-band / 2, band / 2)])
    xs = [x0] + cuts + [x1]
    return [(xs[i], xs[i + 1], i % 2 == 0) for i in range(len(xs) - 1)]


def _yz_prism(prof, x0, x1):
    """extrude a (y, z) outline along x from x0 to x1."""
    M = np.eye(4); M[:3, :3] = [[0, 0, 1], [1, 0, 0], [0, 1, 0]]   # (u, v, w) -> (x=w, y=u, z=v)
    return xf(prism2d(np.array(prof, float), x0, x1), M)


def holder_a_assembled():
    segs = [_yz_prism(_a_profile(ser), xa, xb) for xa, xb, ser in _x_bands(cx_mid - a_w / 2, cx_mid + a_w / 2)]
    a = segs[0]
    for sgm in segs[1:]:
        a = union(a, sgm)
    cut = []
    for x in a_screw_x:
        cut.append(union(ycyl(3.4, -a_t - 1, 1, wall + x, a_screw_z, 48),
                         ycyl(a_head_d, -a_t - 1, -a_t + a_head_h, wall + x, a_screw_z, 48)))
    hexa = circle(nut_af / 2 / math.cos(math.pi / 6), 6)
    for s in (-1, 1):
        x = cx_mid + s * nut_dx
        cut.append(union(ycyl(m4_d, -a_t - 1, 1, x, nut_z),
                         xf(prism2d(hexa, -nut_depth, 1), T(x, 0, nut_z), R(-90, 0, 0), R(0, 0, 90))))
    return subtract(a, concat(cut))      # cutters in one batch must not overlap each other


def _b_profile(t, serrated=True):
    y_in = -a_t                       # leg inner face (meets holder A's outer face)
    y_out = y_in - b_t
    p = [(y_out, -t - foot_t), (foot_reach, -t - foot_t), (foot_reach, -t - 1), (foot_reach - 1, -t),
         (y_in + 2, -t), (y_in, -t + 2)]
    # ridges: peaks must land in holder A's groove bottoms -> foot top is set by t
    z = -t + 2.5
    while serrated and z + serr_pitch <= -t + leg_l - 0.5:
        p += [(y_in, z), (y_in + serr_ridge, z + serr_pitch / 2)]
        z += serr_pitch
    p += [(y_in, z), (y_in, -t + leg_l), (y_out, -t + leg_l)]
    return p


def _xz_slot(x, t, y0, y1):
    """stadium slot in the (x, z) plane, through y0..y1."""
    st = rrect(m4_d, slot_hi - slot_lo + m4_d, m4_d / 2, x - m4_d / 2, -t + slot_lo - m4_d / 2, FN)
    M = np.eye(4); M[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]   # (u, v, w) -> (x=u, y=w, z=v)
    return xf(prism2d(st, y0, y1), M)


def holder_b_assembled(t=t_nom):
    segs = [_yz_prism(_b_profile(t, ser), xa, xb) for xa, xb, ser in _x_bands(cx_mid - b_w / 2, cx_mid + b_w / 2)]
    b = segs[0]
    for sgm in segs[1:]:
        b = union(b, sgm)
    cut = []
    for s in (-1, 1):
        x = cx_mid + s * nut_dx
        y0, y1 = -a_t - b_t - 1, -a_t + 1.5
        cut.append(_xz_slot(x, t, y0, y1))
    return subtract(b, concat(cut))


def _to_bed(ps):
    U, _ = to_mesh(ps)
    lo = U.min(0)
    return xf(ps, T(-lo[0], -lo[1], -lo[2]))


def holder_a():
    """print: inner (body-side) face on the plate, serrations up."""
    M = np.eye(4); M[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
    return _to_bed(xf(holder_a_assembled(), M))


def holder_b():
    """print on its side: the L outline flat on the plate, so layers run through the corner."""
    M = np.eye(4); M[:3, :3] = [[0, 1, 0], [0, 0, 1], [1, 0, 0]]
    return _to_bed(xf(holder_b_assembled(), M))

