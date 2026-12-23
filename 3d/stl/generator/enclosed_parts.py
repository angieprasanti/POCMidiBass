"""Two-piece pickup bar: the LID carries everything (bobbin bores, solder holes, the signal wire channel, the
COMMON bus groove and junction hole, cable chamber); the BASE is a flat cover underneath, with the toothed cradle that
grips the cable -> STL.
Run:  python3 enclosed_parts.py [lid base ears feet shims]   (writes ../pickup_*.stl)
  lid  - prints open side down, as exported: the open face sits on the bed, the
         roof bridges over the bores and channels. NO supports
  base - flat cover, floor down, posts, pegs, keeper ridges and cable cradle up. NO supports
  ears - the two removable ears, flat. NO supports
Narrow version (22 Dec): 18.7 mm wide. Each bobbin has two solder holes, tucked into the gaps between the bores
(solid plastic between hole and bore): SIGNAL towards the back on the cable side, COMMON towards the front on the
other side. BACK: a wire channel for the cable's five signal cores, right behind the bores. FRONT: a shallow groove
for ONE bare 22 AWG bus wire that links the five COMMON holes and ends in the junction hole, where the
cable's COMMON core is soldered. Six screws: four at the ends, two between the coils in the middle.
The foot ears are separate parts: each is held by two more M2 screws into the lid's back edge. The base's keeper ridge rises into the back channel: it locates the base and
holds the cores in.
"""
import math
import os
import sys
import numpy as np
from csg import *

FN = 48
num_strings, spacing, fb_radius = 5, 17.6, 241.3   # five string coils, no hum coil
coil_d, coil_h = 12.0, 6.2
tube_clear, tube_wall, tube_gap = 0.1, 1.2, 4.0  # tube id = flange + 2 x clear (slide fit); gaps face front/back
base_extra = 0.5                                # base made 0.5 mm thicker by sitting the coils 0.5 mm lower in the
                                                 # lid (the B and G coils had 0.56 mm of air under them): same total height
floor_t, wall_t, corner_r = 1.5 + base_extra, 1.2, 2.0   # floor_t = base plate; walls 1.2 = 3 lines of a 0.4 nozzle
lid_t, lid_clear, post_clear = 0.6, 0.05, 0.05   # roof 0.6 = 3 layers of 0.2 (2 is the minimum for a bridge)
roof_extra = 0.12                                # one more 0.12 mm layer of roof over B, E, D and G. Not over A, the
                                                 # highest point, so the bar gets no taller
screw_in, pilot_d, pilot_l = 3.2, 1.6, 4.2       # screw_in = end screws, distance from the bar's edges. M2x6 reach 4 mm
csk_d, csk_h = 4.2, 0.95
wire_w = 1.4                                     # the cable's own cores (up to 1.1 mm over the insulation), stacked
recess = 0.8                                     # base pockets under the rail and the back lane: room for the joints
end_l = 11.4                                    # B coil's centre -> end of the bar
feet = True
# the cable enters through the end wall into a chamber where its cores fan out: five into the back channel, COMMON
# to the junction hole. Sharp teeth in the base and a cable tie hold it, so a pull never reaches a joint
cable_d = 4.2                                     # MEASURE YOUR CABLE with calipers and set cable_d to it
                                                  # (4.2 = the 6-core screened cable in the shopping list)
cable_shift = 1.2                                 # cable sits this much in front of the coils' centre line, to clear the foot
flare, flare_l = 0.8, 2.0                         # cable exit opens out by 0.8 mm over the last 2 mm: no sharp
                                                  # edge for the cable to bend over (bend relief)
# The BASE grips: it prints groove up, so its teeth come out sharp. They are steep on the chamber side and slope towards
# the mouth, so they bite harder when the cable is pulled out. The lid only presses the cable down with a smooth saddle.
tooth_bite, tooth_side, tooth_l, tooth_pitch, base_teeth = 0.45, 0.2, 1.1, 1.5, 4   # bite at the bottom / at the sides
                                                  # (for a 4.2 mm cable's thin jacket; a 6 mm cable can take 0.7, 0.35)
