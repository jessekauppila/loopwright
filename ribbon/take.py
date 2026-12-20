"""Film a take with the camera Pi, bring it here, and read it.

    python ribbon/take.py --pi pretend --width-cm 56          try it with no Pi
    python ribbon/take.py --pi jesse@ribboncam --check        is the rig ready?
    python ribbon/take.py --pi jesse@ribboncam --width-cm 56  film, fetch, read

It says aloud what to do: hold the sheet of tags up, put it down, let the
ribbon hang, swing, stop. Measure the sheet as tags.py says; for separate
stickers give --height-cm and --tag-cm too. Without a size the take is kept
but speeds come out in pixels.

Each take makes runs/<take>.mp4 and runs/<take>.json, then a reader run. The
.json has the time of every frame on this computer's clock (time.monotonic),
so a robot run from here can be laid beside it later. The Pi's copy goes only
once this one is checked.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import shlex
import shutil
import subprocess
import sys
import time

import numpy as np

import tags

HERE = pathlib.Path(__file__).resolve().parent
RUNS = HERE.parent / "runs"
PROGRAM = HERE / "pi" / "ribbon_cam.py"
ON_PI = ".ribbon_cam.py"
BOARD_S, DOWN_S, STILL_S = 6, 4, 4  # sheet up, sheet down, ribbon hanging still
# How wide a view is at 1 m, full sensor: the makers' figures from memory, so a guide only.
VIEW_AT_1M = {"ov5647": 1.0, "imx219": 1.2, "imx708": 1.3, "imx708_wide": 2.4}


class Rig:
    """The program on the Pi, and a line to it."""

    def __init__(self, pi):
        self.pi = pi
        if pi == "pretend":
            command = [sys.executable, str(HERE / "pi" / "pretend.py")]
        else:
            self.shell(f"cat > {ON_PI}", PROGRAM.read_bytes())
            command = self.over(f"python3 -u {ON_PI}")
        self.line = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def over(self, command):
        return ["ssh", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5", self.pi, command]

    def shell(self, command, data=None):
        if subprocess.run(self.over(command), input=data).returncode:
            raise SystemExit(f"Could not reach the Pi. Is it on, and does this work on its own?   ssh {self.pi}")

    def hear(self):
        answer = self.line.stdout.readline()
        if not answer:
            raise SystemExit("The Pi hung up. Any take in progress stays on it, in ribbon-takes.")
        answer = json.loads(answer)
        if "error" in answer:
            raise SystemExit(f"The Pi says: {answer['error']}")
        return answer

    def ask(self, do, **more):
        self.line.stdin.write(json.dumps({"do": do, **more}) + "\n")
        self.line.stdin.flush()
        return self.hear()

    def fetch(self, path, to):
        command = ["cat", path] if self.pi == "pretend" else self.over(f"cat {shlex.quote(path)}")
        with open(to, "wb") as out:
            return subprocess.run(command, stdout=out).returncode == 0

    def close(self):
        self.line.stdin.close()
        self.line.wait(timeout=20)
        self.line.stdout.close()


def clock_gap(rig, tries=40):
    """How far the Pi's clock is ahead of this one, and how wrong that could be, seconds.

    The quickest reply says most: its answer was made somewhere in that round trip."""
    best = None
    for _ in range(tries):
        before = time.monotonic()
        there = rig.ask("clock")["now"]
        after = time.monotonic()
        if best is None or after - before < best[0]:
            best = after - before, there - (before + after) / 2, (before + after) / 2
    trip, gap, at = best
    return {"at": at, "gap_s": gap, "within_s": trip / 2}


def to_here(times_us, before, after):
    """The Pi's frame times on this computer's clock, letting the two clocks drift apart evenly."""
    there = np.asarray(times_us) / 1e6
    ends = [before["at"] + before["gap_s"], after["at"] + after["gap_s"]]
    return there - np.interp(there, ends, [before["gap_s"], after["gap_s"]])


def steadiness(times_us):
    """Frames a second while running smoothly, and how many frames were lost."""
    steps = np.diff(times_us) / 1e6
    if len(steps) < 2:
        raise SystemExit("The take has almost no frames in it")
    usual = float(np.median(steps))
    smooth = steps[np.abs(steps - usual) < usual * 0.5]
    lost = int(np.maximum(np.round(steps / usual) - 1, 0).sum())
    return 1 / float(smooth.mean()), lost


def speak(words, aloud=True):
    print(f"  >> {words}", flush=True)
    if aloud and shutil.which("say"):
        subprocess.Popen(["say", words])


def prompts(sized, seconds):
    """(when, words) through the take, when the swing may start, and the take's length."""
    out, t = [], 0
    if sized:
        out += [(0, "Hold the board up, and keep it still"), (BOARD_S, "Board down")]
        t = BOARD_S + DOWN_S
    out += [(t, "Let the ribbon hang still"), (t + STILL_S, "Swing"), (t + STILL_S + seconds, "Stop")]
    return out, t + STILL_S, t + STILL_S + seconds + 0.5


