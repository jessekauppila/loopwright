"""Draw what the models predict over a real clip, and measure how far off they are.

    python ribbon/compare.py clip.mov --fps 240 --scale-m 0.6 --scale-px 410 --length 0.6

The reader finds the stick tip and the ribbon's line in each frame (see
reader.py). The tip's track is then fed to both models, the trailing chain
and the physics ribbon, and their ribbons are drawn over the video beside
the one the reader found. The gap between them is the correction the models
need. Writes runs/<run id>.rrd and runs/<run id>.json.

The models only know where the tip went. They start from the ribbon as read
in the first frame, at rest, so the first moments of a clip that starts
mid-swing are wrong. Gaps are averaged from the point where the tip has
travelled two ribbon lengths.

Tested on clean fake videos only (see fake_video.py), not yet on footage.
"""
import argparse
import datetime
import json
import math
import pathlib
import subprocess
import sys

import cv2
import numpy as np

import colours as colour
from chain import trail
from physics import simulate
import tags
from reader import file_fps, read_frames, video_frames

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"


def to_metres(px, metres_per_pixel):
    """Pixels (y down) to metres (y up). metres_per_pixel may be the map from a sheet of tags."""
    return tags.to_plane(px, metres_per_pixel) * [1, -1]


def to_pixels(m, metres_per_pixel):
    return tags.from_plane(np.asarray(m, float) * [1, -1], metres_per_pixel)


def fill_gaps(track):
    """Fill frames where the tip was not found from the frames either side."""
    track = np.array(track, float)
    known = ~np.isnan(track[:, 0])
    if not known.any():
        raise ValueError("the tip marker was not found in any frame")
    at = np.arange(len(track))
    for c in range(2):
        track[:, c] = np.interp(at, at[known], track[known, c])
    return track


def along(line, n, length=None):
    """n + 1 points spaced evenly along a line. If `length` is longer than
    the line, the rest hangs straight down from its end."""
    line = np.asarray(line, float)
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    if length is not None and length > arc[-1]:
        line = np.vstack([line, line[-1] - [0.0, length - arc[-1]]])
        arc = np.append(arc, length)
    want = np.linspace(0.0, arc[-1] if length is None else length, n + 1)
    return np.stack([np.interp(want, arc, line[:, 0]), np.interp(want, arc, line[:, 1])], axis=-1)


def drive(tip, fps, length, first_line=None, chain_links=200, physics=None):
    """Run both models along a measured tip track (metres, one row a frame).

    first_line: the ribbon as read in the first frame, tip first, or None to
    start hanging. Returns (chain, physics ribbon), each (frames, points, 2).
    """
    physics = dict(physics or {})
    physics_links = physics.pop("links", 60)

    def start(links):
        if first_line is None or len(first_line) < 2:
            return None
        shape = along(first_line, links, length)
        return shape + (tip[0] - shape[0])

    # The chain needs tip steps of half a link or less, so the track is filled in.
    furthest = np.linalg.norm(np.diff(tip, axis=0), axis=1).max() if len(tip) > 1 else 0.0
    fine = max(1, math.ceil(furthest / (length / chain_links / 2)))
    at = np.arange((len(tip) - 1) * fine + 1) / fine
    frames = np.arange(len(tip))
    tip_fine = np.stack([np.interp(at, frames, tip[:, 0]), np.interp(at, frames, tip[:, 1])], axis=-1)
    chain = trail(tip_fine, length, chain_links, start(chain_links))[::fine]
    ribbon = simulate(tip, fps, length, links=physics_links, start=start(physics_links), **physics)
    return chain, ribbon


def line_gap(read, predicted):
    """Average distance from the points of the line the reader found to a
    predicted ribbon. One way only: the reader often loses the tail, and a
    prediction should not be marked down for ribbon the reader did not see."""
    if len(read) < 2:
        return np.nan
    dense = along(predicted, 400)
    return float(np.linalg.norm(read[:, None, :] - dense[None, :, :], axis=-1).min(axis=1).mean())


