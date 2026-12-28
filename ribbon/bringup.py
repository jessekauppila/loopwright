"""Bring up a part on servo 6, step by step, and keep one record of how it went.

    ~/.venvs/lerobot/bin/python ribbon/bringup.py PORT --part v2              the fork, every step
    ~/.venvs/lerobot/bin/python ribbon/bringup.py PORT --part v2 --from zero  start at a later step
    ~/.venvs/lerobot/bin/python ribbon/bringup.py PORT --part spinner45 --stick 60
    ~/.venvs/lerobot/bin/python ribbon/bringup.py --part v2 --steps           list the steps, move nothing

Run it in a Terminal window of your own, every time a part goes on servo 6: a horn put back on can sit a spline
tooth (about 14 degrees) away from where it was, so the range and zero are measured again, not reused.

Two kinds of part. One with end stops (the v1 holder, the v2 fork):
  scan    all six motors answer twice at 1 Mbaud, 11-13 V, under 50 C
  range   swing the part by hand stop to stop (arm_range.py); the travel seen must be within TRAVEL_SLACK of the
          drawing's; the range, LeRobot's copy and the motor's limits are written 3 degrees inside the stops
  nudge   servo 6 moves 5 degrees at torque 150, then 10 at the default, and back; each must get most of the way
          (NUDGE_REACH), come back within NUDGE_BACK, and keep its load under NUDGE_LOAD; no guard trip
  zero    arm_circle.py --jaw-level: at home, the stick's tip held up by hand, then level; which way the part
          turns, and its zero, saved
  dry     the 8 cm circle and the 100 cm figure-eight planned with that zero, every check passed
  eight   the 100 cm figure-eight over the dome, all six servos, two loops at 0.2 m/s

Two more for a part with stops, run only with --only (the zero step already sets level against the phone):
  check   arm_circle.py --jaw-check: the stick turned to in-line; you compare it with level and say if it agrees
  circle  one slow 8 cm circle on the arm, two loops

One that spins (a spinner hub, servo 6 in velocity mode; no stops):
  scan    as above
  dry     arm_spin.py --dry at the hub's cone angle
  spin    arm_spin.py at 10 RPM for 10 s, its position limits opened for the spin and put back after

Each step asks before it starts (Enter to go, s to skip, q to stop). The first step that fails ends the sequence,
and says how to carry on from it. The record, with every step's numbers, is runs/bringup-PART-DATE.json, written
after each step, and everything shown and typed is in runs/bringup-PART-DATE.log, for Claude to read. The steps run the existing scripts; their own prompts and guards still apply.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
RUNS = HERE / "runs"
CAL = HERE / "calibration" / "ribbon_follower.json"
ZERO = HERE / "calibration" / "jaw_zero.json"
TICKS = 4096 / 360

# What each part is. travel_deg: stop to stop on the drawing. stick: the usual stick's whole length, cm.
PARTS = {
    "v1": {"kind": "stops", "holder": "v1", "travel_deg": 77, "stick": 29},   # measured Dec 26 (933-1805); its drawing said 110
    "v2": {"kind": "stops", "holder": "v2", "travel_deg": 90, "stick": 29},
    "spinner30": {"kind": "spin", "cone": 30, "stick": 60},
    "spinner45": {"kind": "spin", "cone": 45, "stick": 60},
    "spinner60": {"kind": "spin", "cone": 60, "stick": 60},
}
STEPS = {"stops": ["scan", "range", "nudge", "zero", "dry", "eight"], "spin": ["scan", "dry", "spin"]}
TRAVEL_SLACK = 10.0     # degrees the measured stop-to-stop travel may differ from the drawing's
NUDGE_REACH = 0.6       # a nudge must reach this share of the move asked (the stick's weight holds it a little short)
NUDGE_BACK = 1.5        # degrees from its start it must come back to
NUDGE_LOAD = 400        # of 1000: a nudge loaded harder than this is rubbing or binding


class Failed(Exception):
    pass


LOG = None             # the session's transcript, runs/bringup-PART-DATE.log; set by main()


def say(text=""):
    """Print, and keep it in the transcript."""
    print(text)
    if LOG:
        with LOG.open("a") as f:
            f.write(text + "\n")


def ask(prompt):
    said = input(prompt)
    if LOG:
        with LOG.open("a") as f:
            f.write(f"{prompt}{said}\n")
    return said


def run(cmd):
    """Run one of the arm scripts in this terminal, its prompts and all, through macOS's `script`, which adds
    everything it shows and everything typed to the transcript. Under `script` a Ctrl-C goes to that script alone,
    not to this sequence as well. Returns its exit code."""
    say("  $ " + " ".join(str(c) for c in cmd[1:]))
    cmd = [str(c) for c in cmd]
    if LOG:
        cmd = ["script", "-q", "-a", str(LOG)] + cmd
    return subprocess.call(cmd)


def script(name):
    return [sys.executable, HERE / name]


def newest(pattern, since):
    files = [f for f in RUNS.glob(pattern) if f.stat().st_mtime >= since]
    return max(files, key=lambda f: f.stat().st_mtime) if files else None


# ---- the judgements, kept apart from the hardware so they can be tested ----

def judge_scan(reads):
    """reads: one dict per pass, {id: (volts, celsius)}."""
    for k, r in enumerate(reads, 1):
        if set(r) != set(range(1, 7)):
            raise Failed(f"pass {k}: ids {sorted(r)} answered, not 1-6. Check the cable after the last id that answers.")
        for i, (v, c) in r.items():
            if v is None or not 11 <= v <= 13:
                raise Failed(f"pass {k}: motor {i} reads {v} V, not 11-13 V.")
            if c is None or c >= 50:
                raise Failed(f"pass {k}: motor {i} is at {c} C. Let it cool.")
    return {"passes": len(reads), "volts": [round(v, 1) for v, _ in reads[-1].values()],
            "hottest_c": max(c for _, c in reads[-1].values())}


def judge_range(before, after, travel_deg, inset_deg=3.0):
    if (after["range_min"], after["range_max"]) == (before["range_min"], before["range_max"]):
        raise Failed("the range did not change: nothing was written.")
    seen = (after["range_max"] - after["range_min"]) / TICKS + 2 * inset_deg
    if abs(seen - travel_deg) > TRAVEL_SLACK:
        raise Failed(f"{seen:.0f} deg seen stop to stop, against the drawing's {travel_deg:g}: a stop is missing or "
                     "something else stops it. Look before going on.")
    return {"range": [after["range_min"], after["range_max"]], "travel_deg": round(seen, 1),
            "middle": (after["range_min"] + after["range_max"]) // 2}


def judge_nudge(result, degrees):
    if not result or not result.get("ok"):
        raise Failed(f"nudge of {degrees:g} deg: " + (result or {}).get("why", "no result"))
    out, back = result["moves"]
    if abs(out["deg"]) < NUDGE_REACH * degrees:
        raise Failed(f"nudge of {degrees:g} deg reached only {out['deg']:+.1f}: too weak, or it is caught.")
    if abs(back["deg"]) > NUDGE_BACK:
        raise Failed(f"came back to {back['deg']:+.1f} deg from its start, more than {NUDGE_BACK:g}.")
    if max(abs(out["load"]), abs(back["load"])) > NUDGE_LOAD:
        raise Failed(f"load {out['load']} / {back['load']}: over {NUDGE_LOAD}, so something rubs.")
    return {"out_deg": out["deg"], "back_deg": back["deg"], "load": [out["load"], back["load"]]}


# ---- the steps ----

def step_scan(a, part):
    import arm_scan
    reads = []
    for _ in range(2):
        b = arm_scan.bus(a.port)
        b._connect(handshake=False)
        try:
            b.set_baudrate(b.default_baudrate)
            ids = b._scan(b._definition(arm_scan.JOINTS[0])) or {}
            r = {}
            for i in sorted(ids):
                v = arm_scan.read(b, "Present_Voltage", i)
                r[i] = (None if v is None else v / 10, arm_scan.read(b, "Present_Temperature", i))
            reads.append(r)
        finally:
            b._close()
        time.sleep(0.5)
    return judge_scan(reads)


def step_range(a, part):
    before = json.loads(CAL.read_text())["gripper"]
    say(f"  The drawing says {part['travel_deg']:g} deg stop to stop. Swing it end to end twice, then Ctrl-C.")
    run(script("arm_range.py") + [a.port, "--inset", 3])
    return judge_range(before, json.loads(CAL.read_text())["gripper"], part["travel_deg"])


def step_nudge(a, part):
    import arm_nudge
    from lerobot.motors import Motor, MotorNormMode, SerialMotorsBus
    cal = json.loads(CAL.read_text())
    out = {}
    ask("  Push the part by hand to about the middle of its swing, clear the stick's path, then Enter ")
    b = SerialMotorsBus(a.port, {"gripper": Motor(cal["gripper"]["id"], "sts3215", MotorNormMode.RANGE_M100_100)})
    b.connect()
    try:
        b.disable_torque()
        for degrees, torque in ((5, 150), (10, None)):
            ask(f"  Enter to move it {degrees} deg and back" + (f" at torque {torque}" if torque else "") + " ")
            out[f"{degrees}deg"] = judge_nudge(arm_nudge.nudge(b, "gripper", cal["gripper"], degrees, torque), degrees)
    finally:
        b.disable_torque()
        b.disconnect(disable_torque=False)
    return out


def step_zero(a, part):
    t0 = time.time()
    run(script("arm_circle.py") + [a.port, "--holder", part["holder"], "--stick", a.stick, "--jaw-level"])
    d = json.loads(ZERO.read_text()).get(part["holder"], {})
    when = d.get("measured")
    if not when or datetime.datetime.fromisoformat(when).timestamp() < t0 - 1:
        raise Failed("no new zero was saved.")
    return {"zero_deg": d["zero_deg"], "level_encoder": d["level_encoder"]}


def step_check(a, part):
    code = run(script("arm_circle.py") + [a.port, "--holder", part["holder"], "--stick", a.stick, "--jaw-check"])
    if code:
        raise Failed(f"--jaw-check ended with code {code}.")
    said = ask("  Did the stick's real angle agree with the model's, within about 5 deg? y/n, or a number "
                 "(how far off, deg): ").strip().lower()
    if said not in ("y", "yes"):
        raise Failed(f"the angle check said {said!r}: tell Claude the two numbers before running figures.")
    return {"agrees": True}


def step_dry(a, part):
    if part["kind"] == "spin":
        code = run(script("arm_spin.py") + ["--dry", "--cone", part["cone"], "--stick", a.stick])
        if code:
            raise Failed("the spin's plan failed its checks (above).")
        return {"spin_plan": "passed"}
    for cmd in (script("arm_circle.py") + ["--holder", part["holder"], "--stick", a.stick, "--size", 8, "--dry"],
                script("arm_dome.py") + ["--holder", part["holder"], "--stick", a.stick, "--figure", "eight",
                                         "--size", 100, "--dry"]):
        if run(cmd):
            raise Failed("a plan failed its checks (above).")
    return {"circle_8cm": "passed", "eight_100cm": "passed"}


def step_circle(a, part):
    t0 = time.time()
    run(script("arm_circle.py") + [a.port, "--holder", part["holder"], "--stick", a.stick, "--size", 8,
                                   "--speed", 0.1, "--loops", 2])
    f = newest("circle-2*.json", t0)
    if f is None:
        raise Failed("no circle run was recorded.")
    s = json.loads(f.read_text())["scores"]
    return {"run": f.stem, "tip_error_mm_rms": s["tip_error_mm"]["rms"], "off_circle_mm_rms": s["off_circle_mm"]["rms"]}


def step_eight(a, part):
    t0 = time.time()
    run(script("arm_dome.py") + [a.port, "--holder", part["holder"], "--stick", a.stick, "--figure", "eight",
                                 "--size", 100, "--loops", 2])
    f = newest("eight-2*.json", t0)
    if f is None:
        raise Failed("no figure-eight run was recorded.")
    s = json.loads(f.read_text())["scores"]
    return {"run": f.stem, "tip_error_mm_rms": s["tip_error_mm"]["rms"]}


def step_spin(a, part):
    t0 = time.time()
    run(script("arm_spin.py") + [a.port, "--cone", part["cone"], "--stick", a.stick, "--rpm", 10, "--seconds", 10,
                                 "--open-limits"])
    f = newest("spin-2*.json", t0)
    if f is None:
        raise Failed("no spin was recorded.")
    rec = json.loads(f.read_text())
    if rec.get("stopped"):
        raise Failed(f"the spin stopped: {rec['stopped']}.")
    return {"run": f.stem, "rpm_mean": rec["scores"]["rpm_mean"], "rpm_lowest": rec["scores"]["rpm_lowest"]}


ACTIONS = {"scan": step_scan, "range": step_range, "nudge": step_nudge, "zero": step_zero, "check": step_check,
           "dry": step_dry, "circle": step_circle, "eight": step_eight,
           "spin": step_spin}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port", nargs="?")
    p.add_argument("--part", required=True, choices=sorted(PARTS))
    p.add_argument("--stick", type=float, help="the stick's whole length, cm (default: the part's usual stick)")
    p.add_argument("--from", dest="start", help="begin at this step")
    p.add_argument("--only", choices=sorted(ACTIONS), help="run just this one step (check and circle are only run "
                                                          "this way)")
    p.add_argument("--steps", action="store_true", help="list the steps and stop")
    a = p.parse_args()
    part = PARTS[a.part]
    steps = STEPS[part["kind"]]
    a.stick = a.stick or part["stick"]
    if a.only:
        steps = [a.only]
    elif a.start:
        if a.start not in steps:
            raise SystemExit(f"--from: the steps for {a.part} are {', '.join(steps)}")
        steps = steps[steps.index(a.start):]
    print(f"{a.part} ({part['kind']}), {a.stick:g} cm stick: " + " > ".join(steps))
    if a.steps:
        return
    if not a.port:
        raise SystemExit("Give the port.")
    RUNS.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = RUNS / f"bringup-{a.part}-{stamp}.json"
    global LOG
    LOG = out.with_suffix(".log")
    record = {"part": a.part, "kind": part["kind"], "stick_cm": a.stick, "started": stamp, "steps": {}}
    for name in steps:
        say(f"\n== {name} ==")
        said = ask("  Enter to start, s to skip, q to stop: ").strip().lower()
        if said == "q":
            break
        if said == "s":
            record["steps"][name] = {"skipped": True}
            continue
        try:
            got = ACTIONS[name](a, part)
            record["steps"][name] = {"ok": True, **got}
            say(f"  PASS {name}: {got}")
        except Failed as e:
            record["steps"][name] = {"ok": False, "why": str(e)}
            say(f"  FAIL {name}: {e}\n  Fix it, then carry on with: --part {a.part} --from {name}")
            break
        except KeyboardInterrupt:
            record["steps"][name] = {"ok": False, "why": "stopped by Ctrl-C"}
            say(f"\n  Stopped. Carry on with: --part {a.part} --from {name}")
            break
        finally:
            out.write_text(json.dumps(record, indent=1))
    else:
        say(f"\nAll steps done for {a.part}.")
    say(f"Record: {out}  Transcript: {LOG}")


if __name__ == "__main__":
    main()
