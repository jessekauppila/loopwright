# Ribbon

An SO-101 arm swings a ribbon on a stick. A camera scores what the ribbon
does, and a search maps which patterns, sizes and speeds hold a shape.

The plan is in `../docs/ribbon-test-plan.md`. There is no arm yet, and
nothing here has been measured on a real ribbon. What exists: two ribbon
models, a paper comparison of ways to hold the stick, a video reader, and a
comparison of both models against a clip. The reader and the comparison have
run on synthetic clips only.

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

- **Yellow line:** the physics ribbon (added Dec 7, see below).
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
speed and angle plotted beside it. Run `ribbon/fetch_arms.py` once to
download the arms' real shapes (about 15 MB each, kept out of git in `data/`);
without it the arm is drawn as plain lines. The tip's path is coloured by how
fast the joints would let the tip go there: purple slowest, cyan fastest. The stick is red and the
physics ribbon yellow. Every view uses the colours in `colours.py`.

![The squat arm on the dome figure-eight](../docs/squat-dome-view.jpg)

 `arm.py` holds the arm's geometry, taken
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

### Getting more speed out of the dome (Nov 30, 2026)

    .venv/bin/python ribbon/mounts.py --explore
    .venv/bin/python ribbon/mounts.py --view dome --pattern figure-eight --size 150 --slim 0.5 --flick 1

Same paper basis as above. Figure-eight 150 cm long over the dome, 60 cm
stick:

| How it is driven | Tip speed |
| --- | --- |
| One speed all the way round | 3.1 m/s |
| Slowing at the far ends, arm and stick in one line | 3.1 m/s at the ends, 4.3 over the top |
| The same, with the wrist bending along with the shoulder | 3.0 m/s at the ends, 7.4 over the top |
| The same with an 80 cm stick | 9.3 over the top |

- **The slow place is the far end of each loop,** where the tip turns
  sideways and only the base joint can carry it. Its lever there is the
  tip's distance out from the base, so a longer figure is faster.
- **The fast place is the crossing over the top,** where the shoulder swings
  the full 0.9 m radius.
- **A wrist flick adds to the swing.** The shoulder, elbow and wrist all
  turn the same way, so their speeds add. Bending the wrist as far as the
  shoulder swings raises the top speed from 4.3 to 7.4 m/s. The elbow cannot
  join in both directions: it stops 7 degrees past straight.
- **Making the figure narrower does not raise the speed.** It only shortens
  the loop, so more loops fit in a second.
- **The over-the-top figures are a ceiling.** They ignore the time a joint
  needs to change speed, and a servo has no torque left at its no-load
  speed. Expect a real arm to reach a fraction of them.

**What speed is needed is not known.** That is the hand test's question. A
rough bound, not a measurement: the end of a ribbon of length L was laid
down L/v seconds ago, and in that time it can fall at most g(L/v)^2/2. For a
0.5 m ribbon that is 14 cm at 3 m/s and 8 cm at 4 m/s; for a 1 m ribbon,
55 cm at 3 m/s and 9 cm at 7.4 m/s. Air slows the fall, so real ribbons
should do better than this.

### A squat arm (Nov 30, 2026)

Jesse's point: with the arm and stick in one line, the arm ends up
cantilevered far out at the ends of the loops, which looks awkward and loads
the shoulder. The alternative is to fold the arm (upper arm leaning back,
forearm leaning forward, stick still upright above the base) and let the
elbow and wrist tip the stick over.

    .venv/bin/python ribbon/mounts.py --gaits
    .venv/bin/python ribbon/mounts.py --view dome --pattern figure-eight --size 150 --slim 0.5 --fold 40 --lean 0 --curl 1 --flick 1

Figure-eight 150 cm long, 60 cm stick, arm folded 40 degrees. Same paper
basis; the holding load also assumes the model's link masses and a 20 g
stick.

| How the swing is made | At ends | Over the top | Wrist's furthest reach from the base | Shoulder load to hold still |
| --- | --- | --- | --- | --- |
| Straight arm, shoulder only | 3.1 m/s | 4.3 m/s | 26 cm | 7.1 kg cm |
| Straight arm, shoulder and wrist | 3.0 | 7.4 | 20 cm | 5.2 |
| Squat, elbow and wrist, upper arm still | 2.9 | 6.7 | 14 cm | 3.7 |
| Squat, all three joints | 3.0 | 10.9 | 18 cm | 5.1 |
| Squat, upper arm leaning back as the stick goes forward | 2.7 | 4.7 | 10 cm | 1.7 |

