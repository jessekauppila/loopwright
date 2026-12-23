"""Schematic of the top edge, cut down the middle: now vs proposed (flush groove, low slit, LED outside the chamber on an
aluminium bar screwed to the rail). mm; y toward the viewer, z up; plate face y = 0. Proposal is a sketch, not the model."""
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
pz, zr, R = 76.2, 80.0, 25.4
def box(ax, y0, y1, z0, z1, c, **k): ax.add_patch(Rectangle((y0, z0), y1 - y0, z1 - z0, fc=c, ec="#333", lw=.6, **k))
def common(ax, chamfer):
    box(ax, -37.75, -12.35, zr - R/2, zr + R/2, "#9aa0a8")                     # rail
    if chamfer:
        ax.add_patch(Polygon([(-6.35, 50), (-6.35, pz), (-2.5, pz), (0, pz - 2.5), (0, 50)], fc="#111", ec="#333", lw=.6))
    else:
        box(ax, -6.35, 0, 50, pz, "#111")
    box(ax, -37.75, -6.85, 50, zr - R/2, "#f2a0b6")                          # foam
fig, (a, b) = plt.subplots(1, 2, figsize=(15, 7.2), facecolor="white")
# now
common(a, False)
a.add_patch(Polygon([(-12.35, zr - R/2), (-12.35, zr + R/2), (2.3, zr + R/2), (2.3, pz - 6.2), (0.9, pz - 6.2), (0.9, pz + 0.8),
                     (-7.25, pz + 0.8), (-7.25, zr - R/2)], fc="#e2d3b3", ec="#333", lw=.6))
box(a, 2.3, 4.5, pz - 4.7, pz - 2.2, "#2a2a2c")                               # gasket
box(a, 4.5, 7, pz - 6.2, pz - 5.2, "#7a6a52"); box(a, 10, 40.5, pz - 6.2, pz - 5.2, "#7a6a52")   # blades: slit 7-10
box(a, 5, 16, 89.7, 93.7, "#ffd75e")                                          # LED inside the chamber
for yl in (16, 12, 10):
    a.plot([yl, 7 if yl > 8 else yl], [89.7, pz - 6.2], color="#e8a33d", lw=.8)
a.plot([16, 0], [89.7, pz - 6.2 - (7 * 13.5 / 9)], color="#e8a33d", lw=1.6)
a.annotate("lit frost starts\n~13-16 mm into the window", (0.5, pz - 6.2 - 14), (12, 52), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
a.annotate("lip stands 2.3 mm proud", (2.0, pz - 6), (14, 64), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
a.annotate("LED inside the cold chamber:\nits heat stays in", (12, 93.7), (12, 104), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
a.annotate("slit 7-10 mm up, above the frost", (8.5, pz - 5.7), (14, 70), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
a.set_title("now", fontsize=13)
# proposed
common(b, True)
b.add_patch(Polygon([(-12.35, zr - R/2), (-12.35, zr + R/2), (0, zr + R/2), (0, pz - 2.08), (-2.38, pz + 0.3), (-6.85, pz + 0.3), (-6.85, zr - R/2)], fc="#e2d3b3", ec="#333", lw=.6))
b.add_patch(Polygon([(-38, zr + R/2), (-38, zr + R/2 + 3.2), (14, zr + R/2 + 3.2), (14, zr + R/2), ], fc="#c9ced6", ec="#333", lw=.6))  # alu bar
box(b, 1, 8, zr + R/2 - 1.5, zr + R/2, "#ffd75e")                             # LED on the bar's underside
box(b, 8, 14, pz - 1, zr + R/2, "#55585e")                                    # printed light housing, front wall
box(b, 4, 8, pz - 1, pz + 1, "#55585e")                                       # upper slit jaw
box(b, 0, 8, pz + 1, pz + 1.6, "#9ad0ea", alpha=.9)                           # acrylic window
for y in (1, 2.5, 4):
    b.plot([y, y], [zr + R/2 - 1.5, 52], color="#e8a33d", lw=1.2)
b.annotate("light runs along the plate,\n0-4 mm up: lit from the window's edge", (2.5, 60), (14, 56), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
b.annotate("plate edge filed to a 45° chamfer;\nthe lip sits flush on it", (-0.6, pz - 1.2), (-36, 104), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
b.annotate("aluminium bar on the rail's top face,\nscrewed to a T-nut: the rail is the heatsink", (-20, zr + R/2 + 3), (-36, 112), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
b.annotate("LED pocket outside the chamber,\nsealed by an acrylic window, vented to the room", (5, zr + R/2 - 1), (16, 98), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
b.annotate("slit: 0-4 mm", (4, pz), (16, 82), fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
b.set_title("proposed (sketch)", fontsize=13)
for ax in (a, b):
    ax.set_xlim(-40, 42); ax.set_ylim(50, 118); ax.set_aspect("equal"); ax.set_facecolor("#f4f6f8")
    ax.set_xlabel("mm toward the viewer (plate face at 0)")
fig.savefig(__import__("sys").argv[1], dpi=105, bbox_inches="tight")
