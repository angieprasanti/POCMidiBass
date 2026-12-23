"""Renders 3d/enclosure_slim.png .  Run: python3 enclosure_slim.py <out.png>"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, H)
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
import enclosure_parts as E
import enclosure_slim_parts as S
from csg import *
from zr import render
from conn_ghosts import ghosts

t = E.t_nom


def mesh(ps):
    U, F = to_mesh(ps)
    return U[F]


box = mesh(S.box())
lid = mesh(S.lid_assembled())
lid2 = mesh(S.lid_raised_assembled())
clamp = mesh(S.cable_clamp_assembled())
ha = mesh(xf(E.holder_a_assembled(), *S.HOLDER))
hb = mesh(xf(E.holder_b_assembled(t), *S.HOLDER))
body = mesh(cube(S.out_l + 50, 95, t, -25, S.out_w - 95, -t))
yc, zc = S.wall + S.cable_y, S.floor_t + S.cable_zc
cable = mesh(xcyl_ := xf(cylinder(40, d=S.cable_d, fn=32), T(S.wall + S.cc_x0 - 4, yc, zc), R(0, 90, 0)))

WOOD, GREY, TEAL, GOLD, DARK, BLACK = (0.78, 0.62, 0.42), (0.70, 0.71, 0.74), (0.32, 0.70, 0.62), (0.93, 0.55, 0.20), (0.45, 0.46, 0.50), (0.18, 0.18, 0.2)
a = render([(body, WOOD), (box, GREY), (lid, TEAL), (lid2, TEAL), (ha, GOLD), (hb, DARK), (cable, BLACK)], elev=30, azim=118, W=1500, H=820)
G = ghosts(S, S.standoff_h, S.pcb_x0)
b = render([(box, GREY), (clamp + [0, 0, 14], GOLD), (cable, BLACK)] + [(mesh(p), c) for p, c in G], elev=48, azim=120, W=1500, H=820)

fig = plt.figure(figsize=(16, 27), dpi=100)
gs = fig.add_gridspec(3, 1, height_ratios=[820, 820, 760], hspace=0.06)
for k, (img, ttl) in enumerate([
        (a, f"Control box: {S.H + S.lid_t:.1f} mm tall ({S.H2 + S.lid_t:.1f} mm over the USB-C/MIDI bay), {S.out_l:.0f} x {S.out_w:.0f} mm"),
        (b, "Lid off: USB-C panel cable (blue) and DIN (black) in the bay; pickup cable into the crimp clamp (bar lifted) at the far end; cleat outside")]):
    ax = fig.add_subplot(gs[k]); ax.imshow(img); ax.axis('off'); ax.set_title(ttl, fontsize=14, fontweight='bold', loc='left')

# ---- section along the cable
ax = fig.add_subplot(gs[2]); ax.set_aspect('equal'); ax.axis('off')
ax.set_title("Section along the pickup cable (far end of the box)", fontsize=14, fontweight='bold', loc='left')
x0 = S.cc_x0 - S.tie_l - 6
W_ = S.out_l
ax.add_patch(Rectangle((x0, 0), W_ - x0, S.floor_t, fc='#d7d8dc', ec='#555'))
ax.add_patch(Rectangle((W_ - S.wall, 0), S.wall, S.H, fc='#d7d8dc', ec='#555'))
ax.add_patch(Rectangle((x0, S.H), W_ - x0, S.lid_t, fc='#7cc4b4', ec='#2a7a5a'))
ax.add_patch(Rectangle((W_ - S.wall - S.fit - 1.6, S.H - S.lip_h), 1.6, S.lip_h, fc='#7cc4b4', ec='#2a7a5a'))
cx0 = S.wall + S.cc_x0
ax.add_patch(Rectangle((cx0, S.floor_t), S.cc_l, S.cable_zc, fc='#d7d8dc', ec='#555'))
ax.add_patch(Rectangle((cx0, zc), S.cc_l, S.cc_bar_t, fc='#f0a04b', ec='#8a5010'))
ax.add_patch(Rectangle((x0 + 2, zc - S.cable_d / 2), W_ + 14 - x0 - 2, S.cable_d, fc='#333', alpha=0.85))
for k in range(S.cc_ribs):
    xr = cx0 + (S.cc_l - S.cc_ribs * S.cc_rib_w) / (S.cc_ribs + 1) * (k + 1) + S.cc_rib_w * k
    ax.add_patch(Polygon([(xr, zc - S.cable_d / 2 + S.cc_squeeze / 2 - 0.1), (xr + S.cc_rib_w / 2, zc - S.cable_d / 2 + S.cc_squeeze / 2 + S.cc_rib_h + 0.2), (xr + S.cc_rib_w, zc - S.cable_d / 2 + S.cc_squeeze / 2 - 0.1)], fc='#d7d8dc', ec='#555'))
    ax.add_patch(Polygon([(xr, zc + S.cable_d / 2 - S.cc_squeeze / 2 + 0.1), (xr + S.cc_rib_w / 2, zc + S.cable_d / 2 - S.cc_squeeze / 2 - S.cc_rib_h - 0.2), (xr + S.cc_rib_w, zc + S.cable_d / 2 - S.cc_squeeze / 2 + 0.1)], fc='#f0a04b', ec='#8a5010'))
tx = S.wall + S.cc_x0 - S.tie_l / 2 - 0.8
ax.add_patch(Rectangle((tx, zc - S.cable_d / 2 - 1.0), 1.6, S.cable_d + 2.0, fc='#eee', ec='k'))
ax.add_patch(Rectangle((W_ - 1, zc - S.cable_d / 2 - 0.2), 16, S.cable_d + 0.4, fc='none', ec='#888', ls='--'))
for (x, y, s, ha_) in [(cx0 + S.cc_l / 2, zc + S.cc_bar_t + 3.2, "crimp clamp: bar + 2 x M3x8,\nribs bite into the jacket", 'center'),
                       (tx + 0.8, -2.4, "cable tie on the jacket\n(stop: can't pass the clamp)", 'center'),
                       (W_ + 1, zc + S.cable_d / 2 + 2.6, "flared hole in the end wall,\nheat-shrink sleeve outside", 'left'),
                       (x0 + 1, zc + S.cable_d / 2 + 2.4, "cores (with slack) to the perfboard", 'left'),
                       (x0, S.H + S.lid_t + 1.2, f"lid: inside height {S.in_h} mm, {S.H + S.lid_t:.1f} mm overall", 'left')]:
    ax.text(x, y, s, ha=ha_, va='center', fontsize=10)
ax.set_xlim(x0 - 2, W_ + 22); ax.set_ylim(-6, S.H + S.lid_t + 7)
plt.savefig(sys.argv[1] if len(sys.argv) > 1 else 'enclosure_slim.png', bbox_inches='tight')