- **Squat costs almost nothing.** The tip's highest point drops 4 cm, and
  the speed at the loop ends drops by a few percent.
- **It roughly halves the cantilever,** in reach and in shoulder load.
- **It frees the elbow.** A straight elbow can only bend one way; a folded
  one can swing both ways, so it can add its speed to the swing.
- **The wrist alone is not enough.** It runs out of travel on a 150 cm
  figure.
- Not checked: whether the folded arm's parts collide with each other.

### Torque, and whether the shoulder should swing too (Nov 30, 2026)

`dynamics.py` uses MuJoCo to work out the torque each joint needs to follow a
motion, from the public model's link masses and a 20 g stick. A servo's
torque is taken to fall in a straight line from 30 kg cm at rest to nothing
at its no-load speed. Left out: the servo's own motor and gears, friction,
stick bend and the ribbon's pull, so this is still optimistic.

    .venv/bin/python ribbon/mounts.py --gaits

Squat arm, figure-eight 150 cm long, steady 2.5 m/s at the tip:

| | Upper arm still | Shoulder swings too |
| --- | --- | --- |
| Speed at the loop ends | 2.9 m/s | 3.0 m/s |
| Speed over the top (ceiling) | 6.7 m/s | 10.9 m/s |
| Steady speed the torque allows | 2.9 m/s | 2.9 m/s |
| Hardest acceleration of any swinging joint | 1,520 deg/s² | 870 deg/s² |
| Peak torque: shoulder | 11 kg cm | 14 kg cm |
| Peak torque: elbow | 10 kg cm | 10 kg cm |
| Peak torque: wrist | 5 kg cm | 5 kg cm |
| Wrist's furthest reach from the base | 14 cm | 18 cm |

- **Sharing the swing three ways cuts each joint's acceleration by over
  40%,** but not its torque. The shoulder works harder because it now swings
  the whole arm.
- **The still shoulder is not idle.** It needs 11 kg cm just to stay put
  against the elbow and wrist throwing the stick.
- **Torque is not what limits the steady speed here.** Every joint stays
  under half its stall torque; the base joint's speed is the limit. That
  could change once motor and gear inertia are counted.
- **The shoulder's real gain is over the top,** where three joints adding
  their speeds raise the ceiling from 6.7 to 10.9 m/s.

### Two arms, with and without a fast base servo (Nov 30, 2026)

    .venv/bin/python ribbon/mounts.py --compare
    .venv/bin/python ribbon/mounts.py --arm so102 --view dome --pattern figure-eight --size 150 --slim 0.5 --fold 40 --curl 1 --flick 1

The same squat dome figure-eight (150 cm long, 60 cm stick of 20 g) on the
SO-101 and on Robonine's SO-ARM102, each from its own public model and its
own servo figures. "Fast base" swaps the base servo for an ST3215-HS (106 RPM
against 45, 20 kg cm against 30). Still paper: no-load speeds, rigid arm,
motor and gear inertia left out.

| Arm | Steady, joint speed only | Steady, torque counted | Over the top (ceiling) |
| --- | --- | --- | --- |
| SO-101 | 2.9 m/s | 2.9 m/s | 6.7 to 10.9 m/s |
| SO-101, fast base | 6.7 | 3.9 to 4.5 | 6.7 to 10.9 |
| SO-ARM102 | 3.0 | 2.9 | 6.8 to 16.1 |
| SO-ARM102, fast base | 6.8 | 4.2 to 4.7 | 6.8 to 16.1 |

The ranges cover three ways of sharing the swing: upper arm still, all three
joints equally, and each joint in proportion to its servo's speed.

- **As sold, the two arms are the same at steady speed.** Both have a 45 RPM
  base servo, and the base sets the pace.
- **A fast base servo lifts both to about 4 to 4.7 m/s.** After that, torque
  runs out: the elbow or shoulder on the SO-101, the weaker fast base servo
  itself on the SO-ARM102.
- **The SO-ARM102's advantage is over the top.** Its shoulder and elbow
  servos are two thirds faster, which raises the ceiling there from 10.9 to
  16.1 m/s when they take a bigger share of the swing.
