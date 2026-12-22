# Frost cell: a first assembly model

    ~/.venvs/cad/bin/python hardware/frost-rig/fetch_vendor.py   the makers' 3D files, into vendor/ (not in git)
    ~/.venvs/cad/bin/python hardware/frost-rig/cell.py           STLs, pictures, a sheet of the printed parts, and the
                                                                 whole rig as frost_cell.step (CAD) and frost_cell.glb (web), into out/ (not in git)
    ~/.venvs/cad/bin/python hardware/frost-rig/cell.py --cells 2           a 2 x 2 grid of cells behind one 260 mm plate
    ~/.venvs/cad/bin/python hardware/frost-rig/cell.py --camera-mount frame    the camera on a frame of four posts instead

Each size goes to its own folder, out/1-cell/ or out/2x2/.

The cell stands upright like a window, so it can grow into a wall piece.
From the front: the camera on posts, an acrylic window, a 50 mm deep black
chamber with light strips hidden under lips on both sides, the black plate,
the Peltier module in foam, a printed clamp, then the CPU cooler with its fan
blowing up through the fins. Below the plate: a gutter for melt water, and a
mist chamber (mister in a water cup, a 40 mm fan, a silica gel drawer) whose
damp air rises through a slot at the front, away from the plate. Above the
cooler: a bay for the Pi and the H-bridge.

| Part | Where its shape comes from |
| --- | --- |
| Camera Module 3, SHT45 | the makers' own STEP files |
| Plate | `../frost-plate/make_plate.py` |
| Peltier module | 40 x 40 x 3.8 mm |
| Pi 3A+ | Raspberry Pi's drawing: 65 x 56, holes 58 x 49, header 8.5 tall |
| Arctic Freezer 36 cooler | Arctic's drawing (126 wide, 159 base to top, 104 across the fans); its base and heat pipes are drawn simply until measured |
| Mister, Cytron MD13S driver, 40 mm fan | **placeholders**: measure the real ones with calipers |

Not yet parts to print: walls, fixings and fits come once the cooler is
measured.

Upright suits the cooler too: tower coolers are made to sit sideways on a
PC's upright motherboard. Flat with the plate facing up, the heat pipes
would run downward from the base, the orientation they work worst in (how
much worse depends on the pipes; not measured).

## The camera mount

The stick holder's idea turned to the camera: one 8 mm D-shaped post stands
out of the chamber's top, and a printed carriage slides along it. The
carriage's collar is slit, and a small hose clamp squeezes it onto the post.
The post's flat stops it turning, so the picture never rotates between runs.
A stop ring behind the collar marks the distance, so the camera goes back
to the same place after it comes off. Sliding the carriage changes the
distance, and with it focus and field of view, which a frame of four posts
(`--camera-mount frame`) fixes.

## Scaling: a grid of cells

A cell is one Peltier module, one Freezer 36, one printed clamp, one
DS18B20 and one Cytron MD13S driver. A bigger piece is a grid of the same
cells on a 130 mm pitch (the cooler's 126 mm, and a little air) behind one
plate, 1/4 in thick so the cold spreads between modules
(`../frost-plate/make_plate.py --size 260 --cells 2`). The fans blow up, so a
lower row warms the air the row above it breathes; a rough estimate is a few
degrees, not measured. Each cell can run at its own temperature, which puts a
gradient across one plate. The camera stands farther back on a bigger plate
(`lens_distance`).

## The cell and its box (`modules.py`)

    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py     the cell, the box and the desk test, into out/modules/

Decided Dec 22 (see `docs/decisions.md`); the module docstring describes
every part. One Peltier module on a water block inside a 6 in square of 80/20
1010. The cold parts hang off a 1/8 in aluminium back plate on four springs
and press the Peltier onto a 6 in, 1/4 in black plate on the front, which
stands off the square on printed pads with nylon screws. 1 in XPS foam board
fills the square. The box hangs on the square by a tongue in the top rail's
slot and two thumb screws; its bezel hides the plate's edges; LED bars in
hoods rake light in through slits in swappable cards.

| View | What it is |
| --- | --- |
| cell | the square, back plate, cradle, springs, block, Peltier, foam, black plate |
| box | bezel, walls, window and ring, slit cards, light hoods, thumb screws, sensor |
| desk | cell and box on an 80/20 stand, with mist unit, camera, pump and radiator |

Printed parts: the cradle, standoff pads, box (about 160 mm, fits the X2D),
window ring, slit cards, light hoods, mist tray and camera bracket.
Placeholders: water block, springs, pump, radiator, mist unit, LED bars, and
the 80/20 profile (1010 assumed until Jesse confirms his). In the model, x
runs to the viewer's left when seen from the front.
