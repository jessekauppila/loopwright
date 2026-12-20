"""A pretend camera Pi, so a take can be tried with no hardware: ribbon/take.py --pi pretend

It runs the real Pi program, on this computer, with the camera swapped for a
drawn one: a sheet of tags held up, put down, then a figure-eight at 2 m/s.
Its clock is wrong on purpose, as a real Pi's is.
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fake_video  # noqa: E402
import ribbon_cam  # noqa: E402
import tags  # noqa: E402

CLOCK_AHEAD = 12345.678
WIDTH, HEIGHT, PX_PER_M = 960, 720, 300.0
SPEED = 2.0
ribbon_cam.TAKES = pathlib.Path(os.environ.get("PRETEND_TAKES", HERE.parent.parent / "runs" / "pretend-pi"))


def scene(t, swing, swing_from, fps):
    if t < swing_from - 3:
        frame = np.full((HEIGHT, WIDTH, 3), 60, np.uint8)
        page = tags.sheet("poster-18x24in", dpi=round(PX_PER_M * 0.0254 * 10))
        page = cv2.resize(page, (round(page.shape[1] / 10), round(page.shape[0] / 10)), interpolation=cv2.INTER_AREA)
        y, x = (HEIGHT - page.shape[0]) // 2, (WIDTH - page.shape[1]) // 2
        frame[y:y + page.shape[0], x:x + page.shape[1]] = page[..., None]
        return frame
    return swing[min(max(0, int(round((t - swing_from) * fps))), len(swing) - 1)]


class PretendCamera:
    model = "pretend"

    def now(self):
        return time.monotonic() + CLOCK_AHEAD

    def modes(self):
        return [{"size": [WIDTH, HEIGHT], "fps": 60.0, "bit_depth": 8, "crop_limits": [0, 0, WIDTH, HEIGHT]}]

    def start(self, mode, size, fps, shutter_us, distance_m):
        return {"shutter_us": shutter_us, "gain": 1.0, "light_share": 1.0}

    def film(self, film, seconds, fps, rolling):
        """Drawn first, then given out, so a slow computer does not change it."""
        swing_from = float(os.environ.get("PRETEND_SWING_FROM", "14"))
        swing, _ = fake_video.make("figure-eight", 60, SPEED, seconds=max(1.0, seconds - swing_from), fps=round(fps))
        n, lost = round(seconds * fps), {int(i) for i in os.environ.get("PRETEND_LOST", "").split(",") if i}
        with tempfile.TemporaryDirectory() as tmp:
            raw = pathlib.Path(tmp) / "drawn.h264"
            make = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{WIDTH}x{HEIGHT}", "-r", f"{fps}", "-i", "-",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-bf", "0", "-pix_fmt", "yuv420p", "-f", "h264", str(raw)],
                stdin=subprocess.PIPE)
            for i in range(n):
                if i not in lost:
                    make.stdin.write(scene(i / fps, swing, swing_from, fps).tobytes())
            make.stdin.close()
            if make.wait():
                raise RuntimeError("ffmpeg could not draw the pretend video")
            data = raw.read_bytes()
        start = self.now()
        times = [round((start + i / fps) * 1e6) for i in range(n) if i not in lost]
        film.add(data, times[0])
        film.times[:] = times
        rolling()
        if not os.environ.get("PRETEND_HURRY"):
            time.sleep(seconds)

    def stop(self):
        pass


if __name__ == "__main__":
    ribbon_cam.serve(PretendCamera)