- **The SO-ARM102 can also turn the figure sideways.** Its base turns 352
  degrees, so the long way can run side to side. A circle round the top is
  still out: it needs a full turn.
- **Its elbow bends 63 degrees past straight,** where the SO-101's stops at 7.
- **In this model the SO-ARM102 is not longer** than the SO-101 (wrist 41 cm
  above the table against 43 with the arm straight up). Robonine's 483 mm
  reach figure presumably includes the gripper.
- **It is heavier to hold up** (5.6 kg cm against 3.7 at the shoulder), on a
  shoulder servo rated 50 against 30.

![The SO-ARM102 on the dome figure-eight](../docs/so102-dome-view.jpg)

### Hanging the arm upside down (Dec 1, 2026)

    .venv/bin/python ribbon/mounts.py --hang
    .venv/bin/python ribbon/mounts.py --hung --view dome --pattern figure-eight --size 150 --slim 0.5 --fold 40 --lean 0 --curl 1 --flick 1

The same squat figure-eight with the base bolted overhead and the arm
hanging down, so the dome becomes a bowl below the arm. `--hung` works with
every other option. The joint movement is identical; only the pull of
gravity is turned over. Still paper, with the same things left out as above.

| SO-101, upper arm still | On a table | Hung |
| --- | --- | --- |
| Steady tip speed | 2.9 m/s | 2.9 m/s |
| Steady, with a fast base servo | 4.5 m/s | 4.7 m/s |
| Torque to hold still, shoulder | 3.7 kg cm | 3.7 kg cm |
| Peak torque at 2.5 m/s: shoulder / elbow / wrist | 10.8 / 10.2 / 4.5 kg cm | 3.8 / 3.6 / 1.6 kg cm |
| Nearest a still 1 m ribbon comes to the arm | 1 cm | 60 cm |

- **Speed does not change.** The base servo sets the pace either way up.
- **The swing takes about a third of the torque.** A hung arm is a pendulum:
  at each end of the swing gravity pulls it back toward the middle, where on
  a table gravity pulls it further over and the servos must fight that as
  well as turn the arm round. The SO-ARM102 shows the same (shoulder 13.9
  down to 5.2 kg cm).
- **The ribbon falls clear.** On a table, a tip that stops near the top
  drops the ribbon down the stick and onto the arm. Hung, the ribbon hangs
  below the tip, a stick's length from the arm, wherever the tip stops.
- **Not checked:** how stiff the overhead frame must be, whether these
  servos and their gears mind running upside down, and how a bowl below the
  arm looks beside a dome above it.

![The SO-101 hung from above on the same figure-eight](../docs/hung-dome-view.jpg)

How these speeds compare with the other projects, and what a bendy stick or
a faster servo would add, is in `../docs/ribbon-speed-notes.md`.

## The video reader: tip, ribbon line and tip speed from a clip (Dec 1, 2026)

    .venv/bin/python ribbon/fake_video.py
    .venv/bin/python ribbon/reader.py runs/fake-figure-eight.mp4 --scale-m 1 --scale-px 300

`reader.py` reads a ribbon video with OpenCV. For each frame it finds the
stick tip from a coloured marker (red by default), walks the ribbon's centre
line from the tip toward the tail, and works out tip speed. It logs the
video with the tip and line drawn over it to Rerun, so you can see whether
it found the right thing.

![The reader on a fake clip](../docs/reader-view.jpg)

**It has only been tested on fake videos.** `fake_video.py` draws a ribbon
from the chain predictor, so the true tip, shape and scale are known. Those
clips have no blur, no hand in shot and even light. On them:

| What | Result on the fake clips |
| --- | --- |
| Tip position | Within 0.3 pixels |
| Tip speed | Within 2 percent once up to speed |
| Centre line, open shapes (40 cm circle, 100 cm figure-eight) | Whole ribbon traced in every frame |
| Centre line, looping shapes (60 cm figure-eight) | Whole ribbon in about 9 frames in 10 |
| Centre line, ribbon coiled on itself (15 cm circle) | Whole ribbon in about 2 frames in 10 |

Where the ribbon lies on or beside itself, one frame cannot say which
strand is which, and the line stops short. It stays on the ribbon; it just
does not reach the tail.

