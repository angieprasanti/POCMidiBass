"""Renders 3d/pickup_ears.png: how the removable ears go on.  Run: python3 ears.py <out.png>"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); sys.path.insert(0, H)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import enclosed_parts as E
from csg import *
from zr import render

TEAL, ORANGE, GREY, STEEL = (0.32, 0.70, 0.62), (0.93, 0.55, 0.20), (0.70, 0.71, 0.74), (0.45, 0.45, 0.5)
lid, base = E.lid(), E.base()


def mesh(ps):
    """Turned round, to look from the bridge pickup side."""
    U, F = to_mesh(ps); t = U[F]
    t[..., 0] *= -1; t[..., 1] *= -1
    return t


def screw(x, out):
    y = E.depth + E.ear_arm + out
    return union(E.side_hole(x, y - 6, 5.1, 1.55), E.side_hole(x, y - E.csk_h, E.csk_h, 1.9, 3.8))


def shot(gap, back, W, H, box=None):
    """gap: ear pulled off this far sideways; back: ear and screws pulled this far away from the bar's back edge."""
    cut = (lambda p: p) if box is None else (lambda p: intersect(p, box))
    parts = [(mesh(cut(lid)), TEAL), (mesh(cut(base)), GREY)]
    for s in ((-1, 1) if box is None else (1,)):
        parts.append((mesh(xf(E.ear(s), T(s * gap, back, 0))), ORANGE))
        parts += [(mesh(xf(screw(x, 1.8 * back), T(s * gap, 0, 0))), STEEL) for x in E.EAR_SCREWS[s]]
    return render(parts, elev=30, azim=-62, W=W, H=H)


pics = [(shot(0, 0, 1500, 520), "Ears on, seen from the bridge pickup side"),
        (shot(4, 9, 1500, 700, cube(40, 60, 30, 38, -10, -5)), "Each ear is held by two M2x6 screws. Take both out to remove it")]
fig = plt.figure(figsize=(15, 13), dpi=90)
gs = fig.add_gridspec(2, 1, height_ratios=[520, 700], hspace=0.08)
for k, (img, t) in enumerate(pics):
    ax = fig.add_subplot(gs[k]); ax.imshow(img); ax.axis('off'); ax.set_title(t, fontsize=14, fontweight='bold', loc='left')
plt.savefig(sys.argv[1] if len(sys.argv) > 1 else 'ears.png', bbox_inches='tight')