lid_press = 0.3                                   # the lid's saddle squeezes the cable down by this much
# cradle: walls on the base up to the cable's centre line. Their 45 degree backs let the lid print without support
cradle_top, cradle_clear = 0.6, 0.15              # flat on top of the walls; gap between the walls and the lid
# cable tie (2.5 mm wide) round the jacket, just inside the end wall: too big to be pulled out through the cable's channel
tie_w, tie_t = 2.5, 1.1                           # strap width and thickness
tie_recess, tie_room = 1.0, 3.5                   # pocket in the base under the strap: depth, length along the bar
core_slot_w, core_slot_d = 1.4, 2.5               # COMMON core: junction hole -> chamber
notch_w, notch_d = 1.0, 1.2                       # bared end of a signal core: channel -> solder hole, below the face
screw_wall = 1.0                                  # least plastic between the front wall's slot and the front end screw
chamber_l = 8.0                                    # chamber for the cable tie and a loop of slack in each core
grip_l = 8.5                                       # toothed channel + flared mouth, chamber -> end of the bar
# in the solid plastic between the coils: M2 screws in the two middle gaps (E-A, A-D) so the base can't be pried off
# along its length, and locating pegs on the base in the two outer gaps (B-E, D-G), which press into the lid's face.
mid_screw_gaps, peg_gaps = (1, 2), (0, 3)
peg_d, peg_h, peg_hole_d, peg_hole_depth = 3.0, 2.5, 3.1, 2.9
foot_in, ear_w = 7.0, 10.8
ear_arm, ear_clear, ear_hole_d = 2.5, 0.1, 2.3   # arm along the bar's back edge; gap to the bar; holes for the M2 screws
ear_screw_z, ear_pilot_l = 4.5, 4.0              # M2x6 through the arm: 3.5 mm of thread. Clear of the coil bores
m3_clear = 3.4
wheel_d, wheel_h, wheel_knurl = 10.5, 3.4, 24
nut_af, nut_h = 5.6, 2.5
pad_t, pad_pilot = 2.4, 2.7
pad_csk_d = 6.2
pad_in, pad_out, pad_front, pad_back = 6.5, 7.5, 5.0, 5.5

sag = lambda x: fb_radius - math.sqrt(fb_radius ** 2 - x * x)
half_span = (num_strings - 1) / 2 * spacing
tube_id = coil_d + 2 * tube_clear
tube_od = tube_id + 2 * tube_wall

# lanes, front -> back: wall | bus groove (over the COMMON holes) | bobbin bore | solid | signal wire channel | wall
hole_d, hole_depth = 1.8, 3.0                   # solder holes: lead end + wire end sit in, solder on top
com_dx, com_dy = -4.1, -6.9                     # COMMON hole, from its coil's centre (1 mm of solid plastic to the bore)
sig_dx, sig_dy = 6.0, 5.3                       # signal hole, same. The two are nearly opposite, like the bobbin's notches
bus_dy = -7.3                                   # bus wire line
chan_gap = 1.0                                  # solid plastic: bore -> signal wire channel
coil_y = -(com_dy - hole_d / 2) + wall_t        # front edge is y = 0
rail_yc, cpad_yc = coil_y + com_dy, coil_y + sig_dy     # COMMON and signal solder holes
bus_y = coil_y + bus_dy
wire_y0 = coil_y + tube_id / 2 + chan_gap
wire_y1 = wire_y0 + wire_w
depth = wire_y1 + wall_t
rail_y0 = wall_t
cable_y = coil_y - cable_shift

