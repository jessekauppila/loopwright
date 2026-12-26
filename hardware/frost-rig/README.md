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

## The frost module on two rails (`modules.py`)

    ~/.venvs/cad/bin/python hardware/frost-rig/modules.py     quick, desk, module, chamber and big views, into out/modules/

Decided Dec 22, 2026 (see `docs/decisions.md`); the module docstring describes
every part. Flat drawings: https://claude.ai/artifact/XUKgYq2kn8ZhXgeNJwKyAT ;
3D: https://claude.ai/artifact/VJC8R9d24TXijePr4B39nk

| View | What it is |
| --- | --- |
| quick | stage 1: a Peltier on a CPU cooler under a 70 mm offcut |
| desk | stage 2 and 3: one 6 in plate on two rails, chamber, stand, camera, mister, pump, radiator |
| module | the sandwich alone: rails, strips, plate, latch, foam, cold module, back plate |
| chamber | the chamber alone |
| big | 18 x 12 in plate, three rails, six modules, one chamber, on a wall |

Placeholders: water block, springs, LED bars, mister, pump, radiator, CPU
cooler. Screws are drawn without holes. Measure the 80/20 (outside size, slot
opening, lip thickness) before printing anything that rides in a slot.

### Stages and cost (Dec 22, 2026)

The first table was the estimate. The parts list in `parts.json` came later
(listings found Dec 22, 2026, eBay included), and its totals are higher for
stage 1. That's because stage 1 now buys the driver, the thermometers and the
humidity sensor, and every later stage reuses them: about $190-275, then
$310-390, then $215-300. Each line in it says whether the price was read from
the seller's page, from a search snippet, an estimate or a used eBay listing.

Write-ups: [Frost, simply](https://claude.ai/artifact/7YWCVY5Sk6A4ae5qwgaye9)
(plain) and [Frost rail sandwich, drawn](https://claude.ai/artifact/XUKgYq2kn8ZhXgeNJwKyAT)
(13 drawings plus the parts list).

Run cycle (estimated): dry the chamber below about 20% RH with silica gel and
a fan, cool the plate, add mist in steps, steer by plate temperature,
photograph from one lit side at a time, reverse to melt, drain, dry again.

Build it in seven steps, one at a time, each answering one question (the
`steps` list in `parts.json`): (1) does it frost, about $110-135; (2) does dry
air change it, $49-60; (3) the full plate on the rails, still on the tower
cooler, $100-130; (4) the water loop, $200-230; (5) the chamber and the light,
$140-165; (6) mist, $65-75. Core total about $665-795. (7) A gallery finish
is optional, $150-230. Step 3 runs the full plate on air before the water loop
is bought: estimated -5 to -10 C, enough to test evenness, the ribs and the
rails.

The 3D model has the ribbed grooves and the double chamber walls (Dec 22).
`out/modules/desk/cut_groove.png` is a cut through the top groove. `section.py` draws a labelled colour cut
(`out/modules/desk/section.png`). `plate_heat.py` maps plate temperature for
several Peltier layouts and `raking_light.py` how the raking light fades; both
are estimates, written up at https://claude.ai/artifact/3PQbcvRbjP43s2UDJgWDK5. The same page has the
first light test (colour, polarizers, breathing) and ideas for keeping the
frost moving instead of melting it.

First estimate:

| Stage | What | Answers | Cost |
| --- | --- | --- | --- |
| 1. Quick test | Peltier, CPU cooler, aluminium offcut, 12 V supply, H-bridge, thermometer | does it frost, how fast, does it reverse | about $40-70 |
| 2. Desk test | 6 in plate on the rails, water-cooled, foam, sensors | how cold and how even at full size; cycle times | about $245-340 |
| 3. Chamber | glass, four-side lights, mist, gaskets, warming strip | steering and imaging | about $170-275 |

Calculated, not measured: the 6 in plate reaches about -14 C with a decent
water cooler; a cycle (cool, then reverse to clear) takes roughly 20-35 min.

### Where to get the plate (searched Dec 22, 2026; no quotes taken)

- McMaster-Carr 7083T31: black anodized 6061 bar, 1/4 x 6 in, cut to length:
  a 6 x 6 in plate with no holes, next-day. Only 6 or 12 in wide.
- SendCutSend: 6061 at 0.250 in with black Type II anodize, up to 23 x 23 in,
  but anodized parts need one hanging hole (0.063 in min): put it in a corner
  the strips cover. Edges come out black.
- Xometry: pre-anodized black 6061, 0.063-0.500 in, laser cut: no hole, but
  cut edges likely bare.
- Plain 6061 1/4 in plate (Zoro, Online Metals, Metals Depot) plus a local
  anodizer, for sizes past 23 in.

### What the papers say (read Dec 22, 2026)

- Labuschagne, Zhu, Rohlfs (Univ. Twente / RWTH Aachen), "Micro-CT compatible
  platform for frost formation studies", IEA Heat Pump Conference 2026,
  https://doi.org/10.23697/0c4j-ja80 . A Peltier cold plate in a small wind
  tunnel, humid air over it. Droplets condensed first (within 2 min), froze
  at about 21 min starting at the colder edges, and the front crossed the
  plate in about 15 s. The result was frozen droplets under a dull, even
  white frost: the failure to avoid. Edges and where the air arrives frosted
  most.
- Libbrecht (Caltech), plate-on-pedestal growth, arXiv 1503.01019. A Peltier
  stage at -15 C with warmer air at -14 C above; a single seed crystal grown
  2-3.6 mm in 30-90 min, imaged by microscope at 1 um per pixel. Raising the
  temperature gap starts branching; lowering it again facets; a low-then-high
  sequence places side branches. Too high a gap condenses droplets, which
  later freeze and stop growth. Seeding is "perhaps the most difficult step".
- Takeaway for the rig: get the plate below freezing before the humid air
  arrives, and raise humidity in small steps, so vapour deposits as ice
  rather than condensing as water. Seed where ferns should start.
