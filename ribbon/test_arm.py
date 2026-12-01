"""Checks on the paper arm.

    pytest ribbon
"""
import numpy as np

from arm import SERVO_SPEED, jacobian, skeleton, tip, track
from mounts import check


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
    assert np.isclose(r["max_tip_speed_m_s"], SERVO_SPEED * 0.854, rtol=0.03)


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