Two things you must tell it:

- **The scale.** A known length in the shot and the pixels it spans
  (`--scale-m`, `--scale-px`). Without it, speeds are in pixels a second.
  To find the pixels: run once without, then hover over the two ends of the
  stick in the viewer and read off the positions.
- **The real frame rate of slow-motion footage** (`--fps 240`). A phone
  saves slow motion to play back at 30 frames a second, and the file only
  says 30. Left alone, every speed comes out eight times too low.

For the hand test this asks for: a red marker on the stick tip (or give
another colour with `--marker-hue`), a ribbon of a different strong colour,
a plain dark background, and a fixed camera square to the swing.

## The physics ribbon, and comparing both models with a clip (Dec 7, 2026)

    .venv/bin/python ribbon/predict.py --pattern figure-eight --size 60 --speed 1.5
    .venv/bin/python ribbon/predict.py --pattern figure-eight --size 60 --speed 3 --weight 40
    .venv/bin/python ribbon/compare.py runs/fake-figure-eight.mp4 --scale-m 1 --scale-px 300 --length 1

`physics.py` is a second guess at the ribbon, drawn in yellow beside the
pink trailing chain. It is a chain with weight: gravity pulls it down, and
the air pushes hard on its face and hardly at all along its length. Unlike
the trailing chain, it changes with speed, so it can show a ribbon sagging
when the tip is slow.

It has three settings. None has been measured.

| Setting | Default | Where the number comes from |
| --- | --- | --- |
| `--weight`, grams a square metre | 80 | A guess. It can be measured: weigh a known length on a kitchen scale |
| `--face-drag` | 1.5 | A flat plate square to the wind is about 1.2 to 2. To be fitted from footage |
| `--skin-drag` | 0.02 | A guess. To be fitted from footage |

It leaves out twist, movement out of the plane, bending stiffness and the
air the ribbon drags along with it.

**What it shows with the default settings** (computed, nothing measured), on
a 60 cm figure-eight with a 1 m ribbon:

| Tip speed | How far below the tip the ribbon reaches, as a share of its length |
| --- | --- |
| 0.5 m/s | 0.99: it hangs and is dragged about |
| 1.5 m/s | 0.82 |
| 3 m/s | 0.41: it streams behind the tip, below the path |

The free tail is the least trustworthy part. Doubling the links moves the
ribbon by 3 to 10 mm on average, and the smoothing that stops link-sized
zigzags moves it by 13 to 23 mm.

**The ribbon on the arm.** `mounts.py --view` now draws the physics ribbon
in yellow on the stick tip of the rendered arm, in three dimensions:

    .venv/bin/python ribbon/mounts.py --view dome --pattern figure-eight --size 150 \
        --slim 0.5 --fold 40 --lean 0 --curl 1 --flick 1 --speed 2 --loops 4

The tip starts at rest, reaches `--speed` over a second (default: the
fastest the joints allow on paper) and goes round `--loops` times. The
ribbon does not know about the table or the arm and passes through both:
in the run above a 1 m ribbon dips below the table in 39 of 244 frames,
mostly at the start, when it hangs from a tip 63 cm up. In three
dimensions the air is taken to push equally on any sideways movement; a
real ribbon cutting edge-on would feel less.

`compare.py` puts both guesses over a real clip. The reader finds the tip
and the ribbon in each frame; the tip's track alone drives both models; all
three lines are drawn on the video (read in green, chain in pink, physics
in yellow), with the gap from the read line plotted in millimetres. That
gap is what the models have to be corrected by.

**It has only been run on the fake clip**, which is drawn from the trailing
chain. There the chain lands 3.4 mm from the read ribbon (a pixel is
3.3 mm) and the physics ribbon 193 mm, as they should. That proves the
plumbing, not either model.

The Dec 1 hand-test clips cannot be used for it. In them the ribbon is held
in the hand with no stick or tip marker, they were filmed at 30 frames a
second, the ribbon leaves the frame, and two are stored on their side. A
clip for `compare.py` needs:

- a marker on the stick tip in a colour the ribbon is not (the flagging
  tape is orange-red, so not red: give the colour with `--marker-hue`);
- the whole ribbon in frame, against a plain dark background;
- slow motion (120 or 240 frames a second), camera fixed and square to the
  swing;
