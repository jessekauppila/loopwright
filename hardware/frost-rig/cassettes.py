"""Cuts through one edge light unit with each cassette, with the light traced: where the sheet lands on the plate.

    ~/.venvs/cad/bin/python hardware/frost-rig/cassettes.py      writes out/modules/bench/cassettes.png
"""
import cadquery as cq
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

import cell
import modules as m

KINDS = [("parabola", 6.0), ("parabola", 9.0), ("parabola", 12.0), ("flat", None)]


def faces(shape):
    slab = cq.Solid.makeBox(2000, 2000, 0.02, cq.Vector(-1000, -1000, -0.01))
    out = []
    for f in shape.val().intersect(slab).Faces():
        if f.normalAt().z > 0.9:
            vs, tris = f.tessellate(0.05)
            out.append([[(vs[i].x, vs[i].y) for i in t] for t in tris])
    return out


def rays(kind, f, alpha=5.0, v0=6.0, band=13.0, n=9):
    a = np.radians(alpha); F = np.array([m.LED_D, m.LED_H])
    uh = np.array([-np.cos(a), -np.sin(a)]); vh = np.array([-np.sin(a), np.cos(a)])
    out = []
    for v in np.linspace(v0 + 0.3, v0 + band - 0.3, n):
        if kind == "parabola":
            P = F + (v * v / (4 * f) - f) * uh + v * vh
        else:
            nrm = uh - np.array([0.0, 1.0]); nrm /= np.linalg.norm(nrm); t = np.array([nrm[1], -nrm[0]])
            mid = F + np.array([0.0, 10.0]); k = (v - v0 - band / 2) * 18 / band
            P = mid + k * t
            d = (P - F) / np.linalg.norm(P - F); uh2 = d - 2 * np.dot(d, nrm) * nrm
            Q = P + uh2 * (P[1] / -uh2[1]) if uh2[1] < 0 else None
            out.append((P, Q if Q is not None and Q[0] < 0 else None)); continue
        out.append((P, P + uh * (P[1] / np.sin(a))))
    return F, out


def main():
    fig, axs = plt.subplots(2, 2, figsize=(15, 7.6), facecolor="white")
    for ax, (kind, f) in zip(axs.flat, KINDS):
        Lc = m.EDGE_L["z"]
        sh, fi, bl = m.cassette(kind, f, Lc)
        bar = cell.box(m.BAR[0], m.BAR[1], m.BAR[2], m.BAR[3], -Lc - 5, Lc + 5)
        led = cell.box(m.LED_D - 5, m.LED_D + 5, -6.0, m.LED_H, -Lc, Lc)
        plate = cell.box(-60, 0, -m.T, 0, -10, 10)
        for shape, col in ((m.holder("+z"), "#e2d3b3"), (bar, "#c9ced6"), (led, "#ffd75e"), (sh, "#55585e"), (fi, "#8fd3ff"),
                           (bl, "#7a6a52"), (plate, "#111")):
            for tris in faces(shape):
                ax.add_collection(PolyCollection(tris, facecolors=col, edgecolors="none", antialiased=False))
        F, rs = rays(kind, f)
        land = []
        for P, Q in rs:
            ax.plot([F[0], P[0]], [F[1], P[1]], color="#e8a33d", lw=0.6, alpha=0.6)
            if Q is None:                                    # reflected up or outward: lost in the housing
                ax.plot([P[0], P[0] + 3], [P[1], P[1] + 3], color="#999", lw=1.0)
                continue
            ax.plot([P[0], max(Q[0], -60)], [P[1], P[1] + (max(Q[0], -60) - P[0]) * (Q[1] - P[1]) / (Q[0] - P[0])], color="#e8a33d", lw=1.0)
            land.append(-Q[0])
        name = f"parabola, focal length {f:.0f} mm" if kind == "parabola" else "flat mirror (for comparison)"
        lost = sum(Q is None for _, Q in rs)
        extra = f"\n{lost} of {len(rs)} traced rays never reach the plate (grey)" if lost else ""
        ax.set_title(f"{name}: lands {min(land):.0f}-{max(land):.0f} mm in from the edge{extra}", fontsize=10.5)
        ax.set_xlim(-60, 32); ax.set_ylim(-14, 22); ax.set_aspect("equal"); ax.set_facecolor("#f4f6f8")
        ax.set_xlabel("mm out from the plate's edge"); ax.set_ylabel("mm above the plate's face")
    axs[0, 0].annotate("plate", (-40, -1.6), (-55, 8), arrowprops=dict(arrowstyle="-", lw=.7))
    axs[0, 0].annotate("aluminium bar\n(heatsink)", (8, -7.6), (-30, -12), arrowprops=dict(arrowstyle="-", lw=.7))
    axs[0, 0].annotate("LED, facing out", (14, -5.5), (20, -12), arrowprops=dict(arrowstyle="-", lw=.7))
    axs[0, 0].annotate("printed holder", (26, 5), (20, 21), arrowprops=dict(arrowstyle="-", lw=.7))
    axs[0, 0].annotate("cassette with\nmirror film", (8, 12), (-30, 16), arrowprops=dict(arrowstyle="-", lw=.7))
    axs[0, 0].annotate("slit blades", (2.7, 0), (-20, 4), arrowprops=dict(arrowstyle="-", lw=.7))
    out = m.OUT / "bench" / "cassettes.png"
    fig.savefig(out, dpi=100, bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main()
