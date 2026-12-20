"""The scale of a clip, from a printed sheet of four ArUco tags held where the ribbon swings.

    python ribbon/tags.py --print            write the sheets to print, in runs/
    python ribbon/tags.py clip.mov --width-cm 56 --fps 240      check what a clip's sheet says

Hold the sheet still for three seconds in the plane the ribbon will move in,
flat to that plane, then put it down and swing. The reader finds the tags and
works out where every pixel lies on that plane, in metres. That also takes out
a camera that is not quite square to it. The camera must not move afterwards.

Four separate stickers on a board do as well: give the height and the size of
a tag too (--height-cm, --tag-cm), since you chose where they went.

Printers change sizes, so measure the printed sheet: --width-cm is from the
left edge of the left tags to the right edge of the right ones.

Anything nearer or further than the sheet was held reads too big or too small:
5 cm in 1.2 m is 4 percent. Lens bending is not corrected.
"""
import argparse
import pathlib

import cv2
import numpy as np

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
TAGS = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
# The full-size sheet, cm. Tags 0 and 1 on top, 2 and 3 below.
TAG, ACROSS, DOWN = 14.0, 42.0, 27.0
WIDTH = ACROSS + TAG
SHEETS = {"poster-18x24in": (60.96, 45.72, 1.0), "letter": (27.94, 21.59, 0.45)}  # paper, and the size of the pattern on it
STICKER = 16.0  # a tag on its own letter-size sticker, cm
STILL_S, LOOK_S = 0.5, 20.0  # how long the sheet must be still, and how far into the clip to look


def corners(size):
    """Where the 16 tag corners are on the sheet, metres from its middle, y down: (4, 4, 2).

    size: the width across the tags of the printed sheet, or (width, height,
    tag) for stickers on a board; all outside edge to outside edge, metres."""
    wide, high, tag = size if np.ndim(size) else np.array([WIDTH, DOWN + TAG, TAG]) * size / WIDTH
    middle = np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]]) * [(wide - tag) / 2, (high - tag) / 2]
    square = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * tag / 2
    return middle[:, None] + square[None]


def measured(args):
    """The size asked for on the command line, metres."""
    if not (args.height_cm or args.tag_cm):
        return args.width_cm / 100
    if not (args.height_cm and args.tag_cm and args.width_cm):
        raise SystemExit("For separate stickers give all three: --width-cm, --height-cm and --tag-cm")
    if args.width_cm < 2 * args.tag_cm or args.height_cm < 2 * args.tag_cm:
        raise SystemExit("The width and height are across both tags, outside edge to outside edge")
    return args.width_cm / 100, args.height_cm / 100, args.tag_cm / 100


def add_sizes(ap):
    ap.add_argument("--width-cm", type=float, help="the sheet of tags in the clip sets the scale: left edge of the left tags to right edge of the right")
    ap.add_argument("--height-cm", type=float, help="for separate stickers: top edge of the top tags to bottom edge of the bottom ones")
    ap.add_argument("--tag-cm", type=float, help="for separate stickers: one tag, edge to edge")


def sheet(kind, dpi=300):
    """A sheet ready to print, as a black and white picture."""
    wide, high, size = SHEETS[kind]
    px = dpi / 2.54
    page = np.full((round(high * px), round(wide * px)), 255, np.uint8)
    for i, square in enumerate(corners(WIDTH * size / 100)):
        x0, y0 = np.round((square[0] * 100 + [wide / 2, high / 2]) * px).astype(int)
        x1, y1 = np.round((square[2] * 100 + [wide / 2, high / 2]) * px).astype(int)
        tag = cv2.aruco.generateImageMarker(TAGS, i, 6)
        page[y0:y1, x0:x1] = cv2.resize(tag, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
    words = [f"Print at actual size (100%). Tags should span {WIDTH * size:.1f} cm, left edge to right edge.",
             "Measure that and give it to the reader as --width-cm. This side up."]
    for k, line in enumerate(words):
        scale = wide * px / 1900
        (w, h), _ = cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, scale, max(1, round(scale * 1.5)))
        cv2.putText(page, line, (round((wide * px - w) / 2), round(high * px / 2 + (k - 0.3) * h * 2.2)),
                    cv2.FONT_HERSHEY_SIMPLEX, scale, 0, max(1, round(scale * 1.5)), cv2.LINE_AA)
    return page


