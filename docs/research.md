# Ribbon: the research, and a test for each piece

Written by `ribbon/studies.py`; run it again to refresh the numbers. To watch the recordings: `python ribbon/studies.py --show`.

**Everything here is on paper.** The arm is the public SO-101 model with the maker's servo figures, the stick holder is the second one as drawn (not printed), and the ribbon is a physics guess that has not been compared with a real ribbon. Each test takes one finding from the research and asks the same thing of our set-up: a 30 cm stick (measured) and a 1 m ribbon (length not chosen yet). A result says what to expect and what to check on the rig.

How each research figure was come by (measured by them, stated, or derived here) is in [ribbon-test-plan.md](ribbon-test-plan.md) and [ribbon-speed-notes.md](ribbon-speed-notes.md).

## A fast ribbon follows the tip's path

**Research:** University of Tokyo, ribbon (2016) and rope (2013). A ribbon moved fast at a steady speed follows the line the tip drew, and a trailing chain predicts it. Shapes held for about 0.4 s before gravity took over. Their shapes were drawn at about 1.5 to 3.7 m/s (derived here from ribbon length and stated times). [Ribbon paper](https://www.jstage.jst.go.jp/article/mej/3/6/3_15-00510/_pdf/-char/en), [Rope paper](https://www.jstage.jst.go.jp/article/jrsj/31/6/31_31_628/_pdf), [Project page](http://www.k2.t.u-tokyo.ac.jp/fusion/RibbonManipulation/index-e.html), [Review chapter](https://www.intechopen.com/chapters/66343).

**Our test:** Our arm draws its 150 cm figure-eight at three speeds. The ribbon as physics.py guesses it (gravity and air, yellow) is compared with the pure memory of the tip's path (blue). The score is how far apart they are, as a share of the ribbon's length.

**Reading:** Going faster brings the physics ribbon closer to the tip's path (52% of its length apart at 0.75 m/s, 13% at 2.83). Tokyo's own largest errors were 11 to 19% of their ribbon's length. Both ribbons here are models, so this says what speed to try first on the rig, not that the real ribbon will follow.

| | |
| --- | --- |
| at 0.75 m/s | the two ribbons differ by 52% of the ribbon's length on average, 79% at worst |
| at 1.5 m/s | the two ribbons differ by 37% of the ribbon's length on average, 55% at worst |
| at 2.83 m/s | the two ribbons differ by 13% of the ribbon's length on average, 16% at worst |
| fastest our arm draws this figure | 3.0 m/s (estimate); Tokyo drew theirs at about 1.5 |

Recording: `runs/study-tokyo.rrd` (made by `python ribbon/studies.py tokyo`).

## Three numbers aim a whip; the same action does not repeat

**Research:** Columbia, Iterative Residual Policy (2022). An action of three numbers, one camera watching a flat plane, and an arm with a 50 cm stick were enough to hit targets with a rope's tip. A move tuned in simulation missed by 21.6 cm where correcting from results reached 1.3 cm. Small changes at the start changed the result. [Paper](https://ar5iv.labs.arxiv.org/html/2203.00663), [Project page](https://irp.cs.columbia.edu/).

**Our test:** A single forward swing set by three numbers (how far, how fast, how much wrist). A grid of 48 is tried against a target, keeping those the servos allow and that keep the ribbon off the table. The ribbon here is 0.5 m, so that it hangs clear before the swing. The best is then repeated with the ribbon leaning a few degrees at the start.

**Reading:** Three numbers are enough to aim the ribbon's end: the best of 37 actions passes 4.3 cm from the target, the middle one 31 cm. A ribbon leaning a few degrees at the start moves the result by only 0.2 cm, so the model does not show the sensitivity Columbia measured on a real rope. That is a limit of the model (no air currents, no twist), not a reason to skip repeats. Columbia's lesson is that an action tuned on paper will miss on the real ribbon and has to be corrected from camera results.

| | |
| --- | --- |
| actions tried | 48, of which 37 are within the servos' travel, speed and torque and keep the ribbon off the table (on paper) |
| best action | swing 25 degrees each way in 0.35 s, wrist 0.75 times the elbow |
| its closest approach | 4.3 cm from the target |
| the middle action of the grid | 31 cm |
| same action, ribbon leaning 3 or 6 degrees at the start | 4.4 to 4.5 cm |

Recording: `runs/study-whip.rrd` (made by `python ribbon/studies.py whip`).

## Score the instant that matters, not the average

**Research:** Carnegie Mellon, flying knot (2026). A dynamic rope move was learned on hardware within 10 tries from one human demonstration. Weighting every moment equally failed; scoring only the key instant worked. [Paper](https://arxiv.org/pdf/2602.21302).

**Our test:** The same grid of swings as the whip test, scored two ways: the closest the ribbon's end comes to the target at any instant, and its average distance over the whole run. Do the two scores choose the same action?

**Reading:** On a move this simple both scores pick the same best action, and their five best share 3. So on paper the choice of score changes the ranking below the winner, not the winner. Carnegie Mellon's finding came from a harder move, a thrown knot. An average rewards a ribbon that loiters near the target; the instant rewards one that gets there. Keep both in every run's record, so that the rig can show which one agrees with Jesse's own judgment of a shape.

| | |
| --- | --- |
| best by its closest instant | swing 25 degrees each way in 0.35 s, wrist 0.75 times the elbow: closest 4.3 cm, average 58 cm |
| best by its average | swing 25 degrees each way in 0.35 s, wrist 0.75 times the elbow: closest 4.3 cm, average 58 cm |
| the two scores' five best actions | 3 in common |

Recording: `runs/study-knot.rrd` (made by `python ribbon/studies.py knot`).

## A cheap model and a few tries identify the ribbon

**Research:** Casting an unknown string (2024). Comparing camera footage with a simple string model estimated the string, and targets were reached in one to five tries. [Paper](https://arxiv.org/pdf/2401.17082).

**Our test:** A made-up ribbon, lighter and slipperier than the model's default, stands in for footage (green). The model's one weight number is adjusted over six tries to match it. The score is the gap between model and footage.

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

Recording: `runs/study-casting.rrd` (made by `python ribbon/studies.py casting`).

## Named moves chained into one performance

**Research:** FIG. Rhythmic Gymnastics, Denso arm (2015). Gymnastics ribbon moves were sorted into named routines and five were chained into one performance on an industrial arm, with a 600 mm stick and a 4 m ribbon. The speeds used were not found. [Project write-up](https://www.creativeapplications.net/project/rhythmic-gymnastics-denso-robotic-arm-and-the-sensibility-of-human-movement/), [Denso VS-050-S2](https://www.densorobotics.com/?p=7634).

**Our test:** A circle over the top, a spiral and the figure-eight in one run, with an eased move between each, checked against joint travel and collisions.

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

Recording: `runs/study-denso.rrd` (made by `python ribbon/studies.py denso`).

## What a bendy stick adds

**Research:** Fly casting: Løvoll and Borger; Anderson (CMU); DLR sprung joint. A fly rod's spring gives about a fifth of the tip's speed and its leverage the rest, and only when the stroke is timed to the rod (wobble 2 to 6 times a second, stroke about 0.45 s). [The Rod & The Cast](https://www.sexyloops.com/articles/rodcast.shtml), [Casting gyro measurements](https://publications.ri.cmu.edu/storage/publications/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf), [DLR sprung joint](https://elib.dlr.de/55371/1/WolfHirzinger-ICRA-StiffnessDesign1131.pdf).

**Our test:** A beam estimate of how fast the measured wand (4 mm across, 300 mm long) wobbles on its own, for three materials it might be, against how often the figure-eight swings it.

**Reading:** Whatever the 30 cm wand is made of, its own wobble (10 to 31 times a second) is far above the 1.8 swings a second of the figure-eight, so it acts as a stiff lever: it adds almost no speed and stays predictable. A fly rod gains its fifth only because the cast is timed to the rod. A whip-like stop is quicker than a swing and would come closer. The wand's material is not known and the tip load is a guess. No recording: there is nothing to watch.

| | |
| --- | --- |
| how often the figure-eight swings the stick | 1.8 times a second at 3.0 m/s |
| if the wand is wood | it wobbles at about 10 times a second, 6 times faster than it is swung |
| if the wand is fibreglass | it wobbles at about 17 times a second, 10 times faster than it is swung |
| if the wand is carbon fibre | it wobbles at about 31 times a second, 17 times faster than it is swung |

No recording.

## Also referred to, with no test here

- **[Lightpainting with a robotic arm, Czech Technical University](https://cyber.felk.cvut.cz/teaching/dpext/detail.phtml?id=1880&l=).** A proposal for an arm swinging lit poi for long exposures. Not tested: an idea for how to photograph the result.
- **[Rhythmic gymnastics ribbon rules](https://en.wikipedia.org/wiki/Ribbon_(rhythmic_gymnastics)).** Ribbon 6 m, stick 50 to 60 cm, a swivel at the tip. No speed measurements were found.
- **[ST3215 servo figures, Waveshare](https://www.waveshare.com/st3215-servo.htm).** 45 turns a minute with no load and 30 kg cm at 12 V. Every speed and torque limit in these tests comes from these two numbers; neither has been measured here.
- **[SO-101 arm model and print files, TheRobotStudio](https://github.com/TheRobotStudio/SO-ARM100).** Joint places, travel and part shapes. The printed parts were checked against these shapes on a computer; the arm is not yet assembled.
- **[LeRobot SO-101 guide, Hugging Face](https://huggingface.co/docs/lerobot/so101).** Assembly, motor numbering and calibration. Calibration writes each joint's travel into its servo, which is what will hold the jaw to 42 degrees each way.
- **Madeline Gannon's work with industrial arms.** The source of the idea that a person's position could pick among shapes the search has found. Comes after the search; see docs/decisions.md.
