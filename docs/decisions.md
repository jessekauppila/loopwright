# Decisions

Newest first. Each entry says what was decided and why. Add to this file
whenever a decision is made, and move items out of "Open" when they close.

## Open

- **Which project is built first.** Frost was chosen as the first loop
  project on Nov 27. The ribbon's much faster loop (seconds per run, not
  twenty minutes) may move it ahead. Not decided.
- **Leader arm servos.** The leader is still wanted for hand-led
  demonstrations, but nothing is ordered. Alibaba is the cheap route once
  nothing is waiting on it.
- **Follower power supply.** The arm's README asks for 12 V at 5 A or more
  for the 12 V servos. What the ForgeMotion kit includes is not confirmed.
- **Ribbon end effector.** Stick in the gripper, an angled socket on the
  wrist, or a small spinner motor at the wrist.
- **UV wavelength.** 365 nm gives the stronger glow for the rig; a public
  piece may call for something else.
- **Frost order.** Buy the glass test parts first, or everything at once.
  Which Pi model and camera are on hand is still unconfirmed.
- **Repo name.** `loopwright` "for now".

## 2026-11-30

Recorded on Nov 30. The arm and filament choices were made between Nov 28
and Nov 30.

- **Ribbon arm: build the SO-101, not the SO-ARM 102.** Why: it is smaller
  and cheaper, the 102 does not speed up the wrist, and the aim is to see
  how far the cheaper arm gets.
- **Print both arms myself, in black Bambu PLA-CF**, from one 1 kg spool.
  Why: a black arm disappears under blacklight. That one spool covers both
  arms is an estimate, not a measurement.
- **Follower servos are the 12 V STS3215 (C018).** Why: 30 kg.cm stall
  torque against 16.5 kg.cm for the 7.4 V type.
- **Buy the follower electronics first, from ForgeMotion Labs.** Why: the
  follower is the arm that gets programmed, the kit ships from the US with
  a power supply and board, and servos in hand are needed for the print
  gauge test. Seeed's kit was on backorder to late December. Not yet
  ordered when this was written.
- **Print order: gauges, then one motor holder, then the follower from the
  base up, then the leader.** Why: each part is test-fitted before the next
  is printed, so a bad tolerance costs one small part.
- **Hand test: an ultralight ice fishing rod replaces the dowel.** Why: its
  flex softens direction changes, and gripping it at the handle or near the
  tip gives two stiffnesses.
- **Hand test lights: a filtered 365 nm flashlight and a 395 nm one, plus a
  USB 385 to 400 nm bar.** Why: 365 nm is the plan for the rig, and the pair
  shows the difference on every ribbon. A 365 nm flood waits until a ribbon
  is worth photographing.

## 2026-11-28

- **One shared repo for all the loop projects**, with a folder per project
  and a shared `docs/`. Why: the projects share a stack and a method, and one
  repo can be opened from the phone as well as the computer, which removes
  the need to keep a separate chat project in sync.

## 2026-11-27

- **Ribbon: improve on the real rig, do not simulate the ribbon.** Why: in
  the Columbia rope work, a move tuned in simulation missed by 21.6 cm where
  run-to-run correction reached 1.3 cm.
- **Ribbon: the trailing-chain model is the predictor** behind the fidelity
  score. Why: it needs no measured properties, and the Tokyo ribbon work
  showed it holds when the tip moves fast.
- **Ribbon: every run starts with the ribbon hanging still**, and runs are
  repeated. Why: the same action can give different results from small
  changes in starting state or airflow.
- **Ribbon: patterns stay in one plane facing the camera at first.** Why: one
  ordinary camera is then enough.
- **Ribbon: closed-loop learning starts from one hand-led demonstration**,
  then corrects over about ten tries, scoring the instant that matters. Why:
  this is what worked for Carnegie Mellon's flying knot.
- **Ribbon: UV-reactive ribbon under blacklight, on a black backdrop, with a
  black arm.** Why: it makes the ribbon trivial for the camera to find, and
  it is the black light theatre technique.
- **Burr: search for labyrinths**, puzzles whose solution is one path with no
  choices. Why: the interest is the line of movement the hands trace. A
  puzzle must also pass the physics check, since a twist shortcut breaks the
  single path.
- **Burr: BurrTools and the printer come first; MuJoCo is for play and for
  finding twist shortcuts.** Why: a burr is a discrete search problem.
- **Frost: the rig is the Dometic cooler**, and every powered part runs on
  5 V. Why: nothing near the meltwater switches mains.
- **Mirrors and light painting are art pieces, not learning steps.** Why:
  they are mostly kinematics and aiming, which I already know.
- **Do not build a shared toolkit first.** Why: a framework designed before
  any project uses it usually fits none of them. (Claude's advice, adopted
  here.)
