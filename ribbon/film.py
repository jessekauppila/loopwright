"""Film an arm run with the camera Pi, under the run's own name.

    arm_dome.py PORT --figure eight ... --film jesse@ribboncam      the real Pi
    arm_dome.py PORT --figure eight ... --film pretend              no Pi: a drawn video, to try the plumbing

For each run the camera starts first, the arm starts LEAD_S after the first frame, and the camera runs TAIL_S past
the end, to see the ribbon settle. Beside runs/<run>.json this leaves runs/<run>.mp4 and runs/<run>-video.json: the
time of every frame on this computer's clock (time.monotonic), and the frame at which the arm started.

Filming never stops the arm. If the camera fails, it says so once and the runs carry on unfilmed: every call here
catches its own errors, because an error let out mid-run would cut the arm's torque.
"""
import hashlib
import json
import pathlib
import time

import numpy as np

import take

HERE = pathlib.Path(__file__).resolve().parent
LEAD_S, TAIL_S = 1.0, 2.0      # filmed before the arm starts and after it ends


class Camera:
    def __init__(self, pi, fps=120.0, shutter=1000.0, distance=None, out=None):
        self.pi, self.out, self.now = pi, pathlib.Path(out or HERE / "runs"), None
        self.asked = {"fps": fps, "shutter_us": round(1e6 / shutter)} | ({"distance_m": distance} if distance else {})
        try:
            self.rig = take.Rig(pi)
            take.check(self.rig)
        except (SystemExit, Exception) as e:
            self._lost(f"could not reach the camera ({e})")

    def _lost(self, why):
        print(f"  FILM: {why}. The runs carry on unfilmed.")
        self.rig, self.now = None, None

    def start(self, name, seconds):
        """Start filming `name`; returns when the camera has been rolling for LEAD_S. True if it is filming."""
        if not self.rig:
            return False
        try:
            before = take.clock_gap(self.rig)
            self.rig.ask("record", name=name, seconds=LEAD_S + seconds + TAIL_S, **self.asked)
            self.now = {"name": name, "before": before}
            time.sleep(LEAD_S)
            return True
        except (SystemExit, Exception) as e:
            self._lost(f"the camera did not start ({e})")
            return False

    def finish(self, started, stopped=None):
        """Wait for the take that start() began, fetch it, and write the video and its times. `started` is
        time.monotonic() as the arm's first command went out. Returns the video's path, or None."""
        if not (self.rig and self.now):
            return None
        name, before, self.now = self.now["name"], self.now["before"], None
        try:
            got = self.rig.hear()
            after = take.clock_gap(self.rig)
            self.out.mkdir(exist_ok=True)
            raw, video = self.out / f"{name}.h264", self.out / f"{name}.mp4"
            for _ in range(3):
                if self.rig.fetch(got["path"], raw) and hashlib.sha256(raw.read_bytes()).hexdigest() == got["sha256"]:
                    break
            else:
                raise RuntimeError(f"the video did not arrive whole; it is still on the Pi: {got['path']}")
            fps, lost = take.steadiness(got["times_us"])
            take.to_mp4(raw, video, fps, len(got["times_us"]))
            here = take.to_here(got["times_us"], before, after)
            within = max(before["within_s"], after["within_s"])
            record = {"run": name, "kind": "run video", "pi": self.pi, "camera": got["fixed"], "size": got["size"],
                      "sensor_mode": got["sensor_mode"], "fps": fps, "frames": len(here), "frames_lost": lost,
                      "clock_within_s": within, "arm_started_monotonic": started,
                      "arm_start_frame": int(np.searchsorted(here, started)), "stopped": stopped,
                      "clock": {"before": before, "after": after}, "frame_times": [round(t, 6) for t in here.tolist()]}
            (self.out / f"{name}-video.json").write_text(json.dumps(record))
            raw.unlink()
            self.rig.ask("forget", name=name)
            notes = [f"{lost} frames lost"] * bool(lost) + ["too dark"] * (got["fixed"].get("light_share", 1) < 0.9)
            print(f"       filmed: {len(here)} frames at {fps:.0f} a second, arm starts at frame {record['arm_start_frame']}, "
                  f"times good to {within * 1000:.1f} ms" + (" (CHECK: " + ", ".join(notes) + ")" if notes else ""))
            return video
        except (SystemExit, Exception) as e:
            self._lost(f"the video of {name} was not saved ({e})")
            return None

    def close(self):
        try:
            if self.rig:
                self.rig.close()
        except (SystemExit, Exception):
            pass
        self.rig = None