- the sheet of tags held in the plane of the swing first, for the scale (see
  "The scale, from a sheet of tags" below);
- a start with the ribbon hanging still.

## Finding and opening runs (Dec 7, 2026)

    .venv/bin/python ribbon/runs.py                  list every run
    .venv/bin/python ribbon/runs.py --kind arm       one kind: predict, arm, read or compare
    .venv/bin/python ribbon/runs.py --open 34 35     open several in one viewer
    .venv/bin/python ribbon/runs.py --open latest    the newest of each kind
    .venv/bin/python ribbon/runs.py --note 35 "sags at the top of the loop"

`runs.py` lists what is in `runs/` with a number, the kind of run and its
main settings and scores. Runs opened together appear in the viewer's left
panel, grouped by kind; click one to switch to it. A note is your own
judgment of a run and is kept in its `.json` file.

## The gripper servo as a swing joint (Dec 14, 2026)

    .venv/bin/python ribbon/jaw.py                 the figure-eight, on a table and hung
    .venv/bin/python ribbon/jaw.py --circles       circles over the top of the dome, base still
    .venv/bin/python ribbon/jaw.py --spirals
    .venv/bin/python ribbon/jaw.py --sequence      a circle, a spiral, then the figure-eight, in Rerun
    .venv/bin/python ribbon/collide.py             does the stick, clamp or arm hit anything

`jaw.py` adds the gripper servo to the paper arm as a sixth joint, with the
stick on a holder in place of the moving jaw
(`../hardware/ribbon-stick-holder/`). The wrist roll chooses which way that
joint acts. Same paper basis as the mount check: the public SO-101 model and
the maker's servo figures, a 60 cm 20 g stick, and about 27 g assumed for
the holder. Nothing measured.

Steady tip speed on the squat figure-eight with servo torque counted:

| Figure length | Jaw held still | Jaw sideways, on a table | Jaw sideways, hung |
| --- | --- | --- | --- |
| 150 cm | 2.9 m/s | 4.0 | 5.0 |
| 60 cm | 1.4 | 2.8 | 3.2 |

- **Sideways is what helps.** The jaw shares the base joint's turn, and the
  base was the limit. Adding the jaw to the swing itself leaves the steady
  speed where it was.
- **Circles and spirals become possible.** Over the top of the dome the jaw
  moves the tip sideways and the other joints move it front to back, so the
  base stays still: 20 cm at about 3.0 m/s, 40 cm at 2.8, 60 cm at 2.1. The
  solver found nothing at 80 cm; whether the arm can do it with the base
  helping is untried.
- **`collide.py` is coarse.** It treats each part as its convex hull and
  skips neighbouring parts. A clear result can be believed; a hit means look
  closer. The holder against the gripper body and servo is checked in the
  CAD instead.
- **Left out:** LeRobot runs the gripper servo at half torque, and the
  servo's own acceleration limit and the control rate are not modelled.
- `holder_model.py` builds the arm model the viewer draws, with the holder
  in place of the jaws, from the holder's print files.

## The second holder, and a test for each piece of research (Dec 18, 2026)

    .venv/bin/python ribbon/studies.py             run every test; writes the recordings and docs/research.md
    .venv/bin/python ribbon/studies.py --show      a page with each recording beside its research
    .venv/bin/python ribbon/jaw.py --holder v1     any jaw.py command for the first holder

`jaw.py`, `collide.py` and the viewer now describe the second stick holder
(`../hardware/ribbon-stick-holder-v2/`: a fork, two hose clamps and a pointed
collet) unless told otherwise. What that changes on paper:

- **The jaw swings 42 degrees each way** from straight, where the first
  holder allowed -10 to 100 with the stick turned 45 degrees.
- **With the real wand (30 cm, measured) the figures are smaller and
  slower** than the 60 cm tables above: the 150 cm figure-eight at about
  3.0 m/s with the jaw sideways, a 20 cm circle at 1.5 and a 40 cm circle at
  1.0. A 60 cm circle is out of reach.
- **The holder's weight is still a guess**: 15 g more than the stock jaw,
  with the two clamps taken as 6 g each.

