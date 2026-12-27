import json
import pathlib

import pytest


import arm_pose  # noqa: E402

CAL = json.loads((pathlib.Path(__file__).parent / "calibration" / "ribbon_follower.json").read_text())


def test_offset_puts_encoder_2047_at_model_zero():
    off = arm_pose.offsets(CAL)
    for j in arm_pose.JOINTS:
        mid = (CAL[j]["range_min"] + CAL[j]["range_max"]) / 2
        lerobot_deg_at_2047 = (2047 - mid) / arm_pose.TICKS
        assert lerobot_deg_at_2047 - off[j] == pytest.approx(0)


def test_every_planned_pose_is_inside_the_calibrated_range():
    off = arm_pose.offsets(CAL)
    lim = arm_pose.limits(CAL, off)
    for _, pose in arm_pose.plan({j: 0.0 for j in arm_pose.JOINTS}):
        for j in arm_pose.JOINTS:
            assert lim[j][0] <= pose[j] <= lim[j][1]


def test_profile_is_smooth_and_slow():
    a = {j: 0.0 for j in arm_pose.JOINTS}
    b = dict(a, shoulder_pan=60.0)
    steps = arm_pose.profile(a, b)
    assert steps[-1] == b
    per_step = [abs(steps[k + 1]["shoulder_pan"] - steps[k]["shoulder_pan"]) for k in range(len(steps) - 1)]
    peak = max(per_step) * arm_pose.RATE
    assert peak < arm_pose.SPEED * 1.6              # a cosine profile peaks at pi/2 times its average
    assert per_step[0] < per_step[len(per_step) // 2]  # starts gently


def test_expectations_name_a_direction():
    home = {j: 0.0 for j in arm_pose.JOINTS}
    for j in arm_pose.JOINTS:
        words = arm_pose.expect(j, home)
        assert any(w in words for w in ("left", "right", "up", "down", "clockwise"))


def test_roughness_is_zero_when_following_exactly_and_grows_with_stick_slip():
    t = [k / 50 for k in range(51)]
    cmd = [10 * x for x in t]                                 # 10 deg/s
    assert arm_pose.roughness(t, cmd, cmd) == pytest.approx(0)
    jerky = [c - 0.5 * ((k // 5) % 2) for k, c in enumerate(cmd)]   # holds then jumps, half a degree
    assert arm_pose.roughness(t, cmd, jerky) > 5


def test_only_plans_one_joint():
    steps = arm_pose.plan({j: 0.0 for j in arm_pose.JOINTS}, "shoulder_pan")
    assert [label for label, _ in steps] == ["home", "shoulder_pan +30", "home"]
