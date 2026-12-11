# Decisions

Newest first. Each entry says what was decided and why. Add to this file
whenever a decision is made, and move items out of "Open" when they close.

## Open

- **Which project is built first.** Frost was chosen as the first loop
  project on Nov 27. The ribbon's much faster loop (seconds per run, not
  twenty minutes) may move it ahead. Not decided.
- **Ribbon end effector.** The gripper is ruled out (see 2026-11-30). Still
  open: what replaces it. A straight socket on the wrist is the leading
  option; an angled socket showed no gain on paper; a spinner motor has not
  been looked at.
- **Ribbon: stick direction, pattern surface and camera position.** Two
  candidates from the paper check. (1) Jesse's dome: arm and stick in one
  line, swung over the top, patterns wrapped on the dome, figure-eight
  crossing above the base; about 2 to 3 m/s for figures 1 m or more across.
  (2) A level stick pointing at the camera with small flat patterns; faster
  on paper, less believable. Where the camera goes for the dome is not
  worked out. Nothing tried on a real arm.
- **Ribbon: what tip speed is needed.** Unknown until the hand test. The
  Tokyo ribbon shapes were drawn at about 1.5 to 3.7 m/s (derived, see
  `docs/ribbon-speed-notes.md`), which is the range the dome figure-eight
  reaches on paper. First hand result (Dec 1, Jesse's judgment by eye, no
  measurement): a 24 in flagging-tape ribbon stays aloft at 40 loops a
  minute, roughly 1.3 m/s if the circle is 2 ft across. Jesse wants longer
  ribbons for more intricate shapes; how the needed speed grows with length
  is the next thing to test.
- **Ribbon: a faster servo on the base joint.** The ST3215-HS (106 RPM
  against 45) would lift the steady speed from about 2.9 to about 4.5 m/s on
  paper with a 20 g stick. Same size and bus as the standard servo; shaft
  fit and LeRobot support are unconfirmed, and no one was found doing it.
  Robonine replied (Dec 2) about the SO-ARM102: their LeRobot plugin checks
  the servo model on ID 1, so its mapping must be edited and the base
  recalibrated; they did not confirm the fit (mount, horn, rear shaft); the
  standard STS3215 showed more backlash than their STS3235 in their tests
  (0.77 against 0.44 degrees); they have no joint speeds measured under
  load. Not decided.
- **Ribbon: how bendy the stick should be.** A fly rod's bend adds about a
  fifth to tip speed, and only when timed. Start stiff and predictable, or
  thin and lively: not decided.
- **Ribbon: whether the later, industrial version is built on Loupe's
  stack.** Jesse is interested (Dec 1): a Comau arm on B&R drives at Loupe in
  Portland, with the piece doubling as a showcase for their software beside
  Python, Rerun and OpenCV. Nothing has been asked of Loupe yet. Not known:
  which arm, whether a laptop can set variables and read joint positions,
  the cell's limits and guarding, and what Loupe would want in return.
- **Ribbon: arm on a table or hung from above.** On paper (Dec 1) hanging
  leaves tip speed unchanged, cuts the swing's peak servo torque to about a
  third, and lets a stopped ribbon fall clear of the arm. Against it: it
  needs a stiff overhead frame, and the pattern becomes a bowl below the arm.
  To be judged by eye in the hand test, rod held both ways up.
- **Ribbon: whether the piece reacts to people.** Jesse's idea (Dec 1), after
  Madeline Gannon's work. Claude's suggestion: a person's position picks
  among shapes the search has already found, so an action stays a few
  numbers per run. It comes after the search has produced a map.
