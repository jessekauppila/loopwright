# Decisions

Newest first. Each entry says what was decided and why. Add to this file
whenever a decision is made, and move items out of "Open" when they close.

## Open

- **Ribbon: where the camera goes.** Jesse's idea (Dec 20): fix the Pi and
  camera under the loft over the space, so it is always in the same place,
  and mark the floor. Not decided: it depends on the loft's height and on
  getting the camera about level with the swing, not looking down on it.
- **Ribbon end effector: decided on paper, not yet proven.** See 2026-12-14.
  It stays here until the holder is printed, fitted to the servo and has
  swung a stick. Still untested: the fit on the horn, whether it slides on,
  the end stops, and whether the clamp holds.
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
  To be judged by eye in the hand test, rod held both ways up. On paper
  (Dec 18, `docs/research.md`) a hung arm also lets a single swing or cast
  use a full metre of ribbon, where a table limits it to about half.
- **Ribbon: whether the piece reacts to people.** Jesse's idea (Dec 1), after
  Madeline Gannon's work. Claude's suggestion: a person's position picks
  among shapes the search has already found, so an action stays a few
  numbers per run. It comes after the search has produced a map.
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

## 2026-12-26

- **Ribbon: first powered moves go through `ribbon/arm_nudge.py`, one joint
  at a time, with a runaway guard.** The guard cuts a joint's torque once it
  strays about 2 degrees outside its start-to-target span. Why: on the first
  run the elbow, asked for 5 degrees, ran 165 degrees to its folded stop and
  pushed there at its torque cap, and the wrist roll drove the wrong way on
  every downward move (4 of 4). Both only ever pushed toward higher
  positions. Every register on all six motors read the same. After a bent
  pin between the elbow and wrist flex motors was found and straightened,
  all of these joints moved under control both ways: three elbow runs and
  one wrist roll run. How a bad data contact caused one-way runaway is not
  understood. Watch for it coming back.
- **Ribbon: small returns stop short, and that is expected.** On 2-degree
  elbow moves the way back ends about 1.6 degrees off the goal, pushing the
  right way at about half the cap. This is LeRobot's soft gain (P 16, no
  integral) against gravity and the hand: an explanation that fits, not a
  measurement.

## 2026-12-20

- **Ribbon: the camera rig is built in three stages** (Jesse, Dec 20): a new
  camera Pi filming hand swings; then the Mac running the arm with the same
  camera Pi; then a second Pi running the arm. Why: one new thing at a time.
  The camera program is separate from the arm's, so it does not change when
  the arm moves from the Mac to a Pi. The first stage is `ribbon/take.py`;
  run only with a pretend Pi so far.

## 2026-12-19

- **Ribbon: a clip's scale comes from a printed sheet of ArUco tags**, held in
  the plane of the swing before each take. Why: the camera and rig will move
  from place to place, a wall behind is at the wrong distance, and the sheet
  also corrects a camera that is not square. Jesse's call to use tags now.
- **Ribbon: the Mac runs the arm, a Raspberry Pi is only the camera.**
  Proposed, not yet decided. Why: the arm's timing stays on one wired machine,
  and the older Pis on hand have too little memory for LeRobot. The two clocks
  are lined up by a sharp nod at the start of each run, seen in both the motor
  log and the video. Neither the nod nor the matching is built.
- **Ribbon: other people's clips are shown in their own sites' players or
  linked to, never copied.** Why: it costs nothing, and the clips stay their
  makers' to show or take down. Jesse agreed the plan.
- **Ribbon: the test page can be exported for free hosting.** Proposed, not
  yet decided: the page on GitHub Pages, recordings on the Hugging Face Hub,
  shown in Rerun's viewer at app.rerun.io. Checked: that viewer fetches files
  from the Hub. Nothing is published.
- **String figures join the projects, starting with the tool.** Jesse's call.
  A simulated bench and a printable two-peg fork come before the cameras and
  the game. Why: the fork fits a hand grip and the arm, so trying it by hand
  tests the robot's real tool. The ribbon keeps first call on the arm.