def compare(frames, fps, metres_per_pixel, length=None, chain_links=200, physics=None, **colours):
    """Read the frames, run both models on the tip track, and measure the gaps.

    Returns a dict: what the reader found (`read`), the two predicted
    ribbons in metres and in pixels, the gap of each from the read line per
    frame in mm, and the scores.
    """
    read = read_frames(frames, fps, metres_per_pixel, **colours)
    tip = to_metres(fill_gaps(read["tip_px"]), metres_per_pixel)
    lines = [to_metres(l, metres_per_pixel) if len(l) else np.empty((0, 2)) for l in read["centre_px"]]
    if length is None:
        length = read["summary"]["ribbon_length_median_m"]
        if length is None:
            raise ValueError("the ribbon was not found; give its length with --length")
    chain, ribbon = drive(tip, fps, length, lines[0], chain_links, physics)
    gap_chain = np.array([line_gap(l, c) for l, c in zip(lines, chain)]) * 1000
    gap_physics = np.array([line_gap(l, p) for l, p in zip(lines, ribbon)]) * 1000

    travelled = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(tip, axis=0), axis=1))])
    settled = (travelled >= 2 * length) & ~np.isnan(gap_chain)
    scores = {
        **read["summary"],
        "ribbon_length_used_m": float(length),
        "frames_with_line": int((~np.isnan(gap_chain)).sum()),
        "frames_scored": int(settled.sum()),
        "chain_gap_mm_mean": float(gap_chain[settled].mean()) if settled.any() else None,
        "physics_gap_mm_mean": float(gap_physics[settled].mean()) if settled.any() else None,
    }
    return {"read": read, "tip": tip, "chain": chain, "physics": ribbon,
            "chain_px": to_pixels(chain, metres_per_pixel), "physics_px": to_pixels(ribbon, metres_per_pixel),
            "gap_chain_mm": gap_chain, "gap_physics_mm": gap_physics, "scores": scores}