coil_x = lambda i: -half_span + i * spacing
inner_drop = max(sag(abs(coil_x(i)) + coil_d / 2) - sag(abs(coil_x(i))) for i in range(1, num_strings - 1))
Z0 = coil_h + sag(half_span) + inner_drop + lid_clear - base_extra   # roof underside at the centre (z = 0: base top / lid's open face)
zu = lambda x: Z0 - sag(x) if abs(x) <= half_span else Z0 - sag(half_span)
zflat = zu(half_span + 1)
roof_t = lambda x: lid_t + roof_extra * min(1.0, max(0.0, (abs(x) - 7.0) / 4.0))   # blends in between A and its neighbours
# each coil is pushed up against the roof by a post on the base: post height = lowest roof point over the flange - coil
post_z = lambda i: min(zu(x) for x in np.linspace(coil_x(i) - coil_d / 2, coil_x(i) + coil_d / 2, 41)) - coil_h - post_clear
z_bot = -floor_t
h_mid = 3.781                                   # ear underside (kept from the earlier lids, so the feet work the same)

ring_x1 = coil_x(num_strings - 1) + tube_od / 2
com_x, sig_x = (lambda i: coil_x(i) + com_dx), (lambda i: coil_x(i) + sig_dx)
x_min = round(coil_x(0) - end_l, 1)
chamber_x0 = ring_x1 + 0.6                      # the cable chamber starts just past the G coil
chamber_x1 = chamber_x0 + chamber_l
x_max = round(chamber_x1 + grip_l, 1)
xb0, xb1 = com_x(0) - 1.6, chamber_x1 + 1.0     # ends of the base's pockets (clear of the end screws' heads)

gap_xy = lambda i: ((coil_x(i) + coil_x(i + 1)) / 2, coil_y)     # middle of the solid between coils i and i + 1
SCREWS = [(x, y) for x in (x_min + screw_in, x_max - screw_in) for y in (screw_in, depth - screw_in)]
SCREWS += [gap_xy(i) for i in mid_screw_gaps]
# two ear screws at each end, going into the back edge; the back end screws of the base move between them.
# Keep the two at least 4.4 mm apart, so their heads don't touch
EAR_SCREWS = {-1: (x_min + 1.8, x_min + 6.2), 1: (x_max - 6.6, x_max - 2.0)}
ear_arm_x = {-1: x_min + 9.0, 1: x_max - 8.9}
SCREWS[1] = (x_min + 4.0, depth - screw_in)
SCREWS[3] = (x_max - 4.3, depth - screw_in)
Z_TOP = Z0 + lid_t
foot_y = coil_y + 8.2                            # as close to the coils' line as the cable at the G end allows
foot_xs = [x_min - foot_in, x_max + foot_in]
ear_z0, ear_z1 = 0.0, zflat + roof_t(half_span)  # ears start at the lid's open face (lowest lift 3.8 mm on the lower wheel)
lift0 = ear_z0 - z_bot

XZ = np.eye(4); XZ[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]
YZX = np.eye(4); YZX[:3, :3] = [[0, 0, 1], [1, 0, 0], [0, 1, 0]]     # profile in y-z, extruded along x


def curve_solid(dz, zlo):
    """Solid under the radiused roof surface; dz(x) = how far above the roof's underside."""
    xs = [x_min - 1] + list(np.linspace(-half_span, half_span, 129)) + [x_max + 1]
    prof = [(xs[0], zlo)] + [(x, zu(x) + dz(x)) for x in xs] + [(xs[-1], zlo)]
    return xf(prism2d(np.array(prof), -1, depth + 1), XZ)


def footprint(z0, z1):
    return prism2d(rrect(x_max - x_min, depth, corner_r, x_min, 0, FN), z0, z1)


slot_w = 1.2                                     # lead slots from the bobbin to its holes
keep_h, keep_clear = 0.6, 0.15                   # keeper ridges on the base that rise into both wire channels
chan_depth = 5.5 + keep_h                        # wire channels: 5.5 mm of room for the stacked cores (four, and five for
                                                 # the last 2 mm) above the keeper ridge
