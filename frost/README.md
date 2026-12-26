# Frost

A rig that grows window frost on a cold glass pane and learns to steer it
between pattern types: ferns, plates, granular crust and clear glass.

The plan, the loop, the stack and the order list are in the frost handoff
doc: https://claude.ai/artifact/Eg8V9L6QHz5ne2FoRfyKcv (not yet copied into
this repo). The rig, its wiring and the build order are drawn in
https://claude.ai/artifact/2rkhp4y4rCwkF5WR2Yg9oj

On hand: the Dometic compressor cooler, a Raspberry Pi and a Pi camera.
Next step: the glass test (about $56 of parts), to see whether this cooler
makes frost worth chasing.

## The thermal model: predictions before the glass test (Dec 21, 2026)

How cold the glass gets, how fast, and whether the heater pads clear it.
From the repo root, with the `.venv` set up:

    .venv/bin/python frost/thermal.py --steady
    .venv/bin/python frost/thermal.py --under-fan 1.5 --hood
    .venv/bin/python -m pytest frost

`--steady` prints a table; without it, one cycle (cool 40 min, melt 8 min
with the pads, cool 20 min) goes to `runs/<run id>.rrd` and `.json` and
opens Rerun. Every number below is a prediction, not a measurement. The
weakest guesses are how much air leaks through the hood, and what the glass
radiates to. The glass test is what checks them; then the model gets fitted.

6 mm glass, cooler at −22 °C, room 20 °C and 40% humidity:

| Set-up | Top of the glass, settled |
| --- | --- |
| Open top, no fan | +0.6 °C: no frost |
| Open top, fan blowing under the glass at 1.5 m/s | −6.9 °C |
| Hood, no fan | −1.7 °C |
| Hood and the fan | −9.3 °C |
| Hood and the fan, at 3 m/s, hood sealed well | −14.0 °C |

- **The cooler alone will barely freeze the glass.** Cold air sinks to the
  bottom, so the air under the glass is still and warmest. A small fan inside
  the cooler blowing along the underside matters more than anything else.
- **Thinner glass hardly helps:** 3 mm is about 0.4 °C colder than 6 mm. The
  air on each side insulates far more than the glass does.
- **Ferns (near −15 °C) need everything:** the fan, a well-sealed hood, and
  perhaps a colder cooler.
- **Room air wets the glass before it frosts.** At 20 °C and 40% humidity the
  dew point is +6 °C, so cooling glass passes through a film of water first,
  which freezes to the milky crust. For ferns: cool the glass under dry air,
  then bring in the damp air. (So the hood starts dry and the atomizer comes
  on once the glass is cold.)
- **The pads clear only what they sit on.** Glass carries heat sideways
  slowly. On a 15 cm pane two pads (3.7 W each at 5 V, Adafruit's figure)
  clear their ends in about 4 minutes, while the middle is still −5 °C after
  8. On a 10 cm pane the two pads cover it all and it clears in 3 minutes.
  So: a 10 cm pane, or a pad under the middle, or warm air blown over the top.

The crystal types in the table come from the handoff's recollection of
Nakaya's diagram, not yet checked against Libbrecht.

## A Peltier plate instead of the cooler (Dec 21, 2026)

The cooler test above looks marginal for ferns, so a second rig is on the
table: a black anodized aluminium plate on one TEC1-12706 Peltier module, on
a CPU cooler, under a shallow closed box. The Pi sets the plate's temperature
directly, and running the module backwards melts the frost.

    .venv/bin/python frost/peltier.py                   plate sizes against heatsinks
    .venv/bin/python frost/peltier.py --dt-max 55       the same with a weaker module
    .venv/bin/python frost/peltier.py --run --plate-cm 8

Predicted, not measured: 8 cm plate, closed box, room at 20 °C.

| Module | Good tower cooler (0.15 K/W) | Small CPU cooler (0.3) | Cheap kit fins (0.5) |
| --- | --- | --- | --- |
| As good as its sheet (dT max 66 K) | −27 °C | −21 °C | −15 °C |
| A bit worse (55 K) | −17 °C | −12 °C | −7 °C |
| Much worse (45 K) | | −4 °C | +1 °C |

- **The heatsink and the module's real strength decide it.** Plate size
  matters less: 6 to 10 cm changes it by 2 to 3 °C.
- **It is fast:** below −10 °C in 2 to 4 minutes, and melted in under a minute
  backwards at 2 A. So runs of a few minutes, not half an hour.
- **Wired straight to 12 V** it runs near its best current, about 4.7 A and
  56 W, so a first test needs no controller.
- Cheap modules are known to fall short of their sheet; by how much is what
  the first test measures. Fit `--dt-max` to it.
