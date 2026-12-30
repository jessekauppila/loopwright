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

## 2026-12-27

- **Ribbon spinner: servo 6 spins the hub (layout C), with three fixed hubs
  at 30, 45 and 60 degrees.** Jesse chose fixed hubs over an adjustable
  joint: lighter, and nothing to slip while spinning. A camera-stand joint
  with a wing nut (about 10 g more, an estimate) is kept in reserve if the
  angle gets changed often. A rotating jaw was ruled out for this: it tilts
  the spin axis, which the wrist already does, not the stick's angle from
  it. Why these three: on paper, facing the camera a 60 cm stick clears the
  table up to about 35 degrees; with the axis up, 60 degrees gives about
  2.2 m/s at 40 RPM against 1.8 at 45. The 20 degree hub was dropped: about
  0.8 m/s.
- **Ribbon spinner: the hub sits 1.5 mm down over the horn, and each horn
  screw has a side window for pliers.** Both asked for by Jesse. The pocket
  is the stock jaw's (measured). Its cost: the face that seats on the horn
  is now a 20 mm bridge, and only a thin ring touches the bed. `pocket_d =
  0` in `spinner.scad` goes back to a flat face if the print shows that
  matters.
- **Ribbon spinner: the hub squeezes the stick with two hose clamps, not
  pinch screws; and collets should be interchangeable between holders.**
  Jesse's choice: fewer fiddly parts. The hub keeps the first holder's
  sleeve seat. Weight is not the reason either way: the hub is 3.5 g
  lighter (sliced) but two clamps are guessed at 6 g each against about 3 g
  of screws and nuts.
- **Ribbon: one collet for every holder, the first holder's slit sleeve.**
  Jesse's call (Dec 27): he has two printed and likes them. The standard,
  from `hardware/ribbon-stick-holder/holder.scad`: a 10 mm bore (10.25
  drawn), a click ring 6 mm in from the mouth, 39.2 mm from the mouth to
  the stick's butt stop, the shear pin 4 mm from the butt. The sleeve is
  drawn 9.75 mm across; Jesse measures 9.5 on his prints. The spinner hubs
  already follow it. The second holder's fork has the same bore and ring
  and from Dec 27 the same pin position (it was about 9 mm from the butt).
- **Ribbon: the second holder's pointed collet is retired.** Jesse
  (Dec 27): the first sleeve is the collet, it grips from all sides and
  comes in every stick size; the pointed one was a second design nobody
  asked for, and having two caused confusion. Its taper is the one thing
  worth keeping. Do not draw another collet; if the taper is wanted, add it
  to the first sleeve as an option.

## 2026-12-26

- **Ribbon: go nearer the servos' limits behind guards, not by guesswork.**
  The runner takes `--max-speed` (up to 220 deg/s; no-load is about 270)
  and `--torque` (up to 700 of 1000, the gripper 500), and records both.
  A series ends when any joint spends over 300 ms at 95% of its torque
  limit, since more correction would only ask that joint for more. Before
  each run it waits while any motor is 50 C or more, until all are under
  45 C, and stops at 60 C. Why 700: read off this arm, the servos drop to
  20% after 200 ms over 80% load; whether that 80% is of full torque or of
  Torque_Limit is not known, so stay under it either way. The servos' own
  70 C cutoff is the usual figure, not read off this arm.
- **Ribbon: on paper the figure-eight is held back by our speed cap, not
  torque.** `arm_dome.py --figure eight --balance` lists each joint's use
  for each share of the base's turn given to the holder. At 0.9 and 1.3 m/s
  every busy joint is limited by speed, and the most even split is a share
  of 0.4 (0.5 so far). Shoulder lift and wrist roll do almost nothing. The
  torque model leaves out the motors, gears and ribbon, and the real dome
  circle reached the holder's 400 limit at 0.6 m/s, so the real runs decide.
- **Ribbon: a tip spinner, probably servo 6 itself.** Jesse chose a spinner
  over a slip-ring base (Dec 26). Three layouts were drawn as blocks
  (`hardware/ribbon-spinner/`): the spare servo on a yoke on servo 6, a
  servo on the wrist roll, or servo 6 spinning a hub on its own horn.
  Claude recommends the last: no new cable, the stock gripper body kept, no
  collisions found, and the arm's wrist still aims the spin axis. Its catch:
  servo 6's position limits and LeRobot's gripper settings must change for
  velocity mode. On paper a 60 cm stick at 45 degrees spins its tip at about
  1.6 to 2.0 m/s at 45 RPM. Jesse picked this layout the same day (see
  2026-12-27).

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
- **Ribbon: keep LeRobot's gain (P 16) for now; the jerk seen in the pose
  check is slow motion, not the gain.** Measured on the shoulder pan with
  `arm_pose.py`: at about 12 degrees a second the encoder moved 3 to 5 steps
  every 20 ms, never stopping, at P 16 and at P 32 alike (roughness about
  3 degrees a second both times, near the floor one encoder step sets).
  Commands went out every 20 ms, spread 2 ms. The jerk is where a joint is
  asked for less than one encoder step (0.09 degrees) per command: at the
  start and end of each move, and on joints that move only a little while
  another moves a lot. There it sits still, then steps. P 32 halved the lag
  (1.8 to 1.0 degrees) without making it rougher. Why: ribbon moves are
  fast, where the servos follow smoothly. Revisit the gain if lag matters
  at phase 2 speeds.
