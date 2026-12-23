"""Renders 3d/enclosed_pickup_feet.png.  Run: python3 feet.py <out.png>"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, H)
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import enclosed_parts as E
from csg import *
from zr import render
m = lambda ps: (lambda U, F: U[F])(*to_mesh(ps))
lift = 4.0
dz = lift   # assembled frame shift: bar raised by lift
under = E.z_bot
mid = m(E.base()); lid = m(E.bar())
P = [(mid + [0, 0, dz], (0.70, 0.71, 0.74)), (lid + [0, 0, dz], (0.32, 0.70, 0.62))]
body = m(cube(E.x_max - E.x_min + 50, 50, 1, E.x_min - 25, -12, under - 1))
P.append((body, (0.55, 0.35, 0.22)))
for sgn, x in zip((-1, 1), E.foot_xs):
    P.append((m(xf(E.pad(sgn), T(x, E.foot_y, under))), (0.25, 0.25, 0.28)))
    P.append((m(xf(cylinder(20, d=3.0, fn=24), T(x, E.foot_y, under))), (0.85, 0.85, 0.88)))
    lw = under + E.lift0 + lift - E.wheel_h
    P.append((m(xf(E.wheel(), T(x, E.foot_y, lw))), (0.93, 0.55, 0.20)))
    uw = E.ear_z1 + dz + E.wheel_h
    P.append((m(xf(E.wheel(), T(x, E.foot_y, uw), R(180, 0, 0))), (0.93, 0.55, 0.20)))
a = render(P, elev=22, azim=-60, W=1600, H=800)
# close-up of the right foot, exploded
x = E.foot_xs[1]; Q = []
Q.append((m(xf(E.pad(1), T(x, E.foot_y, 0))), (0.25, 0.25, 0.28)))
Q.append((m(xf(cylinder(20, d=3.0, fn=24), T(x, E.foot_y, 0))), (0.85, 0.85, 0.88)))
Q.append((m(xf(E.wheel(), T(x, E.foot_y, 6))), (0.93, 0.55, 0.20)))
earonly = E.ear(1)
Q.append((m(earonly) + [0, 0, 13 - E.ear_z0], (0.32, 0.70, 0.62)))
Q.append((m(xf(E.wheel(), R(180, 0, 0))) + [x, E.foot_y, 26 + E.wheel_h], (0.93, 0.55, 0.20)))
b = render(Q, elev=18, azim=-55, W=1000, H=800)
fig = plt.figure(figsize=(16, 15), dpi=100)
gs = fig.add_gridspec(2, 1, height_ratios=[800, 800], hspace=0.08)
for k, (img, t) in enumerate([(a, f"Thumbwheel feet: bar raised {lift:.0f} mm off the body, ears clamped between two wheels on each screw"),
                              (b, "One foot, exploded: pad (taped to body, M3x20 countersunk up through it) / lower wheel / removable ear / upper wheel")]):
    ax = fig.add_subplot(gs[k]); ax.imshow(img); ax.axis('off'); ax.set_title(t, fontsize=14, fontweight='bold', loc='left')
plt.savefig(sys.argv[1], bbox_inches='tight')
