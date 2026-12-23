"""The prototype plate for SendCutSend: 6 x 6 in, four corner holes for M5 90-degree countersinks.

    ~/.venvs/cad/bin/python hardware/frost-rig/plate_dxf.py      writes plate_6in_m5_countersunk.dxf here

Draw only the minor hole (SendCutSend: M5 x 0.8, 90 deg, minor 5.00 mm); pick countersink on those holes in their
app, 1/4 in (.250) 6061 T6, black anodize. Holes 20 mm in from each edge (their page gives no edge minimum)."""
import ezdxf

from modules import HERE_DXF_SIZE as SIZE, HOLE_IN, HOLE_D  # noqa: E402  (defined in modules.py, so the 3D model agrees)
from pathlib import Path


def main():
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (SIZE, 0), (SIZE, SIZE), (0, SIZE)], close=True)
    for x in (HOLE_IN, SIZE - HOLE_IN):
        for y in (HOLE_IN, SIZE - HOLE_IN):
            msp.add_circle((x, y), HOLE_D / 2)
    out = Path(__file__).with_name("plate_6in_m5_countersunk.dxf")
    doc.saveas(out)
    print(out)


if __name__ == "__main__":
    main()
