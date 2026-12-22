"""The frost cold plate, as a flat part for a laser-cutting service (SendCutSend and the like).

    python hardware/frost-plate/make_plate.py             writes plate-80mm.dxf and a preview
    python hardware/frost-plate/make_plate.py --size 100
    python hardware/frost-plate/make_plate.py --size 260 --cells 2    a plate over four modules, 130 mm apart

A square of 1/8 in (3.175 mm) aluminium, 5052 or 6061, black anodized, with
rounded corners and a clamping hole near each corner. The Peltier module
(40 mm) sits under the middle; the holes stay clear of it. Millimetres.
Anodizing services want at least one hole, which these are.
"""
import argparse
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
MODULE = 40.0
HOLE = 3.4         # clearance for M3 nylon screws: nylon, so they carry little heat into the plate
INSET = 6.0        # hole centres from the edges
CORNER = 3.0


def outline(size):
    """Lines and arcs of the rounded square, centred on 0, 0: ("line", x0, y0, x1, y1) or ("arc", cx, cy, r, a0, a1)."""
    h, r = size / 2, CORNER
    parts = []
    for k, (cx, cy) in enumerate(((h - r, h - r), (-h + r, h - r), (-h + r, -h + r), (h - r, -h + r))):
        parts.append(("arc", cx, cy, r, 90 * k, 90 * k + 90))
    parts += [("line", h - r, h, -h + r, h), ("line", -h, h - r, -h, -h + r), ("line", -h + r, -h, h - r, -h), ("line", h, -h + r, h, h - r)]
    return parts


def centres(size, cells=1):
    """Middle of each cell's Peltier module, for a plate over a cells x cells grid."""
    s = size / cells
    return [(-size / 2 + s * (i + 0.5), -size / 2 + s * (j + 0.5)) for i in range(cells) for j in range(cells)]


def holes(size, cells=1):
    """Four clamping holes round each module, INSET from the edges of its share of the plate."""
    c = size / cells / 2 - INSET
    return [(cx + x, cy + y) for cx, cy in centres(size, cells) for x in (-c, c) for y in (-c, c)]


def dxf(size, cells=1):
    rows = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
            "0", "SECTION", "2", "ENTITIES"]
    for p in outline(size):
        if p[0] == "line":
            rows += ["0", "LINE", "8", "0", "10", f"{p[1]:.4f}", "20", f"{p[2]:.4f}", "11", f"{p[3]:.4f}", "21", f"{p[4]:.4f}"]
        else:
            rows += ["0", "ARC", "8", "0", "10", f"{p[1]:.4f}", "20", f"{p[2]:.4f}", "40", f"{p[3]:.4f}", "50", f"{p[4]:.4f}", "51", f"{p[5]:.4f}"]
    for x, y in holes(size, cells):
        rows += ["0", "CIRCLE", "8", "0", "10", f"{x:.4f}", "20", f"{y:.4f}", "40", f"{HOLE / 2:.4f}"]
    return "\n".join(rows + ["0", "ENDSEC", "0", "EOF", ""])


def preview(size, path, scale=6, cells=1):
    import cv2
    import numpy as np
    n = int(size * scale + 40)
    img = np.full((n, n, 3), 255, np.uint8)
    at = lambda x, y: (int(round(n / 2 + x * scale)), int(round(n / 2 - y * scale)))
    for p in outline(size):
        if p[0] == "line":
            cv2.line(img, at(p[1], p[2]), at(p[3], p[4]), (0, 0, 0), 2, cv2.LINE_AA)
        else:
            pts = [at(p[1] + p[3] * math.cos(math.radians(a)), p[2] + p[3] * math.sin(math.radians(a))) for a in np.linspace(p[4], p[5], 12)]
            cv2.polylines(img, [np.array(pts)], False, (0, 0, 0), 2, cv2.LINE_AA)
    for x, y in holes(size, cells):
        cv2.circle(img, at(x, y), int(HOLE / 2 * scale), (0, 0, 0), 2, cv2.LINE_AA)
    m = MODULE / 2
    for cx, cy in centres(size, cells):
        cv2.rectangle(img, at(cx - m, cy + m), at(cx + m, cy - m), (180, 120, 40), 1, cv2.LINE_AA)
    cv2.imwrite(str(path), img)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--size", type=float, default=80.0, help="side of the square, mm")
    ap.add_argument("--cells", type=int, default=1, help="a plate over a cells x cells grid of Peltier modules")
    args = ap.parse_args()
    size, cells = args.size, args.cells
    if size / cells < MODULE + 4 * INSET:
        raise SystemExit(f"Too small: each cell's holes must clear its {MODULE:g} mm module")
    name = f"plate-{size:g}mm" + (f"-{cells}x{cells}" if cells > 1 else "")
    out = HERE / f"{name}.dxf"
    out.write_text(dxf(size, cells))
    preview(size, HERE / f"{name}-preview.png", 6 if size < 150 else 3, cells)
    print(f"wrote {out}: {size:g} mm square, {4 * cells * cells} holes of {HOLE} mm")