def main():
    import rerun as rr
    import rerun.blueprint as rrb

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("--fps", type=float, help="real frames a second when filmed (slow motion: 120 or 240)")
    ap.add_argument("--scale-m", type=float, help="a known length in the shot, metres")
    ap.add_argument("--scale-px", type=float, help="the pixels that length spans")
    ap.add_argument("--width-cm", type=float, help="instead: take the scale from the sheet of tags in the clip (see tags.py)")
    ap.add_argument("--length", type=float, help="ribbon length, m (default: the middle length the reader saw)")
    ap.add_argument("--from", dest="start", type=float, default=0.0, help="start this many real seconds in")
    ap.add_argument("--seconds", type=float, help="how many real seconds to use (default: to the end)")
    ap.add_argument("--links", type=int, default=200, help="links in the trailing chain (default 200)")
    ap.add_argument("--weight", type=float, default=80, help="physics: ribbon weight, grams a square metre (default 80)")
    ap.add_argument("--face-drag", type=float, default=1.5, help="physics: air drag on the ribbon's face (default 1.5)")
    ap.add_argument("--skin-drag", type=float, default=0.02, help="physics: air drag along the ribbon (default 0.02)")
    ap.add_argument("--marker-hue", type=int, nargs=2, metavar=("LO", "HI"),
                    help="hue of the tip marker, 0 to 180 (default: red)")
    ap.add_argument("--ribbon-hue", type=int, nargs=2, metavar=("LO", "HI"),
                    help="hue of the ribbon, 0 to 180 (default: any strong colour but the marker's)")
    ap.add_argument("--no-view", action="store_true", help="write the files but do not open the viewer")
    args = ap.parse_args()
    if not pathlib.Path(args.video).exists():
        ap.error(f"no such file: {args.video}")
    fps = args.fps or file_fps(args.video)
    sheet = None
    if args.width_cm and not (args.scale_m or args.scale_px):
        try:
            mpp, sheet = tags.scale_of(args.video, fps, args.width_cm / 100)
        except ValueError as why:
            raise SystemExit(f"No scale: {why}")
        print(tags.words(sheet))
    elif args.scale_m and args.scale_px and not args.width_cm:
        mpp = args.scale_m / args.scale_px
    else:
        ap.error("give --width-cm, or both --scale-m and --scale-px")
    first = int(round(args.start * fps))
    count = int(round(args.seconds * fps)) if args.seconds else None
    colours = {}
    if args.marker_hue:
        colours["marker_hue"] = [tuple(args.marker_hue)]
    if args.ribbon_hue:
        colours["ribbon_hue"] = tuple(args.ribbon_hue)
    physics = {"weight": args.weight, "face_drag": args.face_drag, "skin_drag": args.skin_drag}

    r = compare(video_frames(args.video, first, count), fps, mpp, args.length, args.links, physics, **colours)
    scores = r["scores"]

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"compare-{stamp}-{pathlib.Path(args.video).stem}"
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{run_id}.rrd"
    blueprint = rrb.Blueprint(
        rrb.Horizontal(
            rrb.Spatial2DView(origin="/video", name="Video: read (green), chain (pink), physics (yellow)"),
            rrb.Vertical(
                rrb.TimeSeriesView(origin="/plots/gap", name="Gap from the ribbon read (mm)"),
                rrb.TimeSeriesView(origin="/plots/tip_speed", name="Tip speed (m/s)"),
                rrb.TextDocumentView(origin="/run", name="Run"),
            ),
            column_shares=[3, 2],
        ),
        collapse_panels=True,
    )
    rr.init("loopwright_ribbon_compare", recording_id=run_id)
    rr.save(path, default_blueprint=blueprint)
    rr.log("plots/gap/chain", rr.SeriesLines(names="trailing chain", colors=colour.CHAIN), static=True)
    rr.log("plots/gap/physics", rr.SeriesLines(names="physics", colors=colour.PHYSICS), static=True)

    settings = {"video": str(args.video), "fps_used": fps, "fps_in_file": file_fps(args.video),
                "from_s": args.start, "seconds": args.seconds, "scale_m": args.scale_m,
                "scale_px": args.scale_px, "tags": sheet, "chain_links": args.links,
                "physics_weight_g_m2": args.weight, "physics_face_drag": args.face_drag,
                "physics_skin_drag": args.skin_drag, **{k: list(v) for k, v in colours.items()}}
    doc = [f"# {run_id}", "", "Green: the ribbon read from the video. Pink (trailing chain) and yellow (physics) are predicted from the tip's track alone. White: tip.",
           "", "| | |", "| --- | --- |"]
    doc += [f"| {k} | {v if not isinstance(v, float) else round(v, 3)} |" for k, v in {**settings, **scores}.items()]
    rr.log("run/summary", rr.TextDocument("\n".join(doc), media_type="text/markdown"), static=True)

    read = r["read"]
    for i, frame in enumerate(video_frames(args.video, first, count)):
        # Keep the recording a sensible size: nothing wider than 1280 is stored.
        shrink = min(1.0, 1280 / max(frame.shape[:2]))
        if shrink < 1.0:
            frame = cv2.resize(frame, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
        rr.set_time("time", duration=i / fps)
        rr.log("video/frame", rr.Image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).compress(jpeg_quality=70))
        line = read["centre_px"][i]
        rr.log("video/read", rr.LineStrips2D([line * shrink] if len(line) > 1 else [], colors=colour.READ, radii=1.5))
        rr.log("video/chain", rr.LineStrips2D([r["chain_px"][i] * shrink], colors=colour.CHAIN, radii=1.5))
        tip_px = read["tip_px"][i] * shrink
        rr.log("video/tip", rr.Points2D([] if np.isnan(tip_px[0]) else [tip_px], colors=colour.TIP, radii=4))
        rr.log("video/physics", rr.LineStrips2D([r["physics_px"][i] * shrink], colors=colour.PHYSICS, radii=1.5))
        if not np.isnan(r["gap_chain_mm"][i]):
            rr.log("plots/gap/chain", rr.Scalars(float(r["gap_chain_mm"][i])))
            rr.log("plots/gap/physics", rr.Scalars(float(r["gap_physics_mm"][i])))
        if not np.isnan(read["tip_speed"][i]):
            rr.log("plots/tip_speed", rr.Scalars(float(read["tip_speed"][i])))
    rr.disconnect()
    (RUNS / f"{run_id}.json").write_text(json.dumps(
        {"run_id": run_id, "kind": "prediction against video", "settings": settings, "scores": scores}, indent=2))

    print(f"run {run_id}")
    print(f"  tip found in {scores['frames_with_tip']} of {scores['frames']} frames; "
          f"ribbon line read in {scores['frames_with_line']}; {scores['frames_scored']} scored")
    for k in ("chain_gap_mm_mean", "physics_gap_mm_mean"):
        print(f"  {k}: {scores[k] if scores[k] is None else round(scores[k], 1)}")
    print(f"  recording: {path}")
    if not args.no_view:
        rerun = pathlib.Path(sys.executable).parent / "rerun"
        subprocess.Popen([str(rerun), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