junction_d, junction_depth = 3.0, 4.0
# COMMON bus: ONE bare 22 AWG (0.64 mm) tinned copper wire pressed into a groove in the open face, along the line
# of the five COMMON solder holes. Each coil's front lead is soldered to it in its own hole (the 42 AWG still only
# travels ~2 mm); the bus ends in the junction hole, where the cable's COMMON core is soldered in.
bus_w, bus_depth = 0.9, 1.0
bus_x0 = com_x(0) - 1.5
COMMON_END = (coil_x(num_strings - 1) + 5.65, coil_y - 6.3)   # junction hole: end of the bus + the COMMON core


def hole(x, y):
    return xf(cylinder(hole_depth + 1, d=hole_d, fn=24), T(x, y, -1))


def coil_cut(i):
    """Bore for one bobbin (up to the roof) and its two solder holes, each with solid plastic between it
    and the bore: the lead comes out of the bore's open end and is bent over into its hole."""
    cx = coil_x(i)
    c = intersect(xf(cylinder(42, d=tube_id, fn=64), T(cx, coil_y, -1), R(0, 0, 1.7 * i + 2.8)), curve_solid(lambda x: 0.0, -2))
    return concat([c, hole(com_x(i), rail_yc), hole(sig_x(i), cpad_yc)])


def cable_cz():
    # cable centre: 0.3 mm above the base, so the tie's strap fits under it. Cables over 4.6 mm sit lower (no room for a tie)
    return min(cable_d / 2 + 0.3, 4.9 - cable_d / 2)


def cradle_x1(side):
    """Where a cradle wall ends: the back one (1) at the flare, the front one (-1) before the front end screw."""
    return x_max - flare_l - 0.2 if side > 0 else SCREWS[2][0] - pilot_d / 2 - screw_wall - cradle_clear


def cradle_wall(side, c=0.0):
    """One wall of the base's cradle (side 1 = back, -1 = front); c > 0 gives the slot for it in the lid."""
    y0, top = cable_d / 2, cable_cz() + c
    foot = y0 + cradle_top + top + c
    prof = [(y0 - 1.5, -1), (foot, -1), (foot, 0), (y0 + cradle_top + c, top), (y0 - 1.5, top)]
    x0 = chamber_x1 - (0.5 if c else 0.0)
    return xf(prism2d(np.array([(cable_y + side * y, z) for y, z in prof]), x0, cradle_x1(side) + c), YZX)


def cradle_floor():
    """Solid under the cable between the walls, all the way to the end of the bar. Narrower than the lid's channel."""
    w = cable_d / 2 - 0.2
    return cube(x_max - chamber_x1, 2 * w, cable_cz() + 0.5, chamber_x1, cable_y - w, -0.5)


def base_tooth(x):
    """Tooth across the bottom half of the cable. Its bore is wider and set higher than the cable, so it bites
    tooth_bite at the bottom and less at the sides: the cable drops in from above without being shaved."""
    r, cz, h = cable_d / 2, cable_cz(), tooth_bite - tooth_side
    rb = r - tooth_side
    ring = subtract(xf(cylinder(tooth_l, d=cable_d + 0.6, fn=40), T(x, cable_y, cz), R(0, 90, 0)),
                    union(xf(cylinder(tooth_l + 0.02, d1=2 * rb, d2=2 * (r + h) + 0.02, fn=40), T(x - 0.01, cable_y, cz + h), R(0, 90, 0)),
                          xf(cylinder(1, d=2 * rb, fn=40), T(x - 0.9, cable_y, cz + h), R(0, 90, 0))))
    front = r + 1 if x + tooth_l <= cradle_x1(-1) else r - 0.2      # no front wall by the end screw: stay on the floor
    return intersect(ring, cube(tooth_l + 2, front + r + 1, cz + 1.5, x - 1, cable_y - front, -1.5))


tooth_x = lambda k: chamber_x1 + 0.3 + k * tooth_pitch


