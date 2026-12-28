# Arm calibration

`ribbon_follower.json` is the SO-101 follower's calibration, made with `lerobot-calibrate` on Dec 26, 2026
(LeRobot 0.7.1, 12 V STS3215 motors, ids 1-6). LeRobot reads it from
`~/.cache/huggingface/lerobot/calibration/robots/so_follower/`; this is the backup.

To put it back after the cache is lost, or on another computer:

    mkdir -p ~/.cache/huggingface/lerobot/calibration/robots/so_follower
    cp ribbon/calibration/ribbon_follower.json ~/.cache/huggingface/lerobot/calibration/robots/so_follower/

Calibrate again, and copy the new file here, if a motor is taken out, swapped or its horn is moved.

## After fitting the stick holder

The holder (`hardware/ribbon-stick-holder`) takes the moving jaw's place on servo 6, so the gripper's recorded
range (1495-3011, made with the jaw) may no longer be safe. Before servo 6 is powered with the holder on:

1. Power off. Swing the holder by hand through its whole travel; note anything it or the stick touches.
2. Power on, motors stay off. Run `ribbon/arm_scan.py PORT --watch`, swing the holder from one end of its free
   travel to the other, and note the lowest and highest numbers in column `6:`.
3. Give those numbers to Claude: the gripper's `range_min` and `range_max` here, in the LeRobot cache copy, and
   the motor's own position limits are then set to them, less a few degrees.
4. Run `ribbon/arm_circle.py PORT --holder v1 --stick 29 --jaw-check`: it goes to home and turns the stick to
   45 degrees, which the holder's drawing says lies in line with the forearm. Say how far off it looks.

The other five joints keep their calibration.

## Second holder (v2 fork), Dec 27, 2026

The v2 fork (`hardware/ribbon-stick-holder-v2`) is now on servo 6. Measured by hand, torque off, with
`arm_scan.py`: the fork stops at 1156 (closed) and 2214 (open), 1058 steps or 93 degrees, against the design's
45 degrees each way. The gripper's range here, in the LeRobot cache copy, and the motor's own position limits
are 1190 to 2180: 34 steps (3 degrees) in from each stop. Homing offset unchanged (1906).

The v1 holder's range was 956 to 1782 (commit b624d21). Put that back, in both files and the motor's limits,
if the v1 holder goes on again.