`studies.py` takes six findings from the research this project leans on and
asks the same of our arm, wand and ribbon, with one Rerun recording each.
The write-up, with every number, is [docs/research.md](../docs/research.md).
All of it is on paper, and three of the six say so about themselves: the
model does not show the run-to-run scatter Columbia measured, the two ways
of scoring agree on a move as simple as ours, and the ribbon it "identifies"
is a made-up one.

## Longer sticks, a hung arm and a fly cast (Dec 18, 2026)

    .venv/bin/python ribbon/studies.py --list      the tests, and the set-ups each is run in
    .venv/bin/python ribbon/studies.py flycast     run one test in all its set-ups

Most tests in `studies.py` now run in several set-ups: the measured 30 cm
wand and a longer stick, with the arm on a table and hung upside down. There
are seven tests and 23 recordings. The page from `--show` has a list of
tests down the left, one test at a time in the middle with a button for each
set-up, and a first page with every result in one table. The arrow keys move
between tests and set-ups, and each view has its own address.

What the model says (all on paper, with a stick that does not bend):

- **A 60 cm stick draws the figure-eight faster**: about 4.0 m/s against 3.0
  on a table, 5.0 against 3.1 hung. The physics ribbon then sits closer to
  the tip's path (8% of its length apart against 13%).
- **Hanging the arm lets a single swing use the whole metre of ribbon.** On
  a table a metre of ribbon lies on the table before the swing, so those
  tests use half a metre there.
- **A fly cast: the pause between the back and forward strokes matters, and
  not smoothly.** Across the six set-ups the best pause lays the ribbon's end 31
  to 88% of the ribbon's length ahead of the tip and the worst 14 to 56%,
  and pauses a tenth of a second apart can differ by about 40 points. The ribbon's end moves 1.2 to
  1.8 times as fast as the stick's tip. A 1 m stick does worse than a
  30 or 60 cm one with these ribbons.
- **Bend starts to matter at about 60 cm.** As 4 mm fibreglass a 60 cm stick
  wobbles about 5 times a second and a 1 m stick about 2, which is the
  timing a fly rod has against its stroke. From there the stiff stick in the
  model stops being a fair picture.
- **A whole 9 ft fly rod is too much.** Holding it level takes about two
  thirds of the shoulder servo's torque, and the fastest casting stroke the
  servos allow is 2 s, against a caster's 0.45.

Two changes to the model came with this. A stick longer than 60 cm now
weighs more (33 g a metre, a guess; 20 g below that, as before). And the
research tests now count that a servo has less torque the faster it turns,
as `jaw.py` already did, so two whip actions that passed before no longer do.

## Shakes that leave folds (Dec 19, 2026)

    .venv/bin/python ribbon/shake.py              all four moves, in four set-ups
    .venv/bin/python ribbon/shake.py heavy        only this one

From the clips in `docs/ribbon-movement-sources.md`. On paper only. Stills go to
`runs/shake-<move>.png`, recordings to the local page.

| Move | Best set-up | Shake | Result |
| --- | --- | --- | --- |
| Zigzag | hung, either stick | 10 cm, 4 a second | 2.9 folds, but gentle ripples |
| Zigzag, 300 g a square metre | hung, 60 cm stick | 20 cm, 5 a second | 3.9 folds, 0.8 times as wide as they are far apart |
| Corkscrew | hung, either stick | 10 cm, 3 a second | 2.6 folds, gentle |
| Travelling snake | hung, 60 cm stick | 20 cm, 5 a second, swept at 2 m/s | 3.4 folds, clear waves |

- **The caster's folds are about twice as wide as they are far apart**, read by
  eye from stills. Nothing the arm can drive here gets there.
- **Weight makes the folds.** The model's usual ribbon (80 g a square metre)
  ripples; one as heavy as canvas folds, with the same shake.
- **Length matters too.** Half a metre of ribbon, all that clears a table, never
  holds three folds reliably.
- **The heavy zigzag uses 89% of what the base servo can give**, by the maker's
  figures. A real servo may not keep up with five shakes a second, the play in
  its gears is not counted, and neither is the stick's own wobble, which for a
  60 cm stick is estimated near the same rate.

## The scale, from a sheet of tags (Dec 19, 2026)

    .venv/bin/python ribbon/tags.py --print
    .venv/bin/python ribbon/tags.py clip.mov --fps 240 --width-cm 56
    .venv/bin/python ribbon/reader.py clip.mov --fps 240 --width-cm 56 --from 6

