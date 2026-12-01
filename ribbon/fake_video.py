"""Draw a fake ribbon video from the trailing-chain model, to test the reader.

    python ribbon/fake_video.py --pattern figure-eight --size 60 --speed 2

Writes runs/fake-<pattern>.mp4. Everything about it is known exactly: where
the tip is in each frame, the ribbon's shape and the scale. It is far
cleaner than phone footage: no blur, no hand, no uneven light.
"""
import argparse
import pathlib

import cv2
import numpy as np

from predict import predict

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
# Colours as OpenCV wants them: blue, green, red.
RIBBON, MARKER, STICK = (255, 200, 40), (40, 60, 255), (90, 90, 90)


def make(pattern="figure-eight", size_cm=60, speed=2.0, length=1.0, links=100, seconds=4.0,
         fps=120, ramp=1.0, width=960, height=720, px_per_m=300.0, noise=0.0, seed=0):
    """Frames of a ribbon swung in the given pattern, and the truth behind them.

    Returns (frames (T, height, width, 3) uint8, truth). truth holds, per
    frame, the tip and the ribbon's points in pixels, plus the tip speed in
    m/s and the scale.
    """
    r, _ = predict(pattern, size_cm, speed, length, links, seconds, fps, ramp)
    centre = np.array([width / 2, height * 0.4])

    def to_px(points):  # metres, y up -> pixels, y down
        return centre + np.asarray(points) * [px_per_m, -px_per_m]

    rng = np.random.default_rng(seed)
    hand = to_px([0.0, -0.9])  # where the stick is held, well below the pattern
    frames = np.zeros((len(r["t"]), height, width, 3), np.uint8)
    chains = to_px(r["chain"])
    for frame, chain in zip(frames, chains):
        cv2.line(frame, tuple(map(int, hand)), tuple(map(int, chain[0])), STICK, 3, cv2.LINE_AA)
        cv2.polylines(frame, [np.round(chain * 16).astype(np.int32)], False, RIBBON, 5, cv2.LINE_AA, shift=4)
        cv2.circle(frame, tuple(np.round(chain[0] * 16).astype(int)), 8 * 16, MARKER, -1, cv2.LINE_AA, shift=4)
        if noise:
            frame[:] = np.clip(frame + rng.normal(0, noise, frame.shape), 0, 255).astype(np.uint8)
    truth = {"t": r["t"], "tip_px": chains[:, 0], "ribbon_px": chains, "tip_speed": r["speed"],
             "px_per_m": px_per_m, "fps": fps, "length": length}
    return frames, truth


def write(frames, path, fps):
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, frames.shape[2:0:-1])
    for frame in frames:
        out.write(frame)
    out.release()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pattern", default="figure-eight")
    ap.add_argument("--size", type=float, default=60, help="pattern size across, cm")
    ap.add_argument("--speed", type=float, default=2.0, help="tip speed, m/s")
    args = ap.parse_args()
    frames, truth = make(args.pattern, args.size, args.speed)
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"fake-{args.pattern}.mp4"
    write(frames, path, truth["fps"])
    print(f"wrote {path}: {len(frames)} frames at {truth['fps']} a second, {truth['px_per_m']:g} pixels to the metre")
