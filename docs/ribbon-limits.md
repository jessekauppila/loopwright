# Ribbon: finding the limits

Draft, Dec 18, 2026, added to on Dec 19. Not yet agreed. It proposes how to find what the rig can
do: big patterns, wild patterns, whips, fly casts and moves chained together.

Google Gemini read the research and the model code and proposed a first
version. Claude checked parts of it and changed others. **Nothing here has
been measured.** Speeds are from the paper model. Pass marks labelled "guess"
are starting points to be replaced by what the rig shows.

## How to find an edge

Do not run a full grid. For each move, change one number at a time.

1. Start at the easy end. Every run starts with the ribbon hanging still.
2. Step up until a run fails. Film the failure: it may be the best-looking run.
3. Go back one step and run it five times.
4. The edge is the hardest setting that passes four times out of five.
5. Give every run a rating by eye, 1 to 5, beside its scores. A run that fails
   on the numbers and rates 5 is a find, not a failure.

## Step 0: the bare stick

Before any ribbon, find the stick's real top speed. Every other range is a
share of it. Run the cast stroke and the figure-eight with no ribbon, filmed
at 240 frames a second, logging asked-for and actual joint angles.

Paper speeds of the stick tip, arm on a table, gripper servo at LeRobot's half
torque. "Cast" is 30 degrees each way; "eight" is the 150 cm figure-eight.

| Servos deliver | 30 cm stick: cast | eight | 60 cm stick: cast | eight |
| --- | --- | --- | --- | --- |
| 100% of the maker's figures | 3.7 m/s | 2.9 m/s | 6.0 m/s | 3.8 m/s |
| 75% | 2.8 | 2.1 | 4.3 | 2.9 |
| 50% | 1.7 | 1.3 | 2.7 | 1.9 |

Tokyo drew ribbon shapes at about 1.5 to 3.7 m/s (derived).

## What to change

| Setting | Low | High | Step | What sets the ends |
| --- | --- | --- | --- | --- |
| Speed, share of step 0's top speed | 25% | 100% | 12.5% | Low: the model's ribbon just hangs at 0.5 m/s. High: the servos |
| Stick | 30 cm | 100 cm | 30, 60, 80, 100 | The wand in hand; past 80 cm the model shows no gain |
| Ribbon length | 0.5 m | 2 m | 0.5 m | Low: shorter shows little. High: sag, and the floor |
| Ribbon weight, g a square metre | about 40 | about 160 | two or three ribbons | Weigh each one. Heavier casts further in the model |
| Ribbon width | 2 cm | 5 cm | 1 cm | The test plan's range. The model cannot show width: it cancels out there, so only the rig can |
| Circle and spiral size | 10 cm | 60 cm | 10 cm | Low: the ribbon coils on itself. High: the gripper's travel |
| Figure-eight size | 60 cm | 150 cm | 30 cm | Reach |
| Whip or cast swing, each way | 10 degrees | 30 degrees | 5 degrees | Larger swings have not been checked |
| Stroke time | 1.0 s | the shortest step 0 allows | 0.1 s | On paper about 0.35 s for 20 degrees and 0.5 s for 30 |
| Wrist, times the elbow | 0 | 1.5 | 0.5 | The range tried on paper |
| Cast pause | 0 s | 1 s | 0.1 s | Found on the rig: the model cannot pick it (below) |
| Drift: how far the whole figure moves each loop | 0 | the sag seen in one loop | a quarter of that sag | Set from video. Only for the drifting figure-eight |
| Arm | on a table | hung | the two | Table first. Hung clears the ribbon |

## The five families, in order