def sticker(i, dpi=300):
    """One tag on a letter page, with a square to cut round: its white border must stay."""
    px = dpi / 2.54
    page = np.full((round(27.94 * px), round(21.59 * px)), 255, np.uint8)
    side, cut = round(STICKER * px), round((STICKER + 5) * px)
    x, y = (page.shape[1] - side) // 2, round(3.5 * px)
    page[y:y + side, x:x + side] = cv2.resize(cv2.aruco.generateImageMarker(TAGS, i, 6), (side, side), interpolation=cv2.INTER_NEAREST)
    edge = (cut - side) // 2
    cv2.rectangle(page, (x - edge, y - edge), (x + side + edge, y + side + edge), 0, 2)
    where = ["top left", "top right", "bottom left", "bottom right"][i]
    for k, line in enumerate((f"Tag {i}: goes {where}, this way up.", f"Black square should measure {STICKER:.1f} cm. Cut on the thin line; keep the white border.")):
        cv2.putText(page, line, (x - edge, y + side + edge + round((1.2 + k) * px)), cv2.FONT_HERSHEY_SIMPLEX, 1.5, 0, 3, cv2.LINE_AA)
    return page


def detector():
    how = cv2.aruco.DetectorParameters()
    how.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(TAGS, how)


def find(frame, seeing):
    """The four tags' corners in a picture, (4, 4, 2), or None unless each is seen exactly once."""
    squares, ids, _ = seeing.detectMarkers(frame)
    if ids is None:
        return None
    ids = ids.ravel().tolist()
    if any(ids.count(i) != 1 for i in range(4)):
        return None
    return np.array([squares[ids.index(i)][0] for i in range(4)], float)


def to_plane(points, scale):
    """Pixels to metres, y down. scale is metres to a pixel, or the 3 x 3 map from a sheet of tags."""
    points = np.asarray(points, float)
    if np.ndim(scale) != 2:
        return points * scale
    flat = np.concatenate([points, np.ones(points.shape[:-1] + (1,))], axis=-1) @ np.asarray(scale).T
    return flat[..., :2] / flat[..., 2:]


def from_plane(points, scale):
    """Metres, y down, back to pixels."""
    return to_plane(points, np.linalg.inv(scale)) if np.ndim(scale) == 2 else np.asarray(points, float) / scale


def map_from(seen, size):
    """The map from pixels to metres on the sheet's plane, and how far to trust it."""
    real = corners(size)
    plane, _ = cv2.findHomography(seen.reshape(-1, 2), real.reshape(-1, 2))
    if plane is None:
        raise ValueError("the tags were found but do not make a flat sheet")
    miss = np.linalg.norm(to_plane(seen, plane) - real, axis=-1)
    middle = from_plane(np.zeros(2), plane)
    # Turn the map so that level in the picture is level in metres, however the sheet was tipped.
    step = to_plane(middle + [1.0, 0.0], plane) - to_plane(middle, plane)
    turn = np.arctan2(step[1], step[0])
    c, s = np.cos(-turn), np.sin(-turn)
    plane = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ plane
    jac = np.stack([to_plane(middle + d, plane) - to_plane(middle - d, plane) for d in np.eye(2) * 0.5], axis=1)
    big, small = np.linalg.svd(jac, compute_uv=False)
    return plane, {
        "metres_per_pixel": float(np.sqrt(big * small)),
        "tag_px": float(np.linalg.norm(seen - np.roll(seen, 1, axis=1), axis=-1).mean()),
        "turned_deg": float(np.degrees(np.arccos(min(1.0, small / big)))),
        "corner_error_mm": float(np.sqrt((miss ** 2).mean()) * 1000),
    }


