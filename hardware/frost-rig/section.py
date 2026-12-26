"""A labelled cut through the desk module at x = 0, in colour: what each piece is, and where the air is.

    ~/.venvs/cad/bin/python hardware/frost-rig/section.py      writes out/modules/desk/section.png
"""
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

import modules as m

SHOW = {"rails": ("80/20 rail", "#9aa0a8"), "plate": ("plate, 1/4 in aluminium", "#111114"),
        "strips": ("printed strip: groove, ribs,\nhollow web", "#e2d3b3"), "latch": (None, "#e2d3b3"),
        "peltier": ("Peltier", "#f2f2ea"), "water_block": ("water block", "#b9bfc8"), "cradle": ("cradle", "#55585e"),
        "foam": ("foam", "#f2a0b6"), "back_plate": ("printed back plate", "#55585e"), "t_nuts": ("T-nut", "#cc8033"),
        "strip_screws": ("screw", "#3a3c40"), "chamber": ("chamber: two skins,\nsealed air between", "#c9ccd0"),
        "glass_inner": ("inner pane", "#9ad0ea"), "glass_outer": ("outer pane", "#9ad0ea"), "blades": ("slit blades", "#7a6a52"),
        "led_bars": ("LED bar", "#ffd75e"), "gasket": ("gasket", "#2a2a2c"), "warm_strip": ("warming strip", "#d9534f")}


def cut(shape):
    slab = cq.Solid.makeBox(0.02, 2000, 2000, cq.Vector(-0.01, -1000, -1000))
    out = []
    for f in shape.val().intersect(slab).Faces():
        if f.normalAt().x > 0.9:
            vs, tris = f.tessellate(0.05)
            out.append(([[(vs[i].y, vs[i].z) for i in t] for t in tris],
                        [((e.startPoint().y, e.startPoint().z), (e.endPoint().y, e.endPoint().z)) for e in f.Edges()]))
    return out


def draw(ax, parts, window, left, right):
    for k, (_, col) in SHOW.items():
        if k not in parts:
            continue
        for tris, edges in cut(parts[k][0]):
            ax.add_collection(PolyCollection(tris, facecolors=col, edgecolors="none", antialiased=False))
            for p0, p1 in edges:
                ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#333", lw=0.6)
    (x0, x1), (y0, y1) = window
    for side, items in ((x0, left), (x1, right)):
        n = len(items)
        for i, (text, pt) in enumerate(sorted(items, key=lambda t: -t[1][1])):
            ty = y1 - (i + 0.5) * (y1 - y0) / n
            ax.annotate(text, pt, (side + (-5 if side == x0 else 2) * (x1 - x0) / 60, ty), annotation_clip=False,
                        ha="right" if side == x0 else "left", va="center", fontsize=9.5, color="#1d232a",
                        arrowprops=dict(arrowstyle="-", color="#555", lw=0.7, shrinkA=2, shrinkB=0))
            ax.plot(*pt, "o", ms=2.5, color="#c0392b")
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.set_facecolor("#f4f6f8")
    ax.tick_params(colors="#556", labelsize=8); ax.set_xlabel("mm, toward the viewer (plate face at 0)", color="#445")


def main():
    parts = m.layout("desk")
    pz, zr, cz = m.DESK.pz, m.DESK.zr, m.DESK.cz
    fig, (a, b) = plt.subplots(1, 2, figsize=(17, 9), facecolor="white", gridspec_kw=dict(width_ratios=[1, 1.45], wspace=0.75))
    draw(a, parts, ((m.YRB - 5, m.Y_FACE + 10), (-cz - 4, cz + 4)),
         [("80/20 rail", (m.YRC, -zr)), ("foam", (m.YRC, 45)), ("Peltier", (-8.2, 10)), ("water block", (-16, -10)),
          ("printed back plate", (m.YRB - 2, -60))],
         [("chamber, double wall", (40, cz - 5.5)), ("LED bar", (10, cz - 13)), ("plate (black)", (-3, 30)),
          ("slit blades", (25, m.DESK.oz + 0.5)), ("inner and outer panes", (m.Y_G2 + 1.5, -20)), ("warming strip", (m.Y_G2 + 4, -m.DESK.oz - 9))])
    a.set_title("the desk module, cut down the middle", color="#111")
    lo, hi = pz - 13, cz + 2
    draw(b, parts, ((m.YRB - 3, 20), (lo, hi)),
         [("chamber's ridge in the rail's top slot", (m.YRC, zr + m.RAIL / 2 - 1)), ("80/20 rail", (-30, zr - 4)),
          ("T-nut", (m.YRF - 3, zr)), ("strip's ridge in the rail's front slot", (m.YRF - 1, zr + 2.5)),
          ("sealed air channel in the strip's web", (m.YRF + 2.4, pz - 4)), ("foam", (m.YRC, lo + 2))],
         [("chamber: two skins, sealed air gap", (12, cz - 5.5)), ("LED bar", (10, cz - 15)),
          ("screw into the T-nut", (-2, zr)), ("front lip of the groove", (1.8, pz - 0.2)),
          ("ribs: the plate touches only these", (0.6, pz - 3)), ("back ribs", (-6.8, pz - 5.2)),
          ("slit blade", (12, m.DESK.oz + 0.5)), ("plate", (-3, lo + 3))])
    b.set_title("close-up of the top groove", color="#111")
    out = m.OUT / "desk" / "section.png"
    fig.savefig(out, dpi=110, bbox_inches="tight", facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