| Family | Numbers that define a run | Ramp | The limit is reached when |
| --- | --- | --- | --- |
| 1. Steady: circle, spiral, figure-eight | size, speed | Large and slow; add speed; then shrink | It sags, coils on itself, or the arm lags |
| 2. Wild: crossings, sharp turns, fast-slow strokes | size, top speed, slow-to-fast ratio, tilt | Even speed first; then contrast; then crossings | It droops in the slow parts or tangles at a crossing |
| 3. Whip: one sharp swing | swing, stroke time, wrist | Shorten the stroke; widen the swing; add wrist | The end gets no faster, or the arm lags |
| 4. Fly cast: back, pause, forward | swing, stroke time, pause | Fix a clean stroke; then sweep the pause | It never lays out ahead, or hits the arm or table |
| 5. Chained moves | list of moves, speed, time between | Half speed, 1.2 s between; speed up; then shorten the gaps | It tangles in a gap, or the servos overheat |

Only chain moves that have already passed alone.

## The patterns

"On the arm" means the paper model has drawn it with the arm's joints.

| Pattern | Family | What it tests | State |
| --- | --- | --- | --- |
| Circle, spiral, figure-eight | 1 | The baseline | On the arm |
| Snake (side-to-side wave) | 1 | Fast reversals | Not built |
| **Drifting figure-eight** (Jesse, Dec 2) | 1 | Whether moving the whole figure a little each loop makes up for sag, so it looks aloft | On the arm (`ribbon/wild.py`) |
| A whole shape aloft at once (Jesse, Dec 2) | 1 | The longest, widest ribbon that shows one complete figure | Not built |
| **Calligraphy stroke** | 2 | Slow, then fast, then slow | On the arm (`ribbon/wild.py`) |
| **Kolam loop** | 2 | Intricacy: one line with many turns | On the arm (`ribbon/wild.py`) |
| **Painting a sphere** (Jesse) | 1 | The whole ball, wound like thread | On the arm (`ribbon/wild.py`) |
| **Six-petal flower** (Jesse, Dec 19) | 2 | Fewer, larger loops, as swings through the top | On the arm (`ribbon/wild.py`) |
| **Kolam, three large loops** | 2 | The kolam with gentler turns | On the arm (`ribbon/wild.py`) |
| **Weather spiral** on the dome | 2 | A pattern made for a sphere | On the arm (`ribbon/wild.py`) |
| Sona and Vanuatu sand drawings | 2 | More one-line figures | Not built |
| Celtic and Dürer's knots | 2 | A real crossing, over and under, which needs depth | Not built, next after the first batch |
| Arabic letterforms, Islamic geometry | 2 | Changing speed; symmetry | Not built |
| Escher loops | 2 | Figures that close on themselves | Not built |
| Whip, fly cast | 3, 4 | One sharp instant | On the arm, still being worked on |
| Conducting in two, three and four | 5 | A clear accent on each beat | Not built, later |
| Moves timed to a song | 5 | The arm leading the beat, because the ribbon arrives late | Not built, later |
| Paths from video of conductors, casters and whip crackers | 2 to 5 | Whether a person's movement survives being slowed and shrunk | Not built, later |
| Dance phrasing | 5 | How one move leads into the next | Not built, later |

### What the first four showed on paper (Dec 18)

`ribbon/wild.py` works them out and adds them to the local page
(`python ribbon/studies.py --show`). The ribbon is 0.5 m on a table and 1 m
hung. "Apart" is the ribbon's average distance from the tip's path, as a share
of its length; the mark is 20%.

| Pattern | Best set-up | Peak speed shown | Apart | Range over all four set-ups |
| --- | --- | --- | --- | --- |
| Drifting figure-eight | 60 cm stick, hung | 4.0 m/s | 13% | 13 to 16% |
| Calligraphy stroke | 60 cm stick, table | 2.8 m/s | 16% | 16 to 33% |
| Weather spiral | 60 cm stick, table | 3.5 m/s | 23% | 23 to 49% |
| Kolam loop | 60 cm stick, table | 1.0 m/s | 41% | 41 to 49% |

- **Tight turns cost speed, and speed is what holds the ribbon up.** The kolam
  can only be drawn at about 1 m/s. Try it with fewer, larger loops.
- **One lift may be enough.** In the model the figure-eight's sag is the same
  in the second loop and the fifth. Hung with a 60 cm stick it rides 7 cm low,
  and a 7 cm lift cancels it. The figure need not keep climbing.
