"""The dome circle's plan, and a whole run series against a stand-in arm that does exactly what it is told."""
import json
import time

import copy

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
    ad.setup(0.29, "v1")
    v1 = copy.deepcopy(ad.CAL)
    v1["gripper"].update(range_min=956, range_max=1782)     # the v1 holder's recorded travel (commit b624d21)
    monkeypatch.setattr(ad, "CAL", v1)
    return ad


class FakeBus:
    motors = JOINTS = ap.JOINTS + ["gripper"]
    load = {}               # Present_Load per motor, 0 if not given
    temps = None            # a list of temperatures to give in turn, the last one kept; 30 if None

    def sync_read(self, name, normalize=True, **_):
        if name == "Present_Temperature":
            t = (self.temps.pop(0) if len(self.temps) > 1 else self.temps[0]) if self.temps else 30
            return {m: t for m in self.motors}
        if name == "Present_Load":
            return {m: self.load.get(m, 0) for m in self.motors}
        return {m: 0 for m in self.motors}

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


def dome_series(dome, monkeypatch, tmp_path, runs=2, torque=None, load=None, temps=None):
    """A dome series on the stand-in arm; returns (the arm, the run logs)."""
    (tmp_path / "runs").mkdir(parents=True)
    monkeypatch.setattr(ac, "HERE", tmp_path)
    t, tips, poses, numbers = dome.plan(20, 0.4, 1)
    off = ap.offsets(dome.CAL)
    rest = ap.rest_pose()
    robot = FakeArm({j: rest[j] + off[j] for j in ap.JOINTS} | {"gripper": 98.0})
    robot.bus.load, robot.bus.temps = load or {}, temps
    monkeypatch.setattr(ap, "open_arm", lambda *a, **k: robot)
    monkeypatch.setattr(ap, "close_arm", lambda *a, **k: None)
    cfile = tmp_path / "runs" / "dome-correction.json"
    correction, history = ac.load_correction(cfile, len(poses), False)

    def to_start(robot, off, moves, first, from_home):
        ac.move_gripper(robot, dome.jaw_to_pct(first["gripper"]))
        ap.move(robot, off, {j: first[j] for j in ap.JOINTS}, moves, "dome start")

    ac.run_series("fake", {}, t, poses, correction, history, cfile, dome.limits6(off), numbers, 0.2, runs, to_start,
                  kind="dome circle", prefix="dome", torque=torque, cal=dome.CAL)
    return robot, sorted((tmp_path / "runs").glob("dome-2*.json"))


def test_a_joint_pinned_at_its_torque_limit_ends_the_series(dome, fake_clock, monkeypatch, tmp_path):
    _, logs = dome_series(dome, monkeypatch, tmp_path, runs=3, torque={"gripper": 400}, load={"gripper": 395})
    assert len(logs) == 1
    s = json.loads(logs[0].read_text())["scores"]
    assert s["at_limit_ms"]["gripper"] > ac.MAX_AT_LIMIT_MS
    assert s["at_limit_ms"]["wrist_flex"] == 0


def test_a_hot_motor_is_waited_for_and_a_very_hot_one_ends_it(dome, fake_clock, monkeypatch, tmp_path):
    _, logs = dome_series(dome, monkeypatch, tmp_path / "a", runs=1, temps=[52, 49, 46, 44])
    assert len(logs) == 1                                                # waited until 44, then ran
    _, logs = dome_series(dome, monkeypatch, tmp_path / "b", runs=1, temps=[61])
    assert logs == []


def test_torque_option_is_checked(dome):
    assert dome.parse_torque("wrist_flex=600,gripper=450") == {"wrist_flex": 600, "gripper": 450}
    assert dome.parse_torque("500")["shoulder_pan"] == 500
    for bad in ("gripper=600", "wrist_flex=900", "elbow=400"):
        with pytest.raises(SystemExit):
            dome.parse_torque(bad)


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


