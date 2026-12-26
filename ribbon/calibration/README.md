# Arm calibration

`ribbon_follower.json` is the SO-101 follower's calibration, made with `lerobot-calibrate` on Dec 26, 2026
(LeRobot 0.7.1, 12 V STS3215 motors, ids 1-6). LeRobot reads it from
`~/.cache/huggingface/lerobot/calibration/robots/so_follower/`; this is the backup.

To put it back after the cache is lost, or on another computer:

    mkdir -p ~/.cache/huggingface/lerobot/calibration/robots/so_follower
    cp ribbon/calibration/ribbon_follower.json ~/.cache/huggingface/lerobot/calibration/robots/so_follower/

Calibrate again, and copy the new file here, if a motor is taken out, swapped or its horn is moved.
