"""The frost cold plate, as a flat part for a laser-cutting service (SendCutSend and the like).

    python hardware/frost-plate/make_plate.py             writes plate-80mm.dxf and a preview
    python hardware/frost-plate/make_plate.py --size 100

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


def holes(size):
    c = size / 2 - INSET
    return [(x, y) for x in (-c, c) for y in (-c, c)]


def dxf(size):
    rows = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
            "0", "SECTION", "2", "ENTITIES"]
    for p in outline(size):
        if p[0] == "line":
            rows += ["0", "LINE", "8", "0", "10", f"{p[1]:.4f}", "20", f"{p[2]:.4f}", "11", f"{p[3]:.4f}", "21", f"{p[4]:.4f}"]
        else:
            rows += ["0", "ARC", "8", "0", "10", f"{p[1]:.4f}", "20", f"{p[2]:.4f}", "40", f"{p[3]:.4f}", "50", f"{p[4]:.4f}", "51", f"{p[5]:.4f}"]
    for x, y in holes(size):
        rows += ["0", "CIRCLE", "8", "0", "10", f"{x:.4f}", "20", f"{y:.4f}", "40", f"{HOLE / 2:.4f}"]
    return "\n".join(rows + ["0", "ENDSEC", "0", "EOF", ""])


def preview(size, path, scale=6):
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
    for x, y in holes(size):
        cv2.circle(img, at(x, y), int(HOLE / 2 * scale), (0, 0, 0), 2, cv2.LINE_AA)
    m = MODULE / 2
    cv2.rectangle(img, at(-m, m), at(m, -m), (180, 120, 40), 1, cv2.LINE_AA)
    cv2.imwrite(str(path), img)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--size", type=float, default=80.0, help="side of the square, mm")
    size = ap.parse_args().size
    if size < MODULE + 4 * INSET:
        raise SystemExit(f"Too small: the holes must clear the {MODULE:g} mm module")
    out = HERE / f"plate-{size:g}mm.dxf"
    out.write_text(dxf(size))
    preview(size, HERE / f"plate-{size:g}mm-preview.png")
    print(f"wrote {out}: {size:g} mm square, 4 holes of {HOLE} mm at {INSET:g} mm from the edges")
