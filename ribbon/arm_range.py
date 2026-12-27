"""Record one joint's range by hand and make it the calibrated range: for the gripper servo after the stick holder
replaces the moving jaw.

    ~/.venvs/lerobot/bin/python ribbon/arm_range.py PORT                 the gripper (servo 6)
    ~/.venvs/lerobot/bin/python ribbon/arm_range.py PORT --joint gripper --inset 2

The motors stay off the whole time. Swing the joint slowly by hand from one end of its free travel to the other, a
couple of times; Ctrl-C when done. The lowest and highest positions seen, each moved --inset degrees inward, become
the joint's range_min and range_max in ribbon/calibration/ribbon_follower.json, in LeRobot's copy in
~/.cache/huggingface/lerobot/calibration/robots/so_follower/, and in the motor's own position limits, which it
keeps after power-off. Only that joint changes; its homing offset is kept, so the model's angles do not move.
The old file is saved beside the new one first. Asks before writing anything.
"""
import argparse
import datetime
import json
import pathlib
import shutil
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_scan  # noqa: E402

CAL = HERE / "calibration" / "ribbon_follower.json"
CACHE = pathlib.Path.home() / ".cache/huggingface/lerobot/calibration/robots/so_follower/ribbon_follower.json"
TICKS = 4095 / 360


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("port")
    p.add_argument("--joint", default="gripper", choices=arm_scan.JOINTS)
    p.add_argument("--inset", type=float, default=2.0, help="degrees kept inside each end seen (default 2)")
    a = p.parse_args()
    cal = json.loads(CAL.read_text())
    motor_id = cal[a.joint]["id"]
    b = arm_scan.bus(a.port)
    b._connect(handshake=False)
    try:
        b.disable_torque(a.joint)                            # limp; and a Feetech's EEPROM opens with torque off
        first = arm_scan.read(b, "Present_Position", motor_id)
        if first is None:
            raise SystemExit(f"Motor {motor_id} ({a.joint}) does not answer.")
        lo = hi = first
        print(f"{a.joint} is at {first}; old range {cal[a.joint]['range_min']}-{cal[a.joint]['range_max']}.")
        print("Swing it slowly by hand from one end of its free travel to the other, twice. Ctrl-C when done.")
        try:
            while True:
                v = arm_scan.read(b, "Present_Position", motor_id)
                if v is not None:
                    lo, hi = min(lo, v), max(hi, v)
                print(f"\r  now {v}   lowest {lo}   highest {hi}   ", end="", flush=True)
                time.sleep(0.05)
        except KeyboardInterrupt:
            print()
        inset = round(a.inset * TICKS)
        new_min, new_max = lo + inset, hi - inset
        if new_max - new_min < 20 * TICKS:
            raise SystemExit(f"Only {(hi - lo) / TICKS:.0f} deg of travel seen: not saved. Swing it end to end.")
        print(f"Seen {lo}-{hi} ({(hi - lo) / TICKS:.0f} deg). New range, {a.inset:g} deg inside each end: "
              f"{new_min}-{new_max} (was {cal[a.joint]['range_min']}-{cal[a.joint]['range_max']}).")
        if input("Write it to the calibration files and the motor? y/n ").strip().lower() != "y":
            print("Nothing written.")
            return
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy(CAL, CAL.with_name(f"ribbon_follower.before-{a.joint}-{stamp}.json"))
        cal[a.joint]["range_min"], cal[a.joint]["range_max"] = int(new_min), int(new_max)
        text = json.dumps(cal, indent=4)
        CAL.write_text(text)
        if CACHE.parent.exists():
            CACHE.write_text(text)
        b.disable_torque(a.joint)                            # as LeRobot's write_calibration does
        b.write("Min_Position_Limit", a.joint, int(new_min), normalize=False)
        b.write("Max_Position_Limit", a.joint, int(new_max), normalize=False)
        got = (arm_scan.read(b, "Min_Position_Limit", motor_id), arm_scan.read(b, "Max_Position_Limit", motor_id))
        print(f"Motor limits now {got[0]}-{got[1]}. Saved {CAL}" + (f" and {CACHE}" if CACHE.parent.exists() else "")
              + f". The old file is {CAL.name.replace('.json', '')}.before-{a.joint}-{stamp}.json.")
        if got != (new_min, new_max):
            print("The motor did not take the new limits: tell Claude before running anything.")
    finally:
        b._close()


if __name__ == "__main__":
    main()
