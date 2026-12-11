# Ribbon Project: Test Plan and Stack

Copied on Nov 28, 2026 from the live doc at
https://claude.ai/artifact/2vD617U8mBLchHjM1F5vy5. If the two differ, check
which was edited last.

An SO-101 arm swings a ribbon on a stick, a camera scores what the ribbon
does, and a search maps which patterns, sizes and speeds hold a shape.
Nothing is built yet, and every number below is an estimate until the first
hand test.

## What the project asks

The project maps what a ribbon can and cannot do when a small arm moves it,
and uses that map to compose movement.

- How tight a circle can the ribbon follow before it collapses?
- How slow can the tip go before the ribbon droops to the floor, and how fast
  before the arm cannot keep up?
- Which patterns from the library hold their shape in the air, and at what
  size?
- What does each pattern look like as a long exposure of a light on the stick
  tip?
- Can the rig adjust a pattern from what it sees, run after run?

It is the same loop as the frost project, with one difference that matters: a
run lasts seconds, not twenty minutes, so hundreds of runs a day are possible.

## The loop

One run is about ten seconds of one pattern at one setting. Step 5 feeds back
into step 1.

1. **Pick.** Choose a pattern and its settings: size, speed, plane tilt,
   ribbon length.
2. **Act.** The arm traces the pattern with the stick tip.
3. **Observe.** A side camera records the ribbon. The arm logs joint
   positions, load and temperature.
4. **Score.** Software turns the video into numbers: aloft or not, tangled or
   not, how closely the ribbon redrew the path.
5. **Decide.** A search picks the next settings, aiming at the edges where a
   pattern stops working.

## Test plan

Each phase has a question that decides whether to go on.

1. **Hand test (no arm, about $15).** A dowel, two or three ribbons and a
   phone filming in slow motion. Swing circles and figure-eights by hand at
   different speeds. *Question: at what tip speed does a 1 m ribbon hold a
   shape, and is that within the arm's reach of roughly 1 to 3 m/s?*
2. **Arm, one pattern.** Mount a light stick in the gripper and run plain
   circles. Log servo load and temperature. *Question: can the arm sustain
   the speed from phase 1 for ten seconds without overheating or skipping?*
3. **First sweep.** Run the grid in the next section by script, with the
   camera recording and no scoring yet. Label a sample by eye. *Question:
   does the ribbon behave the same way twice at the same settings?*
4. **Automatic scoring.** Build the scores, check them against the hand
   labels, and draw the first map of where each basic pattern works.
5. **Pattern library.** Add curves from the library, including ones with
   crossings. Add the tip light and long exposures.
6. **Closed loop.** Replace the grid with a search that picks its own next
   run. Then lead one demonstration by hand through the leader arm, and let
   the rig correct it run by run, scoring the instant that matters.
7. **Whips and casts.** Short, sharp moves scored at a single instant. Last,
   because they are the hardest on the servos.

## First sweep

The first sweep is 288 runs: four patterns, three sizes, four speeds and
three ribbon lengths, each run twice. At about 30 seconds a run including
settling, that is roughly two and a half hours, split into three batches
because the ribbon is changed by hand.

