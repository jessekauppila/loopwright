import numpy as np
import pytest

import arm_circle as ac


def test_path_starts_and_ends_at_rest_at_the_same_point():
    t, pts = ac.tip_path(0.08, 0.1, 3)
    assert np.allclose(pts[0], pts[-1], atol=1e-9)
    v = np.linalg.norm(np.diff(pts, axis=0), axis=1) / np.diff(t)
    assert v[0] < 0.01 and v[-1] < 0.01
    assert v.max() == pytest.approx(0.1, rel=0.02)


def test_path_goes_round_the_right_number_of_times():
    t, pts = ac.tip_path(0.08, 0.1, 3)
    length = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
    assert length == pytest.approx(3 * np.pi * 0.08, rel=0.01)


def test_default_circle_is_reachable_and_within_the_checks():
    _, _, poses, numbers = ac.plan(0.08, 0.1, 3)
    assert ac.problems(numbers) == []
    assert numbers["joint_span_deg"]["shoulder_pan"] < 0.5    # stays in the arm's own plane


def test_too_fast_is_refused():
    t, _, poses, _ = ac.plan(0.08, 0.3, 3)
    wide = {j: (-180.0, 180.0) for j in ac.JOINTS}
    assert any("deg/s" in x for x in ac.command_problems(t, poses, wide))


def test_learning_cancels_a_steady_sag():
    n = 200
    targets = np.zeros((n, 5))
    corr = np.zeros((n, 5))
    for _ in range(6):                                         # a plant that sags 3 degrees below what it is sent
        measured = targets + corr - 3.0
        corr = ac.learn(corr, targets, measured)
    assert np.abs((targets + corr - 3.0) - targets).max() < 0.05


def test_learning_cancels_a_steady_delay():
    n, d = 300, 6                                              # the arm answers d steps late
    t = np.arange(n) / 50
    targets = np.zeros((n, 5))
    targets[:, 1] = 20 * np.sin(2 * np.pi * t / 2.0)
    corr = np.zeros((n, 5))
    errors = []
    for _ in range(8):
        sent = targets + corr
        measured = np.vstack([np.repeat(sent[:1], d, axis=0), sent[:-d]])
        errors.append(np.abs(measured - targets)[50:-50, 1].mean())
        corr = ac.learn(corr, targets, measured)
    assert errors[-1] < errors[0] / 4


def test_correction_is_capped():
    corr = ac.learn(np.zeros((10, 5)), np.full((10, 5), 100.0), np.zeros((10, 5)))
    assert np.abs(corr).max() <= ac.MAX_CORRECTION


def test_new_tracker_matches_the_old_plan_for_the_bare_gripper():
    import arm
    t, pts = ac.tip_path(0.08, 0.1, 1)
    home = np.zeros(5)
    q_old, _ = arm.track(pts, home, ac.TIP, home=home)
    q_new, _ = ac.track(pts, home, home)
    assert np.degrees(np.abs(q_old - q_new)).max() < 1e-9     # learned corrections stay valid


def test_holder_stick_lies_in_line_at_45_degrees():
    import jaw
    jaw.use_holder("v1")
    ac.HOLDER, ac.STICK, ac.JAW_DEG = "v1", 0.29, 45.0
    try:
        butt, end = ac.tool_points(np.zeros(5))[-2:]
        d = (end - butt) / np.linalg.norm(end - butt)
        assert d[0] > 0.999                                    # straight forward, level, at home
        assert np.linalg.norm(end - butt) == pytest.approx(0.29)
        assert abs(ac.plane_y()) < 0.01
    finally:
        ac.HOLDER, ac.STICK, ac.JAW_DEG = None, 0.0, 45.0


def test_gripper_target_maps_45_degrees_inside_the_range():
    import json
    import pathlib
    cal = json.loads((pathlib.Path(ac.__file__).parent / "calibration" / "ribbon_follower.json").read_text())
    cal["gripper"].update(range_min=956, range_max=1782)        # the v1 holder's recorded travel (commit b624d21)
    pct = ac.gripper_target(cal, 45)
    raw = cal["gripper"]["range_min"] + pct / 100 * (cal["gripper"]["range_max"] - cal["gripper"]["range_min"])
    assert raw == pytest.approx(2047 + ac.JAW_SIGN * 45 * 4095 / 360)
    with pytest.raises(SystemExit):
        ac.gripper_target(cal, 0)                              # the holder's recorded travel stops at about 21 deg


def test_level_jaw_puts_the_stick_level():
    import jaw
    jaw.use_holder("v1")
    ac.HOLDER, ac.STICK = "v1", 0.29
    try:
        q = np.radians([-0.6, 0.7, 3.8, -0.3, 0.5])            # the arm's real sag at home
        j = ac.stick_level_jaw(q)
        assert abs(ac.stick_pitch(q, j)) < 0.01
        assert ac.stick_pitch(q, j + 5) == pytest.approx(5, abs=0.1)   # one for one in the arm's plane
    finally:
        ac.HOLDER, ac.STICK = None, 0.0


def test_jaw_sign_is_measured_from_tip_up_and_level(monkeypatch):
    import jaw
    jaw.use_holder("v2")
    monkeypatch.setattr(ac, "HOLDER", "v2")
    monkeypatch.setattr(ac, "STICK", 0.29)
    q = np.zeros(5)
    j = ac.stick_level_jaw(q)
    up = ac.sign_from(1808 + 340, 1808, q, j)            # encoder rose as the tip went up
    assert up in (-1, 1)
    assert ac.sign_from(1808 - 340, 1808, q, j) == -up    # the other way round gives the other sign
    assert ac.sign_from(1808 + 50, 1808, q, j) is None    # too close together to tell


def test_the_fork_lifts_the_stick_before_the_arm_leaves_rest():
    import jaw
    old = (ac.HOLDER, ac.JAW_SIGN, ac.STICK)
    try:
        jaw.use_holder("v2")
        ac.HOLDER, ac.STICK = "v2", 0.29
        lo, hi = jaw.JAW_LIMITS
        up_is_hi = jaw.tip(np.r_[np.zeros(5), hi], 0.29)[2] > jaw.tip(np.r_[np.zeros(5), lo], 0.29)[2]
        ac.JAW_SIGN = 1
        assert ac.lift_pct() == (80.0 if up_is_hi else 20.0)
        ac.JAW_SIGN = -1
        assert ac.lift_pct() == (20.0 if up_is_hi else 80.0)
    finally:
        ac.HOLDER, ac.JAW_SIGN, ac.STICK = old