- **String: the fork pushes its loop off with a plate.** On paper a plain fork
  let go of a taut loop 4 times in 18; the plate did 18 in 18 with the least
  pull. The stock jaws, closing, did as well, and stay the fallback. To be
  confirmed by hand. (Claude's choice; `string/README.md`.)
- **String: the spreading pegs replace the fork as the arm's tool, and stick
  out sideways.** Two arms stand at the ends of the cradle and roll their
  wrists. Why: a real Soldier's Bed needs a swing of about 100 degrees, which
  the arm cannot make from the side. 45 of 48 in simulation, against 0 of 21.
  (Claude's choice.)
- **String: the camera goes underneath, looking up.** With the arms at the
  ends, the hands hide the crossings from above. (Claude's choice.)
- **String: the figure is scored by its four crossings.** A single X had been
  counted as Soldier's Bed, which was wrong; those counts are withdrawn.
- **String: get it working first, then try Gemini 4 Hydrogen.** Jesse's call.
  It will write plans that `string/plan.py` scores.

## 2026-12-18

- **Ribbon: the research tests run with longer sticks and with the arm hung
  upside down, as well as the measured wand on a table.** Jesse's call. Why:
  the research used longer sticks (Columbia 50 cm, Denso and gymnasts 60 cm,
  a fly rod 2.7 m), and a hung arm has no table under the ribbon. What it
  shows on paper is in `docs/research.md`. It does not settle "arm on a
  table or hung" or the stick's length: both still wait on a real ribbon.
  A fly-casting test was added the same day (back stroke, pause, forward
  stroke; scored by how far ahead of the tip the ribbon's end gets).
- **Ribbon: on paper a stick longer than 60 cm weighs 33 g a metre.** Up to
  60 cm it stays at the 20 g used so far. Why: a 1 m or longer stick cannot
  fairly be taken to weigh what a 60 cm one does, and 33 g a metre puts a
  9 ft fly rod at 90 g. A guess: no long stick has been weighed. The stick
  in the model still does not bend, which stops being fair from about 60 cm
  (see the stick length test in `docs/research.md`).
- **The crawling arm is started, in a repo of its own.** This closes "Whether
  a crawling arm joins the projects". An SO-101 unbolted from its table pulls
  itself along a smooth floor. Jesse wants it moved along a little, as another
  project to talk about; the ribbon stays first. It lives in
  `~/GitHub/crawling-arm`, apart from the one shared repo decided on Nov 28,
  because it shares the arm with the ribbon and little else. The first step is
  a MuJoCo test of the gait and the foot. Only one arm's parts are on order,
  so on hardware the two projects take turns.
- **Ribbon: the next stick holder uses two hose clamps, not bolts.** Jesse's
  call, for a firmer grip and an easier print. It keeps end stops, and a
  collet that clicks in and is swapped for each stick, now with a pointed end
  that supports more of the stick. The clamps squeeze a one-piece slit nose:
  a loose cap was drawn first and dropped, as one more thing to lose. Drawn as a straight fork in
  `hardware/ribbon-stick-holder-v2/`; not printed. What it gives up: swing
  (90 degrees between stops, was 115) and the filament pin that sheared in a
  crash, so the breakaway in rule 8 is open again.
- **Ribbon: the paper model and the viewer use the second holder from now
  on.** Jesse asked to start using it. `ribbon/jaw.py` describes it unless
  given `--holder v1`: the jaw swings 42 degrees each way from straight, and
  the stick is the measured 30 cm wand in the new tests. The first holder is
  the one that is printed; the second is not, and its weight in the model is a
  guess (two clamps at 6 g each).
- **Ribbon: each piece of research gets a test of its own, with a Rerun
  recording.** `ribbon/studies.py` runs six (Tokyo, Columbia, Carnegie
  Mellon, the casting paper, the Denso piece, fly rods) and writes
  `docs/research.md`. They are on paper and say what to check on the rig;
  they do not replace rule 1. Why: so that what is being tested, and what it
  rests on, can be seen in one place.

## 2026-12-14

- **The ribbon is built first, and the repo's front page is about it.** This
  closes "Which project is built first". Frost and burr are parked, not
  dropped. Why: the ribbon's loop takes seconds a run where frost takes
  twenty minutes, and it is where the work has gone since Nov 28. (Jesse's
  call.)
- **Ribbon: the gripper servo swings the stick.** A printed holder takes
  the place of the moving jaw, so servo 6 becomes one more joint and the arm
  stays stock to LeRobot: six motors, the usual calibration and
  teleoperation. This answers "Ribbon end effector" on paper. Why: turned
  sideways by the wrist roll, the jaw joint shares the base joint's work,
  which is what limits the figure-eight. On paper the 150 cm figure-eight
  goes from 2.9 to about 4.0 m/s with torque counted (5.0 hung), and circles
  and spirals over the top of the dome become possible with the base still;
  without it they cannot be drawn at all. Adding the jaw to the swing itself
  gains nothing at steady speed. (`ribbon/jaw.py`; estimates, nothing
  measured.)
- **Ribbon: the holder goes on the stock gripper body first.** The fixed jaw
  is cut off only if it gets in the way. Why: one new printed part and no
  change to the arm. The cost: on the stock body the stick meets the fixed
  jaw at about 30 degrees of jaw opening, which leaves room for the sideways
  motion and a 20 cm circle but not the bigger circles.
- **Ribbon: the holder has end stops, and the servo's limits come from
  calibration.** The holder meets the cut gripper body at -12 and 103
  degrees. LeRobot's calibration writes each joint's recorded range into the
  servo (read from its source, Dec 14), so swinging the holder stop to stop
  while calibrating sets the limits. LeRobot also runs the gripper servo at
  half torque. Our own code keeps to -10 to 100.
- **Ribbon: how the stick is held.** A slotted printed sleeve in a 10 mm
  bore, pinched by two M3 screws; a snap ring keeps the sleeve in; a piece
  of 1.75 mm printer filament through the clamp, sleeve and stick is the
  retaining pin. Why filament and not steel: it shears in a crash, which is
  the breakaway ribbon rule 8 asks for. A seat for one small hose clamp is
  there as a backup.
- **Printed parts: CadQuery for fillets, OpenSCAD for trimming.** The holder
  is built in CadQuery on the official SO-101 STEP file, then OpenSCAD trims
  it against the space the servo and gripper body sweep through and makes
  the cuts. The official print files match the simulation shapes to within
  0.1% by volume. Print files are built, not kept in git
  (`hardware/ribbon-stick-holder/build.sh`).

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

## 2026-12-09

- **The follower's parts are ordered.** This replaces "Nothing ordered yet"
  under 2026-12-02.
  - Servos: seven Feetech STS3215-C018 from WowRobo, order OC5479 (a
    five-pack and two singles, $106.93 plus $40 shipping). Seven, not six,
    so there is a spare from the same batch.
  - WowRobo's answers (Leo Xiao, Dec 9): each servo comes with its cable,
    horns and M2x6 and M3x6 screws; all seven share a firmware version; they
    ship within 3 days and take 5 to 7 business days; no duty is due on
    delivery; they do not sell a driver board.
  - From Amazon: a serial bus servo driver board, a Mean Well GST60A12-P1J
    12 V 5 A supply, a two-pack of Anker USB-C cables, an M2/M2.5/M3 socket
    head screw kit, an M4 button head kit, and iGaging calipers.
  - Not confirmed: that the driver board is a genuine Waveshare one.

## 2026-12-07

- **Ribbon: a physics model is built as a second guess, to be corrected by
  footage.** Jesse's direction: see what we think the ribbon should do,
  compare it with what it does, correct the model, and later use the
  corrected model to design patterns. `ribbon/physics.py` is a chain with
  weight, gravity and air drag; `ribbon/compare.py` draws it and the
  trailing chain over a clip and measures the gap. Why: the trailing chain
  cannot show sag or anything that depends on speed, and those are what the
  hand test is asking about. This narrows the Nov 27 rule, it does not drop
  it: no move is tuned in the model and trusted on the rig. The model is
  scored against the camera like anything else. Its three settings are
  guesses until fitted; the Dec 1 clips cannot be used to fit them (see
  `ribbon/README.md`).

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

- **Stack choices that follow what robot-learning teams use.** From a
  small sample of what teams named in 2026 (about a dozen, not verified):
  - If the crawling arm is built, it trains in MuJoCo with a PyTorch-based
    reinforcement learning library, and its servo model is fitted from real
    logs. Why: it is how sim-to-real teams describe their work. Isaac Lab is the
    other simulator they name, but it needs an NVIDIA graphics card.
  - Every dataset is published in LeRobot format on the Hugging Face Hub.
    Why: it was the only data format any of them named.
  - ROS 2 is added once, as a thin bridge (joint states out, a run command
    in), not as the base of either project. Why: it was the tool named most often, and
    neither project needs it. It runs on Linux.
  - Rerun and OpenCV stay. C++ and whole-body control are left out;
    neither project needs them.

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
- ~~**Frost: the rig is the Dometic cooler**~~ (replaced Dec 22, 2026 by the
  Peltier cartridge below). Every powered part near the meltwater still runs
  on low voltage, and the mains supply stays outside the piece.
- **Frost: the module is a sandwich across two 80/20 rails** (Dec 22, 2026,
  replacing the printed tile drawn earlier that day). Why: the rails carry
  everything, so nothing large has to be printed, and the same parts scale by
  making the rails longer (wider) or adding a middle rail (taller). Every
  printed part fixes with a ridge in a slot and a screw into a T-nut; no
  screw passes through a rail.
  - The black plate (6061, 1/4 in, anodized, no holes) slides in from the
    side along grooves in printed strips on the rails' front, like film into
    a film holder; a printed latch closes the open end. Only plastic touches it.
  - The cold module (Peltier, water block, cradle) sits on spring screws on a
    printed back plate in the rails' back slots. Several modules on one big
    plate, each at its own temperature, is how the pattern gets steered.
  - 1 in XPS foam, cut oversize, is pressed in between the rails: trapped on
    every side, no glue.
  - The chamber is a printed box, open at the back, that slides over the
    sandwich on ridges in the rails' top and bottom slots and hides it all.
    Gasket cord where it meets the plate and round the glass.
- **Frost: light from all four sides**, each an LED bar on its own channel
  behind two sliding blades; the gap is the slit, so both its width and its
  distance from the plate can be set and logged. Card blades first.
- **Frost: warm the glass, not the chamber.** Double glass with a warming
  strip at the outer pane's edge, switched by the Pi from the humidity
  reading. Warming the chamber would change the frost being studied.
- **Frost: one plumbing standard, in view.** G1/4 ports and 10/13 mm soft
  tubing for cooling, mist and drain alike; quick-disconnects on cooling.
  Ports underneath, tubes hanging below as part of the piece.
- **Frost: a D5-class pump with a reservoir from the start** (Dec 22, 2026),
  or a cheaper D5-style clone (Barrow, Bykski). Run slow on one module; the
  same pump should serve later, larger pieces. Used 12 V supplies (old PC
  ATX, LED bricks, server supplies) are fine: about 6 A per module, fuse
  each line, use 80% of the label's 12 V amps.
- **Frost: grow in size in steps:** one 6 in module, then a 4 x 4 grid of
  modules (about 24 in), then larger.
- **Frost: build in three stages.** (1) Quick test: a Peltier on a CPU cooler
  under a small offcut, to see it frost and reverse. (2) Desk test: the full
  6 in plate on the rails, water-cooled. (3) The chamber.
- **Frost: the point is the patterns frost makes on its own, steered, not
  forced.** Michel Winterberg's Melting (2024) is the closest precedent and
  imposes digital symmetry; this work does not.
- **Frost: 1/8 in plate tiles, and one light unit per edge with swappable cassettes** (Dec 22, 2026).
  The plate is now 1/8 in (black anodized 12 x 12 in engraving blanks, cut
  into 6 in tiles; tiles meet edge to edge in a larger square, so cut edges
  hide). Calculated: a 6 in tile on one Peltier stays within about 1 degC.
  M3 countersunk corners (M5 is too deep for 1/8 in). Each edge gets a
  printed holder with a notch for a plain 1/8 x 3/4 in aluminium bar (the
  heatsink, two drilled holes); the LED strip lies on it facing out and a
  clip-on cassette's mirror turns the light back across the plate. Side
  bars span the two rails and screw into them; the top and bottom holders
  screw to the rails behind the plate and hold its corners. Cassettes to
  compare first on the top edge: parabolas of 6, 9 and 12 mm and a flat
  mirror (traced: the flat one wastes most of the light). Replaces the
  sliding 1010 light bars.
- **Frost: the prototype plate screws on at its corners, and the lights start open** (Dec 22, 2026).
  Jesse's call: rather than chamfering a plate edge for a flush groove, the
  prototype plate comes from SendCutSend with four countersunk corner holes
  (black anodized, if the quote allows at 1/4 in), held flush by black nylon
  flat-head screws into printed posts on T-nuts in the rails' front slots.
  All four edges are then open, so light can reach the plate from the very
  edge on every side. The film-holder strips come back, or change, in a
  later round. The light carriages (distance, height, tilt, a movable slit,
  a swappable bare-LED or curved-mirror head) mount to the same front
  slots, out in the open to play with. Order of builds: open bench first;
  then a cover that slips over plate and lights, carrying the front frame
  already designed (double glass, snap tabs, warming strip); then the
  sealed LED pockets on aluminium bars.
- **Frost: colour light from each side, polarizers, and a breathing cycle to test** (Dec 22, 2026).
  Jesse liked lighting each side in its own colour (Rheinberg illumination
  at wall scale), so step 5 uses an addressable RGBW strip (SK6812, one Pi
  pin) instead of the white CRI strip and MOSFETs. Crossed polarizing film
  (on the slits, and between the panes) is to deepen the black; the panes
  must be annealed, not tempered. LEDs flash for photos and dim for display,
  mounted outside the double wall, because their heat lands on the plate.
  Before buying, an optional step-1 add-on tests three things: colour on
  freezer frost, polarizers on a phone, and whether frost reshapes when the
  plate swings across the frost point (breathing) instead of melting. Black
  light was ruled out: ice does not fluoresce.
- **Frost: hollow strip webs, rails 6 mm behind the plate** (Dec 22, 2026).
  The cold's shortest way into a rail was through the back ribs and a 2 mm
  web, too thin to hollow. The rails now sit 6 mm behind the plate (was 3) so
  the web holds a sealed 2 mm air channel behind the ribs; the foam comes
  forward to 0.5 mm from the plate's back. Estimated: about 4 W lost through
  the strips becomes about 2 W, and the rail goes from 7-12 °C (could sweat
  below a 9 °C dew point) to 12-16 °C. Calculated, not measured: a
  thermistor on the rail checks it. Also fixed: the strip's body was not
  joined to its web above the plate's edge.
- **Frost: keep the rails from chilling.** The plate touches its printed
  strips only on thin ribs, with air between, not along a flat groove. Why:
  estimated, the flat groove would let the rails settle near 4 C and sweat
  on the outside of the piece; ribs should keep them near 16 C. A thermistor
  on a rail checks it in the desk test.
- **Frost: double-walled chamber**, two printed skins with a sealed still-air
  gap. Why: air-tightness against the dryer, steady chamber air (the
  plate-to-air gap steers the frost), warm inner walls. Not for the cooling
  budget, where walls matter little (about 8 W of 50, estimated).
- **Frost: two humidity sensors, chamber and room**, none at the plate. Why:
  the room shows what leaks in and explains run-to-run drift; a sensor at the
  plate would frost over and can't reach the layer that matters.
- **Frost: buy in seven small steps**, each answering one question before
  the next is bought, and run the full plate on the tower cooler (step 3)
  before buying the water loop (step 4). Why: no step costs more than about
  $230, and each one's answer can change what comes next.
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