def run_prompts(plan, aloud, hurry=False):
    start = time.monotonic()
    for when, words in plan:
        if not hurry:
            time.sleep(max(0.0, start + when - time.monotonic()))
        speak(words, aloud)


def to_mp4(raw, out, fps, frames):
    """The same pictures in a file other programs can open. Nothing is re-encoded."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", f"{fps:.4f}", "-i", str(raw), "-c", "copy", str(out)], check=True)
    count = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                            "-of", "csv=p=0", str(out)], check=True, capture_output=True, text=True).stdout.strip().strip(",")
    if int(count) != frames:
        raise SystemExit(f"The video has {count} frames but the Pi timed {frames}. Kept as {raw}; do not trust its times.")


def check(rig):
    sys.path.insert(0, str(PROGRAM.parent))
    from ribbon_cam import choose_mode, picture_size
    told = rig.ask("about")
    gap = clock_gap(rig)
    mode = choose_mode(told["modes"])
    fps = min(mode["fps"], 120)
    wide, high = picture_size(mode["size"], fps)
    print(f"{told['pi']}, camera {told['camera']}, {told['free_bytes'] / 1e9:.1f} GB free")
    print(f"  will film {wide} x {high} at {fps:.0f} frames a second")
    if told["camera"] in VIEW_AT_1M:
        full = max(m["crop_limits"][2] for m in told["modes"])
        across = VIEW_AT_1M[told["camera"]] * mode["crop_limits"][2] / full
        print(f"  sees about {across * 1.5:.1f} m across from 1.5 m away, {across * 2:.1f} m from 2 m (a guide; check the picture)")
    print(f"  clocks matched to within {gap['within_s'] * 1000:.1f} ms")
    for name in told["waiting"]:
        print(f"  still on the Pi, never fetched: ribbon-takes/{name}.h264")


def film(rig, args, sized):
    name = f"take-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    plan, swing_at, length = prompts(sized, args.seconds)
    before = clock_gap(rig)
    print(f"{name}: the camera is settling, about 5 seconds. Stay out of the way of the light.")
    asked = {"fps": args.fps, "shutter_us": round(1e6 / args.shutter)}
    if args.distance:
        asked["distance_m"] = args.distance
    rolling = rig.ask("record", name=name, seconds=length, **asked)["rolling"]
    run_prompts(plan, not args.quiet, args.hurry)
    got = rig.hear()
    after = clock_gap(rig)

    RUNS.mkdir(exist_ok=True)
    raw, video = RUNS / f"{name}.h264", RUNS / f"{name}.mp4"
    for _ in range(3):
        if rig.fetch(got["path"], raw) and hashlib.sha256(raw.read_bytes()).hexdigest() == got["sha256"]:
            break
    else:
        raise SystemExit(f"The video did not arrive whole. It is still on the Pi: {got['path']}")
    fps, lost = steadiness(got["times_us"])
    to_mp4(raw, video, fps, len(got["times_us"]))
    here = to_here(got["times_us"], before, after)
    # Frames are counted, not timed, by the reader: so start it at the frame nearest the word "Swing".
    first = int(np.searchsorted(np.asarray(got["times_us"]) / 1e6, rolling + swing_at))
    record = {"run_id": name, "kind": "take",
              "settings": {"pi": args.pi, "seconds": args.seconds, "camera": got["fixed"], "size": got["size"], "sensor_mode": got["sensor_mode"],
                           "tags_cm": [args.width_cm, args.height_cm, args.tag_cm]},
              "scores": {"frames": len(here), "fps": fps, "frames_lost": lost, "clock_within_s": max(before["within_s"], after["within_s"])},
              "swing_frame": first, "clock": {"before": before, "after": after}, "frame_times": [round(t, 6) for t in here.tolist()]}
    (RUNS / f"{name}.json").write_text(json.dumps(record))
    raw.unlink()
    rig.ask("forget", name=name)

    print(f"  {len(here)} frames at {fps:.1f} a second, {got['size'][0]} x {got['size'][1]}; shutter 1/{1e6 / got['fixed']['shutter_us']:.0f} s")
    print(f"  frame times good to {record['scores']['clock_within_s'] * 1000:.1f} ms on this computer's clock")
    if lost:
        print(f"  CHECK: {lost} frames were lost. Speeds near the gaps read low. If it keeps happening, try --fps {int(fps * 0.75)}")
    if got["fixed"]["light_share"] < 0.9:
        print(f"  CHECK: too dark, with {got['fixed']['light_share']:.0%} of the light wanted. Add a lamp.")
    if got["fixed"]["shutter_us"] > 1.2e6 / args.shutter:
        print("  CHECK: the shutter had to slow down for lack of light, so a fast tip will blur. Add a lamp.")
    if got["fixed"].get("focus_found") is False:
        print("  CHECK: the camera could not focus. Give --distance, metres from camera to ribbon.")
    print(f"  video: {video}")
    return video, fps, first / fps


def read(video, fps, start, args):
    command = [sys.executable, str(HERE / "reader.py"), str(video), "--fps", f"{fps:.4f}", "--from", f"{start:.4f}"]
    for flag in ("width_cm", "height_cm", "tag_cm", "marker_hue", "ribbon_hue"):
        value = getattr(args, flag)
        if value is not None:
            command += ["--" + flag.replace("_", "-"), *map(str, value if isinstance(value, list) else [value])]
    if args.no_view:
        command.append("--no-view")
    sys.stdout.flush()
    return subprocess.run(command).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pi", required=True, help="the Pi, as you would ssh to it (jesse@ribboncam), or: pretend")
    ap.add_argument("--check", action="store_true", help="say what the rig has and stop")
    ap.add_argument("--seconds", type=float, default=10, help="how long to swing")
    ap.add_argument("--fps", type=float, default=120, help="most frames a second to ask for; the camera may give fewer")
    ap.add_argument("--shutter", type=float, default=1000, help="1000 means 1/1000 of a second")
    ap.add_argument("--distance", type=float, help="camera to ribbon, metres: fixes the focus, for cameras that can")
    tags.add_sizes(ap)
    ap.add_argument("--marker-hue", type=int, nargs=2, metavar=("LO", "HI"), help="hue of the tip marker, as for reader.py")
    ap.add_argument("--ribbon-hue", type=int, nargs=2, metavar=("LO", "HI"), help="hue of the ribbon, as for reader.py")
    ap.add_argument("--quiet", action="store_true", help="show the prompts but do not say them")
    ap.add_argument("--no-view", action="store_true", help="do not open the viewer")
    ap.add_argument("--hurry", action="store_true", help=argparse.SUPPRESS)  # tests: do not wait between prompts
    args = ap.parse_args()
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("This needs ffmpeg: brew install ffmpeg")
    sized = bool(tags.measured(args)) if args.width_cm or args.height_cm or args.tag_cm else False
    if not 1 <= args.seconds <= 100:
        ap.error("--seconds should be 1 to 100")
    rig = Rig(args.pi)
    if args.check:
        check(rig)
        rig.close()
        return
    video, fps, start = film(rig, args, sized)
    rig.close()
    raise SystemExit(read(video, fps, start, args))


if __name__ == "__main__":
    main()
