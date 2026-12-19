# Ribbon stick holder

A printed holder that takes the place of the SO-101 follower's moving jaw, so
the gripper servo swings a stick. Why, and what it gains on paper, is in
`docs/decisions.md` (2026-12-14) and `ribbon/README.md`.

Not printed or test-fitted yet.

## Files

| File | What it is |
| --- | --- |
| `holder.scad` | Every dimension, the trimming against the servo and gripper body, the cuts, the sleeve, and the assembly |
| `holder_cq.py` | The same shapes as true solids on the official STEP file, with filleted joins |
| `build.sh` | Builds everything and checks for collisions |
| `page/`, `show.sh` | A page showing the holder beside a Rerun recording |
| `previews/` | Pictures of the current design |

`stl/` (the print files) and `page/models/` are built, not kept in git.

## Building

    hardware/ribbon-stick-holder/build.sh
    hardware/ribbon-stick-holder/build.sh 3.2 4.5     also a sleeve for a rod 3.2 mm at the mouth, 4.5 mm at the butt

It needs OpenSCAD, CadQuery in `~/.venvs/cad`, and this repo's `.venv`. It
fetches the official SO-101 files into `data/so101/` if they are missing,
and takes about three minutes. The collision line at the end should read 0
at every angle.

## Printing

- `stl/stick-holder.stl`: as it loads, one ear of the yoke flat on the bed.
  Tree supports.
- `stl/sleeve-<d>mm.stl`: upright, lip down, no supports. One per stick.
  `sleeve-4mm-snug.stl` is a tighter spare for the 4 mm wand, marked by a flat
  on its lip.
- `stl/gripper-body-no-fixed-jaw.stl`: only if the stock body's fixed jaw
  gets in the stick's way.

Hardware: two M3 x 20 screws and nuts, and a short piece of 1.75 mm filament
as the retaining pin.

## Ideas for the next version

- **A flat face to print on** (Jesse, 2026-12-14). The stock moving jaw has a
  flat side and prints lying on it, 22 mm tall. The holder cannot use that
  face: its clamp points the other way, to centre the stick in the jaw's
  travel. It prints standing on one ear instead (about 5 cm2 on the bed, 48
  mm tall, supports under the clamp and between the ears). The idea: bring
  the underside of the wedge, the clamp's root and the rib down level with
  the lower ear's outer face, so the whole underside is one flat face.
  Supports would then be needed only in the gap between the ears. Use
  chamfers, not rounding, on the edges that touch the bed. Expect a few
  grams more plastic; check the collision line after.
- **Trim against a smooth swept shape.** Trimming against a join of turned
  copies is what leaves the mesh slivers that `build.sh` cleans up.
- **Fillet the rest.** 54 of the new edges are rounded; 178 are still sharp.
