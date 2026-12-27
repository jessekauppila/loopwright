"""What is on the SO-101's motor bus, without moving anything. Read only: nothing is written to the motors.

    ~/.venvs/lerobot/bin/python ribbon/arm_scan.py PORT            every motor that answers, at every baud rate
    ~/.venvs/lerobot/bin/python ribbon/arm_scan.py PORT --watch    live positions: move one joint by hand, see its id
    ~/.venvs/lerobot/bin/python ribbon/arm_scan.py PORT --link 2000  read every motor 2000 times, count failed reads

PORT is what lerobot-find-port printed, e.g. /dev/tty.usbmodem5A7A0123451. The power supply must be plugged in too.
"""
import argparse
import time

from lerobot.motors import Motor, MotorNormMode, SerialMotorsBus

JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]  # ids 1 to 6


def bus(port):
    return SerialMotorsBus(port, {n: Motor(i + 1, "sts3215", MotorNormMode.RANGE_M100_100) for i, n in enumerate(JOINTS)})


def read(b, name, motor_id):
    try:
        return b._read(name, motor_id, 1)
    except Exception:
        return None


def scan(b):
    definition = b._definition(JOINTS[0])
    found = {}
    for rate in sorted(definition.baudrates, key=lambda r: r != b.default_baudrate):
        b.set_baudrate(rate)
        ids = b._scan(definition)
        if ids:
            found[rate] = ids
            print(f"{rate:>8} baud: ids {sorted(ids)}")
    b.set_baudrate(b.default_baudrate)
    if not found:
        print("No motor answered. Check the power supply, the USB cable and the 3-pin cable from the board.")
        return
    ids = found.get(b.default_baudrate, {})
    for i in sorted(ids):
        if i in b._definitions:
            volts = read(b, "Present_Voltage", i)
            print(f"  id {i} ({JOINTS[i - 1]}): position {read(b, 'Present_Position', i)}, "
                  f"{'?' if volts is None else f'{volts / 10:.1f}'} V, {read(b, 'Present_Temperature', i)} C")
        else:
            print(f"  id {i}: not one of the arm's ids 1-6")
    if set(ids) == set(range(1, 7)) and len(found) == 1:
        print("All six answer as ids 1-6 at 1 Mbaud: ready to calibrate.")
    elif list(ids) == [1] or list(found.get(next(iter(found)), {})) == [1]:
        print("Only id 1 answers. Either only the shoulder pan motor is on the bus (check the chain cables), or the "
              "motors are all still at their factory id 1: then set them up one at a time with lerobot-setup-motors.")
    else:
        print("Some ids are missing or extra: compare with 1-6 above.")


def watch(b):
    last = {}
    print("Move one joint at a time by hand. Ctrl-C to stop.")
    while True:
        now = {i: read(b, "Present_Position", i) for i in range(1, 7)}
        moved = [i for i in now if now[i] is not None and i in last and last[i] is not None and abs(now[i] - last[i]) > 15]
        row = "  ".join(f"{i}:{'--' if v is None else v:>5}" for i, v in now.items())
        print(row + ("   <- moving: " + ", ".join(f"id {i} ({JOINTS[i - 1]})" for i in moved) if moved else ""), flush=True)
        last = now
        time.sleep(0.3)


def link(b, count):
    """Read each motor's position `count` times and count the reads that fail. Wiggle a cable while it runs to
    find a loose one: the motors past a bad contact start failing."""
    fails = {i: 0 for i in range(1, 7)}
    t0 = time.time()
    for n in range(1, count + 1):
        for i in fails:
            if read(b, "Present_Position", i) is None:
                fails[i] += 1
        if n % 200 == 0 or n == count:
            row = "  ".join(f"{i}:{f:>4}" for i, f in fails.items())
            print(f"{n:>6} reads each, failed: {row}", flush=True)
    print(f"{time.time() - t0:.0f} s. Any failures at rest mean a poor contact; the first failing id is just past it.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port")
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--link", type=int, metavar="N", help="read every motor N times and count failed reads")
    a = ap.parse_args()
    b = bus(a.port)
    b._connect(handshake=False)
    try:
        if a.link:
            link(b, a.link)
        elif a.watch:
            watch(b)
        else:
            scan(b)
    except KeyboardInterrupt:
        pass
    finally:
        b._close()


if __name__ == "__main__":
    main()
