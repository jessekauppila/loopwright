"""The 1/8 in prototype plate: a 6 x 6 in square cut from a 12 x 12 in black anodized blank, four M3 countersunk corner
holes 15 mm in from each edge. Writes a DXF and a 1:1 drilling template to print (check the 100 mm scale bar first).

    ~/.venvs/cad/bin/python hardware/frost-rig/plate_dxf.py

Drill 3.2 mm, then countersink lightly (90 deg) until a black nylon M3 flat-head sits flush."""
from pathlib import Path

import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from modules import HERE_DXF_SIZE as SIZE, HOLE_IN, HOLE_D

HERE = Path(__file__).parent
HOLES = [(x, y) for x in (HOLE_IN, SIZE - HOLE_IN) for y in (HOLE_IN, SIZE - HOLE_IN)]


def dxf():
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (SIZE, 0), (SIZE, SIZE), (0, SIZE)], close=True)
    for x, y in HOLES:
        msp.add_circle((x, y), HOLE_D / 2)
    out = HERE / "plate_6in_m3_drill.dxf"
    doc.saveas(out)
    return out


def template():
    mm = 1 / 25.4
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 8.5 / mm); ax.set_ylim(0, 11 / mm); ax.axis("off")
    ox, oy = (8.5 / mm - SIZE) / 2, 50
    ax.add_patch(plt.Rectangle((ox, oy), SIZE, SIZE, fill=False, lw=0.6))
    for x, y in HOLES:
        ax.plot([ox + x - 6, ox + x + 6], [oy + y, oy + y], "k", lw=0.4)
        ax.plot([ox + x, ox + x], [oy + y - 6, oy + y + 6], "k", lw=0.4)
        ax.add_patch(plt.Circle((ox + x, oy + y), HOLE_D / 2, fill=False, lw=0.4))
    ax.plot([ox, ox + 100], [oy - 20, oy - 20], "k", lw=1.2)
    ax.text(ox + 50, oy - 28, "this bar must measure 100 mm: print at 100%, no scaling", ha="center", fontsize=9)
    ax.text(ox, oy + SIZE + 8, f"Frost plate, 6 x 6 in ({SIZE} mm). Four holes {HOLE_D} mm, {HOLE_IN:.0f} mm in from each edge.\n"
            "Tape to the plate, centre-punch the crosses, drill 3.2 mm, countersink 90 deg until an M3 flat-head sits flush.",
            fontsize=9, va="bottom")
    out = HERE / "plate_6in_m3_template.pdf"
    fig.savefig(out)
    return out


if __name__ == "__main__":
    print(dxf()); print(template())
