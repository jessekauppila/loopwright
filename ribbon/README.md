# Ribbon

An SO-101 arm swings a ribbon on a stick. A camera scores what the ribbon
does, and a search maps which patterns, sizes and speeds hold a shape.

The plan is in `../docs/ribbon-test-plan.md`. There is no arm and no camera
yet. What exists is two digital tests: the ribbon predictor, and a paper
comparison of ways to hold the stick.

## The digital test: the trailing-chain predictor

Give it a tip pattern and it draws the ribbon shape the trailing-chain model
predicts. From the repo root, with the `.venv` set up:

    .venv/bin/python ribbon/predict.py --pattern circle --size 20 --speed 1.5 --length 1.0
    .venv/bin/python ribbon/predict.py --pattern figure-eight --links 1000
    .venv/bin/python -m pytest ribbon

Each run writes `runs/<run id>.rrd` (the Rerun recording) and
`runs/<run id>.json` (settings and scores), then opens the Rerun viewer.
`runs/` is not kept in git.

| File | What it holds |
| --- | --- |
| `chain.py` | The model: each point follows the one before it at a fixed distance. Also the "path memory" line it is compared with |
| `patterns.py` | Circle and figure-eight tip paths, with a smooth ramp up to speed |
| `predict.py` | The command: runs the model, logs to Rerun, writes the run files |
| `test_chain.py` | Five checks with known answers |

In the viewer:

- **Pink line:** the chain model's ribbon.
- **Blue line:** the last ribbon-length of the tip's path, the plan's "the
  ribbon is a memory of the path" rule.
- **Grey line:** the whole tip path. **White dot:** the tip.
- **Plots:** tip speed, and the average gap between pink and blue.

## What the digital test showed (Nov 28, 2026)

These are properties of the model, computed here. Nothing was measured on a
real ribbon.

- **The number of links changes the answer a great deal.** On a 20 cm circle
  with a 1 m ribbon, the average gap between the chain and the path memory
  is about 360 mm at 10 links, 62 mm at 200 and 13 mm at 1000. Short links
  redraw the path; long links spiral inward.
- **Long links leave a dead tail.** Each link on a circle settles on a
  smaller circle than the one before. Once the chain reaches the centre, the
  rest of the ribbon stops moving and stays where it was last dragged.
- **Speed does not change the shape.** The model is geometry only. Slow and
  fast runs draw the same ribbon; only the clock differs.

So the link length is a setting that has to come from a real ribbon. The hand
test footage is the first chance to fit it.

## The mount check: where and how to hold the stick

`mounts.py` compares ways of holding the stick, on paper. For each mount,
pattern and size it finds the fastest tip speed at which no joint turns
faster than the servo's no-load rating of 270 degrees a second.

    .venv/bin/python ribbon/mounts.py
    .venv/bin/python ribbon/mounts.py --stick 0.8
    .venv/bin/python ribbon/mounts.py --view forward-square --pattern circle --size 20

`--view` opens a 3D view of the arm tracing the pattern, with each joint's
speed and angle plotted beside it. `arm.py` holds the arm's geometry, taken
from the public SO-101 model. The stick is assumed to start at the wrist-roll
output, in place of the gripper.

### What the mount check showed (Nov 30, 2026)

All of this is an estimate. The arm's geometry is from the public model, not
a measured arm. The speed limit is the no-load rating, so real speeds will be
lower, and acceleration, heat and stick flex are not considered.

Fastest tip speed for a 20 cm circle with a 60 cm stick:

| Mount | Fastest tip speed | Ribbon hangs clear of the arm by |
| --- | --- | --- |
| Arm and stick in one line, straight up | Cannot draw it: the tip is already at full reach | 0 cm |
| Stick straight up, forearm level, camera at the side | Cannot draw it: the wrist is at its limit | 0 cm |
| Stick straight up, forearm level, camera overhead | Past a joint limit (0.7 m/s for a 10 cm circle) | 0 cm |
| Stick leaning 45 degrees, camera at the side | Cannot draw it (0.3 m/s for a 10 cm circle) | 42 cm |
| Stick leaning 45 degrees, pattern square to the stick | 2.8 m/s | 42 cm |
| Stick level, pointing at the camera, pattern square to the stick | 4.0 m/s | 60 cm |
| The same with a socket angled 15 degrees | 3.9 m/s | 58 cm |

- **The tip is fast across the stick and slow along it.** The stick is much
  longer than the arm, so every joint swings the tip sideways and none can
  push it far in or out. A pattern has to lie square to the stick.
- **So the camera looks down the length of the stick,** not at the arm from
  the side.
- **Pointing the stick straight up loses the base joint.** That joint then
  turns about the stick's own line and barely moves the tip. A level stick
  gives it the longest lever.
- **A straight-up stick hangs the ribbon on the arm.** A level or leaning
  stick hangs it 40 to 60 cm clear.
- **An angled socket gains nothing here.** It matters only if the wrist-roll
  joint is to draw circles by itself.
- **A longer stick is faster on paper:** 3.1 m/s at 40 cm, 4.0 at 60 and 5.0
  at 80, for the level stick. Not counted: a longer stick is heavier to
  swing and bends more.

### Painting a dome (Nov 30, 2026)

Jesse's idea, tested on paper the same way: keep the arm and stick in one
straight line, swing it about the shoulder so the tip paints a dome about
0.9 m in radius, and wrap the pattern over the top with its middle straight
above the base. Only the base joint and the shoulder-lift joint move.

    .venv/bin/python ribbon/mounts.py --only dome,dome-sideways
    .venv/bin/python ribbon/mounts.py --view dome --pattern figure-eight --size 100

Figure-eight with its crossing above the base, 60 cm stick. Size is measured
over the dome's surface, end to end.

| Size | Fastest tip speed | Loops a second | Ribbon clear of the arm at the start |
| --- | --- | --- | --- |
| 30 cm | 0.7 m/s | 0.8 | 6 cm |
| 60 cm | 1.4 m/s | 0.8 | 16 cm |
| 100 cm | 2.2 m/s | 0.7 | 28 cm |
| 150 cm | 3.1 m/s | 0.7 | 42 cm |

- **A figure-eight through the top is the natural pattern for this mount.**
  The shoulder swings the stick over the top and back; the base joint only
  rocks 45 degrees each way to steer the swing. No joint goes near a limit.
- **The base joint sets the pace.** It makes the same quarter turn however
  big the figure is, so every size takes about 1.3 seconds a loop. Bigger
  figures are faster at the tip because they cover more ground in that time.
- **The long way must run front to back.** Turned side to side, the base
  joint would need more than its 220 degrees of travel.
- **A circle around the top cannot be drawn.** It needs the base joint to
  turn all the way round, and it cannot.
- **The start matters for the ribbon.** At the top the ribbon hangs on the
  arm. Starting a run at the far end of the figure, leaning forward, hangs
  it clear by the distances in the table.
- **These speeds are more believable than the flat-pattern ones.** The
  joints reverse about once a second, not many times. Whether the servos can
  supply that acceleration is still not checked.

## Next

The hand test from the plan: a dowel, two or three ribbons and a phone
filming in slow motion, to find what tip speed holds a shape. Its footage
also gives the first real ribbon shapes to set the link length against.
