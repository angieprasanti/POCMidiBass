"""Renders 3d/enclosed_pickup_exploded.png (lid carries the coils and wiring).  Run: python3 final3d.py <out.png>"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, H)
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import enclosed_parts as E
from csg import *
from zr import render


def mesh(ps):
    U, F = to_mesh(ps)
    return U[F]


rf = E.coil_d / 2
bob = revolve([(2.2, 0), (rf, 0), (rf, .6), (2.7, .6), (2.7, 5.6), (rf, 5.6), (rf, 6.2), (2.2, 6.2)], fn=48)
coil = revolve([(2.7, .6), (rf - .15, .6), (rf - .15, 5.6), (2.7, 5.6)], fn=48)
lid = mesh(E.lid()); base = mesh(E.base())
xs = E.chamber_x0 + 3
core = 1.1                                    # the cable's own cores, B at the bottom of the channel (against the roof)
wires = [xf(cylinder(xs - E.sig_x(i), d=core, fn=10), T(E.sig_x(i), E.wire_y0 + 0.55 + 0.3 * (i % 2), E.chan_depth - 0.56 - 1.06 * i), R(0, 90, 0))
         for i in range(E.num_strings)]
wires.append(xf(cylinder(xs - E.COMMON_END[0], d=core, fn=10), T(E.COMMON_END[0], E.COMMON_END[1], 1.2), R(0, 90, 0)))
wires = mesh(concat(wires))
# COMMON bus: one bare 22 AWG wire in its groove, from just before the B coil to the junction hole
bus = mesh(xf(cylinder(E.COMMON_END[0] - E.bus_x0, d=0.64, fn=8), T(E.bus_x0, E.bus_y, 0.5), R(0, 90, 0)))
cable = mesh(xf(cylinder(30, d=E.cable_d, fn=32), T(E.chamber_x1 - 4, E.cable_y, E.cable_cz()), R(0, 90, 0)))
tie = mesh(concat([subtract(xf(cylinder(E.tie_w, d=E.cable_d + 2 * E.tie_t, fn=40), T(E.chamber_x1 - 0.1 - E.tie_w, E.cable_y, E.cable_cz()), R(0, 90, 0)),
                            xf(cylinder(E.tie_w + 2, d=E.cable_d, fn=40), T(E.chamber_x1 - 1 - E.tie_w, E.cable_y, E.cable_cz()), R(0, 90, 0))),
                   cube(4.5, 3.6, 4.6, E.chamber_x1 - 4.6, E.cable_y + E.cable_d / 2 + 0.6, E.cable_cz() - 2.3)]))      # cable tie and its head
coils = []
for i in range(E.num_strings):
    coils.append((mesh(xf(bob, T(E.coil_x(i), E.coil_y, E.post_z(i)))), (0.85, 0.85, 0.80)))
    coils.append((mesh(xf(coil, T(E.coil_x(i), E.coil_y, E.post_z(i)))), (0.80, 0.45, 0.20)))
ears = concat([xf(E.ear(s), T(s * 12, 0, 0)) for s in (-1, 1)])
ears = mesh(ears)
GREY, TEAL, GOLD, BLUE, DARK = (0.70, 0.71, 0.74), (0.32, 0.70, 0.62), (0.93, 0.55, 0.20), (0.25, 0.40, 0.85), (0.35, 0.35, 0.38)


def flip(t):                                  # lid turned upside down on the bench (180 degrees about x)
    t = t.copy(); t[..., 1] = E.depth - t[..., 1]; t[..., 2] = -t[..., 2]; return t


ex = 14
COPPER = (0.85, 0.45, 0.15)
a = render([(base + [0, 0, -ex], GREY), (lid + [0, 0, 6], TEAL), (ears + [0, 0, 6], GOLD), (wires + [0, 0, 6], BLUE), (bus + [0, 0, 6], COPPER), (cable + [0, 0, 6], DARK), (tie + [0, 0, 6], GOLD)]
           + [(m + [0, 0, -ex * 0.45], c) for m, c in coils], elev=24, azim=-62, W=1600, H=900)
b = render([(flip(lid), TEAL), (flip(wires), BLUE), (flip(bus), COPPER), (flip(cable), DARK), (flip(tie), GOLD)] + [(flip(m), c) for m, c in coils],
           elev=60, azim=-80, W=1600, H=640)
c = render([(base, GREY)], elev=40, azim=-62, W=1600, H=480)
fig = plt.figure(figsize=(16, 22), dpi=100)
gs = fig.add_gridspec(3, 1, height_ratios=[900, 640, 480], hspace=0.07)
for k, (img, t) in enumerate([
        (a, "Exploded: solid lid (holds the coils, wiring and cable) / removable ears (orange) / bobbins / flat base"),
        (b, "Lid upside down on the bench, the way you wire it: solid, with coils in their bores, two solder holes beside every coil,\nthe cable's own signal cores in the back channel (blue), cable tie (orange), one bare COMMON bus wire at the front (copper) ending in the junction hole"),
        (c, "Base: flat cover; posts push each coil up, pegs and keeper ridges slot into the lid, pockets clear the joints")]):
    ax = fig.add_subplot(gs[k]); ax.imshow(img); ax.axis('off'); ax.set_title(t, fontsize=15, fontweight='bold', loc='left')
plt.savefig(sys.argv[1] if len(sys.argv) > 1 else 'exploded.png', bbox_inches='tight')