def cable_cut():
    """Chamber for the core joints, and the channel through the end wall that the cable lies in."""
    ch = cube(chamber_l, wire_y1 - rail_y0, chan_depth + 1, chamber_x0, rail_y0, -1)
    x1, cz = chamber_x1, cable_cz()
    run = union(xf(cylinder(x_max - x1 + 2, d=cable_d, fn=40), T(x1 - 1, cable_y, cz - lid_press), R(0, 90, 0)),
                cube(x_max - x1 + 2, cable_d, cz + 1, x1 - 1, cable_y - cable_d / 2, -1))
    run = union(run, xf(cylinder(flare_l + 0.01, d1=cable_d, d2=cable_d + 2 * (flare + lid_press), fn=40),
                        T(x_max - flare_l, cable_y, cz - lid_press), R(0, 90, 0)))        # flared mouth, no step after the saddle
    run = union(run, concat([cradle_wall(side, cradle_clear) for side in (-1, 1)]))          # slots for the base's cradle walls
    run = union(run, cube(chamber_x0 + 1 - COMMON_END[0], core_slot_w, core_slot_d + 1, COMMON_END[0], COMMON_END[1] - core_slot_w / 2, -1))
    return union(ch, run)


def peg_xy():
    return [gap_xy(i) for i in peg_gaps]


def peg_holes():
    return [xf(cylinder(peg_hole_depth + 1, d=peg_hole_d, fn=32), T(x, y, -1)) for x, y in peg_xy()]


def pegs():
    """Pegs with a small chamfer at the tip so they find their holes."""
    out = []
    for x, y in peg_xy():
        p = union(xf(cylinder(peg_h - 0.4 + 0.5, d=peg_d, fn=32), T(x, y, -0.5)),
                  xf(cylinder(0.4, d1=peg_d, d2=peg_d - 0.8, fn=32), T(x, y, peg_h - 0.4)))
        out.append(p)
    return out


def lid():
    """Assembled frame: z = 0 is the open face (on the base), the roof follows the radius. Solid,
    apart from the bobbin bores, lead slots, solder holes, wire channel and the cable chamber."""
    L = intersect(footprint(0, 40), curve_solid(roof_t, -1))
    L = subtract(L, concat([coil_cut(i) for i in range(num_strings)]))
    print("  bores", flush=True)
    L = subtract(L, cube(chamber_x0 + 1 - (sig_x(0) - 2), wire_w, chan_depth + 1, sig_x(0) - 2, wire_y0, -1))   # signal cores
    L = subtract(L, concat([cube(notch_w, wire_y0 + 0.3 - cpad_yc, notch_d + 1, sig_x(i) - notch_w / 2, cpad_yc, -1) for i in range(num_strings)]))
    L = subtract(L, cube(COMMON_END[0] - bus_x0, bus_w, bus_depth + 1, bus_x0, bus_y - bus_w / 2, -1))   # COMMON bus groove
    L = subtract(L, xf(cylinder(junction_depth + 1, d=junction_d, fn=32), T(COMMON_END[0], COMMON_END[1], -1)))
    L = subtract(L, cable_cut())
    L = subtract(L, concat(peg_holes()))
    print("  cable chamber", flush=True)
    if feet:                                     # square the back corners, so the ears seat against them; ear screw holes
        for x in (x_min, x_max - corner_r - 0.2):
            L = union(L, cube(corner_r + 0.2, corner_r + 0.2, ear_z1, x, depth - corner_r - 0.2, 0))
        L = subtract(L, concat([side_hole(x, depth - ear_pilot_l, ear_pilot_l + 1, pilot_d) for xs in EAR_SCREWS.values() for x in xs]))
    return subtract(L, concat([xf(cylinder(pilot_l + 1, d=pilot_d, fn=20), T(x, y, -1)) for x, y in SCREWS]))


def side_hole(x, y0, l, d1, d2=None):
    """Hole for an ear screw: starts at y0, runs l towards the back, level with the screws."""
    return xf(cylinder(l, d1=d1, d2=d2 or d1, fn=24), T(x, y0, ear_screw_z), R(-90, 0, 0))