- **At half the maker's servo figures** the figure-eight's top speed drops from
  4.5 to 2.0 m/s in that set-up.

### The sphere, larger loops, and lengths (Dec 19)

All on paper. `ribbon/lengths.py` tries 5 sticks, 5 ribbons, table and hung,
for 5 patterns. The speed is 90% of what the servos allow, or less if that
would take a servo's average torque over its rated load. It never had to be
held back for that.

With an 80 cm stick and the arm hung:

| Pattern | Speed | 1 m ribbon | 1.5 m | 2 m | 3 m |
| --- | --- | --- | --- | --- | --- |
| Painting a sphere | 4.4 m/s | 13% | 12% | 11% | 12% |
| Figure-eight, 150 cm | 4.5 m/s | 12% | 11% | 10% | 12% |
| Six-petal flower | 3.7 m/s | 14% | 13% | 12% | 16% |
| Kolam, three large loops | 2.3 m/s | 23% | 41% | 45% | 48% |
| Circle, 91 cm | 1.7 m/s | 26% | 38% | 45% | 48% |

- **Swings through the top of the ball are fast; going round it is slow.** For
  circles and kolams the base joint is held still and cannot help.
- **The kolam works as petals.** Six large ones in one slow sweep of the base.
  Four petals square to each other manage only about 1.4 m/s, because the
  base has to swing 90 degrees between them.
- **First choice: 80 cm stick, 1.5 m ribbon, arm hung.** Painting a sphere with
  servos at half strength, it is 20% apart; a 60 cm stick is 32%. A 100 cm
  stick gains little (18%). The ribbon stays about 40 cm off the ceiling,
  against 8 to 14 cm with a 60 cm stick.
- **It needs height:** the ribbon reaches about 2.1 m below the mounting, 2.3 m
  with weak servos. With a 1 m ribbon it is about 1.7 m.
- **On a table** the ribbon limits things: with an 80 cm stick, 1 m clears the
  table in all five patterns, and 1.5 m does not in three of them.
- **About 0.6 to 0.8 m of ribbon holds the shape** (within 15 cm of the path),
  however long the ribbon. The rest trails.
- **The least certain part is the stick.** The model's does not bend. By the
  beam estimate in `ribbon-speed-notes.md`, a 4 mm fibreglass rod wobbles at
  about 4 times a second at 80 cm, against 7 at 60; carbon about 8.
- Changing the model's numerical settings moved the ribbon 2 to 3 mm.

## Long runs