| Variable | Values |
| --- | --- |
| Pattern | Circle, figure-eight, spiral, snake (side-to-side wave) |
| Pattern size (cm across) | 10, 20, 30 |
| Tip speed (% of the arm's sustainable maximum from phase 2) | 25, 50, 75, 100 |
| Ribbon length (m) | 0.5, 1.0, 1.5 |
| Repeats | 2 |

Held fixed for the first sweep: one stick length (about 60 cm), one ribbon
width and material, and one pattern plane facing the camera. Stick length,
ribbon material and plane tilt are the next variables to open up. Every run
starts with the ribbon hanging still, so that runs can be compared.

## Scoring

Each run gets five numbers, all from the side camera and the arm's own log.

| Score | How it is measured |
| --- | --- |
| Aloft | Share of frames where no ribbon is below a floor line |
| Tangle | Whether the visible ribbon length drops sharply, which means it wrapped the stick or itself |
| Fidelity | Average distance between the ribbon's centre line and the shape the trailing-chain model predicts |
| Repeatability | How much the ribbon shape varies from one cycle of the pattern to the next |
| Effort | Peak servo load and temperature rise during the run |

**The predictor.** The trailing-chain model comes from the Tokyo ribbon work:
each point on the ribbon follows the point before it at a fixed distance,
starting from the stick tip. It needs no measured properties and a few lines
of code. Fidelity is how far the real ribbon departs from it. The model
ignores gravity, so the speed at which fidelity collapses is the slow limit
the sweep is looking for.

**Score moments, not averages.** Shapes hold only briefly, so each pattern
also gets a score at one chosen instant per cycle. With a strobe, that
instant is the flash.

The tip path comes from the arm's joint log and its kinematic model, checked
against a light on the tip seen by the camera. A hand rating of how good each
run looks is kept beside the numbers, because the aim is movement worth
watching.

## Rig and stack

The rig is one SO-101 follower arm, a stick, a ribbon and two cameras. The
follower does the work. A leader arm is recommended for the closed-loop
phase, where one hand-led demonstration seeds each pattern.

**Hardware**

| Part | Choice | Note |
| --- | --- | --- |
| Arm | SO-101 follower, 12 V servos | Not yet bought. [Servo no-load speed is 45 RPM](https://www.waveshare.com/st3215-servo.htm), or 270 degrees a second |
| Stick | Fibreglass or carbon rod, about 60 cm, a few grams | Held in the gripper at first; a printed socket later. A longer stick gives more tip speed for the same joint speed |
| Ribbon | Satin or rayon, 2 to 5 cm wide, 0.5 to 1.5 m | Limp and not stretchy; stiff or stretchy material tracked worse in the precedent. A swivel at the stick tip, as gymnastics ribbons use, stops it winding up |
| Visibility | UV-reactive ribbon under a blacklight, black backdrop | Makes the ribbon easy for software to separate from the background |
| Scoring camera | Side view, 60 frames a second or more | A phone in slow motion for the hand test; a Pi or USB camera after |
| Exposure camera | Any camera with manual long exposure | Photographs a small LED on the stick tip |
| Computer | Laptop | Runs the arm, the scoring and the logging |

**Software**

| Layer | Choice |
| --- | --- |
| Arm control | LeRobot's SO-101 driver, sending joint targets |
| Pattern to motion | Python: curve for the tip, then inverse kinematics from the arm's URDF, with smooth speed ramps |
| Scoring | OpenCV |
| Logging and viewing | Rerun: video, tip path, servo load and scores on one timeline |
| Run storage | LeRobotDataset format, one episode per run, plus a table of settings and scores |
| Search | A fixed grid first, then Bayesian optimisation (scikit-optimize or BoTorch) |
| Later | Run-to-run correction from one demonstration: measure the error at the instant that matters, correct, repeat. Expect about ten tries per pattern |
| Optional | MuJoCo, to preview arm motion and reach only. Ribbon simulation is not planned: in the rope precedent, moves tuned in simulation missed on the real robot |

The action for a run is a handful of numbers (pattern, size, speed, tilt),
not frame-by-frame control. That keeps the search space small enough to map.

## Pattern library

Every pattern is stored the same way: a closed curve for the stick tip, with
a speed along it. Two working rules guide which patterns to try. Both are
hypotheses for the hand test and the first sweep to confirm.

- **The ribbon is a memory of the path.** It shows about the last
  ribbon-length of where the tip went. A pattern whose whole loop is about as
  long as the ribbon should be drawn complete in the air.
- **Crossings need depth.** Where a pattern crosses itself, the ribbon meets
  its own trail. The over and under of a knot drawing becomes an instruction
  to pass in front or behind.

| Source | What it offers |
| --- | --- |
| Rhythmic gymnastics | Named ribbon elements: circles, spirals, snakes, figure-eights. The baseline set |
| Kolam (South Indian threshold drawings) | Single continuous lines looping around a grid of dots |
| Sona (Angola) and Vanuatu sand drawing | More one-line traditions, drawn without lifting the finger |
| Celtic knots and Dürer's knots | One-strand interlace with explicit over and under crossings |
| Islamic geometric and Arabic calligraphic forms | Symmetry, and strokes with changing speed |
| Calligraphy generally | Gesture: slow then fast, which a constant-speed curve lacks |
| Escher | Tilings and loops that close on themselves |
| Weather patterns on the globe | Flows on a sphere. The stick tip moves on a sphere around the arm, so these map directly |
| Dance notation and choreography | Phrasing and sequence: how one pattern leads into the next |
| Fly casting and whips | A separate family, scored at one instant |
| Orchestra conducting | Beat patterns for two, three and four, drawn in one plane, with a marked instant on each beat |
| Video of conductors, casters and whip crackers | Wrist paths taken from ordinary video by pose tracking, then shrunk and slowed to fit the arm |

One-line patterns come first, because one ribbon can only draw one line.

## Risks and open questions

The main risk is speed: the arm may be too slow for anything but a short,
light ribbon. The hand test settles that for about $15, before any arm is
bought for this.

- **Speed.** The tip speed of 1 to 3 m/s is an estimate from the servo's
  no-load rating and a 60 cm stick. Under load it will be lower.
- **Gears and heat.** Fast reversals strip these servos' gears, and sustained
  motion heats them. Use smooth curves, cap acceleration, and rest between
  runs.
- **Eyes.** A thin stick moving fast is hard to see. Wear safety glasses and
  mark a keep-out circle.
- **Reach.** The arm has five joints, so it cannot hold every stick angle at
  every point. Some patterns will need to be tilted or shrunk to fit.
- **Air.** Drafts change ribbon behaviour. Close doors and note the room.

Open questions:

- [ ] Which SO-101 kit, and when? The follower alone covers phases 2 to 5.
  The leader is wanted for phase 6.
- [ ] Does frost stay the first project, with the ribbon second, or does the
  ribbon's faster loop move it ahead?
- [ ] Which camera for scoring: the Pi camera on hand, or a USB camera with a
  higher frame rate?
- [ ] Ribbon material and width. The hand test should try two or three.

## Later: music, conducting and video as sources

Idea from Dec 11. Nothing here is built or tested. It comes after the first
sweep and after a ribbon model that predicts real runs.

- **Moving to the beat.** For recorded music, beat times and tempo are found
  ahead of time and patterns are timed to them. The hand test already steps
  through tempos, so a song's tempo picks the ribbon length and pattern size.
- **The ribbon lags the stick.** The visible accent, a snap or the top of a
  loop, arrives after the arm's move, so the arm has to lead the beat. The
  ribbon model supplies the lead time.
- **Conducting.** Beat patterns are mostly planar and suit a stick. Following
  a recording is choreography. Leading live players, who respond to the arm,
  is a different loop. Precedents: Honda's ASIMO with the Detroit Symphony
  (2008), and an ABB YuMi with Andrea Bocelli in Pisa (2017), taught by hand
  guiding. Both are from memory and not yet checked against a source.
- **Video as input.** Pose tracking gives a conductor's wrist path from one
  camera. The baton tip is too thin and blurred to track. From whips and fly
  casts, take the shape and timing (build, abrupt stop, pause while the loop
  unrolls), not the speed.
- **A shortcut.** Conduct with the leader arm. It records joint motion
  directly, with nothing to convert.

First test: one song, its beats extracted, the best pattern from the sweep
played at that tempo. Score: the gap in milliseconds between each beat and
the ribbon's accent on video. Live music is harder, because finding the beat
as it happens adds delay.

## Later: the labyrinth search for the burr puzzle

The burr puzzle design search should look for labyrinths: puzzles whose
solution is one path with no choices, so the hands trace a single line of
movement from start to finish. A maze, by contrast, branches and has dead
ends.

The measure exists already. `burr.py labyrinth` maps every position the
pieces can reach before one comes off, then counts branch points, dead ends
and positions off the direct route. The current test puzzle scores as
trivial, because its key piece slides out on the first move.

What the search should favour, when it is built:

- No branch points and no dead ends.
- A long path: many steps before the first piece comes off.
- A move sequence with rhythm, such as repeats, reversals or symmetry. This
  needs a measure of its own.
- No twist shortcuts in the physics check, since a shortcut breaks the single
  path.

The link to the ribbon: both projects search a space of movements for paths
that hold together. The ribbon's space is continuous and the burr's is made
of steps. A burr's move sequence could also be played back as a ribbon path.

## Lessons from the precedents

The precedents point one way: improve run by run on the real rig, and do not
rely on simulating the ribbon.

| Precedent | What they found | What it changes here |
| --- | --- | --- |
| [Tokyo ribbon and rope work](https://www.intechopen.com/chapters/66343) | A ribbon moved fast at constant speed follows the tip path, and a simple trailing-chain model predicts it. The model fails at slow speed, shapes hold only briefly, and stiff or stretchy material tracks worse | Use the chain model as the predictor. Expect moments, not held shapes. Choose limp ribbon |
| [Columbia rope whipping](https://ar5iv.labs.arxiv.org/html/2203.00663) | One 60 frames-a-second camera tracking the rope tip in a flat plane was enough. The action was three numbers, on an arm extended with a 50 cm stick. A move tuned in simulation missed by 21.6 cm where the adaptive method reached 1.3 cm | Keep patterns in one plane at first. Keep the action small. Skip ribbon simulation |
| Columbia, on repeatability | The same action can give different results with small changes in starting state or airflow | Start every run from a still ribbon, and repeat runs |
| [Carnegie Mellon flying knot](https://arxiv.org/pdf/2602.21302) | Learned on hardware within 10 trials from one human demonstration. Weighting every moment equally failed; scoring only the key instant worked | Seed each pattern with one leader-arm demonstration. Score the instant that matters |
| [Casting an unknown string](https://arxiv.org/pdf/2401.17082) | Compared camera footage with a simple string model to estimate the string, and reached targets in one to five tries | A cheap model plus a few real tries is enough for whips and casts |
| FIG. Rhythmic Gymnastics (2015) | Sorted gymnastics ribbon moves into algorithms, simulated them, and chained five into one performance on an industrial arm | Build the library as named moves with transitions between them |

## Precedents and sources

Found by web search on Nov 27, 2026. The papers linked in the lessons table
were read through a summarising tool, and the rest as search excerpts.

- [Dynamic manipulation of a rhythmic gymnastics ribbon](http://www.k2.t.u-tokyo.ac.jp/fusion/RibbonManipulation/index-e.html),
  University of Tokyo: a high-speed arm shaping a ribbon, and the basis for
  the "ribbon follows the tip path" rule.
- [Rhythmic Gymnastics, Denso robot arm](https://www.creativeapplications.net/project/rhythmic-gymnastics-denso-robotic-arm-and-the-sensibility-of-human-movement/):
  five ribbon movements on an industrial arm with a 600 mm stick and a 4 m
  ribbon.
- [Iterative Residual Policy](https://irp.cs.columbia.edu/), Columbia: rope
  whipping that improves each attempt from camera feedback.
- [Flying knot](https://arxiv.org/pdf/2602.21302), Carnegie Mellon: learning
  a dynamic rope move on hardware from one demonstration.
- [Lightpainting with a robotic arm](https://cyber.felk.cvut.cz/teaching/dpext/detail.phtml?id=1880&l=),
  Czech Technical University: a proposal for an arm swinging lit poi for long
  exposures.
- [ST3215 servo specifications](https://www.waveshare.com/st3215-servo.htm),
  Waveshare: the 45 RPM no-load speed at 12 V.
