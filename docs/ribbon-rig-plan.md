# Ribbon rig: several Pis, tags fixed to the base

Written Dec 30, 2026. A plan, nothing here is built unless it says so. It
extends the three stages decided on 2026-12-20 (`decisions.md`).

## What it is for

Film every arm run from two or three sides, know where each camera is without
measuring, and line the video up with what the arm did. Later, run the arm
without the Mac beside it.

## The parts

| Part | Runs on | State |
| --- | --- | --- |
| Planning, scoring, learning | Mac | Built (`arm_dome.py`, `arm_circle.py`) |
| Arm player: sends a planned run to the servos, guards it, returns the trace | Mac now, a Pi later | Built on the Mac only |
| Camera: films a take, times each frame | One Pi per camera | Written (`take.py`, `pi/ribbon_cam.py`), run only with a pretend Pi |
| Tag plate: the base locks into it, tags around it and on two uprights | printed, cut | Not drawn |
| Sync light: an LED every camera sees, lit at the start of a run | the machine that runs the arm | Not built |

The Mac reaches every Pi by SSH, over Tailscale or the local network. Only
whole files cross the network: a planned run out, traces and videos back.
Commands to the servos never do: they go every 20 ms and the guards read the
joints after each one, which a network's delays would spoil.

## Timing

Each Pi has its own clock. Three things line them up:

1. chrony on every Pi, following the Mac or one Pi. Not measured here.
2. The sync light, seen in every video at the instant the run starts. It
   also checks (1).
3. `take.py` already notes each frame's time on the Mac's clock.

Cameras on separate Pis do not expose at the same instant: at 120 frames a
second two can be 4 ms apart, 12 mm of ribbon at 3 m/s. For 3D, each camera's
ribbon is worked out at a common time, not frame against frame.

## The tag plate

Not a box over the robot: the figure-eight sweeps 46 cm in front, 37 behind
and 73 high, and a box would hide the ribbon. A plate the base jigs into,
tags round its edge, and two uprights with tags behind the swing, so the
tags are not all in one plane. Each camera then finds its own place from the
tags in every frame, and neither a moved camera nor a moved rig matters.
Tag size waits on the camera models and distances.

## Steps, each tested alone

1. One camera Pi films a hand swing with `take.py --check`, then a take.
2. The same Pi films an arm run: `arm_dome.py --film`, one run number for
   the video and the scores. Written Dec 30 (`ribbon/film.py`), tested with
   the pretend Pi and a pretend arm only; not yet run on the arm or a Pi.
3. Sync light, and a second camera Pi at 90 degrees. Check the two videos
   agree on the light to within a frame.
4. Tag plate. Each camera's place from the tags, checked against a tape
   measure.
5. A third camera if two leave the ribbon hidden too often.
6. The arm player on a Pi: no LeRobot, the servo library only. Needs a
   switch on the arm's 12 V within reach, since Ctrl-C would cross the
   network. Last, because it is the most new code and does not help the
   ribbon fly.

## Not known yet

- The cameras are two Camera Module 3 Wide (Jesse, Dec 30). Expected, not
  measured: the whole view at about 56 frames a second, the middle
  two-thirds at about 120. A wide lens bends straight lines, so each camera
  needs its lens measured once (a printed board held at many angles) before
  its pictures are used to measure; nothing here corrects for that yet.
- The Pis are known (Jesse's photo, Dec 30): two Pi 3 Model A+, one Pi Zero
  2 W, one Pi Zero W v1.1. Proposed: the two 3A+ are cameras one and two;
  the Zero 2 W is the third camera or, later, the arm's Pi; the Zero W is
  too slow to film and can switch the sync light.
- Where the cameras stand (see "where the camera goes", open in
  `decisions.md`).
- Whether a Pi 3A+ can film at 120 frames a second and keep up writing it.
