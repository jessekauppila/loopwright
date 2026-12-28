"""The spinner's pose, its sweep's checks, and the spin loop against a stand-in servo."""
import time

import numpy as np
import pytest

import arm_pose as ap
import arm_spin as sp


def test_aiming_up_keeps_the_whole_sweep_clear():
    q, c = sp.plan("up", 0.6, 45, 40)
    assert c["aim_miss_deg"] <= 10
    assert c["lowest_m"] >= sp.MIN_HEIGHT and c["gap_to_arm_m"] >= sp.MIN_GAP
    assert c["tip_circle_radius_m"] == pytest.approx(0.6 * np.sin(np.radians(45)), abs=1e-3)
    assert c["tip_height_m"][1] - c["tip_height_m"][0] < 0.1               # level circle
    assert sp.problems(c, 40) == []


def test_aiming_forward_with_a_wide_cone_is_refused_and_a_narrow_one_is_not():
    assert sp.plan("forward", 0.6, 45, 10) is None
    q, c = sp.plan("forward", 0.6, 20, 10)
    assert abs(c["axis"][0]) > 0.98


def test_the_sweep_is_a_cone_of_the_right_angle():
    q, _ = sp.plan("up", 0.6, 30, 10)
    a, o = sp.axis_and_apex(q, 30)
    pts = sp.cone(q, 0.6, 30)
    d = pts[:, -1] - o
    ang = np.degrees(np.arccos(d @ a / np.linalg.norm(d, axis=1)))
    assert np.allclose(ang, 30, atol=0.01)


class Bus:
    def __init__(self, follows=True):
        self.goal, self.follows, self.writes = 0, follows, []

    def write(self, reg, motor, value, normalize=True):
        self.writes.append((reg, value))
        if reg == "Goal_Velocity":
            self.goal = value

    def read(self, reg, motor, normalize=True):
        return self.goal if self.follows else 0

    def sync_read(self, reg, normalize=True):
        return {m: (30 if reg == "Present_Temperature" else 0) for m in ap.JOINTS + ["gripper"]}


class Arm:
    def __init__(self, follows=True):
        self.bus = Bus(follows)

    def get_observation(self):
        return {f"{j}.pos": 0.0 for j in ap.JOINTS}


@pytest.fixture
def clock(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", lambda s: now.__setitem__(0, now[0] + max(0.01, s)))


def test_a_spin_reaches_speed_and_ends_stopped(clock):
    off = {j: 0.0 for j in ap.JOINTS}
    torque = {j: 400 for j in ap.JOINTS + ["gripper"]}
    rec = sp.spin(Arm(), off, 20, 5, torque)
    assert rec["stopped"] is None
    assert rec["scores"]["rpm_mean"] == pytest.approx(20, abs=0.2)
    assert rec["samples"][0]["goal"] < rec["samples"][-1]["goal"]           # ramped up


def test_a_blocked_spinner_is_stopped(clock):
    off = {j: 0.0 for j in ap.JOINTS}
    torque = {j: 400 for j in ap.JOINTS + ["gripper"]}
    arm = Arm(follows=False)
    rec = sp.spin(arm, off, 20, 30, torque)
    assert "blocked" in rec["stopped"]
    assert rec["samples"][-1]["t"] < sp.RAMP_S + sp.SLOW_S + 0.5
    assert arm.bus.writes[-1] == ("Goal_Velocity", 0)
