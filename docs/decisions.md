# Decisions

Newest first. Each entry says what was decided and why. Add to this file
whenever a decision is made, and move items out of "Open" when they close.

## Open

- **Which project is built first.** Frost was chosen as the first loop
  project on Nov 27. The ribbon's much faster loop (seconds per run, not
  twenty minutes) may move it ahead. Not decided.
- **Which SO-101 kit, and whether to get the leader arm with it.** The
  follower alone covers the ribbon's first five phases; the leader is wanted
  for hand-led demonstrations.
- **Ribbon end effector.** Stick in the gripper, an angled socket on the
  wrist, or a small spinner motor at the wrist.
- **UV wavelength.** 365 nm gives the stronger glow for the rig; a public
  piece may call for something else.
- **Frost order.** Buy the glass test parts first, or everything at once.
  Which Pi model and camera are on hand is still unconfirmed.
- **Repo name.** `loopwright` "for now".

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
- ~~**Frost: the rig is the Dometic cooler**~~ (replaced Dec 22, 2026 by the
  Peltier cartridge below). Every powered part near the meltwater still runs
  on low voltage, and the mains supply stays outside the piece.
- **Frost: the cell is a Peltier module on a water block inside a 6 in
  square of 80/20** (Dec 22, 2026). The cold parts hang off a flat plate
  across the square's back on four springs, which press the Peltier onto a
  black plate on the front. Why: the block-to-Peltier joint is made once and
  left alone, the printed parts shrink to one small cradle, and the square
  is the part that later pieces repeat. The black plate stands off the
  square on printed pads with nylon screws, since clamped metal would leak
  in more heat than a module pulls (rough estimate). The cavity is filled
  with 1 in XPS foam board.
- **Frost: the box is its own unit** that hangs on the square by a tongue in
  the top rail's slot and locks with two thumb screws. Its bezel hides the
  plate's edges, corners and screws; its window ring screws to its rim.
  Why: it comes off without touching the plate or the cold parts.
- **Frost: hidden raking light through a slit.** LED bars sit in hoods
  outside the box and shine through a thin slit in a swappable card just in
  front of the plate; the bars slide on a knob. Why: light from very low
  makes frost's relief show, and this lets the angle be found by trying.
- **Frost: no scattered layout.** Jesse ruled it out on Dec 22. Bigger pieces
  will repeat the cell; how is decided after one cell works.
- **Frost: 80/20 for structure, DIN rail for the electrics** once there are
  several drivers. Why: DIN rail is made for mounting power supplies, fuses
  and terminals, and is too flimsy to carry the plate.
- **Frost: test one cell and one box first**, with the camera, mist unit and
  water loop on a small 80/20 stand. Why: everything it teaches carries over.
- **Mirrors and light painting are art pieces, not learning steps.** Why:
  they are mostly kinematics and aiming, which I already know.
- **Do not build a shared toolkit first.** Why: a framework designed before
  any project uses it usually fits none of them. (Claude's advice, adopted
  here.)