def ear(sgn):
    """One removable ear (sgn: -1 = B end, 1 = G end), an L that hooks round the bar's back corner."""
    r, c = ear_w / 2, ear_clear
    xe, xh = (x_min - c, foot_xs[0]) if sgn < 0 else (x_max + c, foot_xs[1])     # face on the bar's end, foot screw
    xi = ear_arm_x[sgn]                          # tip of the arm
    y_arm = depth + ear_arm
    pts = [(xe, foot_y - r)] + [(xh + sgn * r * math.cos(a), foot_y + r * math.sin(a))
                                for a in np.linspace(-math.pi / 2, math.pi / 2, 33)]
    pts += [(xe, foot_y + r), (xe - sgn * 1.5, y_arm), (xi, y_arm), (xi, depth + c), (xe, depth + c)]
    e = subtract(prism2d(np.array(pts), ear_z0, ear_z1), xf(cylinder(20, d=m3_clear, fn=32), T(xh, foot_y, ear_z0 - 5)))
    holes = [union(side_hole(x, depth - 1, ear_arm + 3, ear_hole_d),       # closed holes, countersunk
                   union(side_hole(x, y_arm - csk_h, csk_h + 0.01, ear_hole_d, csk_d), side_hole(x, y_arm, 2, csk_d)))
             for x in EAR_SCREWS[sgn]]
    return subtract(e, concat(holes))


def ears_set():
    """Both ears side by side, flat on the bed. They are mirror images, so each one only fits its own end."""
    return concat([xf(ear(-1), T(-x_min, -foot_y, -ear_z0)), xf(ear(1), T(-x_max + 22, -foot_y, -ear_z0))])


def bar():
    """Lid with both ears on, for the pictures."""
    return concat([lid(), ear(-1), ear(1)])


def lead_pocket(i, dx, dy):
    """Pocket in the base from a coil's edge to one of its solder holes, so the thin lead is never pinched."""
    a, r = math.degrees(math.atan2(dy, dx)), math.hypot(dx, dy)
    at = T(coil_x(i), coil_y, -recess)
    return union(xf(cube(r - 5.5, 2.4, recess + 1, 5.5, -1.2, 0), at, R(0, 0, a)),
                 xf(cylinder(recess + 1, d=hole_d + 1.0, fn=32), at, T(dx, dy, 0)))


def base():
    """Flat cover, assembled frame (top face at z = 0). Posts push each bobbin up against the roof;
    shallow pockets under the bus and the back lane leave room for the solder joints."""
    P = footprint(z_bot, 0)
    # the posts' gaps face the two solder holes (turned halfway between them)
    turn = (math.degrees(math.atan2(sig_dy, sig_dx)) + math.degrees(math.atan2(-com_dy, -com_dx))) / 2 - 90
    posts = []
    for i in range(num_strings):
        h = post_z(i)
        if h < 0.2:
            continue
        p = xf(cylinder(h + 0.5, d=tube_id - 0.6, fn=48), T(0, 0, -0.5))
        p = subtract(p, xf(cylinder(h + 2, d=5.0, fn=32), T(0, 0, -1)))
        p = subtract(p, concat([cube(tube_gap, tube_od, h + 2, -tube_gap / 2, 0, -1),
                                cube(tube_gap, tube_od, h + 2, -tube_gap / 2, -tube_od, -1)]))
        posts.append(xf(p, T(coil_x(i), coil_y, 0), R(0, 0, turn)))
    P = union(P, concat(posts + pegs()))
    # pockets under the front lane (bus and COMMON holes), the back lane (wire channel) and each coil lead,
    # and the groove for the cable
    ya, yb = coil_y - tube_id / 2, coil_y + tube_id / 2
    back0 = sig_x(0) - 2.0
    P = subtract(P, union(concat([cube(COMMON_END[0] + 2.5 - xb0, ya - rail_y0, recess + 1, xb0, rail_y0, -recess),
                                  cube(xb1 - back0, wire_y1 - yb, recess + 1, back0, yb, -recess)]),
                          concat([lead_pocket(i, *d) for i in range(num_strings) for d in ((sig_dx, sig_dy), (com_dx, com_dy))])))
    P = union(P, union(concat([cradle_wall(side) for side in (-1, 1)]), cradle_floor()))
    P = subtract(P, xf(cylinder(grip_l + 6, d=cable_d, fn=40), T(chamber_x1 - 5, cable_y, cable_cz()), R(0, 90, 0)))
    tie_hw = cable_d / 2 + tie_t + 0.5            # pocket under the cable tie's strap, wider at the back for its head
    P = subtract(P, cube(tie_room, 2 * tie_hw + 2.5, tie_recess + 1, chamber_x1 - tie_room, cable_y - tie_hw, -tie_recess))
    P = subtract(P, xf(cylinder(flare_l + 0.01, d1=cable_d, d2=cable_d + flare, fn=40),   # flared mouth here too
                       T(x_max - flare_l, cable_y, cable_cz()), R(0, 90, 0)))
    P = union(P, concat(keepers()))
    P = union(P, concat([base_tooth(tooth_x(k)) for k in range(base_teeth)]))
    P = subtract(P, concat([xf(cylinder(5, d=2.3, fn=24), T(x, y, z_bot - 1)) for x, y in SCREWS]))
    return subtract(P, concat([xf(cylinder(csk_h * (csk_d - 2.0) / (csk_d - 2.3), d1=csk_d, d2=2.0, fn=24), T(x, y, z_bot - 0.01))
                               for x, y in SCREWS]))


