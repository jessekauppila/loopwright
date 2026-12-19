# Ribbon: the research, and a test for each piece

Written by `ribbon/studies.py`; run it again to refresh the numbers. To watch the recordings: `python ribbon/studies.py --show`.

**Everything here is on paper.** The arm is the public SO-101 model with the maker's servo figures, the stick holder is the second one as drawn (not printed), the stick does not bend, and the ribbon is a physics guess that has not been compared with a real ribbon. Each test takes one finding from the research and asks the same thing of our set-up. The 30 cm stick is the wand Jesse measured; longer sticks are not bought, and the holder as drawn takes a 4 mm wand. The ribbon's length is not chosen. A hung arm is the same arm bolted upside down to a frame overhead, which has not been built. A result says what to expect and what to check on the rig.

How each research figure was come by (measured by them, stated, or derived here) is in [ribbon-test-plan.md](ribbon-test-plan.md) and [ribbon-speed-notes.md](ribbon-speed-notes.md).

## Every test and set-up at a glance

| Test | Set-up | Result |
| --- | --- | --- |
| [Path memory](#tokyo) | 30 cm stick, on a table | 13% apart at 2.83 m/s, the fastest |
| [Path memory](#tokyo) | 60 cm stick, on a table | 8% apart at 3.79 m/s, the fastest |
| [Path memory](#tokyo) | 30 cm stick, hung upside down | 15% apart at 2.93 m/s, the fastest |
| [Path memory](#tokyo) | 60 cm stick, hung upside down | 12% apart at 4.74 m/s, the fastest |
| [Whip at a target](#whip) | 30 cm stick, on a table | best of 35 actions passes 4.6 cm from the target |
| [Whip at a target](#whip) | 50 cm stick, on a table | best of 37 actions passes 1.2 cm from the target |
| [Whip at a target](#whip) | 30 cm stick, hung upside down | best of 39 actions passes 6.5 cm from the target |
| [Whip at a target](#whip) | 50 cm stick, hung upside down | best of 39 actions passes 2.0 cm from the target |
| [Instant or average](#knot) | 30 cm stick, on a table | both scores pick the same action |
| [Instant or average](#knot) | 50 cm stick, on a table | the scores disagree: best average misses by 9 cm |
| [Instant or average](#knot) | 30 cm stick, hung upside down | both scores pick the same action |
| [Instant or average](#knot) | 50 cm stick, hung upside down | the scores disagree: best average misses by 3 cm |
| [Identify the ribbon](#casting) | 30 cm stick, on a table | gap falls from 14 to 5 mm in 6 tries |
| [Chained moves](#denso) | 30 cm stick, on a table | 13.7 s, inside joint travel; nothing within 3 cm |
| [Chained moves](#denso) | 60 cm stick, on a table | 16.4 s, inside joint travel; nothing within 3 cm |
| [Chained moves](#denso) | 30 cm stick, hung upside down | 13.6 s, inside joint travel; nothing within 3 cm |
| [Chained moves](#denso) | 60 cm stick, hung upside down | 16.4 s, inside joint travel; nothing within 3 cm |
| [Fly cast](#flycast) | 30 cm stick, on a table | pause 0.1 s: 88% laid out ahead; end 1.8x tip speed |
| [Fly cast](#flycast) | 60 cm stick, on a table | pause 0 s: 76% laid out ahead; end 1.3x tip speed |
| [Fly cast](#flycast) | 100 cm stick, on a table | pause 0.3 s: 55% laid out ahead; end 1.2x tip speed |
| [Fly cast](#flycast) | 30 cm stick, hung upside down | pause 0.5 s: 52% laid out ahead; end 1.2x tip speed |
| [Fly cast](#flycast) | 60 cm stick, hung upside down | pause 1 s: 69% laid out ahead; end 1.4x tip speed |
| [Fly cast](#flycast) | 100 cm stick, hung upside down | pause 0.9 s: 31% laid out ahead; end 1.3x tip speed |
| [Stick length and bend](#rod) | 30 cm stick, on a table | bend starts to matter at about 60 cm; a whole fly rod is too much to cast |

<a id="tokyo"></a>

## A fast ribbon follows the tip's path

**Research:** University of Tokyo, ribbon (2016) and rope (2013). A ribbon moved fast at a steady speed follows the line the tip drew, and a trailing chain predicts it. Shapes held for about 0.4 s before gravity took over. Their shapes were drawn at about 1.5 to 3.7 m/s (derived here from ribbon length and stated times). [Ribbon paper](https://www.jstage.jst.go.jp/article/mej/3/6/3_15-00510/_pdf/-char/en), [Rope paper](https://www.jstage.jst.go.jp/article/jrsj/31/6/31_31_628/_pdf), [Project page](http://www.k2.t.u-tokyo.ac.jp/fusion/RibbonManipulation/index-e.html), [Review chapter](https://www.intechopen.com/chapters/66343).

**Our test:** Our arm draws its 150 cm figure-eight at three speeds. The ribbon as physics.py guesses it (gravity and air, yellow) is compared with the pure memory of the tip's path (blue). The score is how far apart they are, as a share of the ribbon's length. The longer stick is 60 cm, the length of a gymnast's and of Denso's.

### Path memory: 30 cm stick, on a table

**Reading:** Going faster brings the physics ribbon closer to the tip's path (52% of its length apart at 0.75 m/s, 13% at 2.83). Tokyo's own largest errors were 11 to 19% of their ribbon's length. Both ribbons here are models, so this says what speed to try first on the rig, not that the real ribbon will follow.

| | |
| --- | --- |
| at 0.75 m/s | the two ribbons differ by 52% of the ribbon's length on average, 79% at worst |
| at 1.5 m/s | the two ribbons differ by 37% of the ribbon's length on average, 55% at worst |
| at 2.83 m/s | the two ribbons differ by 13% of the ribbon's length on average, 16% at worst |
| fastest our arm draws this figure | 3.0 m/s (estimate); Tokyo drew theirs at about 1.5 |

Recording: `runs/study-tokyo-stick30cm-table.rrd`.

### Path memory: 60 cm stick, on a table

**Reading:** Going faster brings the physics ribbon closer to the tip's path (52% of its length apart at 0.75 m/s, 8% at 3.79). Tokyo's own largest errors were 11 to 19% of their ribbon's length. Both ribbons here are models, so this says what speed to try first on the rig, not that the real ribbon will follow.

| | |
| --- | --- |
| at 0.75 m/s | the two ribbons differ by 52% of the ribbon's length on average, 68% at worst |
| at 1.5 m/s | the two ribbons differ by 35% of the ribbon's length on average, 43% at worst |
| at 3.79 m/s | the two ribbons differ by 8% of the ribbon's length on average, 14% at worst |
| fastest our arm draws this figure | 4.0 m/s (estimate); Tokyo drew theirs at about 1.5 |

Recording: `runs/study-tokyo-stick60cm-table.rrd`.

### Path memory: 30 cm stick, hung upside down

**Reading:** Going faster brings the physics ribbon closer to the tip's path (52% of its length apart at 0.75 m/s, 15% at 2.93). Tokyo's own largest errors were 11 to 19% of their ribbon's length. Both ribbons here are models, so this says what speed to try first on the rig, not that the real ribbon will follow.

| | |
| --- | --- |
| at 0.75 m/s | the two ribbons differ by 52% of the ribbon's length on average, 74% at worst |
| at 1.5 m/s | the two ribbons differ by 38% of the ribbon's length on average, 61% at worst |
| at 2.93 m/s | the two ribbons differ by 15% of the ribbon's length on average, 18% at worst |
| fastest our arm draws this figure | 3.1 m/s (estimate); Tokyo drew theirs at about 1.5 |

Recording: `runs/study-tokyo-stick30cm-hung.rrd`.

### Path memory: 60 cm stick, hung upside down

**Reading:** Going faster brings the physics ribbon closer to the tip's path (52% of its length apart at 0.75 m/s, 12% at 4.74). Tokyo's own largest errors were 11 to 19% of their ribbon's length. Both ribbons here are models, so this says what speed to try first on the rig, not that the real ribbon will follow.

| | |
| --- | --- |
| at 0.75 m/s | the two ribbons differ by 52% of the ribbon's length on average, 67% at worst |
| at 1.5 m/s | the two ribbons differ by 35% of the ribbon's length on average, 51% at worst |
| at 4.74 m/s | the two ribbons differ by 12% of the ribbon's length on average, 16% at worst |
| fastest our arm draws this figure | 5.0 m/s (estimate); Tokyo drew theirs at about 1.5 |

Recording: `runs/study-tokyo-stick60cm-hung.rrd`.

<a id="whip"></a>

## Three numbers aim a whip; the same action does not repeat

**Research:** Columbia, Iterative Residual Policy (2022). An action of three numbers, one camera watching a flat plane, and an arm with a 50 cm stick were enough to hit targets with a rope's tip. A move tuned in simulation missed by 21.6 cm where correcting from results reached 1.3 cm. Small changes at the start changed the result. [Paper](https://ar5iv.labs.arxiv.org/html/2203.00663), [Project page](https://irp.cs.columbia.edu/).

**Our test:** A single forward swing set by three numbers (how far, how fast, how much wrist). A grid of 48 is tried against a target, keeping those the servos allow and that keep the ribbon off the table. On a table the ribbon is 0.5 m, so that it hangs clear before the swing; hung upside down it is the full metre. The best is then repeated with the ribbon leaning a few degrees at the start. The longer stick is 50 cm, Columbia's.

### Whip at a target: 30 cm stick, on a table

**Reading:** Three numbers are enough to aim the ribbon's end: the best of 35 actions passes 4.6 cm from the target, the middle one 31 cm. A ribbon leaning a few degrees at the start moves the result by up to 2.5 cm, so the start matters even on paper. Columbia's lesson is that an action tuned on paper will miss on the real ribbon and has to be corrected from camera results.

| | |
| --- | --- |
| target | 70 cm out from the base, 25 cm above the table |
| actions tried | 48, of which 35 are within the servos' travel, speed and torque and keep the ribbon off the table (on paper) |
| best action | swing 20 degrees each way in 0.5 s, wrist 1.5 times the elbow |
| its closest approach | 4.6 cm from the target |
| the middle action of the grid | 31 cm |
| same action, ribbon leaning 3 or 6 degrees at the start | 4.5 to 7.1 cm |

Recording: `runs/study-whip-stick30cm-table.rrd`.

### Whip at a target: 50 cm stick, on a table

**Reading:** Three numbers are enough to aim the ribbon's end: the best of 37 actions passes 1.2 cm from the target, the middle one 16 cm. A ribbon leaning a few degrees at the start moves the result by up to 2.1 cm, so the start matters even on paper. Columbia's lesson is that an action tuned on paper will miss on the real ribbon and has to be corrected from camera results.

| | |
| --- | --- |
| target | 70 cm out from the base, 25 cm above the table |
| actions tried | 48, of which 37 are within the servos' travel, speed and torque and keep the ribbon off the table (on paper) |
| best action | swing 20 degrees each way in 0.9 s, wrist 1.5 times the elbow |
| its closest approach | 1.2 cm from the target |
| the middle action of the grid | 16 cm |
| same action, ribbon leaning 3 or 6 degrees at the start | 0.7 to 3.3 cm |

Recording: `runs/study-whip-stick50cm-table.rrd`.

### Whip at a target: 30 cm stick, hung upside down

**Reading:** Three numbers are enough to aim the ribbon's end: the best of 39 actions passes 6.5 cm from the target, the middle one 55 cm. A ribbon leaning a few degrees at the start moves the result by up to 1.0 cm, so the start matters even on paper. Columbia's lesson is that an action tuned on paper will miss on the real ribbon and has to be corrected from camera results.

| | |
| --- | --- |
| target | 70 cm out from the base, 120 cm below the ceiling |
| actions tried | 48, of which 39 are within the servos' travel, speed and torque and keep the ribbon off the ceiling (on paper) |
| best action | swing 30 degrees each way in 0.7 s, wrist 1.5 times the elbow |
| its closest approach | 6.5 cm from the target |
| the middle action of the grid | 55 cm |
| same action, ribbon leaning 3 or 6 degrees at the start | 5.9 to 7.5 cm |

Recording: `runs/study-whip-stick30cm-hung.rrd`.

### Whip at a target: 50 cm stick, hung upside down

**Reading:** Three numbers are enough to aim the ribbon's end: the best of 39 actions passes 2.0 cm from the target, the middle one 65 cm. A ribbon leaning a few degrees at the start moves the result by up to 1.4 cm, so the start matters even on paper. Columbia's lesson is that an action tuned on paper will miss on the real ribbon and has to be corrected from camera results.

| | |
| --- | --- |
| target | 70 cm out from the base, 120 cm below the ceiling |
| actions tried | 48, of which 39 are within the servos' travel, speed and torque and keep the ribbon off the ceiling (on paper) |
| best action | swing 30 degrees each way in 0.5 s, wrist 0.75 times the elbow |
| its closest approach | 2.0 cm from the target |
| the middle action of the grid | 65 cm |
| same action, ribbon leaning 3 or 6 degrees at the start | 2.4 to 3.4 cm |

Recording: `runs/study-whip-stick50cm-hung.rrd`.

<a id="knot"></a>

## Score the instant that matters, not the average

**Research:** Carnegie Mellon, flying knot (2026). A dynamic rope move was learned on hardware within 10 tries from one human demonstration. Weighting every moment equally failed; scoring only the key instant worked. [Paper](https://arxiv.org/pdf/2602.21302).

**Our test:** The same grid of swings as the whip test, scored two ways: the closest the ribbon's end comes to the target at any instant, and its average distance over the whole run. Do the two scores choose the same action?

### Instant or average: 30 cm stick, on a table

**Reading:** Here both scores pick the same best action, and their five best share 2. So on paper the choice of score changes the ranking below the winner, not the winner. Carnegie Mellon's finding came from a harder move, a thrown knot. An average rewards a ribbon that loiters near the target; the instant rewards one that gets there. Keep both in every run's record, so that the rig can show which one agrees with Jesse's own judgment of a shape.

| | |
| --- | --- |
| best by its closest instant | swing 20 degrees each way in 0.5 s, wrist 1.5 times the elbow: closest 4.6 cm, average 61 cm |
| best by its average | swing 20 degrees each way in 0.5 s, wrist 1.5 times the elbow: closest 4.6 cm, average 61 cm |
| the two scores' five best actions | 2 in common |

Recording: `runs/study-knot-stick30cm-table.rrd`.

### Instant or average: 50 cm stick, on a table

**Reading:** The two scores pick different actions. The one with the best average comes no closer than 9.2 cm, where the best instant is 1.2 cm; their five best share 2. An average rewards a ribbon that loiters near the target; the instant rewards one that gets there. Keep both in every run's record, so that the rig can show which one agrees with Jesse's own judgment of a shape.

| | |
| --- | --- |
| best by its closest instant | swing 20 degrees each way in 0.9 s, wrist 1.5 times the elbow: closest 1.2 cm, average 64 cm |
| best by its average | swing 15 degrees each way in 0.35 s, wrist 1.5 times the elbow: closest 9.2 cm, average 60 cm |
| the two scores' five best actions | 2 in common |

Recording: `runs/study-knot-stick50cm-table.rrd`.

### Instant or average: 30 cm stick, hung upside down

**Reading:** Here both scores pick the same best action, and their five best share 5. So on paper the choice of score changes the ranking below the winner, not the winner. Carnegie Mellon's finding came from a harder move, a thrown knot. An average rewards a ribbon that loiters near the target; the instant rewards one that gets there. Keep both in every run's record, so that the rig can show which one agrees with Jesse's own judgment of a shape.

| | |
| --- | --- |
| best by its closest instant | swing 30 degrees each way in 0.7 s, wrist 1.5 times the elbow: closest 6.5 cm, average 67 cm |
| best by its average | swing 30 degrees each way in 0.7 s, wrist 1.5 times the elbow: closest 6.5 cm, average 67 cm |
| the two scores' five best actions | 5 in common |

Recording: `runs/study-knot-stick30cm-hung.rrd`.

### Instant or average: 50 cm stick, hung upside down

**Reading:** The two scores pick different actions. The one with the best average comes no closer than 3.4 cm, where the best instant is 2.0 cm; their five best share 3. An average rewards a ribbon that loiters near the target; the instant rewards one that gets there. Keep both in every run's record, so that the rig can show which one agrees with Jesse's own judgment of a shape.

| | |
| --- | --- |
| best by its closest instant | swing 30 degrees each way in 0.5 s, wrist 0.75 times the elbow: closest 2.0 cm, average 78 cm |
| best by its average | swing 30 degrees each way in 0.9 s, wrist 1.5 times the elbow: closest 3.4 cm, average 77 cm |
| the two scores' five best actions | 3 in common |

Recording: `runs/study-knot-stick50cm-hung.rrd`.

<a id="casting"></a>

## A cheap model and a few tries identify the ribbon

**Research:** Casting an unknown string (2024). Comparing camera footage with a simple string model estimated the string, and targets were reached in one to five tries. [Paper](https://arxiv.org/pdf/2401.17082).

**Our test:** A made-up ribbon, lighter and slipperier than the model's default, stands in for footage (green). The model's one weight number is adjusted over six tries to match it. The score is the gap between model and footage. One set-up only: the method does not depend on the stick.

### Identify the ribbon: 30 cm stick, on a table

**Reading:** Starting from the model's default the two ribbons are 14 mm apart; after 6 tries they are 5 mm apart at 62 g a square metre. The answer is not the true weight (45) because the drag is wrong too and weight makes up for it, which is what fitting one number to real footage will also do. This is a rehearsal of the method on a made-up ribbon. The real test is compare.py on a filmed clip.

| | |
| --- | --- |
| try 1 | weight 80 g a square metre: 14 mm apart on average |
| try 2 | weight 89 g a square metre: 20 mm apart on average |
| try 3 | weight 131 g a square metre: 41 mm apart on average |
| try 4 | weight 62 g a square metre: 5 mm apart on average |
| try 5 | weight 46 g a square metre: 19 mm apart on average |
| try 6 | weight 73 g a square metre: 9 mm apart on average |
| the made-up ribbon | 45 g a square metre, and less air drag than the model assumes (1.1 against 1.5) |

Recording: `runs/study-casting-stick30cm-table.rrd`.

<a id="denso"></a>

## Named moves chained into one performance

**Research:** FIG. Rhythmic Gymnastics, Denso arm (2015). Gymnastics ribbon moves were sorted into named routines and five were chained into one performance on an industrial arm, with a 600 mm stick and a 4 m ribbon. The speeds used were not found. [Project write-up](https://www.creativeapplications.net/project/rhythmic-gymnastics-denso-robotic-arm-and-the-sensibility-of-human-movement/), [Denso VS-050-S2](https://www.densorobotics.com/?p=7634).

**Our test:** A circle over the top, a spiral and the figure-eight in one run, with an eased move between each, checked against joint travel and collisions. The longer stick is Denso's 60 cm.

### Chained moves: 30 cm stick, on a table

**Reading:** Three named moves chain into one 13.7 s run inside the joints' travel (jaw -26 to 26 degrees of the 42 each way the holder allows); collision check: nothing within 3 cm. The circle and spiral exist only because the gripper servo swings the stick. The moves between figures are plain joint moves: what the ribbon does in them is not planned, and Denso's piece suggests that is where the work is.

| | |
| --- | --- |
| seconds | 13.7 |
| within_joint_limits | True |
| jaw_range_deg | -26 to 26 |
| collision_check | nothing within 3 cm |
| part_1 | circle, 20 cm: shown at 1.39 m/s; torque allows 1.5 |
| part_2 | spiral out to 30 cm and back: shown at 1.36 m/s; torque allows 1.5 |
| part_3 | figure-eight, 150 cm, jaw sharing the base's turn: shown at 2.5 m/s; torque allows 3.0 |

Recording: `runs/study-denso-stick30cm-table.rrd`.

### Chained moves: 60 cm stick, on a table

**Reading:** Three named moves chain into one 16.4 s run inside the joints' travel (jaw -27 to 27 degrees of the 42 each way the holder allows); collision check: nothing within 3 cm. The circle and spiral exist only because the gripper servo swings the stick. The moves between figures are plain joint moves: what the ribbon does in them is not planned, and Denso's piece suggests that is where the work is.

| | |
| --- | --- |
| seconds | 16.4 |
| within_joint_limits | True |
| jaw_range_deg | -27 to 27 |
| collision_check | nothing within 3 cm |
| part_1 | circle, 40 cm: shown at 1.5 m/s; torque allows 2.7 |
| part_2 | spiral out to 60 cm and back: shown at 1.5 m/s; torque allows 2.1 |
| part_3 | figure-eight, 150 cm, jaw sharing the base's turn: shown at 2.5 m/s; torque allows 4.0 |

Recording: `runs/study-denso-stick60cm-table.rrd`.

### Chained moves: 30 cm stick, hung upside down

**Reading:** Three named moves chain into one 13.6 s run inside the joints' travel (jaw -26 to 26 degrees of the 42 each way the holder allows); collision check: nothing within 3 cm. The circle and spiral exist only because the gripper servo swings the stick. The moves between figures are plain joint moves: what the ribbon does in them is not planned, and Denso's piece suggests that is where the work is.

| | |
| --- | --- |
| seconds | 13.6 |
| within_joint_limits | True |
| jaw_range_deg | -26 to 26 |
| collision_check | nothing within 3 cm |
| part_1 | circle, 20 cm: shown at 1.39 m/s; torque allows 1.5 |
| part_2 | spiral out to 30 cm and back: shown at 1.39 m/s; torque allows 1.5 |
| part_3 | figure-eight, 150 cm, jaw sharing the base's turn: shown at 2.5 m/s; torque allows 3.1 |

Recording: `runs/study-denso-stick30cm-hung.rrd`.

### Chained moves: 60 cm stick, hung upside down

**Reading:** Three named moves chain into one 16.4 s run inside the joints' travel (jaw -27 to 27 degrees of the 42 each way the holder allows); collision check: nothing within 3 cm. The circle and spiral exist only because the gripper servo swings the stick. The moves between figures are plain joint moves: what the ribbon does in them is not planned, and Denso's piece suggests that is where the work is.

| | |
| --- | --- |
| seconds | 16.4 |
| within_joint_limits | True |
| jaw_range_deg | -27 to 27 |
| collision_check | nothing within 3 cm |
| part_1 | circle, 40 cm: shown at 1.5 m/s; torque allows 3.0 |
| part_2 | spiral out to 60 cm and back: shown at 1.5 m/s; torque allows 2.4 |
| part_3 | figure-eight, 150 cm, jaw sharing the base's turn: shown at 2.5 m/s; torque allows 5.0 |

Recording: `runs/study-denso-stick60cm-hung.rrd`.

<a id="flycast"></a>

## A fly cast: back, pause, forward

**Research:** Fly casting: Spolek (1986); Anderson, Carnegie Mellon (2006); Løvoll and Borger. A cast is a back stroke, a pause while the line straightens behind, and a forward stroke of about 0.45 s ending in a stop. As the loop rolls out the moving part of the line gets shorter and its end speeds up: about ten times with no air, much less with it (Spolek's model, from its summary). Expert casters turn the rod at 230 to 410 degrees a second (measured with a gyro). [Spolek, the flyline](https://pdxscholar.library.pdx.edu/mengin_fac/44), [Casting gyro measurements and a casting robot](https://publications.ri.cmu.edu/storage/publications/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf), [The Rod & The Cast](https://www.sexyloops.com/articles/rodcast.shtml).

**Our test:** The stick swings back, stops for a pause, and swings forward, with the shortest stroke the servos allow. The pause is tried from 0 to 1 s. The score is how far ahead of the stick's tip the ribbon's end gets once the forward stroke has stopped, as a share of the ribbon's length: 0% is hanging, 100% is laid out straight ahead. The ribbon is 0.5 m on a table and a metre hung. Sticks of 30 cm, 60 cm and 1 m, none of which bends in the model.

### Fly cast: 30 cm stick, on a table

**Reading:** The pause matters: the best (0.1 s) lays the ribbon 88% of its length ahead of the tip, the worst (0.8 s) 56%. The ribbon's end moves 1.8 times as fast as the stick's tip, the speeding-up Spolek describes, with air drag counted. Pauses a tenth of a second apart differ by up to 28 points, so the best pause is a place to start on the rig, not a tuned value. A ribbon is far lighter for its area than a fly line, so air stops it sooner; and the stick here does not bend, so it stores nothing. The ribbon is not kept from passing through the arm.

| | |
| --- | --- |
| stroke | 20 degrees each way in 0.35 s, the shortest the servos allow (on paper); the stick's tip reaches 3.5 m/s |
| best pause | 0.1 s: the ribbon's end gets 88% of the ribbon's length ahead of the stick's tip |
| worst pause | 0.8 s: 56% ahead |
| every pause tried | 0 s 60%, 0.1 s 88%, 0.2 s 79%, 0.3 s 82%, 0.4 s 73%, 0.5 s 72%, 0.6 s 68%, 0.7 s 62%, 0.8 s 56%, 0.9 s 57%, 1 s 57% |
| where the ribbon's end is as the best forward stroke starts | 35% of its length ahead of the tip |
| ribbon end's top speed | 6.3 m/s, 1.8 times the stick tip's |
| wider swings | 30 degrees each way puts the ribbon on the table at every pause |

Recording: `runs/study-flycast-stick30cm-table.rrd`.

### Fly cast: 60 cm stick, on a table

**Reading:** The pause matters: the best (0 s) lays the ribbon 76% of its length ahead of the tip, the worst (0.1 s) 34%. The ribbon's end moves 1.3 times as fast as the stick's tip, the speeding-up Spolek describes, with air drag counted. Pauses a tenth of a second apart differ by up to 42 points, so the best pause is a place to start on the rig, not a tuned value. A ribbon is far lighter for its area than a fly line, so air stops it sooner; and the stick here does not bend, so it stores nothing. The ribbon is not kept from passing through the arm.

| | |
| --- | --- |
| stroke | 30 degrees each way in 0.5 s, the shortest the servos allow (on paper); the stick's tip reaches 6.0 m/s |
| best pause | 0 s: the ribbon's end gets 76% of the ribbon's length ahead of the stick's tip |
| worst pause | 0.1 s: 34% ahead |
| every pause tried | 0 s 76%, 0.1 s 34%, 0.2 s 34%, 0.3 s 40%, 0.4 s 38%, 0.5 s 42%, 0.6 s 47%, 0.7 s 49%, 0.8 s 55%, 0.9 s 58%, 1 s 56% |
| where the ribbon's end is as the best forward stroke starts | 0% of its length behind the tip |
| ribbon end's top speed | 7.5 m/s, 1.3 times the stick tip's |

Recording: `runs/study-flycast-stick60cm-table.rrd`.

### Fly cast: 100 cm stick, on a table

**Reading:** The pause matters: the best (0.3 s) lays the ribbon 55% of its length ahead of the tip, the worst (0.4 s) 26%. A full cast would be near 100%: this one is far from laying the ribbon out. The ribbon's end is no faster than the stick's tip (8.8 against 7.6 m/s): no whip-like speeding-up at this tip speed. Pauses a tenth of a second apart differ by up to 30 points, so the best pause is a place to start on the rig, not a tuned value. A ribbon is far lighter for its area than a fly line, so air stops it sooner; and the stick here does not bend, so it stores nothing. The ribbon is not kept from passing through the arm.

| | |
| --- | --- |
| stroke | 30 degrees each way in 0.6 s, the shortest the servos allow (on paper); the stick's tip reaches 7.6 m/s |
| best pause | 0.3 s: the ribbon's end gets 55% of the ribbon's length ahead of the stick's tip |
| worst pause | 0.4 s: 26% ahead |
| every pause tried | 0 s 49%, 0.1 s 53%, 0.2 s 36%, 0.3 s 55%, 0.4 s 26%, 0.5 s 32%, 0.6 s 36%, 0.7 s 32%, 0.8 s 39%, 0.9 s 33%, 1 s 52% |
| where the ribbon's end is as the best forward stroke starts | 41% of its length behind the tip |
| ribbon end's top speed | 8.8 m/s, 1.2 times the stick tip's |

Recording: `runs/study-flycast-stick100cm-table.rrd`.

### Fly cast: 30 cm stick, hung upside down

**Reading:** The pause matters: the best (0.5 s) lays the ribbon 52% of its length ahead of the tip, the worst (0 s) 14%. A full cast would be near 100%: this one is far from laying the ribbon out. The ribbon's end moves 1.2 times as fast as the stick's tip, the speeding-up Spolek describes, with air drag counted. A ribbon is far lighter for its area than a fly line, so air stops it sooner; and the stick here does not bend, so it stores nothing. The ribbon is not kept from passing through the arm.

| | |
| --- | --- |
| stroke | 30 degrees each way in 0.5 s, the shortest the servos allow (on paper); the stick's tip reaches 3.6 m/s |
| best pause | 0.5 s: the ribbon's end gets 52% of the ribbon's length ahead of the stick's tip |
| worst pause | 0 s: 14% ahead |
| every pause tried | 0 s 14%, 0.1 s 27%, 0.2 s 40%, 0.3 s 49%, 0.4 s 52%, 0.5 s 52%, 0.6 s 51%, 0.7 s 47%, 0.8 s 46%, 0.9 s 44%, 1 s 44% |
| where the ribbon's end is as the best forward stroke starts | 28% of its length behind the tip |
| ribbon end's top speed | 4.4 m/s, 1.2 times the stick tip's |

Recording: `runs/study-flycast-stick30cm-hung.rrd`.

### Fly cast: 60 cm stick, hung upside down

**Reading:** The pause matters: the best (1 s) lays the ribbon 69% of its length ahead of the tip, the worst (0.1 s) 44%. The ribbon's end moves 1.4 times as fast as the stick's tip, the speeding-up Spolek describes, with air drag counted. A ribbon is far lighter for its area than a fly line, so air stops it sooner; and the stick here does not bend, so it stores nothing. The ribbon is not kept from passing through the arm.

| | |
| --- | --- |
| stroke | 30 degrees each way in 0.5 s, the shortest the servos allow (on paper); the stick's tip reaches 6.0 m/s |
| best pause | 1 s: the ribbon's end gets 69% of the ribbon's length ahead of the stick's tip |
| worst pause | 0.1 s: 44% ahead |
| every pause tried | 0 s 57%, 0.1 s 44%, 0.2 s 45%, 0.3 s 45%, 0.4 s 55%, 0.5 s 57%, 0.6 s 61%, 0.7 s 68%, 0.8 s 68%, 0.9 s 69%, 1 s 69% |
| where the ribbon's end is as the best forward stroke starts | 16% of its length behind the tip |
| ribbon end's top speed | 8.6 m/s, 1.4 times the stick tip's |

Recording: `runs/study-flycast-stick60cm-hung.rrd`.

### Fly cast: 100 cm stick, hung upside down

**Reading:** The pause matters: the best (0.9 s) lays the ribbon 31% of its length ahead of the tip, the worst (0 s) 15%. A full cast would be near 100%: this one is far from laying the ribbon out. The ribbon's end moves 1.3 times as fast as the stick's tip, the speeding-up Spolek describes, with air drag counted. A ribbon is far lighter for its area than a fly line, so air stops it sooner; and the stick here does not bend, so it stores nothing. The ribbon is not kept from passing through the arm.

| | |
| --- | --- |
| stroke | 30 degrees each way in 0.6 s, the shortest the servos allow (on paper); the stick's tip reaches 7.6 m/s |
| best pause | 0.9 s: the ribbon's end gets 31% of the ribbon's length ahead of the stick's tip |
| worst pause | 0 s: 15% ahead |
| every pause tried | 0 s 15%, 0.1 s 27%, 0.2 s 25%, 0.3 s 22%, 0.4 s 15%, 0.5 s 16%, 0.6 s 27%, 0.7 s 26%, 0.8 s 23%, 0.9 s 31%, 1 s 30% |
| where the ribbon's end is as the best forward stroke starts | 2% of its length behind the tip |
| ribbon end's top speed | 10.2 m/s, 1.3 times the stick tip's |

Recording: `runs/study-flycast-stick100cm-hung.rrd`.

<a id="rod"></a>

## What a bendy stick adds, and how long a stick the arm can carry

**Research:** Fly casting: Løvoll and Borger; Anderson (CMU); DLR sprung joint. A fly rod's spring gives about a fifth of the tip's speed and its leverage the rest, and only when the stroke is timed to the rod (wobble 2 to 6 times a second, stroke about 0.45 s). [The Rod & The Cast](https://www.sexyloops.com/articles/rodcast.shtml), [Casting gyro measurements](https://publications.ri.cmu.edu/storage/publications/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf), [DLR sprung joint](https://elib.dlr.de/55371/1/WolfHirzinger-ICRA-StiffnessDesign1131.pdf).

**Our test:** A beam estimate of how fast the measured wand (4 mm across, 300 mm long) wobbles on its own, for three materials it might be, against how often the figure-eight swings it. Then the same for longer sticks up to a whole fly rod: what it takes to hold each level, the fastest casting stroke the servos allow, and how the stick's wobble compares with that stroke.

### Stick length and bend: 30 cm stick, on a table

**Reading:** The 30 cm wand wobbles 10 to 31 times a second, far above the 1.8 swings a second of the figure-eight, so it is a stiff lever: it adds almost no speed and stays predictable. A fly rod is timed: its wobble is about 2 to 5 times its stroke's rate (2 to 6 a second against a 0.45 s stroke, a rate of 1.1 a second). As 4 mm fibreglass, sticks of 60 cm (5.2 times) and 100 cm (2.5 times) fall in that range, so from about 60 cm bend would start to matter and the model's stiff stick stops being a fair picture. The arm can hold a whole fly rod level but not cast it: see its row. The stick weights and the tip load are guesses; the wand's material is not known. No recording: there is nothing to watch.

| | |
| --- | --- |
| how often the figure-eight swings the 30 cm wand | 1.8 times a second at 3.0 m/s |
| if the 30 cm wand is wood | it wobbles at about 10 times a second, 6 times faster than it is swung |
| if the 30 cm wand is fibreglass | it wobbles at about 17 times a second, 10 times faster than it is swung |
| if the 30 cm wand is carbon fibre | it wobbles at about 31 times a second, 17 times faster than it is swung |
| a 30 cm stick (20 g) | holding it level takes 22% of the shoulder lift servo's torque; the fastest casting stroke the servos allow is 0.5 s; as 4 mm fibreglass it wobbles 17.3 times a second, 17.3 times that stroke's rate |
| a 60 cm stick (20 g) | holding it level takes 23% of the shoulder lift servo's torque; the fastest casting stroke the servos allow is 0.5 s; as 4 mm fibreglass it wobbles 5.2 times a second, 5.2 times that stroke's rate |
| a 100 cm stick (33 g) | holding it level takes 28% of the shoulder lift servo's torque; the fastest casting stroke the servos allow is 0.6 s; as 4 mm fibreglass it wobbles 2.1 times a second, 2.5 times that stroke's rate |
| a 150 cm stick (50 g) | holding it level takes 36% of the shoulder lift servo's torque; the fastest casting stroke the servos allow is 0.8 s; as 4 mm fibreglass it wobbles 1.0 times a second, 1.6 times that stroke's rate |
| a whole 9 ft fly rod (2.7 m, taken as 90 g) | holding it level takes 68% of the shoulder lift servo's torque; the fastest casting stroke the servos allow is 2 s; a real one wobbles 2 to 6 times a second (stated) |

No recording.

## Also referred to, with no test here

- **[Lightpainting with a robotic arm, Czech Technical University](https://cyber.felk.cvut.cz/teaching/dpext/detail.phtml?id=1880&l=).** A proposal for an arm swinging lit poi for long exposures. Not tested: an idea for how to photograph the result.
- **[Rhythmic gymnastics ribbon rules](https://en.wikipedia.org/wiki/Ribbon_(rhythmic_gymnastics)).** Ribbon 6 m, stick 50 to 60 cm, a swivel at the tip. No speed measurements were found.
- **[ST3215 servo figures, Waveshare](https://www.waveshare.com/st3215-servo.htm).** 45 turns a minute with no load and 30 kg cm at 12 V. Every speed and torque limit in these tests comes from these two numbers; neither has been measured here.
- **[SO-101 arm model and print files, TheRobotStudio](https://github.com/TheRobotStudio/SO-ARM100).** Joint places, travel and part shapes. The printed parts were checked against these shapes on a computer; the arm is not yet assembled.
- **[LeRobot SO-101 guide, Hugging Face](https://huggingface.co/docs/lerobot/so101).** Assembly, motor numbering and calibration. Calibration writes each joint's travel into its servo, which is what will hold the jaw to 42 degrees each way.
- **Madeline Gannon's work with industrial arms.** The source of the idea that a person's position could pick among shapes the search has found. Comes after the search; see docs/decisions.md.
