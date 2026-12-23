"""Renders 3d/pickup_cable_version.png .  Run: python3 cable.py <out.png>"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, H)
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import enclosed_parts as E
from csg import *
from zr import render


def mesh(ps):
    U, F = to_mesh(ps)
    return U[F]


lid = mesh(E.bar()); base = mesh(E.base())
cz = E.cable_cz()
cable = mesh(xf(cylinder(40, d=E.cable_d, fn=32), T(E.chamber_x1 - 4, E.cable_y, cz), R(0, 90, 0)))
tie = mesh(concat([subtract(xf(cylinder(E.tie_w, d=E.cable_d + 2 * E.tie_t, fn=40), T(E.chamber_x1 - 0.1 - E.tie_w, E.cable_y, E.cable_cz()), R(0, 90, 0)),
                            xf(cylinder(E.tie_w + 2, d=E.cable_d, fn=40), T(E.chamber_x1 - 1 - E.tie_w, E.cable_y, E.cable_cz()), R(0, 90, 0))),
                   cube(4.5, 3.6, 4.6, E.chamber_x1 - 4.6, E.cable_y + E.cable_d / 2 + 0.6, E.cable_cz() - 2.3)]))      # cable tie and its head
GREY, TEAL, BLACK, ORANGE = (0.70, 0.71, 0.74), (0.32, 0.70, 0.62), (0.2, 0.2, 0.22), (0.93, 0.55, 0.20)


def flip(t):
    t = t.copy(); t[..., 1] = E.depth - t[..., 1]; t[..., 2] = -t[..., 2]; return t


a = render([(base + [0, 0, 0], GREY), (lid, TEAL), (cable, BLACK)], elev=26, azim=-55, W=1500, H=760)
b = render([(flip(lid), TEAL), (flip(cable), BLACK), (flip(tie), ORANGE)], elev=58, azim=-75, W=1500, H=700)
c = render([(base, GREY)], elev=45, azim=-60, W=1500, H=520)
fig = plt.figure(figsize=(15, 21), dpi=100)
gs = fig.add_gridspec(3, 1, height_ratios=[760, 700, 520], hspace=0.06)
for k, (img, t) in enumerate([
        (a, "The pickup bar with its cable: 9.0 mm tall at the ends, 11.5 mm at the A string"),
        (b, "Lid upside down: the cable comes in through a flared mouth, and a cable tie (orange) just inside stops it being pulled out"),
        (c, "Base: toothed cradle that grips the cable, pegs and keeper ridges that slot into the lid, pockets over the solder holes")]):
    ax = fig.add_subplot(gs[k]); ax.imshow(img); ax.axis('off'); ax.set_title(t, fontsize=13, fontweight='bold', loc='left')
plt.savefig(sys.argv[1] if len(sys.argv) > 1 else 'cable.png', bbox_inches='tight')