def keepers():
    """Ridges on the base that rise into the back (signal) wire channel: they locate the base in the
    lid all along its length and hold the wires up in their channel. Gaps where each wire comes in from
    its solder hole."""
    w = wire_w - 2 * keep_clear
    z0 = -recess - 0.5
    out = []
    for y0, xb in [(wire_y0, chamber_x0 - 0.5)]:     # back (signal) channel only
        segs = [(sig_x(i) + 1.6, sig_x(i + 1) - 1.6) for i in range(num_strings - 1)]
        segs.append((sig_x(num_strings - 1) + 1.6, xb))
        for a, b in segs:
            if b - a > 2.0:
                out.append(cube(b - a, w, keep_h - z0, a, y0 + keep_clear, z0))
    return out


def wheel():
    r0, r1 = wheel_d / 2, wheel_d / 2 - 0.45
    n = wheel_knurl * 2
    pts = np.array([((r0 if k % 2 == 0 else r1) * math.cos(2 * math.pi * k / n),
                     (r0 if k % 2 == 0 else r1) * math.sin(2 * math.pi * k / n)) for k in range(n)])
    W = prism2d(pts, 0, wheel_h)
    W = subtract(W, xf(cylinder(wheel_h + 2, d=m3_clear, fn=32), T(0, 0, -1)))
    return subtract(W, xf(cylinder(nut_h + 1, d=nut_af / math.cos(math.pi / 6), fn=6), T(0, 0, wheel_h - nut_h), R(0, 0, 7)))


def pad(sgn):
    x0, x1 = (-pad_out, pad_in) if sgn < 0 else (-pad_in, pad_out)
    P = prism2d(rrect(x1 - x0, pad_front + pad_back, 2.5, x0, -pad_front, FN), 0, pad_t)
    P = subtract(P, xf(cylinder(pad_t + 2, d=pad_pilot, fn=32), T(0, 0, -1)))
    return subtract(P, xf(cylinder((pad_csk_d - pad_pilot) / 2 + 0.01, d1=pad_csk_d, d2=pad_pilot, fn=32), T(0, 0, -0.01)))


def feet_set():
    parts = [xf(pad(-1), T(-10, 0, 0)), xf(pad(1), T(10, 0, 0))]
    parts += [xf(wheel(), T(-18 + 12 * k, 17, 0)) for k in range(4)]
    return concat(parts)