The first line writes two sheets of four ArUco tags: an 18 x 24 inch poster
and a letter page with the same pattern at 45% size. Glue one to something
flat. Measure from the left edge of the left tags to the right edge of the
right ones (nominally 56 cm and 25.2 cm) and give that as `--width-cm`.

Four separate stickers on a board work too: print `tags-stickers-letter.pdf`
(16 cm tags), stick them square at the corners in the order printed on them,
measure, and give all three sizes, black edge to black edge:
`--width-cm 66 --height-cm 51 --tag-cm 16`.

Film it held still for three seconds where the ribbon will swing, flat to
that plane, put it down, then swing. `--from` starts the reading after the
sheet is gone. The reader and `compare.py` then work in metres on that plane,
corrected for a camera that is not square to it. The second line only checks
the sheet, and says if it was turned, moved, bent or too small.

**Tested on drawn clips only.** With the camera 20 degrees off square, the
tip's speed stayed within 6% of the true 2 m/s; one scale for the whole
picture did not (over 15% out). Lens bending is not corrected, and the swing
must stay in the sheet's plane: 5 cm nearer or further in 1.2 m is 4%.

## Movement clips on the page (Dec 19, 2026)

`studies.py --show` has a "Movement clips" section: people casting, dancing
and cracking whips, each in its own site's player or as a link, with a 1 to 5
rating, a reason, the best moment and "the arm should try this". Where a test
copies a clip, the two are side by side with what does not match. Nothing is
downloaded.

- `clips.json` is the list, kept by hand. `clips.py` reads it and saves ratings.
- `clip_ratings.json` is Jesse's ratings. It appears with the first rating and
  belongs in git. Rebuilding the page does not touch it.

To put the page on a website, with no cost for hosting:

    .venv/bin/python ribbon/studies.py --export site --recordings https://huggingface.co/datasets/OWNER/NAME/resolve/main

This writes `site/index.html` and a list of the recordings to upload, and
uploads nothing itself. Ratings are left out. The page opens the recordings in
Rerun's own viewer at app.rerun.io, at the version that made them; a recording
from an old version will not open in a newer viewer.

## The camera rig: one command films, fetches and reads (Dec 20, 2026)

A Raspberry Pi with a camera films; the Mac runs everything else.

    .venv/bin/python ribbon/take.py --pi pretend --width-cm 56            # no Pi needed
    .venv/bin/python ribbon/take.py --pi jesse@ribboncam --check
    .venv/bin/python ribbon/take.py --pi jesse@ribboncam --width-cm 56

It says aloud when to hold the tags up, put them down, let the ribbon hang,
swing and stop. Then the video comes over, is checked, and goes through
`reader.py`. `--distance 1.8` fixes the focus, for a camera that can.

**It has run only with the pretend Pi** (`pi/pretend.py`, a drawn swing and a
clock set wrong on purpose). The camera half of `pi/ribbon_cam.py` is written
from picamera2's source and has never met a real camera.

- **Setting up the Pi:** Raspberry Pi OS Lite (64-bit), SSH on, then
  `sudo apt install -y python3-picamera2`. Check `ssh jesse@ribboncam` works
  by itself. Nothing else is installed: `take.py` copies the program over
  each time, and it stops when the take is done.
- **It picks the widest view at 55 frames a second or more.** A quicker mode
  often sees only the middle of the picture.
- **Brightness, colour and focus are fixed before filming**, with a shutter of
  1/1000 s. Too little light gets a slower shutter and a warning.
- **Every frame has a time on the Mac's clock**, in the take's `.json`. The gap
  between the clocks is measured before and after each take. That is what a
  robot run will be lined up with. Whether the two really line up has to be
  shown with something both can see, such as a sharp nod of the arm.
- **At 60 frames a second, tight turns read slow.** On a 60 cm figure-eight at
  a steady 2 m/s the reader's smoothing gives 1.79 at the tightest turns (1.87
  at 83 frames a second, 1.93 at 120), even with the tip found perfectly. The
  median is within about 1 percent. For peak speeds, use a phone at 240.

## Next

One clip filmed as above, run through `compare.py`. Then fit the physics
settings and the chain's link length to it, and see which model is closer
and where each goes wrong.

