"""The camera rig's side of a take. Runs on the Pi; ribbon/take.py on the Mac starts it.

You do not install this: take.py copies it over and runs it over SSH for each
take, and it ends when the connection does. It needs only Raspberry Pi OS's
own picamera2 (sudo apt install -y python3-picamera2).

One JSON request a line comes in, and JSON answers go out:
    {"do": "clock"}                    the Pi's clock now, the clock its frames are timed on
    {"do": "about"}                    which Pi, camera, modes and space
    {"do": "record", "name": ..., "seconds": ...}   "rolling" at the first frame, then the report
    {"do": "forget", "name": ...}      remove a take, once the Mac has it
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys
import threading
import time

TAKES = pathlib.Path.home() / "ribbon-takes"
# What the Pi 3's and Zero 2's video chip is rated to encode: 16 x 16 pixel blocks a second.
BLOCKS = 245760
LONGEST_S = 120
SPARE_BYTES = 300_000_000  # leave the card this much room


def choose_mode(modes, fastest=120, enough=55):
    """The sensor mode with the widest view that is still fast enough; then the fastest, then the sharpest.

    A camera's quickest mode often sees only the middle of the picture, and
    the swing has to fit."""
    modes = [m for m in modes if "crop_limits" in m]
    if not modes:
        raise RuntimeError("this camera lists no usable modes")
    quick = [m for m in modes if m["fps"] >= enough] or [max(modes, key=lambda m: m["fps"])]
    return max(quick, key=lambda m: (m["crop_limits"][2] * m["crop_limits"][3], min(m["fps"], fastest),
                                     m["size"][0], -m["bit_depth"]))


def picture_size(size, fps):
    """The biggest picture of this shape the Pi can encode at this rate, never bigger than the sensor gives."""
    for wide in range(min(size[0], 1920) // 32 * 32, 0, -32):
        high = round(wide * size[1] / size[0] / 2) * 2
        if high <= 1088 and -(-wide // 16) * -(-high // 16) * fps <= BLOCKS:
            return wide, high
    raise RuntimeError("no picture size fits")


def exposure(light, most_gain, shutter_us=1000, slowest_us=4000):
    """Shutter and gain for as much light as the camera's own choice gave (shutter in us x gain).

    Short first, to stop the tip blurring. If the gain runs out, a slower
    shutter; if that runs out too, a dark picture. Returns the share of the light got."""
    shutter = min(max(shutter_us, light / most_gain), slowest_us)
    gain = min(max(light / shutter, 1.0), most_gain)
    return int(shutter), gain, min(1.0, shutter * gain / light)


class Film:
    """Writes the encoded video, and keeps the time of each frame and a checksum."""

    def __init__(self, path):
        self.file, self.sum, self.times, self.bytes = open(path, "wb"), hashlib.sha256(), [], 0
        self.first = threading.Event()

    def add(self, data, time_us):
        self.file.write(data)
        self.sum.update(data)
        self.bytes += len(data)
        self.times.append(time_us)
        self.first.set()

    def close(self):
        self.file.close()


class PiCamera:
    """The real camera, by picamera2."""

    def __init__(self):
        os.environ.setdefault("LIBCAMERA_LOG_LEVELS", "*:ERROR")
        try:
            from picamera2 import Picamera2
        except ImportError:
            raise RuntimeError("picamera2 is missing. On the Pi: sudo apt install -y python3-picamera2")
        found = Picamera2.global_camera_info()
        if not found:
            raise RuntimeError("no camera found. Turn the Pi off, reseat the ribbon cable at both ends, and start it again")
        self.model = found[0]["Model"]
        self.cam = Picamera2()

    def now(self):
        return time.clock_gettime(time.CLOCK_BOOTTIME)

    def modes(self):
        return [{"size": list(m["size"]), "fps": m["fps"], "bit_depth": m["bit_depth"], "crop_limits": list(m["crop_limits"])}
                for m in self.cam.sensor_modes if "crop_limits" in m]

    def start(self, mode, size, fps, shutter_us, distance_m):
        """Let the camera settle by itself, then hold everything it chose. Returns what was fixed."""
        cam, frame_us = self.cam, round(1e6 / fps)
        cam.configure(cam.create_video_configuration(
            main={"size": tuple(size), "format": "YUV420"}, buffer_count=6,
            sensor={"output_size": tuple(mode["size"]), "bit_depth": mode["bit_depth"]},
            controls={"FrameDurationLimits": (frame_us, frame_us)}))
        cam.start()
        fixed = {}
        if "LensPosition" in cam.camera_controls:
            from libcamera import controls
            if not distance_m:
                fixed["focus_found"] = bool(cam.autofocus_cycle())
            lens = 1 / distance_m if distance_m else cam.capture_metadata()["LensPosition"]
            cam.set_controls({"AfMode": controls.AfModeEnum.Manual, "LensPosition": lens})
            fixed["focus_m"] = round(1 / lens, 2) if lens else None
        time.sleep(2)
        seen = cam.capture_metadata()
        shutter, gain, share = exposure(seen["ExposureTime"] * seen["AnalogueGain"] * seen.get("DigitalGain", 1.0),
                                        cam.camera_controls["AnalogueGain"][1], shutter_us)
        held = {"AeEnable": False, "ExposureTime": shutter, "AnalogueGain": gain}
        if "ColourGains" in seen:  # not on a camera without colour
            held.update(AwbEnable=False, ColourGains=seen["ColourGains"])
        cam.set_controls(held)
        time.sleep(0.5)
        got = cam.capture_metadata()
        return {**fixed, "shutter_us": got["ExposureTime"], "gain": round(got["AnalogueGain"], 2), "light_share": round(share, 2)}

    def film(self, film, seconds, fps, rolling):
        from picamera2.encoders import H264Encoder
        from picamera2.outputs import Output

        class Keep(Output):
            def outputframe(self, frame, keyframe=True, timestamp=None, packet=None, audio=False):
                film.add(bytes(frame), encoder.firsttimestamp + timestamp)

        encoder = H264Encoder(bitrate=16_000_000, framerate=fps, iperiod=round(fps / 2))
        self.cam.start_encoder(encoder, Keep())
        try:
            if not film.first.wait(5):
                raise RuntimeError("the camera started but sent no frames")
            rolling()
            time.sleep(seconds)
        finally:
            self.cam.stop_encoder()

    def stop(self):
        self.cam.stop()


def read_first(*paths):
    for path in paths:
        try:
            return pathlib.Path(path).read_text().strip("\0\n ")
        except OSError:
            pass
    return None


def about(camera):
    modes = camera.modes()
    return {"pi": read_first("/proc/device-tree/model") or "not a Pi", "camera": camera.model, "modes": modes,
            "free_bytes": free_space(), "waiting": sorted(p.stem for p in TAKES.glob("*.h264"))}


def free_space():
    TAKES.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(TAKES).free


def path_of(name):
    if not re.fullmatch(r"[\w-]+", name):
        raise RuntimeError(f"not a take's name: {name!r}")
    return TAKES / f"{name}.h264"


def record(camera, ask, say):
    path, seconds = path_of(ask["name"]), float(ask["seconds"])
    if not 0 < seconds <= LONGEST_S:
        raise RuntimeError(f"a take can be up to {LONGEST_S} seconds")
    if free_space() < SPARE_BYTES:
        raise RuntimeError(f"the Pi's card is nearly full. Old takes are in {TAKES}")
    if path.exists():
        raise RuntimeError(f"there is already a take called {ask['name']}")
    mode = choose_mode(camera.modes(), ask.get("fps", 120))
    fps = min(mode["fps"], ask.get("fps", 120))
    size = picture_size(mode["size"], fps)
    fixed = camera.start(mode, size, fps, ask.get("shutter_us", 1000), ask.get("distance_m"))
    film = Film(path)
    try:
        camera.film(film, seconds, fps, lambda: say({"rolling": film.times[0] / 1e6}))
    finally:
        film.close()
        camera.stop()
    return {"path": str(path), "bytes": film.bytes, "sha256": film.sum.hexdigest(), "times_us": film.times,
            "fps_asked": fps, "size": size, "sensor_mode": mode, "fixed": fixed}


def serve(open_camera, asks=sys.stdin):
    """Answer requests until the Mac hangs up."""
    out = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)  # anything a library prints goes to stderr, out of the answers' way
    camera = None

    def say(answer):
        print(json.dumps(answer), file=out, flush=True)

    for line in asks:
        try:
            ask = json.loads(line)
            if camera is None:
                camera = open_camera()
            if ask["do"] == "clock":
                say({"now": camera.now()})
            elif ask["do"] == "about":
                say(about(camera))
            elif ask["do"] == "record":
                say(record(camera, ask, say))
            elif ask["do"] == "forget":
                path_of(ask["name"]).unlink()
                say({"forgotten": ask["name"]})
            else:
                raise RuntimeError(f"unknown request {ask['do']!r}")
        except BrokenPipeError:
            return
        except Exception as why:
            say({"error": f"{why}" if isinstance(why, RuntimeError) else f"{type(why).__name__}: {why}"})


if __name__ == "__main__":
    serve(PiCamera)