def scale_from(frames, fps, size):
    """The map from pixels to metres, from the stillest half second of the sheet.

    frames: pairs of (frame number, picture). Returns (map, report)."""
    seeing, seen = detector(), []
    for i, frame in frames:
        found = find(frame, seeing)
        if found is not None:
            seen.append((i / fps, found))
    best = None
    for k, (start, _) in enumerate(seen):
        run = [s for s in seen[k:] if s[0] <= start + STILL_S + 1e-9]
        if len(run) < 4 or run[-1][0] - start < STILL_S * 0.8:
            continue
        # Steady means seen throughout, not once at each end.
        if np.diff([t for t, _ in run]).max() > STILL_S / 3:
            continue
        stack = np.array([c for _, c in run])
        moved = float(np.linalg.norm(stack - stack.mean(axis=0), axis=-1).max())
        if best is None or moved < best[0]:
            best = moved, start, stack.mean(axis=0)
    if best is None:
        raise ValueError(f"all four tags were never seen together for half a second (seen in {len(seen)} of the frames looked at)")
    moved, start, mean = best
    plane, report = map_from(mean, size)
    return plane, {**report, "held_at_s": float(start), "moved_px": moved, "size_cm": (np.array(size) * 100).tolist()}


def some_frames(path, fps, seconds=LOOK_S):
    """About 25 pictures a second from the start of a clip, with their numbers."""
    video, every = cv2.VideoCapture(str(path)), max(1, round(fps / 25))
    for i in range(int(seconds * fps)):
        if not video.grab():
            break
        if i % every == 0:
            ok, frame = video.retrieve()
            if ok:
                yield i, frame
    video.release()


def scale_of(path, fps, size):
    return scale_from(some_frames(path, fps), fps, size)


def words(report):
    """What the sheet said, and anything wrong with it."""
    out = [f"tags: {1 / report['metres_per_pixel']:.0f} pixels to the metre, from the sheet held at {report['held_at_s']:.1f} s"]
    if report["turned_deg"] > 12:
        out.append(f"  CHECK: the sheet was about {report['turned_deg']:.0f} degrees from square to the camera. That is right only if the swing was too.")
    if report["moved_px"] > 3:
        out.append(f"  CHECK: the sheet moved {report['moved_px']:.0f} pixels while it was read. Hold it stiller.")
    if report["corner_error_mm"] > 3:
        out.append(f"  CHECK: the corners are {report['corner_error_mm']:.0f} mm out from a flat sheet. Is the board bent, or a sticker or a measurement out?")
    if report["tag_px"] < 30:
        out.append(f"  CHECK: the tags are only {report['tag_px']:.0f} pixels across. Use the bigger sheet or come closer.")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video", nargs="?")
    ap.add_argument("--print", action="store_true", help="write the sheets to print")
    add_sizes(ap)
    ap.add_argument("--fps", type=float, help="real frames a second when filmed")
    args = ap.parse_args()
    if args.print:
        from PIL import Image
        RUNS.mkdir(exist_ok=True)
        for kind in SHEETS:
            path = RUNS / f"tags-{kind}.pdf"
            Image.fromarray(sheet(kind)).convert("1", dither=Image.Dither.NONE).save(path, resolution=300)
            print(f"wrote {path}")
        pages = [Image.fromarray(sticker(i)).convert("1", dither=Image.Dither.NONE) for i in range(4)]
        path = RUNS / "tags-stickers-letter.pdf"
        pages[0].save(path, resolution=300, save_all=True, append_images=pages[1:])
        print(f"wrote {path}")
    elif args.video and args.width_cm:
        from reader import file_fps
        _, report = scale_of(args.video, args.fps or file_fps(args.video), measured(args))
        print(words(report))
    else:
        ap.error("give --print, or a clip and --width-cm")


if __name__ == "__main__":
    main()