def test_the_ladder_climbs_until_something_gives_and_writes_a_summary(dome, fake_clock, monkeypatch, tmp_path):
    import argparse

    (tmp_path / "runs").mkdir()
    monkeypatch.setattr(dome, "HERE", tmp_path)
    monkeypatch.setattr(ac, "HERE", tmp_path)
    monkeypatch.setattr(dome, "FIGURE", "eight")
    off = ap.offsets(dome.CAL)
    rest = ap.rest_pose()
    robot = FakeArm({j: rest[j] + off[j] for j in ap.JOINTS} | {"gripper": 98.0})
    monkeypatch.setattr(ap, "open_arm", lambda *a, **k: robot)
    monkeypatch.setattr(ap, "close_arm", lambda *a, **k: None)
    a = argparse.Namespace(port="fake", size=100, share=0.4, stick=29, holder="v1", loops=1, runs=1, fresh=True, dry=False,
                           ladder=(0.3, 0.3, 0.9), follow_mm=20.0)
    s = dome.ladder(a, dict(ac.HOLDER_TORQUE), dome.limits6(off))
    assert s["speeds_planned"] == [0.3, 0.6, 0.9] and s["fastest_clean_m_s"] == 0.9 and s["ended_at"] is None
    assert json.loads((tmp_path / "runs" / f"{s['ladder']}.json").read_text())["steps"][2]["runs"]

    robot.bus.load = {"gripper": 399}                                     # pinned at its limit from the first step
    s = dome.ladder(a, dict(ac.HOLDER_TORQUE), dome.limits6(off))
    assert s["ended_at"] == "0.3 m/s" and "gripper" in s["why"] and s["fastest_clean_m_s"] is None


def test_the_fork_starts_out_led_by_its_measured_lag(dome):
    tt = np.arange(0, 4, 1 / ap.RATE)
    poses = [{j: (10 * np.sin(2 * np.pi * x / 2) if j == "gripper" else 5.0) for j in ac.JOINTS} for x in tt]
    c = ac.lead_start(poses)
    k = ac.JOINTS.index("gripper")
    n = int(round(ac.START_LEAD_S["gripper"] * ap.RATE))
    g = np.array([p["gripper"] for p in poses])
    assert np.allclose(g[:-n] + c[:-n, k], g[n:])                    # each command is the plan 0.2 s ahead
    assert np.allclose(np.delete(c, k, axis=1), 0)                  # the other joints are left alone


def test_each_run_of_a_ladder_is_filmed_under_its_own_name(dome, fake_clock, monkeypatch, tmp_path):
    import argparse

    import film

    calls = []

    class Stub:
        def __init__(self, pi):
            calls.append(("open", pi))

        def start(self, name, seconds):
            calls.append(("start", name, round(seconds, 1)))
            return True

        def finish(self, started, stopped=None):
            calls.append(("finish", stopped))

        def close(self):
            calls.append(("close",))

    monkeypatch.setattr(film, "Camera", Stub)
    (tmp_path / "runs").mkdir()
    monkeypatch.setattr(dome, "HERE", tmp_path)
    monkeypatch.setattr(ac, "HERE", tmp_path)
    monkeypatch.setattr(dome, "FIGURE", "eight")
    off = ap.offsets(dome.CAL)
    rest = ap.rest_pose()
    robot = FakeArm({j: rest[j] + off[j] for j in ap.JOINTS} | {"gripper": 98.0})
    monkeypatch.setattr(ap, "open_arm", lambda *a, **k: robot)
    monkeypatch.setattr(ap, "close_arm", lambda *a, **k: None)
    a = argparse.Namespace(port="fake", size=100, share=0.4, stick=29, holder="v1", loops=1, runs=1, fresh=True, dry=False,
                           ladder=(0.3, 0.3, 0.6), follow_mm=20.0, film="jesse@ribboncam")
    s = dome.ladder(a, dict(ac.HOLDER_TORQUE), dome.limits6(off))
    runs = [r for step in s["steps"] for r in step["runs"]]
    assert len(runs) == 2
    assert [c[1] for c in calls if c[0] == "start"] == runs               # the video's name is the run's
    assert [c for c in calls if c[0] == "finish"] == [("finish", None)] * 2
    assert calls[0] == ("open", "jesse@ribboncam") and calls[-1] == ("close",)
    assert "started_monotonic" in json.loads((tmp_path / "runs" / f"{runs[0]}.json").read_text())
