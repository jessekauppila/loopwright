# Frost cell: a first assembly model

    ~/.venvs/cad/bin/python hardware/frost-rig/fetch_vendor.py   the makers' 3D files, into vendor/ (not in git)
    ~/.venvs/cad/bin/python hardware/frost-rig/cell.py           STLs, three pictures and a sheet of the printed parts, into out/ (not in git)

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
| CPU cooler, mister, H-bridge, 40 mm fan | **placeholders**: measure the real ones with calipers |

Not yet parts to print: walls, fixings and fits come once the cooler is
measured.

Upright suits the cooler too: tower coolers are made to sit sideways on a
PC's upright motherboard. Flat with the plate facing up, the heat pipes
would run downward from the base, the orientation they work worst in (how
much worse depends on the pipes; not measured).
