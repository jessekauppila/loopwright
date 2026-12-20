"""Read a ribbon video: where the stick tip is, the ribbon's line, and tip speed.

    python ribbon/reader.py clip.mov --fps 240 --width-cm 56 --from 6
    python ribbon/reader.py clip.mov --fps 240 --scale-m 0.6 --scale-px 410

The tip is found from a coloured marker on the end of the stick (red by
default). The ribbon is anything bright and strongly coloured that is not
the marker; its centre line is walked from the tip toward the tail. Writes
runs/<run id>.rrd, with the video and what was found drawn over it, and
runs/<run id>.json.

Two things the video cannot tell the reader, so you must:
- the scale. Best: hold up the printed sheet of tags first (see tags.py) and
  give its measured width (--width-cm); --from skips past it. Or give a known
  length and the pixels it spans (--scale-m and --scale-px); to find the
  pixels, run once without, then hover over the two ends in the viewer.
  With neither, speeds are in pixels a second.
- the real frame rate of slow-motion footage (--fps). A phone films at 240
  a second and saves the file to play at 30; the file only says 30.

Tested on clean fake videos only (see fake_video.py), not yet on footage.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys

import cv2
import numpy as np

import colours as colour
import tags

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
RED = [(0, 10), (170, 180)]  # hue ranges, on OpenCV's 0 to 180 scale
STEP = 8.0  # pixels between points of the centre line


def masks(frame, marker_hue=RED, ribbon_hue=None, min_colour=80, min_bright=80):
    """Which pixels are marker and which are ribbon. Two (height, width) bool arrays."""
    hue, colour, bright = cv2.split(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV))
    vivid = (colour >= min_colour) & (bright >= min_bright)
    is_marker = np.zeros(hue.shape, bool)
    for lo, hi in marker_hue:
        is_marker |= (hue >= lo) & (hue <= hi)
    marker = vivid & is_marker
    ribbon = vivid & ~is_marker
    if ribbon_hue:
        ribbon &= (hue >= ribbon_hue[0]) & (hue <= ribbon_hue[1])
    return marker, ribbon


def find_tip(marker, min_area=12):
    """Centre and radius of the largest marker-coloured blob, or (None, 0)."""
    n, _, stats, centres = cv2.connectedComponentsWithStats(marker.astype(np.uint8))
    if n < 2:
        return None, 0.0
    best = 1 + int(stats[1:, cv2.CC_STAT_AREA].argmax())
    area = stats[best, cv2.CC_STAT_AREA]
    if area < min_area:
        return None, 0.0
    return centres[best], float(np.sqrt(area / np.pi))


def centre_line(ribbon, tip, tip_radius):
    """Points along the ribbon from the tip to the tail, in pixels: (n, 2).

    Walks outward from the tip a step at a time, each time moving to the
    middle of the ribbon pixels that lie ahead. Looking only ahead carries
    it straight through places where the ribbon crosses itself. Where the
    ribbon runs along itself, or crosses at a shallow angle, it can take the
    wrong branch.
    """
    ys, xs = np.nonzero(ribbon)
    if len(xs) < 20:
        return np.empty((0, 2))
    pix = np.stack([xs, ys], axis=1).astype(float)
    width = 2 * cv2.distanceTransform(ribbon.astype(np.uint8), cv2.DIST_L2, 3).max()
    longest = 1.5 * len(pix) / max(width, 1.0)  # no line can be longer than the ribbon seen

    # First step: the ribbon pixels just outside the marker say which way it leaves.
    away = pix - tip
    dist = np.linalg.norm(away, axis=1)
    ring = (dist > tip_radius + 1) & (dist < tip_radius + STEP + 2)
    if not ring.any():
        return np.empty((0, 2))
    angles = np.arctan2(away[ring, 1], away[ring, 0])
    # Ribbon can pass the marker on more than one side when it loops back over
    # the tip. Walk from each side and keep the longest line.
    bins = np.bincount(((angles + np.pi) / (2 * np.pi) * 12).astype(int) % 12, minlength=12)
    best = np.empty((0, 2))
    for b in np.argsort(bins)[::-1][:3]:
        if bins[b] < 3:
            break
        main = (b + 0.5) / 12 * 2 * np.pi - np.pi
        near = np.abs(np.angle(np.exp(1j * (angles - main)))) < np.pi / 4
        start = pix[ring][near].mean(axis=0)
        line = _walk(pix, np.asarray(tip, float), start, width, longest)
        if len(line) > len(best):
            best = line
    return best


def _walk(pix, tip, here, width, longest):
    heading = (here - tip) / np.linalg.norm(here - tip)
    line = [tip, here]
    travelled = np.linalg.norm(here - tip)
    headings = [heading, heading]
    reach = max(width, 4.0)
    while travelled < longest:
        away = pix - here
        dist = np.linalg.norm(away, axis=1)
        nxt = None
        # Look one step ahead, within 50 degrees and then within 110. If nothing is
        # there, look two and three steps straight ahead: the marker or the stick
        # can hide a short piece of ribbon.
        for step, widest in ((STEP, 0.64), (STEP, -0.34), (2 * STEP, 0.87), (3 * STEP, 0.87)):
            ring = (dist > step - 2.5) & (dist < step + 2.5)
            ahead = away[ring] @ heading / np.maximum(dist[ring], 1e-9)  # cosine of the angle off the heading
            pick = ahead > widest
            if pick.sum() >= 3:
                # Of the pixels ahead, keep those nearest the straightest one, so a
                # second strand in view does not pull the point off the ribbon.
                cand = pix[ring][pick]
                lead = cand[ahead[pick].argmax()]
                nxt = cand[np.linalg.norm(cand - lead, axis=1) < reach].mean(axis=0)
                break
        if nxt is None:
            break
        new_heading = (nxt - here) / np.linalg.norm(nxt - here)
        # Stop if this is ribbon already walked, along its own line: the tail has
        # ended on or beside the ribbon. A true crossing is passed at an angle.
        old, old_headings = np.array(line[:-5]), np.array(headings[:-5])
        if len(old) and ((np.linalg.norm(old - nxt, axis=1) < reach) & (np.abs(old_headings @ new_heading) > 0.8)).any():
            break
        heading = new_heading
        travelled += np.linalg.norm(nxt - here)
        here = nxt
        line.append(here)
        headings.append(heading)
    return np.array(line)


def speed_of(points, fps):
    """Speed along a track of points, in the points' units a second.

    Uses two frames either side of each one, which evens out a pixel of
    jitter. Frames with no point, and their neighbours, give nan.
    """
    points = np.asarray(points, float)
    out = np.full(len(points), np.nan)
    if len(points) >= 5:
        rate = (2 * (points[4:] - points[:-4]) + (points[3:-1] - points[1:-3])) / 10 * fps
        out[2:-2] = np.linalg.norm(rate, axis=1)
    return out


def read_frames(frames, fps, metres_per_pixel=None, on_frame=None, **colours):
    """Read every frame. `frames` is any run of BGR images.

    Returns a dict of per-frame results: tip_px (nan where the marker was
    not found), tip_found, centre_px (a list of (n, 2) arrays), tip_speed
    and ribbon_length_m (metres, or pixels if no scale was given), and a
    summary.
    """
    scale = 1.0 if metres_per_pixel is None else metres_per_pixel  # or the map from a sheet of tags
    tips, lines = [], []
    for i, frame in enumerate(frames):
        marker, ribbon = masks(frame, **colours)
        tip, radius = find_tip(marker)
        line = centre_line(ribbon, tip, radius) if tip is not None else np.empty((0, 2))
        tips.append(tip if tip is not None else [np.nan, np.nan])
        lines.append(line)
        if on_frame:
            on_frame(i, frame, tip, line)
    tips = np.array(tips, float).reshape(-1, 2)
    found = ~np.isnan(tips[:, 0]) if len(tips) else np.zeros(0, bool)
    speed = speed_of(tags.to_plane(tips, scale), fps)
    length = np.array([np.linalg.norm(np.diff(tags.to_plane(l, scale), axis=0), axis=1).sum() if len(l) > 1 else np.nan
                       for l in lines])
    known = speed[~np.isnan(speed)]
    unit = "px" if metres_per_pixel is None else "m"
    summary = {
        "frames": int(len(tips)), "frames_with_tip": int(found.sum()), "fps": float(fps),
        "metres_per_pixel": np.asarray(metres_per_pixel).tolist() if np.ndim(metres_per_pixel) else metres_per_pixel, "units": unit,
        f"tip_speed_median_{unit}_s": float(np.median(known)) if len(known) else None,
        f"tip_speed_fast_{unit}_s": float(np.percentile(known, 95)) if len(known) else None,
        f"ribbon_length_median_{unit}": float(np.nanmedian(length)) if (~np.isnan(length)).any() else None,
    }
    return {"tip_px": tips, "tip_found": found, "centre_px": lines, "tip_speed": speed,
            "ribbon_length_m": length, "summary": summary}


def video_frames(path, start_frame=0, count=None):
    video = cv2.VideoCapture(str(path))
    i = 0
    while count is None or i < start_frame + count:
        if not video.grab():
            break
        if i >= start_frame:
            ok, frame = video.retrieve()
            if not ok:
                break
            yield frame
        i += 1
    video.release()


def file_fps(path):
    video = cv2.VideoCapture(str(path))
    fps = video.get(cv2.CAP_PROP_FPS)
    video.release()
    return fps


def read_video(path, metres_per_pixel=None, fps=None, on_frame=None, start=0.0, **colours):
    """Read a video file, from `start` real seconds in. `fps` overrides the file's own rate (see the top of this file)."""
    if not pathlib.Path(path).exists():
        raise FileNotFoundError(path)
    fps = fps or file_fps(path)
    return read_frames(video_frames(path, int(round(start * fps))), fps, metres_per_pixel, on_frame, **colours)