- **Ribbon: correct the arm run by run, in joint space.** After each run,
  each joint's miss is read 120 ms ahead, smoothed over 0.1 s, and 70% of
  it is added to the next run's commands (`ribbon/arm_circle.py --runs`).
  Measured on the bare gripper, 8 cm circle at 0.10 m/s, five runs: tip
  error 18.0, 9.3, 4.2, 2.2, 2.1 mm rms (worst 34.5 down to 5.7 mm); off
  the circle 8.9 down to 0.6 mm; sag 12.3 down to 0.6 mm; lateness 120 ms
  down to 0. Why: the misses (sag and lag) repeat the same way every run,
  which is what this kind of correction removes, and it is the project's
  first rule on the simplest case. The correction is kept per circle in
  `ribbon/runs/`, which is not in git.
- **Ribbon: the bare-gripper speed ladder (8 cm circle, five corrected runs
  a speed).** Tip error rms, run 1 to run 5: 0.10 m/s 18.0 to 2.1 mm;
  0.15 m/s 20.8 to 2.4; 0.20 m/s 23.4 to 2.5; 0.25 m/s 26.2 to 5.2 by run
  3, where the series stopped because the next correction needed the
  shoulder lift at 123 deg/s, over our own cap of 120. Peak load (of 1000)
  rose with speed: 280, 340, 416, 464, the last close to the shoulder
  lift's torque limit of 500 set by `arm_pose.TORQUE`. Motors stayed at 33
  to 34 C, but runs were only 4 to 9 s. What limits speed here is our own
  caps on joint speed and torque, not the servos' ratings (about 270 deg/s,
  1000). Not yet tested: runs of ten seconds or more.
- **Ribbon: the first stick holder (v1) is fitted, and its zero is
  measured, not assumed.** The gripper servo's travel with the holder is
  encoder 933-1805; the fixed jaw stops it at one end, so the fixed jaw
  stays. The holder sat 22 deg off the model (stick 22 deg above level when
  the model said level, by a phone level): LeRobot's calibration puts the
  gripper's 2047 wherever the jaw sat, which nothing tied to the model, and
  the holder's spline seating adds to it. `arm_circle.py --jaw-level`
  measures it by hand-levelling the stick; it is kept per holder in
  `ribbon/calibration/jaw_zero.json`. Refit the holder, measure again.
- **Ribbon: stick circles (29 cm stick in v1, 12 cm circle) run at
  0.15 m/s.** Five corrected runs: tip error rms 32.7, 14.8, 5.8, 3.4,
  3.2 mm; wrist flex peak load 268-280, under 300 throughout. At 0.20 m/s
  the wrist flex load sat flat at exactly 300 for stretches of about 0.3 s
  (15% of the run), with its torque limit at 300 and again at 400, and the
  error stalled at 5-9 mm. The cause of that ceiling is open: the limit
  reads back 400, the overload protection (80% for 2 s) was not reached,
  and the shoulder lift, with the same current protection, has reached 464.
  The way to more speed is the gripper servo swinging the stick, not more
  wrist torque.
- **Ribbon: the dome circle works on the arm** (`arm_dome.py`: stick up,
  tip 73 cm above the table, the holder's servo swinging it sideways).
  20 cm circle at 0.2 m/s, three corrected runs: tip error rms 23.0, 6.3,
  3.3 mm; peak load 172-184, lower than the in-plane stick circles. On
  paper it stays under our 120 deg/s cap to 0.6 m/s. The physics guess says
  that at these speeds a ribbon mostly hangs: at 0.6 m/s a 30 cm ribbon's
  end swings out about 17 cm from the axis (the tip circle is 10 cm), while
  1 m and longer hang straight down, onto the arm and the table. So the
  first ribbon is a short piece cut from the roll, not the whole roll cut
  back.

## 2026-12-30

- **Ribbon: the rig grows to several Pis, tied to the base by tags.** Jesse's
  direction (Dec 30): one Pi per camera, two or three cameras, later a Pi
  running the arm, all reached from the Mac over Tailscale; and tags fixed to
  something the base jigs into, so cameras find their own place. Why: film
  from all sides without re-measuring when anything moves. Agreed limits:
  the Mac still plans, scores and learns; only whole runs, traces and videos
  cross the network, never the 20 ms servo commands; it is a plate with
  uprights, not a box over the swing. The arm stays on the Mac until the
  cameras work. Plan in `ribbon-rig-plan.md`. Nothing built.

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
