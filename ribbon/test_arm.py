"""Checks on the paper arm.

    pytest ribbon
"""
import numpy as np
import pytest

import arm
from arm import jacobian, skeleton, tip, track
import mounts
from mounts import check


@pytest.fixture(autouse=True)
def so101():
    arm.use("so101")
    yield
    arm.use("so101")


def test_rest_pose_matches_the_public_model():
    # Upper arm vertical, forearm and stick level, pointing forward.
    pts = skeleton([0, 0, 0, 0, 0], stick=0.6)
    assert np.allclose(pts[-2], [0.293, 0.0, 0.234], atol=1e-3)
    assert np.allclose(pts[-1], [0.893, 0.0, 0.234], atol=1e-3)


def test_pan_swings_the_tip_at_its_distance_from_the_pan_axis():
    q = np.zeros(5)
    reach = tip(q, 0.6)[0] - 0.0388353  # the pan axis sits 39 mm forward of the base origin
    assert np.isclose(np.linalg.norm(jacobian(q, 0.6)[:, 0]), reach, atol=1e-4)


def test_tracking_keeps_the_tip_on_the_line():
    q0 = np.zeros(5)
    start = tip(q0, 0.6)
    line = start + np.linspace(0, 0.1, 50)[:, None] * np.array([0, 1.0, 0])
    q, miss = track(line, q0, 0.6)
    assert miss.max() < 1e-4
    assert np.allclose(tip(q[-1], 0.6), line[-1], atol=1e-4)


def test_pattern_square_to_a_level_stick_is_limited_by_the_pan_lever():
    r = check("forward-square", "circle", 20, 0.6)
    assert np.isclose(r["max_tip_speed_m_s"], arm.A.speed[0] * 0.854, rtol=0.03)


def test_arm_and_stick_in_one_line_cannot_draw_a_circle():
    assert not check("straight-up", "circle", 10, 0.6)["reachable"]


def test_dome_figure_eight_crosses_above_the_base_with_a_quarter_turn_of_the_base():
    r = check("dome", "figure-eight", 100, 0.6)
    from_axis = np.linalg.norm(r["loop"][:, :2] - [0.0388353, 0.0], axis=1)
    assert from_axis.min() < 0.005
    assert np.isclose(r["joint_travel_deg"][0], 90.0, atol=1.0)
    assert r["joint_travel_deg"][2:] == [0.0, 0.0, 0.0]
    assert r["limiting_joint"] == "shoulder_pan"


def test_dome_cannot_circle_the_top():
    assert check("dome", "circle", 60, 0.6)["max_tip_speed_m_s"] is None


def test_a_squat_arm_hangs_out_less_and_loads_the_shoulder_less():
    kw = dict(slim=0.5)
    line = check("dome", "figure-eight", 150, 0.6, **kw)
    squat = check("dome", "figure-eight", 150, 0.6, fold=40, lean=0, curl=1, flick=1, **kw)
    assert squat["max_tip_speed_m_s"] is not None
    assert squat["arm_overhang_cm"] < 0.6 * line["arm_overhang_cm"]
    assert squat["shoulder_hold_kg_cm"] < 0.6 * line["shoulder_hold_kg_cm"]
    assert squat["speed_through_top_m_s"] > line["speed_through_top_m_s"]


def test_mujoco_holding_torque_matches_the_hand_estimate():
    from arm import shoulder_load
    from dynamics import torques
    for q in ([0, 0, 0, 0, 0], [0, 0.5, -1.0, 0.3, 0]):
        q = np.array(q, float)
        t = torques(q[None], np.zeros((1, 5)), np.zeros((1, 5)), 0.6)[0]
        assert np.isclose(abs(t[1]), shoulder_load(q, 0.6), rtol=1e-3)


def test_torque_never_allows_more_than_joint_speed_does():
    from dynamics import drivable_speed
    r = check("dome", "figure-eight", 150, 0.6, slim=0.5, fold=40, lean=0, curl=1, flick=1)
    ok_to, _ = drivable_speed(r["angles"], r["loop"], 0.6)
    assert 0 < ok_to <= r["max_tip_speed_m_s"] + 1e-6


def test_so102_points_straight_up_and_rests_level():
    A = arm.use("so102")
    up = A.skeleton(A.pose(0, 0, 0), 0.6)
    assert up[-1][2] - up[-2][2] > 0.599          # stick vertical
    level = A.skeleton(A.pose(0, np.pi / 2, 0), 0.6)
    assert abs(level[-1][2] - level[-2][2]) < 1e-3  # stick level
    assert level[-1][0] > 0.8                       # and pointing forward


def test_so102_draws_the_dome_figure_eight_with_its_faster_shoulder_and_elbow():
    A = arm.use("so102")
    assert A.speed[1] > 1.6 * A.speed[0]
    r = check("dome", "figure-eight", 150, 0.6, slim=0.5, fold=40, lean=0, curl=1, flick=1)
    assert r["max_tip_speed_m_s"] is not None
    assert r["limiting_joint"] == "shoulder_pan"


def test_a_fast_base_servo_raises_the_speed_at_the_loop_ends():
    kw = dict(slim=0.5, fold=40, lean=0, curl=1, flick=1)
    arm.use("so102")
    slow = check("dome", "figure-eight", 150, 0.6, **kw)["max_tip_speed_m_s"]
    arm.use("so102", fast_base=True)
    fast = check("dome", "figure-eight", 150, 0.6, **kw)["max_tip_speed_m_s"]
    assert fast > 1.3 * slow


def test_hanging_the_arm_turns_the_holding_torque_over_and_eases_the_swing():
    from dynamics import along_loop, torques
    peak = {}
    for hung in (False, True):
        arm.use("so101", hung=hung)
        r = mounts.check_dome("dome", "figure-eight", 150, 0.6, slim=0.5, fold=40, lean=0, curl=1, flick=1)
        q, dq, ddq = along_loop(r["angles"], r["loop"])
        still = torques(q[:1], 0 * q[:1], 0 * q[:1], 0.6)[0]
        peak[hung] = (still, np.abs(torques(q, dq * 2.5, ddq * 2.5**2, 0.6)).max(axis=0))
    assert np.allclose(peak[True][0], -peak[False][0], atol=1e-9)   # same pose, gravity reversed
    assert peak[True][1][1] < 0.6 * peak[False][1][1]               # shoulder works less when hung