- **Whether a crawling arm joins the projects, and where it sits in the
  order.** From a Nov 23 chat, not yet in this repo: an SO-101 unbolted from
  its table learns to inch along, with a gait trained by reinforcement
  learning in MuJoCo and a servo model fitted from real logs (after ETH
  Zurich's balancing loader). Jesse's aims (Dec 1): a physical-AI job that
  uses his controls experience, or a return to the arts through one strong
  piece. Claude's view: the crawl is the more direct bet for both aims, the
  ribbon the better fit for what Jesse wants to learn and for a gallery
  piece; both use the same arm. Not decided.
- **Repo name.** `loopwright` "for now".
- **Ribbon: how many links the chain model uses.** The digital test showed
  the predicted shape depends strongly on link length (see
  `ribbon/README.md`). 200 links is a placeholder default. The value should
  be fitted to real ribbon footage from the hand test.
- **Follower servos: WowRobo or ForgeMotion Labs.** The two logs disagree.
  A phone chat on Nov 30 chose ForgeMotion's follower electronics kit on
  Amazon ($184.99 from a price tracker; six 12 V servos, a 12 V supply,
  board and wiring; US stock). The Dec 2 entry below chose six loose C018
  servos from WowRobo, with the board and supply bought apart. The Dec 2
  entry is the later one and is left standing. Jesse to confirm which.
- **Filament: PLA+ or black PLA-CF.** The Dec 2 parts note gives the
  SO-ARM100 repo's PLA+ settings. Phone chats on Nov 28 to 30 chose one 1 kg
  spool of black Bambu PLA-CF for both arms, so the arm disappears under
  blacklight. PLA-CF is more brittle, which is a reason to trust the gauge
  print over the published settings. That one spool covers both arms is an
  estimate. Jesse to confirm which.
- **Ribbon: a model that the runs keep improving.** Claude's proposal
  (Dec 6), on Jesse's question: fit the ribbon model to real footage in
  steps, each kept only if it predicts unseen runs better than the last.
  Trailing chain, then fitted sink, drag and lag, then a mass chain with
  drag, then a learned correction, then using the model to choose runs. The
  arm gets the same treatment from commanded against reported joint
  positions. It would reword working rule 1 to "the real rig is ground
  truth; models are fitted to it and judged on runs they have not seen".
  Not decided, and not yet squared with `ribbon/dynamics.py`.

## 2026-12-11

- **One branch gathers the unmerged work.** `all-work-dec-11` is
  `ribbon-video-reader` (which already held `setup-env-and-burr-checks` and
  `ribbon-mount-check`) plus `ribbon-later-music`. Why: the work had spread
  over four branches, and a phone session had been answering from `main`
  as it stood on Nov 28.
- **Music, conducting and video are later sources for the ribbon.** Written
  up in `docs/ribbon-test-plan.md`. Why: Jesse's idea; it fits the tempo
  steps already in the hand test, and the leader arm gives a way to record
  conducting directly. Nothing built.
- **Print order, from the Nov 30 phone chat:** the repo's gauges first, then
  one motor holder, then the follower from the base up, then the leader,
  each part test-fitted before the next. Why: a bad tolerance then costs
  one small part.
- **The `decisions-arm-and-hand-test` branch is dropped, not merged.** Why:
  the Dec 1 and Dec 2 entries cover the same ground in more detail. Where
  it disagreed with them, the difference is listed under Open.

## 2026-12-02

- **Which arm: a self-printed SO-101 follower with standard 12 V STS3215
  servos.** This closes "Which arm" and the plan's "Which SO-101 kit". Why:
  it is the route with the most documentation and community help, and every
  servo swap looked at carries a catch. The STS3250 mod (Fyrby Additive)
  changed every printed part; LeRobot refuses servos on one bus with
  different firmware, and the fix needs Feetech's Windows-only software; the
  SO-ARM102 runs through a plugin, not LeRobot itself. The faster base servo
  stays open (see above) for after the stock arm runs. The leader arm is
  not bought yet.
- **The stock gripper is built.** It is in the follower print file, its
  servo is ID 6, and LeRobot's SO-101 setup expects six motors. The Nov 30
  decision stands: it will not hold the stick.
- **Where the follower's parts come from.** Nothing ordered yet. Prices are
  from web searches on Dec 2, not checked at checkout.
  - Servos: six Feetech STS3215-C018 (12 V, 30 kg cm, 1:345) from WowRobo
    (shop.wowrobo.com) in one order, so they share a batch and firmware.
    Listed at $15.99 each, $74.95 for five. To check: stock, shipping, and
    that each comes with its cable, horns and screws.
  - Driver board: from WowRobo too if they sell one (no listing found);
    otherwise the Waveshare bus servo adapter (A) on Amazon, $10.60, which
    is the board in the SO-ARM100 parts list.
  - From Amazon: a USB-C data cable (not charge-only; it carries data
    only), and a 12 V supply of 5 A or more with a 5.5 x 2.1 mm plug.
  - Clamps: any two small bar or C-clamps. For the ribbon the base will
    more likely be bolted to plywood.
  - Printing: PLA+, 0.4 mm nozzle, 0.2 mm layers, 15% infill, after the
    repo's Lego gauge print confirms the printer's fit.

## 2026-12-01

- **Ribbon: arm runs approach the limits step by step, as a flight test
  does.** Jesse's rule. Runs go from gentle to harsh, one setting changed at
  a time, with servo load, temperature and position error watched and stop
  limits agreed before each batch. A branch of the grid ends when a limit is
  reached; no run jumps straight to a corner of the grid. Why: to find the
  arm's limits without damaging it. The limit values wait for a real arm.
- **Ribbon: the tip path may be bent so the ribbon looks right.** Jesse's
  idea: if the ribbon sags, shift or stretch the pattern so the shape still
  appears aloft. The score judges the ribbon seen, not the path drawn. How
  to do it (extra settings for the search, or a sink term in the predictor
  fitted from footage) is not decided.

- **Ribbon: the hand-test kit, as Jesse listed it.** Ordered from Amazon: a
  filtered 365 nm UV flashlight, a 1 ft USB blacklight bar (385 to 400 nm),
  four 2 m ribbon wands, fluorescent flagging tape, UV-blocking glasses and
  a Manfrotto PIXI tripod with phone clamp. To buy in Draper: an ultralight
  ice fishing rod (24 to 28 in) as the stick, trail marking ribbon, small
  ball-bearing swivels, neon satin and sheer organza ribbon, neon crepe
  streamer, black felt and painter's tape. Materials are checked in the
  shop under the UV flashlight. Held until after the hand test: a Waveform
  realUV 365 nm flood ($95), Glo-Line and a competition gymnastics ribbon.
  Why: the hand test is also the chance to compare ribbon materials, and
  the costly light waits until the test shows what is needed.

- **Ribbon: a video reader is built before the hand test, with OpenCV.**
  `ribbon/reader.py` finds the stick tip from a coloured marker, walks the
  ribbon's centre line, and measures tip speed. Why: the hand test asks at
  what tip speed a shape holds, and speed cannot be read off a video by
  eye. The same code is the start of phase 4's scoring. It has been tested
  on fake videos only.
- **Ribbon: the hand test uses a coloured marker on the stick tip.** Red by
  default, and a different strong colour from the ribbon. Why: it is what
  the reader tracks.

- **Stack choices that follow what robotics job postings ask for.** From a
  small sample of 2026 postings (about a dozen, not verified as open):
  - If the crawling arm is built, it trains in MuJoCo with a PyTorch-based
    reinforcement learning library, and its servo model is fitted from real
    logs. Why: sim-to-real postings ask for exactly this. Isaac Lab is the
    other simulator they name, but it needs an NVIDIA graphics card.
  - Every dataset is published in LeRobot format on the Hugging Face Hub.
    Why: it was the only data format a posting named.
  - ROS 2 is added once, as a thin bridge (joint states out, a run command
    in), not as the base of either project. Why: it was the most common
    requirement, and neither project needs it. It runs on Linux.
  - Rerun and OpenCV stay. C++ and whole-body control are left out unless
    Jesse aims at humanoid controls roles.

- **Ribbon: an industrial arm is a much later stage, for the piece itself.**
  The hobby arm stays the plan for the learning loop. Why: sensing, scoring
  and the search are the same on any arm, and a small arm Jesse can stand
  beside runs far more often than one in a guarded cell. Jesse may get
  access to a cell at Loupe (Portland) or at Autodesk; which robots those
  cells hold is not known, and that will pick the brand (Comau, KUKA, ABB or
  another).

## 2026-11-30

- **Ribbon: try a fly rod tip section as the stick.** Why: it is built to
  throw a light line with a flick, it is tapered, replacements cost about
  $25, and Jesse fly fishes. Its length and wobble rate are to be measured
  in the hand test. The carbon-or-fibreglass question stays open behind it.
- **Ribbon: paper checks run on both arms.** `ribbon/arms/` holds the SO-101
  and the SO-ARM102, each from its public model, so any check can be run on
  either with `--arm`.

- **Ribbon: the stick will not be held in the gripper.** A different end
  effector comes first. Why: Jesse does not expect the gripper to hold a
  swinging stick. This replaces the plan's "held in the gripper at first".
- **Ribbon: stick length is a variable to test, starting at 60 cm.** Why:
  length trades tip speed against weight and flex, and the paper check
  cannot weigh those.
- **Ribbon: patterns may be drawn on a dome, not only in a flat plane.**
  Why: the stick is much longer than the arm, so the tip naturally moves on
  a sphere around the shoulder, and Jesse wants the arm to paint that
  sphere. This loosens the Nov 27 rule that patterns stay in one plane
  facing the camera; one camera may no longer be enough.
- **Ribbon: the arm works squat, not stretched out.** On the dome, the arm
  stays folded over the base and the elbow and wrist tip the stick; it is
  not held in one line with the stick. Why: Jesse judged the stretched arm
  awkward and too cantilevered, and on paper the squat arm halves the
  shoulder's holding load for almost no loss of speed.
- **Ribbon: mounts are compared on paper before any arm is bought**, with
  `ribbon/mounts.py`. Why: it costs nothing and already rules out the
  straight-up pose. Its numbers are estimates from the public SO-101 model
  and the servo's no-load speed.

## 2026-11-28

- **Ribbon: the first software is a digital test of the trailing-chain
  predictor**, built before the hand test and before any arm or camera. Give
  it a tip path, get the predicted ribbon, look at it in Rerun. Why: it can
  be tested alone, and it is the predictor the fidelity score will need.
  This does not settle which project is built first.
- **Ribbon: digital runs follow the same record-keeping as real ones.** Each
  gets a run ID, a Rerun recording and a settings-and-scores file in `runs/`,
  outside git.
- **One Python environment for the whole repo: Python 3.12 in `.venv`, made
  with `uv`, with `requirements.txt` at the root.** Why: 3.12 is already
  installed, and it is a version the later stack (Rerun, OpenCV, LeRobot) is
  likely to support, where the machine's default 3.14 is a riskier bet.
  `requirements.txt` is left unpinned for now; the versions that passed the
  burr checks are in `burr/README.md`. (Claude's choice during setup; change
  it if LeRobot turns out to need something else.)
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