# LOW RANGE (21 Dec): leave the lower wheel out and rest the ear straight on the pad, with slotted shims
# under it to set the height. The stack pad | shims | ear | upper wheel is all solid plastic clamped by the
# screw, so it's at least as stiff as the wheel version. Lift (base underside above the pad's underside):
#   ear on the pad: pad_t - (ear_z0 - z_bot) = 0.4 mm; each foot's shim set adds up to 5.5 mm in 0.5 mm
#   steps, which overlaps the wheel range (3.8 mm and up).
shim_ts = (0.5, 1.0, 2.0, 2.0)                   # one set per foot
shim_d = wheel_d                                 # same as the wheels: fits under the 10.8 mm ear


def shim(t):
    """C-shaped spacer: slides onto the screw from the side once the upper wheel is slackened."""
    S = prism2d(circle(shim_d / 2, 48), 0, t)
    S = subtract(S, xf(cylinder(t + 2, d=m3_clear, fn=24), T(0, 0, -1)))
    S = subtract(S, cube(shim_d / 2 + 1, m3_clear, t + 2, 0, -m3_clear / 2, -1))
    return S


def shims_set():
    """two sets (one per foot), flat on the bed."""
    return concat([xf(shim(t), T(-27 + 13 * k, 13 * s, 0)) for s in (0, 1) for k, t in enumerate(shim_ts)])


low_lift = pad_t - (ear_z0 - z_bot)              # ear straight on the pad, no shims


def weld(U, F, tol=1e-4):
    _, inv = np.unique(np.round(U / tol).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.ravel()
    V = np.zeros((inv.max() + 1, 3)); V[inv] = U
    F = inv[F]
    return V, F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]


def report():
    print(f"bar {x_max - x_min:.1f} x {depth:.1f} mm, x {x_min:.1f}..{x_max:.1f}, coil_y {coil_y:.2f}")
    print(f"height at A {floor_t + Z_TOP:.3f}, at B/G {floor_t + zflat + roof_t(half_span):.3f}")
    print("posts " + ", ".join(f"{post_z(i):.2f}" for i in range(num_strings)))
    print(f"bus groove y {bus_y - bus_w / 2:.2f}..{bus_y + bus_w / 2:.2f}, {bus_depth} deep; COMMON holes y {rail_yc:.1f}; bore {coil_y - tube_id / 2:.1f}..{coil_y + tube_id / 2:.1f}; signal holes y {cpad_yc:.1f}; wires y {wire_y0:.1f}..{wire_y1:.1f}; junction {COMMON_END}")
    if feet:
        need = ear_z1 - z_bot + nut_h
        lo = max(0.0, pad_t + wheel_h - (ear_z0 - z_bot))
        print(f"feet at x {foot_xs[0]:.1f}, {foot_xs[1]:.1f}; lowest lift {lo:.1f} on the lower wheel, {low_lift:.1f} with the ear on the pad "
              f"(+ shims up to {sum(shim_ts):.1f}); M3x16 up to {16 - need:.1f} mm, M3x20 up to {20 - need:.1f} mm")
    print(f"channel depth {chan_depth:.1f}; roof over channel at the ends {zflat - chan_depth + roof_t(half_span):.2f}")


lid_print = lambda: lid()                          # open side down: z = 0 on the bed
base_print = lambda: xf(base(), T(0, 0, -z_bot))              # floor on the bed
BUILD = {"lid": lid_print, "base": base_print, "ears": ears_set, "feet": feet_set, "shims": shims_set}
NAMES = {"lid": "pickup_enclosed_lid_cable", "base": "pickup_enclosed_base_cable", "ears": "pickup_ears_cable", "feet": "pickup_feet_pads_wheels",
         "shims": "pickup_feet_shims"}

if __name__ == "__main__":
    report()
    outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    for n in sys.argv[1:] or ["lid", "base", "ears", "feet", "shims"]:
        print("building", n, flush=True)
        U, F = weld(*to_mesh(BUILD[n]()))
        bad, vol = check_mesh(U, F)
        print(f"  {n}: {len(F)} tris, bad edges {bad}, volume {vol:.1f} mm3, z {U[:, 2].min():.2f}..{U[:, 2].max():.2f}", flush=True)
        write_stl(f"{outdir}/{NAMES[n]}.stl", U, F, n)
