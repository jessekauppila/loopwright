"""The arm's first powered moves: one joint at a time, a few degrees and back, slowly and at low torque.

    ~/.venvs/lerobot/bin/python ribbon/arm_nudge.py PORT                 every joint, base to gripper
    ~/.venvs/lerobot/bin/python ribbon/arm_nudge.py PORT --joint elbow_flex --degrees 3

Run it in a Terminal window of your own: it waits for Enter before each joint. Keep a hand near the arm and the
power supply in reach; pulling the supply stops everything. Each joint's motor is switched on only for its own
move, holding where it already is first, then off again, so the arm goes limp between joints: rest it so it
cannot fall (folded, or supported by hand) before the shoulder lift and elbow.

Every move stays inside the range calibration recorded (ribbon/calibration/ribbon_follower.json), and steps
toward the middle of that range. Writes only RAM settings (torque on/off, goal, speed, acceleration, torque
limit), which reset when the power is cut; calibration and ids are not touched.
"""
import argparse
import json
import pathlib
import time

from lerobot.motors import Motor, MotorNormMode, SerialMotorsBus

HERE = pathlib.Path(__file__).resolve().parent
CAL = HERE / "calibration" / "ribbon_follower.json"
JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]
TICKS_PER_DEG = 4096 / 360
SPEED = 120          # goal speed, steps a second: about 10 degrees a second
ACCEL = 8            # gentle start and stop
TORQUE = {"shoulder_lift": 450, "elbow_flex": 400}   # torque limit out of 1000; others get 300
MARGIN = 60          # ticks kept clear of each recorded end (about 5 degrees)
GUARD = 25           # ticks a joint may stray outside its start-to-target span before torque is cut (about 2 degrees)


def nudge(b, name, cal, degrees, torque=None):
    now = b.read("Present_Position", name, normalize=False)
    lo, hi = cal["range_min"] + MARGIN, cal["range_max"] - MARGIN
    step = round(degrees * TICKS_PER_DEG) * (1 if now < (lo + hi) / 2 else -1)   # toward the middle
    target = min(max(now + step, lo), hi)
    if not lo <= now <= hi:
        print(f"  {name} is at {now}, outside its safe range {lo}-{hi}: skipped. Move it inward by hand.")
        return {"ok": False, "why": f"at {now}, outside its safe range {lo}-{hi}"}
    b.write("Torque_Limit", name, torque or TORQUE.get(name, 300), normalize=False)
    b.write("Acceleration", name, ACCEL, normalize=False)
    b.write("Goal_Speed", name, SPEED, normalize=False)
    b.write("Goal_Position", name, now, normalize=False)      # hold where it is before switching on
    b.enable_torque(name)
    span = (min(now, target) - GUARD, max(now, target) + GUARD)
    result = {"ok": True, "start": int(now), "asked_deg": round(step / TICKS_PER_DEG, 1), "moves": []}
    try:
        for goal in (target, now):
            b.write("Goal_Position", name, goal, normalize=False)
            t0, trace = time.time(), []
            while time.time() - t0 < 4:
                pos = b.read("Present_Position", name, normalize=False)
                trace.append((round(time.time() - t0, 2), pos))
                if not span[0] <= pos <= span[1]:      # going the wrong way or overshooting: stop at once
                    b.disable_torque(name)
                    print(f"  to {goal:>4}: ran to {pos} ({(pos - now) / TICKS_PER_DEG:+.1f} deg), outside "
                          f"{span[0]}-{span[1]}: torque cut. Do not run {name} again until this is understood.")
                    print(f"  (seconds, position) read: {trace}, load {b.read('Present_Load', name, normalize=False)}")
                    return result | {"ok": False, "why": f"ran to {pos}, outside {span[0]}-{span[1]}: guard cut torque"}
                if abs(pos - goal) <= 4:
                    break
                time.sleep(0.05)
            load = b.read("Present_Load", name, normalize=False)
            print(f"  to {goal:>4}: reached {pos:>4} ({(pos - now) / TICKS_PER_DEG:+.1f} deg), load {load}")
            result["moves"].append({"goal": int(goal), "reached": int(pos), "deg": round((pos - now) / TICKS_PER_DEG, 1),
                                    "load": int(load)})
        return result
    finally:
        b.disable_torque(name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port")
    ap.add_argument("--joint", choices=JOINTS, help="only this joint")
    ap.add_argument("--degrees", type=float, default=5.0)
    ap.add_argument("--torque", type=int, help="torque limit out of 1000 for this run (default 300-450 by joint)")
    a = ap.parse_args()
    if not 0 < a.degrees <= 15:
        raise SystemExit("Keep a nudge between 0 and 15 degrees.")
    if a.torque is not None and not 50 <= a.torque <= 500:
        raise SystemExit("Keep --torque between 50 and 500.")
    cal = json.loads(CAL.read_text())
    b = SerialMotorsBus(a.port, {n: Motor(cal[n]["id"], "sts3215", MotorNormMode.RANGE_M100_100) for n in JOINTS})
    b.connect()
    try:
        b.disable_torque()
        for name in [a.joint] if a.joint else JOINTS:
            input(f"\n{name}: Enter to move it {a.degrees:g} degrees and back (Ctrl-C to stop) ")
            nudge(b, name, cal[name], a.degrees, a.torque)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        b.disable_torque()
        b.disconnect(disable_torque=False)


if __name__ == "__main__":
    main()