`ribbon/longrun.py` makes one run that never stops: the figure-eight swells
and shrinks while the base winds it round the ball and back. It ends where it
began, so it can repeat. Three minutes is 171 figure-eights. On paper, with an
80 cm stick and 1.5 m ribbon, it is 11% apart in every minute and the hottest
servo averages 53% of its rated load (10 kg cm, Waveshare's figure).

The model has no twist, knots, wear or temperature. Those are what long runs
on the rig are for.

| Step | Length | Speed | Go on when |
| --- | --- | --- | --- |
| 1 | 3 minutes, no ribbon | half | No joint lags; temperatures read and logged |
| 2 | 3 minutes | half, then full | Ribbon not wound on the stick or arm |
| 3 | 10 minutes | full | Temperatures level off |
| 4 | 30 minutes | full | The same, and the stick is still tight |
| 5 | Hours | the best found | Someone in the building; keep-out area closed |

Heat is the main check, but the run should also stop itself for a joint that
lags or draws more torque than usual (ribbon wound round something), or a lost
connection. Before and after each run, check the stick, its clamps and the
mounting screws: a loose 80 cm stick at 4 m/s can hurt someone. An arm that
hangs also drops when power is cut, so leave room below it. None of this
checking is written yet.

The last four in the pattern table wait until the ribbon model predicts real runs. The ideas for
music, conducting and video are written up in the unmerged branch
`ribbon-later-music`.

**Scoring the drifting figure-eight.** Run it with and without drift at the
same speed. Compare how far the visible shape sinks over ten loops, and which
one Jesse rates higher. The drift has to stay inside the arm's reach, so note
how many loops it lasts.

## What to measure

| Measure | Fails when |
| --- | --- |
| Arm keeps up | Stick tip under 80% of the asked-for speed, or a joint over 10 degrees behind (guess) |
| Clear of surfaces | Any ribbon within 2 cm of the table or floor, or touching the arm |
| Tangle | Visible ribbon length drops by over 30% (guess) |
| Shape, families 1 and 2 | Over 20% of the ribbon's length from the tip's path (Tokyo's largest errors were 11 to 19%) |
| Whip gain: ribbon end's top speed over stick tip's | No mark; record it. The model says about 1 to 2 |
| Cast layout: how far ahead the end gets, share of length | No mark; record it. 100% is laid out straight |
| Repeats | Ribbon's end lands over 10 cm apart between runs (guess) |
| Accent timing, music only: gap between beat and ribbon's accent | No mark; record it in milliseconds |
| Rating by eye, 1 to 5 | Never fails a run |

Film whips and casts at 240 frames a second. An end moving at 10 m/s travels
17 cm between frames at 60, and 4 cm at 240.

## Stop rules

- Stop the run if a joint is more than 15 degrees behind (guess).
- Stop if any servo passes 55 C or rises 15 C in a run (guess; check the
  servo's own cut-off first).
- Rest at least 20 seconds between runs.
- Keep the gripper joint within 42 degrees each way.
- Keep-out circle of 2.7 m with an 80 cm stick and a 1.5 m ribbon: arm 0.44 +
  stick 0.80 + ribbon 1.50.
- Safety glasses, and a power switch within reach.
- No carbon stick for whips: it breaks into splinters.

## Moves to aim for, likeliest first

This order is a judgment.

1. A 150 cm figure-eight over the dome.
2. Circles of 20 to 40 cm and a spiral, arm hung.
3. Circle, spiral and figure-eight in one run.
4. A whip that touches a target, corrected from video over about ten tries.
5. A fly cast with a 60 cm stick that lays half the ribbon out ahead.
6. A calligraphy stroke: slow, then fast, then slow.
7. A 60 cm stick figure-eight at over 4 m/s, arm hung.
8. A one-line knot or kolam with a real crossing in the air.
9. A cast timed to a bendy stick. Needs about a metre of thin fibreglass.
10. A cast that becomes a figure-eight without the ribbon falling.

**Out of reach:** a supersonic crack. The model's ribbon end reaches about 3.5
to 10 m/s, and sound travels at about 340.

## How far to trust the model here

- **Ribbon end speed: roughly.** Changing only the numerical settings usually
  moves it by less than 20%; the worst case rose 44%.
- **Cast layout: no.** One cast gave 34% to 57% depending only on those
  settings.
- **Left out:** the air the ribbon carries with it, twist, the ribbon hitting
  things, the stick's bend, and the servos' own motors and gears.
- **The 30 cm stick on a table starts with a 0.5 m ribbon touching the
  table** in the cast. Raise the base, shorten the ribbon, or hang the arm.

## Two readers: Claude and Gemini

Use both, on separate jobs, and let the rig decide between them.

- Claude writes and runs the models and does the arithmetic.
- Gemini reviews the result, and looks at photos and video stills.
- For a question that matters, each answers without seeing the other's answer.
  Write both predictions down before the run.
- Agreement is not proof: both read the same notes. Where they differ is
  where a test is most useful.
- Jesse's rating by eye outranks both.

First comparison: 20 stills from the hand test, rated by Jesse first. Each
then says whether the ribbon is aloft, tangled or touching, and gives a rating
from 1 to 5. Count how often each matches Jesse.

## What can be done before there is an arm

1. Weigh the ribbons.
2. Cast and whip by hand with the wand, filmed at 240 frames a second with a
   red marker on the tip. This gives the first real whip gain and layout.
3. Look at the wild patterns and the long run on the local page and rate them
   by eye.
