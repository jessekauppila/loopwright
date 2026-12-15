"""The SO-101 model with the ribbon stick holder in place of the gripper's jaws.

    python ribbon/holder_model.py

Takes the print files in hardware/ribbon-stick-holder/stl/ (the holder, and
the gripper body with its fixed jaw cut off), and writes a copy of the public
arm model that uses them: data/so101/so101_ribbon.urdf. The viewer in jaw.py
draws this model when it exists. data/ is not kept in git, so run this again
after changing the holder.

The holder is drawn from the public simulation shapes and has not been printed.
"""
import pathlib

import numpy as np

from fetch_arms import urdf_path

STL = pathlib.Path(__file__).resolve().parent.parent / "hardware" / "ribbon-stick-holder" / "stl"
# print file (millimetres, in the stock part's own frame) -> the stock shape it replaces
SWAPS = {"stick-holder.stl": "moving_jaw_so101_v1.stl",
         "gripper-body-no-fixed-jaw.stl": "wrist_roll_follower_so101_v1.stl"}
RECORD = np.dtype([("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("extra", "<u2")])


def _to_metres(source, target):
    triangles = np.fromfile(source, dtype=RECORD, offset=84)
    if 84 + 50 * len(triangles) != source.stat().st_size:
        raise ValueError(f"{source} is not a binary STL; export it with --export-format binstl")
    triangles["corners"] *= 0.001
    with open(target, "wb") as f:
        f.write(b"ribbon stick holder, metres".ljust(80, b" "))
        f.write(np.uint32(len(triangles)).tobytes())
        f.write(triangles.tobytes())


def drop_crumbs(path, smallest=1.0):
    """Rewrite a binary STL without any loose piece under `smallest` cubic mm.

    Trimming the holder against the swept servo and body can leave a speck
    floating free of the part, which a slicer would try to print in mid air.
    Returns the number of pieces dropped.
    """
    path = pathlib.Path(path)
    triangles = np.fromfile(path, dtype=RECORD, offset=84)
    corners = triangles["corners"].astype(float)
    _, index = np.unique(np.round(corners.reshape(-1, 3), 3), axis=0, return_inverse=True)
    index = index.reshape(-1, 3)
    parent = np.arange(index.max() + 1)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b, c in index:
        root = find(a)
        parent[find(b)] = root
        parent[find(c)] = root
    piece = np.array([find(a) for a in index[:, 0]])
    volume = np.einsum("ij,ij->i", corners[:, 0], np.cross(corners[:, 1], corners[:, 2])) / 6
    keep = np.zeros(len(triangles), bool)
    dropped = 0
    for name in np.unique(piece):
        if abs(volume[piece == name].sum()) >= smallest:
            keep |= piece == name
        else:
            dropped += 1
    if dropped:
        with open(path, "wb") as f:
            f.write(b"ribbon stick holder".ljust(80, b" "))
            f.write(np.uint32(keep.sum()).tobytes())
            f.write(triangles[keep].tobytes())
    return dropped


def ribbon_urdf(rebuild=False):
    """Path to the arm model with the holder, built if needed. None if the parts are missing."""
    stock = urdf_path("so101")
    if not stock.exists() or not all((STL / name).exists() for name in SWAPS):
        return None
    out = stock.with_name("so101_ribbon.urdf")
    newest = max((STL / name).stat().st_mtime for name in SWAPS)
    if out.exists() and out.stat().st_mtime > newest and not rebuild:
        return out
    text = stock.read_text()
    for ours, theirs in SWAPS.items():
        name = "ribbon_" + ours.replace("-", "_")
        _to_metres(STL / ours, stock.parent / "assets" / name)
        assert theirs in text, theirs
        text = text.replace("assets/" + theirs, "assets/" + name)
    out.write_text(text)
    return out


if __name__ == "__main__":
    made = ribbon_urdf(rebuild=True)
    print(f"wrote {made}" if made else "missing the arm model or the holder's print files; nothing written")