def main():
    import rerun as rr
    import rerun.blueprint as rrb

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("--fps", type=float, help="real frames a second when filmed (slow motion: 120 or 240)")
    ap.add_argument("--scale-m", type=float, help="a known length in the shot, metres")
    ap.add_argument("--scale-px", type=float, help="the pixels that length spans")
    ap.add_argument("--width-cm", type=float, help="take the scale from the sheet of tags in the clip: its measured width across the tags")
    ap.add_argument("--from", dest="start", type=float, default=0.0, help="start reading this many real seconds in")
    ap.add_argument("--marker-hue", type=int, nargs=2, metavar=("LO", "HI"),
                    help="hue of the tip marker, 0 to 180 (default: red)")
    ap.add_argument("--ribbon-hue", type=int, nargs=2, metavar=("LO", "HI"),
                    help="hue of the ribbon, 0 to 180 (default: any strong colour but the marker's)")
    ap.add_argument("--no-view", action="store_true", help="write the files but do not open the viewer")
    args = ap.parse_args()
    if (args.scale_m is None) != (args.scale_px is None):
        ap.error("give both --scale-m and --scale-px, or neither")
    if args.width_cm and args.scale_m:
        ap.error("give --width-cm or --scale-m, not both")
    mpp = args.scale_m / args.scale_px if args.scale_m else None
    fps = args.fps or file_fps(args.video)
    sheet = None
    if args.width_cm:
        try:
            mpp, sheet = tags.scale_of(args.video, fps, args.width_cm / 100)
        except ValueError as why:
            raise SystemExit(f"No scale: {why}")
        print(tags.words(sheet))
    unit = "px" if mpp is None else "m"
    colours = {}
    if args.marker_hue:
        colours["marker_hue"] = [tuple(args.marker_hue)]
    if args.ribbon_hue:
        colours["ribbon_hue"] = tuple(args.ribbon_hue)

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"read-{stamp}-{pathlib.Path(args.video).stem}"
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{run_id}.rrd"
    blueprint = rrb.Blueprint(
        rrb.Horizontal(
            rrb.Spatial2DView(origin="/video", name="Video, with what the reader found"),
            rrb.Vertical(
                rrb.TimeSeriesView(origin="/plots/tip_speed", name=f"Tip speed ({unit}/s)"),
                rrb.TimeSeriesView(origin="/plots/ribbon_length", name=f"Ribbon length seen ({unit})"),
                rrb.TextDocumentView(origin="/run", name="Run"),
            ),
            column_shares=[3, 2],
        ),
        collapse_panels=True,
    )
    rr.init("loopwright_ribbon_reader", recording_id=run_id)
    rr.save(path, default_blueprint=blueprint)

    def on_frame(i, frame, tip, line):
        rr.set_time("time", duration=i / fps)
        rr.log("video/frame", rr.Image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).compress(jpeg_quality=70))
        rr.log("video/tip", rr.Points2D([tip] if tip is not None else [], colors=colour.TIP, radii=5))
        rr.log("video/centre_line", rr.LineStrips2D([line] if len(line) > 1 else [], colors=colour.READ, radii=1.5))

    r = read_video(args.video, mpp, fps, on_frame, args.start, **colours)
    for i, (v, length) in enumerate(zip(r["tip_speed"], r["ribbon_length_m"])):
        rr.set_time("time", duration=i / fps)
        if not np.isnan(v):
            rr.log("plots/tip_speed", rr.Scalars(float(v)))
        if not np.isnan(length):
            rr.log("plots/ribbon_length", rr.Scalars(float(length)))
    settings = {"video": str(args.video), "fps_used": fps, "fps_in_file": file_fps(args.video),
                "scale_m": args.scale_m, "scale_px": args.scale_px, "from_s": args.start, "tags": sheet, **{k: list(v) for k, v in colours.items()}}
    doc = [f"# {run_id}", "", "Read from video. White: the tip, at the marker's centre. Green: the ribbon's line, walked from it.",
           "", "| | |", "| --- | --- |"]
    doc += [f"| {k} | {v} |" for k, v in {**settings, **r["summary"]}.items()]
    rr.log("run/summary", rr.TextDocument("\n".join(doc), media_type="text/markdown"), static=True)
    rr.disconnect()
    (RUNS / f"{run_id}.json").write_text(json.dumps(
        {"run_id": run_id, "kind": "video read", "settings": settings, "scores": r["summary"]}, indent=2))

    s = r["summary"]
    print(f"run {run_id}")
    print(f"  tip found in {s['frames_with_tip']} of {s['frames']} frames, at {fps:g} frames a second")
    if s[f"tip_speed_median_{unit}_s"] is not None:
        print(f"  tip speed: median {s[f'tip_speed_median_{unit}_s']:.2f}, fast {s[f'tip_speed_fast_{unit}_s']:.2f} {unit}/s")
    if mpp is None:
        print("  no scale given, so speeds are in pixels a second")
    print(f"  recording: {path}")
    if not args.no_view:
        rerun = pathlib.Path(sys.executable).parent / "rerun"
        subprocess.Popen([str(rerun), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
