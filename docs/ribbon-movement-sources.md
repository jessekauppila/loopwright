# Ribbon: movement to learn from

Video, photographs, measurements and instructions for moving a long light
thing through the air. Collected by web search on Dec 19, 2026, for Jesse to
rate. Links only; nothing has been downloaded.

**The clips and pictures are in `ribbon/clips.json`**, and are watched and
rated on the test page: run `.venv/bin/python ribbon/studies.py --show` and
open "Movement clips". Ratings are kept in `ribbon/clip_ratings.json`. Codes
such as S5 below are the clips' names in that list. Each clip says how far
Claude checked it; none has been watched through. "Found" below means only
the search listing was seen, and "read" that the text was.

Gymnastics is the weakest section: the searches found rules and coaching
text, but no good routine on video.

Also: [a drawing of the lift](https://www.instagram.com/p/DdbVLigy0zN/) from
Zack Williams's book "Anchor-Centric Spey Casting", and spey_ambassador's
[other reels](https://www.instagram.com/spey_ambassador/reels/).

No Muybridge of fly casting, whips or ribbons turned up. Mili is the closer
match: one picture holding many instants, which is also what our strobe and
long-exposure pictures would be.

## Measurements in papers

| Paper | What was measured | What it gives us |
| --- | --- | --- |
| [How humans hit a target with a whip](https://pmc.ncbi.nlm.nih.gov/articles/PMC9533004) (Krotov and others, 2022) | 16 people, a 1.6 m whip, 12 cameras at 500 frames a second. Average top speed for single throws: hand 6.1 m/s, whip tip 29.7 m/s (read through a summary) | The best candidate for real paths: hand and ten points along the whip. [Data](https://doi.org/10.6084/m9.figshare.c.6229490) and [code](https://github.com/dondestamos/WhipTask_PerformanceWhipHand) are published; not opened yet |
| [Kinematics of the front fly-cast](https://ojs.ub.uni-konstanz.de/cpa/article/view/2932) (Tokar and Hall) | 12 expert casters, a 12.2 m cast, two cameras at 60 frames a second. Read in full | Rod goes from 5 to 128 degrees and back to 3. The pause behind averages 0.09 s (0.03 to 0.29) |
| [Casting stroke, measured and robotic](https://www.ri.cmu.edu/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf) (Carnegie Mellon, 2006) | Rod tip motion and loops, some from a casting robot | Not read: the download timed out twice |

**Against our own tests:** our paper fly cast swept pauses from 0 to 1 s and
its best pause changed from set-up to set-up. The experts' pause is at the
short end of that. Their line is far longer and heavier than our ribbon, so
it is a place to start, not a target.

## Instructions

- [Skagit double spey](https://letsflyfish.com/skagit_double_spey.htm)
  (read, with diagrams). Swing the rod upstream to place the anchor. Circle
  round the outside, then back and up, lifting the line continuously under
  tension. Then accelerate in a straight line to a stop.
- [Skagit casts in general](https://letsflyfish.com/skagit_casts.htm) (read,
  with diagrams). At least two movements: one places the anchor (snap T,
  snap Z or circle C), then a roll cast.
- [Single spey](https://www.sexyloops.com/flycasting/tsinglespeyleft.shtml)
  (found). The rod tip sweeps in a rising crescent.
- [Common whip cracks](https://www.canadawhips.com/?page_id=55) (read). About
  35 named cracks, many with a video.
- [Teaching rhythmic gymnastics](https://media.specialolympics.org/soi/files/sports/Gymnastics_Rhythmic/eyxkoe5y/Teaching.pdf)
  (found). Snakes come from the wrist with the arm extended, three to six at
  a time.
- Cantonese opera water sleeves, Barwo online class, episode 25 (found, but the
  link was dead on Dec 19, 2026). Fingers, wrist, elbow and shoulder move together.

## What carries over to the arm

These are Claude's readings, not tested.

- **Skagit's continuous tension looks like the best fit.** The line is never
  allowed to go slack, which is also how our ribbon stays aloft. The arm
  would do it in air, with no water to grip the line.
- **The zigzag (S5) is the test plan's snake pattern, stood on end.** Tried on
  paper with `ribbon/shake.py`: the arm can hold three to four folds, but only
  a heavy ribbon gives sharp ones, and none as wide as the caster's. See
  `ribbon/README.md`.
- **Snakes are wrist moves and large circles are shoulder moves**, which maps
  onto which servos do the work.
- **A whip's speed-up will probably not transfer.** People got a tip about
  five times faster than the hand. Our model gives the ribbon's end about 1
  to 2 times the stick tip's speed.

## Next

1. Jesse rates the clips, on the test page.
2. Jesse shakes a light and a heavy ribbon by hand, filmed, to check the
   model's claim that weight makes the folds.
3. Trace the stick or rod tip through 2 to 3 seconds of the favourite clip,
   shrink it to the arm's reach, and play it through the models.
