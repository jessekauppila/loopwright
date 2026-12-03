# Ribbon: how our tip speeds compare, and what a bendy stick adds

Gathered by web search on Nov 30, 2026. Each number says whether its source
measured it, stated it, or whether it was derived here. Derived numbers are
the weakest. Our own figures are all on paper (see `ribbon/README.md`).

## Our arm, on paper

Dome figure-eight 150 cm long, squat arm, 60 cm stick, standard servos:
about 3 m/s at the loop ends and up to 6.7 m/s over the top. No-load servo
speed, no allowance for acceleration.

## The other projects

| Project | Arm | Ribbon or rope | Tip speed | Basis |
| --- | --- | --- | --- | --- |
| Tokyo ribbon (2016) | Barrett 4-joint arm; hand up to 6 m/s, 58 m/s² | 2 m ribbon, 5 cm wide, about 10 g | about 3 m/s (circle), 3.7 (crank), 1.5 (wave, figure-eight) | Derived: ribbon length divided by the stated time for each shape |
| Tokyo rope (2013) | 5-joint high-speed arm; hand up to 27 m/s | 0.5 m rope, 5 g | about 3.3 m/s (circle), 1.3 (right angle) | Derived the same way |
| Columbia rope whipping | UR5 with a 50 cm stick; joints capped at 1.0 to 3.14 rad/s | 50 to 150 cm | about 3 m/s from the elbow alone, up to about 7.6 with the shoulder | Derived from the joint cap and arm lengths from memory |
| Carnegie Mellon flying knot | xArm 7 | 1.1 m rope, knot thrown in 0.56 s | Not found | |
| Casting an unknown string | Custom 3-joint arm; hand up to 21.8 m/s | 0.3 m string | Not found | |
| Denso art piece | Denso VS-050S2; up to 8.6 m/s by its spec | 4 m rayon ribbon, 600 mm glass-fibre stick | Speeds used: not found | |
| Gymnasts | | 6 m ribbon, stick 50 to 60 cm | No measurement found | |

- **The Tokyo ribbon shapes were drawn at about 1.5 to 3.7 m/s.** That is the
  range our arm reaches on paper. Their arm could go faster and chose not to.
- **Their shapes did not hold for long.** The circle's error was small for
  about 0.4 s, then grew as gravity took over; the largest errors were 22 to
  38 cm on a 2 m ribbon. (Measured by them.)
- **Nobody states a minimum speed** for the ribbon to follow the tip.
- **Columbia's joints were capped at 180 degrees a second or less**, slower
  than our servo's no-load 270. Their tip was fast because the arm is long.

