"""Islands: parts of a layer that rest on nothing in the layer below, so they would start in mid-air.

    ~/.venvs/cad/bin/python islands.py part.stl [more.stl ...]

The part is checked as it lies, its lowest point on the bed. Each layer (0.2 mm) is drawn on a 0.1 mm grid; a
patch that does not touch the layer below, give or take one grid step, is an island. Before the parts, it checks a
made-up hook whose downward leg starts in mid-air, and stops if that island is not found.
Exits 1 if any part has an island. Binary STL, millimetres. Why: Bambu Studio warned of "floating regions" on the
first hub, where the nose left the root past its rounded bottom edge; its warning names no place.
"""
import sys

import numpy as np
from scipy import ndimage

LAYER, PX = 0.2, 0.1


def islands(t):
    t = t.copy()
    t[:, :, 2] -= t[:, :, 2].min()
    lo, hi = t.min((0, 1)), t.max((0, 1))
    xs, ys = np.arange(lo[0] - 1, hi[0] + 1, PX), np.arange(lo[1] - 1, hi[1] + 1, PX)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    found, prev = [], None
    for z in np.arange(LAYER / 2, hi[2], LAYER):
        above = t[:, :, 2] > z
        n_above = above.sum(1)
        cut = (n_above == 1) | (n_above == 2)
        segs = []
        for tri, ab in zip(t[cut], above[cut]):
            pts = [tri[i, :2] + (z - tri[i, 2]) / (tri[j, 2] - tri[i, 2]) * (tri[j, :2] - tri[i, :2])
                   for i, j in ((0, 1), (1, 2), (2, 0)) if ab[i] != ab[j]]
            if len(pts) == 2:
                segs.append(pts)
        inside = np.zeros(X.shape, bool)
        for (xa, ya), (xb, yb) in segs:           # even-odd rule along +x
            for j in np.where((ys >= min(ya, yb)) & (ys < max(ya, yb)))[0]:
                inside[xs < xa + (ys[j] - ya) / (yb - ya) * (xb - xa), j] ^= True
        if prev is not None:
            lab, n = ndimage.label(inside)
            under = ndimage.binary_dilation(prev, iterations=1)
            for i in range(1, n + 1):
                m = lab == i
                if not (m & under).any():
                    found.append((round(float(z), 1), round(float(m.sum() * PX * PX), 2),
                                  round(float(X[m].mean()), 1), round(float(Y[m].mean()), 1)))
        prev = inside
    return found


def read(path):
    return np.fromfile(path, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                       offset=84)["v"].astype(float)


def box(x0, y0, z0, x1, y1, z1):
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6),
             (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return v[np.array(faces)]


if __name__ == "__main__":
    hook = np.concatenate([box(0, 0, 0, 3, 3, 20), box(0, 0, 18, 12, 3, 21), box(9, 0, 10, 12, 3, 20)])
    if not any(abs(z - 10.1) < 0.3 for z, *_ in islands(hook)):
        sys.exit("islands.py: the control's island was not found; the check is broken")
    bad = False
    for f in sys.argv[1:]:
        got = islands(read(f))
        print(f"  {f}: " + ("no islands" if not got else
                            "; ".join(f"island at {z} mm up, {a} mm2, near x {x} y {y}" for z, a, x, y in got)))
        bad = bad or bool(got)
    sys.exit(1 if bad else 0)
