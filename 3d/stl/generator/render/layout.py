"""Renders 3d/enclosed_pickup_layout_cable.png: the lid from underneath (upside down on the bench), with the wiring."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
import enclosed_parts as E
names = "BEADG"
Y = lambda y: E.depth - y            # upside down: the FRONT edge is now at the top of the picture
jacket_x = E.chamber_x1 - 4.0          # the jacket ends here, 4 mm inside the chamber
fig = plt.figure(figsize=(19.5, 7.6), dpi=100)
ax = fig.add_axes([0.02, 0.06, 0.96, 0.86]); ax.set_aspect('equal'); ax.axis('off')
ax.set_title("LID UPSIDE DOWN ON THE BENCH (open side up), as you wire it. B on the left, FRONT edge at the TOP. The lid is solid apart from what is shown.", loc="left", fontsize=13, fontweight="bold")
ax.add_patch(FancyBboxPatch((E.x_min, 0), E.x_max - E.x_min, E.depth, boxstyle="round,pad=0,rounding_size=2", fc='#dfeee9', ec='#2a7a5a', lw=1.2))
# channels and the COMMON bus groove
ax.add_patch(Rectangle((E.sig_x(0) - 2, Y(E.wire_y1)), E.chamber_x0 + 1 - E.sig_x(0) + 2, E.wire_w, fc='#cfd8f5', ec='none'))
ax.add_patch(Rectangle((E.bus_x0, Y(E.bus_y) - E.bus_w / 2), E.COMMON_END[0] - E.bus_x0, E.bus_w, fc='#f3dcc6', ec='none'))
ax.add_patch(Rectangle((E.chamber_x0, Y(E.wire_y1)), E.chamber_l, E.wire_y1 - E.rail_y0, fc='#cfd8f5', ec='none'))
jx, jy = E.COMMON_END[0], Y(E.COMMON_END[1])
ax.add_patch(Circle((jx, jy), E.junction_d / 2, fc='k'))
ax.annotate("junction hole: end of bus + the cable's COMMON core", (jx, jy + 1.2), (jx - 1, E.depth + 1.6), ha='left', va='bottom', fontsize=9, arrowprops=dict(arrowstyle='-', lw=0.8))
for i in range(E.num_strings):
    cx, cy = E.coil_x(i), Y(E.coil_y)
    ax.add_patch(Circle((cx, cy), E.tube_id / 2, fc='#c87a3a', ec='#22604e', lw=1.5))
    ax.text(cx, cy, names[i], ha='center', va='center', fontsize=18, fontweight='bold', color='w')
    for hx, hy in ((E.com_x(i), Y(E.rail_yc)), (E.sig_x(i), Y(E.cpad_yc))):     # coil lead: bore edge -> hole
        k = (E.coil_d / 2) / math.hypot(hx - cx, hy - cy)
        ax.plot([cx + k * (hx - cx), hx], [cy + k * (hy - cy), hy], color='#c00000', lw=1.6)
        ax.add_patch(Circle((hx, hy), E.hole_d / 2, fc='k'))
    yy = Y(E.wire_y0) - 0.35 - 0.18 * i         # the cable's own core: hole -> notch -> channel -> slack bend -> cable
    ax.plot([E.sig_x(i), E.sig_x(i), E.chamber_x0 + 0.6 + 0.35 * i, E.chamber_x0 + 1.6 + 0.35 * i, jacket_x],
            [Y(E.cpad_yc), yy, yy, Y(E.cable_y) - 3.4 + 0.3 * i, Y(E.cable_y) - 1.5 + 0.5 * i], color='#2850d0', lw=1.4)
    ax.text(E.sig_x(i) + 1.3, Y(E.cpad_yc), f'{names[i]} signal', va='center', fontsize=8 if i < 4 else 6.5)
    ax.text(E.com_x(i) - 1.2 + (0.9 if i == 0 else 0), Y(E.rail_yc) - 1.5, f'{names[i]} COMMON', ha='right', va='center', fontsize=8 if i else 6.5)
ax.plot([E.bus_x0, jx], [Y(E.bus_y)] * 2, color='#c8641e', lw=2.6, solid_capstyle='butt')
ax.plot([jx, E.chamber_x0 + 1.0, E.chamber_x0 + 2.2, jacket_x], [jy, jy, Y(E.cable_y) + 3.0, Y(E.cable_y) + 1.4], color='#2850d0', lw=1.4)
ax.add_patch(Rectangle((jacket_x, Y(E.cable_y) - E.cable_d / 2), E.grip_l + 6, E.cable_d, fc='#333', alpha=0.85))
tie_x = E.chamber_x1 - 0.1 - E.tie_w                    # cable tie, tight round the jacket against the end wall
ax.add_patch(Rectangle((tie_x, Y(E.cable_y) - E.cable_d / 2 - E.tie_t), E.tie_w, E.cable_d + 2 * E.tie_t, fc='#f0a04b', ec='#8a5010', lw=1.0))
ax.annotate('cable tie: stops the cable being pulled out', (tie_x + E.tie_w / 2, Y(E.cable_y) - E.cable_d / 2 - E.tie_t), (E.x_max, -3.0), ha='right', va='top', fontsize=9, arrowprops=dict(arrowstyle='-', lw=0.8))
ax.text(E.x_max - 4, Y(E.cable_y), 'cable', color='w', ha='center', va='center', fontsize=9)
ax.text(E.chamber_x0 + 1, -1.6, 'chamber: a loop of slack in every core', ha='center', va='top', fontsize=9)
ax.text((E.coil_x(0) + E.coil_x(1)) / 2, -1.6, 'back wire channel: the signal cores stack in it', ha='center', va='top', fontsize=9)
ax.text((E.coil_x(0) + E.coil_x(1)) / 2, E.depth + 1.6, 'front: ONE bare 22 AWG bus wire in its groove, soldered in each COMMON hole', ha='center', va='bottom', fontsize=9)
for x, y in E.peg_xy(): ax.add_patch(Circle((x, Y(y)), E.peg_hole_d / 2, fc='w', ec='#22604e', lw=1.0))
for x, y in E.SCREWS: ax.add_patch(Circle((x, Y(y)), 0.9, fc='#555'))
ax.text(E.x_min + 1, -4.6, 'black = solder holes    red = 42 AWG coil leads (out of the bore, over solid plastic, into their hole)    copper = 22 AWG bus    blue = the cable\'s own cores    light blue = wire channel    grey dots = M2 screw holes    white = peg holes', fontsize=10)
ax.set_xlim(E.x_min - 2, E.x_max + 2); ax.set_ylim(-6.0, E.depth + 4)
plt.savefig(sys.argv[1] if len(sys.argv) > 1 else 'layout.png', bbox_inches='tight')