Sources: [Tokyo ribbon](https://www.jstage.jst.go.jp/article/mej/3/6/3_15-00510/_pdf/-char/en),
[Tokyo rope](https://www.jstage.jst.go.jp/article/jrsj/31/6/31_31_628/_pdf),
[Columbia](https://ar5iv.labs.arxiv.org/html/2203.00663),
[flying knot](https://arxiv.org/html/2602.21302),
[casting](https://arxiv.org/html/2401.17082),
[Denso VS-050-S2](https://www.densorobotics.com/?p=7634),
[ribbon rules](https://en.wikipedia.org/wiki/Ribbon_(rhythmic_gymnastics)).

## What a fly rod's bend adds

| What | Number | Basis |
| --- | --- | --- |
| Share of tip speed from the rod's spring | About 20% or less; the rod as a plain lever gives over 80% | Løvoll and Borger's estimate from 500 frames-a-second video |
| Earlier estimate | 83% swing, 17% spring | Stated (Mosser and Buchman, 1980) |
| Line speed, 9 ft rod | 24 m/s as the rod straightens | Measured |
| Hand's turning speed, expert | 230 to 410 degrees a second | Measured with a gyro |
| Rod's own wobble rate | 2 to 6 Hz | Stated in patents, not opened |
| Casting stroke | About 0.45 s | Stated |
| A sprung robot joint, wound up by a counter-swing | 2.7 times the motor's speed | Measured (DLR); a spring in the joint, not a bendy link |

- **A bendy rod adds about a fifth.** Most of a fly rod's speed is leverage.
- **It only adds that when the stroke is timed to the rod.** A fly rod's
  quarter-wobble (about 0.09 s) matches the 0.10 to 0.15 s over which it
  unloads.
- **Our own beam estimate agrees.** A stiff 60 cm stick adds 1 to 8% on a
  figure-eight swung 1.5 times a second. A thin 80 cm fibreglass rod adds
  about a third, and gets harder to predict as it nears its own wobble rate.
- No robot with a bendy link and a reported gain was found.

Sources: [Løvoll and Borger, The Rod & The Cast](https://www.sexyloops.com/articles/rodcast.shtml),
[casting gyro measurements](https://publications.ri.cmu.edu/storage/publications/pub_files/pub4/anderson_dean_2006_1/anderson_dean_2006_1.pdf),
[DLR sprung joint](https://elib.dlr.de/55371/1/WolfHirzinger-ICRA-StiffnessDesign1131.pdf).

## A faster servo

| Servo | No-load speed | Stall torque | Basis |
| --- | --- | --- | --- |
| ST3215, 12 V (assumed so far) | 45 RPM | 30 kg cm | [Stated](https://www.waveshare.com/st3215-servo.htm) |
| ST3215-HS, 12 V | 106 RPM | 20 kg cm | [Stated](https://www.waveshare.com/product/robotics/motors-servos/st3215-hs-servo-motor.htm) |

On paper, for the squat dome figure-eight:

| Which joints get the fast servo | At ends | Over the top |
| --- | --- | --- |
| None | 2.9 m/s | 6.7 m/s |
| Base joint only | 6.7 | 6.7 |
| All | 6.9 | 15.9 |

The table above counts joint speed only. With torque counted as well
(`ribbon/dynamics.py`, rigid arm, motor and gear inertia left out), the gain
from a fast base servo is smaller, and it depends on the stick's weight:

| Stick weight | Standard servos | Fast base servo |
| --- | --- | --- |
| 5 g | 2.9 m/s | 5.3 m/s |
| 10 g | 2.9 | 5.0 |
| 20 g | 2.9 | 4.5 |
| 40 g | 2.8 | 3.8 |

Steady tip speed, squat arm with the upper arm still, 150 cm figure-eight.

- **With standard servos the stick's weight hardly matters,** because the
  base joint's speed is the limit.
- **With a fast base servo the elbow's torque becomes the limit,** so every
  gram on the stick costs speed.
- **Fast servos everywhere is worse than a fast base alone** (3.8 m/s
  against 4.5), because the HS servo has a third less torque.

### Is the swap simple? (searched Nov 30, 2026)

- **Size:** Waveshare lists the HS at 45.22 x 35 x 24.72 mm, the same three
  figures as the standard ST3215. (Stated.)
- **Bus:** same serial bus, same voltage range (6 to 12.6 V). Mixed gear
  ratios on one bus are normal: the SO-101 leader arm ships with three.
  (Stated by retailers and the Seeed wiki.)
- **Not confirmed:** that the output shaft and horn match the SO-101's
  printed parts (the HS page sells a "flat key shaft flange" separately);
  that LeRobot's driver accepts the HS's model number; the HS's gear ratio.
- **Nobody found doing it.** No write-up of an HS servo in an SO-100 or
  SO-101 turned up.

Sources: [ST3215-HS](https://www.waveshare.com/product/robotics/motors-servos/st3215-hs-servo-motor.htm),
[ST3215-HS wiki](https://www.waveshare.com/wiki/ST3215-HS_Servo_Motor),
[servo choices for the SO-101](https://discuss.huggingface.co/t/picking-sts3215-servos-for-so-101-am-i-the-only-one-confused/190529),
[Seeed SO-10x guide](https://wiki.seeedstudio.com/lerobot_so100m/).

## Carbon or fibreglass for the stick

From beam formulas and the torque check, not from a test:

| | Carbon | Fibreglass |
| --- | --- | --- |
| Stiffness for the same thickness | About three times higher | |
| Weight, 60 cm solid rod, 4 mm | 12 g | 14 g |
| Own wobble rate, same rod | 13.5 Hz | 7.1 Hz |
| Extra tip swing from bend on our figure-eight | About 1% | About 5% |
| When overloaded | Snaps, with sharp splinters | Bends a long way first |

- **Carbon puts the tip where the arm's geometry says it is,** which suits
  the mapping phases, where the chain model needs a known tip path.
- **Carbon can be thinner or hollow for the same stiffness,** so lighter,
  which matters once the base servo is fast.
- **Fibreglass is kinder to the servos and safer when it breaks,** which is
  what working rule 8 (a flexible stick) was written for.

## The Robonine SO-ARM102 (looked up Nov 30, 2026)

Jesse is considering this arm in place of the SO-101. Figures are Robonine's
own, from its [product page](https://robonine.com/shop/so-arm102-robotic-arm-kit/)
and [hardware repo](https://github.com/roboninecom/SO-ARM102), unless marked.

| | SO-ARM101 (their figures) | SO-ARM102 |
| --- | --- | --- |
| Frame | PLA | PET-CF (carbon-filled plastic) |
| Reach | 441 mm | 483 mm |
| Base rotation | 220 degrees | 352 degrees |
| Rated payload | 150 g | 300 g |
| Tip sag at 300 g | 7.5 mm | 3.9 mm |
| Price | | $389 for leader and follower, unassembled |

Follower servos, all 12 V:

| Joint | Servo | No-load speed | Stall torque |
| --- | --- | --- | --- |
| Base | STS3235 | 45 RPM (retailers; Robonine gives none) | 30 kg cm |
| Shoulder lift, elbow | STS3250, brushless | 75 RPM | 50 kg cm |
| Wrist flex | STS3235 | 45 RPM | 30 kg cm |
| Wrist roll, gripper | STS3215 | 45 RPM | 30 kg cm |

- **The base is still a 45 RPM servo**, so it is still what limits the
  steady speed of the dome figure-eight.
- **The base turns 352 degrees, not 220.** A figure-eight with its long way
  side to side, which the SO-101 could not do, should be possible.
- **A URDF is published** (`simulation/urdf/so_arm_102.urdf`), so the paper
  check can be redone on this arm's real geometry. Not done yet.

Rough speeds, using these servo figures on the SO-101's geometry as a
stand-in (the SO-ARM102 is about a tenth longer): steady 2.9 m/s as sold,
about 4.3 to 4.7 m/s with a fast base servo. Unchanged from the SO-101,
because the base is the same speed.

### Swapping the base servo on the SO-ARM102

- **Body:** STS3235 is listed at 45.22 x 24.72 x 35 mm with a 25-tooth
  output spline; the ST3215-HS at the same three dimensions. (Retailer and
  maker pages.)
- **Load:** the base turns on a 6812 ball bearing, so the servo there
  supplies torque and little else.
- **Not confirmed:** the HS's output shaft and horn; whether the STS3235's
  metal case and double shaft are used by the printed base; whether
  Robonine's LeRobot plugin, which names the three servo models it supports,
  accepts a fourth.

### Who to ask

- **Robonine:** hello@robonine.com, or an issue on
  [their hardware repo](https://github.com/roboninecom/SO-ARM102/issues).
  They designed the base and wrote the plugin, so both open questions are
  theirs to answer.
- **Feetech,** the servo maker: whether a faster-geared 12 V servo exists in
  the STS3235's body.
- **The LeRobot community** (Hugging Face Discord and forum): whether anyone
  runs a faster servo on one joint of a follower.

## Fly rod tips for the stick (searched Nov 30, 2026)

| What | Price found | Note |
| --- | --- | --- |
| Generic solid carbon tip blanks | $10 on eBay; 5 for an unlisted price on Amazon (39 cm, 0.8 mm tip, 2.1 mm butt) | Short and very thin |
| Echo Carbon XL replacement tip section | $25 | A real fly rod's top section |
| K&E Drift replacement section | $24.95 | |
| Maxxon Falcon tip section | $70 | |

A fly rod's top section is tapered: stiff at the hand end, fine at the tip.
Its length and wobble rate are not given in any listing, so they would have
to be measured: clamp it, pluck it, and film it.

Sources: [eBay solid carbon tip](https://www.ebay.com/itm/197924848766),
[LureSport tip blanks](https://www.amazon.com/LureSport-Building-Components-Fishing-Accessories/dp/B0BFKZ9WLK),
[Echo Carbon XL tip](https://pros.rajeffsports.com/products/replacement-rod-tip-section-echo-carbon-xl),
[K&E Drift sections](https://keoutfitters.com/products/replacement-rod-sections),
[Maxxon Falcon tip](https://maxxonfly.com/products/falcon-fly-rod-tip-section-only),
[STS3235 at Feetech](https://www.feetechrc.com/12v-30kg-metal-shell-metal-tooth-iron-core-motor-magnetic-coding-double-shaft-ttl-series-steering-gear.html),
[STS3235 in the servo database](https://servodatabase.com/servo/feetech/sts3235).
