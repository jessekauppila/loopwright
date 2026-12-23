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
