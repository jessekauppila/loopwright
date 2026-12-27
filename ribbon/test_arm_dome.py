"""The dome circle's plan, and a whole run series against a stand-in arm that does exactly what it is told."""
import json
import time

import numpy as np
import pytest

import arm_circle as ac
import arm_dome as ad
import arm_pose as ap

PATCHED = ["HOLDER", "STICK", "JAW_ZERO", "JOINTS", "tip_of", "send", "read_now", "off_path", "CENTRE_AXES", "HERE"]


@pytest.fixture
def dome(monkeypatch):
    for name in PATCHED:
        monkeypatch.setattr(ac, name, getattr(ac, name))
    ad.setup(0.29)
    return ad


class FakeBus:
    motors = JOINTS = ap.JOINTS + ["gripper"]

    def sync_read(self, name, normalize=True, **_):
        return {m: (30 if name == "Present_Temperature" else 0) for m in self.motors}

    def read(self, *a, **k):
        return 0

    def write(self, *a, **k):
        pass

    def enable_torque(self, *a, **k):
        pass

    def disable_torque(self, *a, **k):
        pass


class FakeArm:
    """LeRobot's follower as the scripts see it, tracking every command at once."""

    def __init__(self, start):
        self.state = dict(start)
        self.bus = FakeBus()

    def configure(self):
        pass

    def get_observation(self):
        return {f"{j}.pos": v for j, v in self.state.items()}

    def send_action(self, action):
        self.state.update({k[:-4]: v for k, v in action.items()})


@pytest.fixture
def fake_clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", lambda s: now.__setitem__(0, now[0] + max(0.0, s)))
    monkeypatch.setattr("builtins.input", lambda *a: "")


def test_dome_plan_keeps_inside_every_check(dome):
    t, tips, poses, numbers = dome.plan(20, 0.6, 3)
    off = ap.offsets(dome.CAL)
    assert dome.problems(numbers) == []
    assert ac.command_problems(t, poses, dome.limits6(off)) == []
    assert numbers["peak_joint_speed_deg_s"]["shoulder_pan"] == 0
    assert numbers["joint_span_deg"]["gripper"] > 20                     # the holder's servo does the swinging
    assert np.abs(dome.off_path(tips, 0.2)).max() < 1.0                  # the plan itself is on the circle, to 1 mm


def test_jaw_scale_round_trips(dome):
    for deg in (10, 30, 45, 60):
        assert dome.pct_to_jaw(dome.jaw_to_pct(deg)) == pytest.approx(deg)


def test_a_dome_series_runs_logs_and_learns(dome, fake_clock, monkeypatch, tmp_path):
    (tmp_path / "runs").mkdir()
    monkeypatch.setattr(ac, "HERE", tmp_path)
    t, tips, poses, numbers = dome.plan(20, 0.4, 1)
    off = ap.offsets(dome.CAL)
    rest = ap.rest_pose()
    start = {j: rest[j] + off[j] for j in ap.JOINTS} | {"gripper": 98.0}
    robot = FakeArm(start)
    monkeypatch.setattr(ap, "open_arm", lambda *a, **k: robot)
    monkeypatch.setattr(ap, "close_arm", lambda *a, **k: None)
    cfile = tmp_path / "runs" / "dome-correction.json"
    correction, history = ac.load_correction(cfile, len(poses), False)

    def to_start(robot, off, moves, first, from_home):
        ac.move_gripper(robot, dome.jaw_to_pct(first["gripper"]))
        ap.move(robot, off, {j: first[j] for j in ap.JOINTS}, moves, "dome start")

    ac.run_series("fake", {}, t, poses, correction, history, cfile, dome.limits6(off), numbers, 0.2, 2, to_start,
                  kind="dome circle", prefix="dome", cal=dome.CAL)
    logs = sorted((tmp_path / "runs").glob("dome-2*.json"))
    assert len(logs) >= 1
    s = json.loads(logs[-1].read_text())["scores"]
    assert s["tip_error_mm"]["rms"] < 1.0                                # a perfect arm draws the plan
    assert "gripper" in s["peak_load"]
    assert json.loads(cfile.read_text())["runs"]
    assert robot.state["gripper.pos" if "gripper.pos" in robot.state else "gripper"] == pytest.approx(98.0, abs=0.5)


def test_figure_eight_plan_keeps_inside_every_check(dome, monkeypatch):
    monkeypatch.setattr(dome, "FIGURE", "eight")
    t, tips, poses, numbers = dome.plan(100, 0.9, 1)
    off = ap.offsets(dome.CAL)
    assert dome.problems(numbers) == []
    assert ac.command_problems(t, poses, dome.limits6(off)) == []
    assert numbers["joint_span_deg"]["shoulder_pan"] > 20                # the base sweeps the arm
    assert dome.off_path(tips, 1.0).max() < 5.0                          # the plan is on its own figure
