"""The SO-101 model with a ribbon stick holder in place of the gripper's jaws.

    python ribbon/holder_model.py          the second holder (fork, hose clamps, pointed collet)
    python ribbon/holder_model.py v1       the first holder (bolted clamp)

Takes the holder's shapes from hardware/, and the gripper body with its fixed
jaw cut off, and writes a copy of the public arm model that uses them:
data/so101/so101_ribbon_v2.urdf. The viewer in jaw.py draws this model when it
exists. data/ is not kept in git, so run this again after changing a holder.

Both holders are drawn from the public simulation shapes. The first has been
printed but not fitted; the second has not been printed.
"""
import collections
import pathlib
import sys

import numpy as np

from fetch_arms import urdf_path

HARDWARE = pathlib.Path(__file__).resolve().parent.parent / "hardware"
STL = HARDWARE / "ribbon-stick-holder" / "stl"
V2 = HARDWARE / "ribbon-stick-holder-v2" / "ref"
BODY = STL / "gripper-body-no-fixed-jaw.stl"
# What stands in for the moving jaw: files in millimetres, in the stock jaw's own frame. For the
# second holder that is the fork, the collet, and the two hose clamps (cut out of the file that also
# holds a stick, which the viewer draws itself).
JAW = {"v1": [STL / "stick-holder.stl"], "v2": [V2 / "fork.stl", V2 / "collet.stl", V2 / "extras.stl"]}
STOCK_JAW, STOCK_BODY = "moving_jaw_so101_v1.stl", "wrist_roll_follower_so101_v1.stl"
RECORD = np.dtype([("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("extra", "<u2")])


def _read(source):
    triangles = np.fromfile(source, dtype=RECORD, offset=84)
    if 84 + 50 * len(triangles) != source.stat().st_size:
        raise ValueError(f"{source} is not a binary STL; export it with --export-format binstl")
    if source.name == "extras.stl":  # keep the clamps, drop the stick beyond the nose
        triangles = triangles[triangles["corners"][:, :, 1].min(axis=1) > -68.0]
    return triangles


def _to_metres(sources, target):
    triangles = np.concatenate([_read(s) for s in sources])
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


def flaws(path):
    """Count what a slicer objects to in a binary STL: triangles with no area,
    and edges not shared by exactly two triangles. Corners are matched exactly,
    as a slicer matches them."""
    corners = np.fromfile(path, dtype=RECORD, offset=84)["corners"]
    _, index = np.unique(corners.reshape(-1, 3), axis=0, return_inverse=True)
    tri = index.reshape(-1, 3)
    p = corners.astype(float)
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
    edges = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    edges = edges[edges[:, 0] != edges[:, 1]]
    _, shared = np.unique(edges, axis=0, return_counts=True)
    return {"triangles": len(tri), "no area": int((area < 1e-9).sum()),
            "open edges": int((shared == 1).sum()), "edges with more than two faces": int((shared > 2).sum())}


def clean_mesh(path, grid=1e-3):
    """Rewrite a binary STL without the slivers that booleans on nearly-touching
    surfaces leave behind. It changes no real geometry:

    - corners closer than `grid` mm are merged;
    - triangles squashed to a line or a point are dropped;
    - pairs of triangles lying exactly on each other, facing opposite ways, are dropped;
    - where a squashed triangle had a corner in the middle of a neighbour's edge,
      the neighbour is split there, so the surface stays closed.

    Returns (flaws before, flaws after).
    """
    path = pathlib.Path(path)
    before = flaws(path)
    corners = np.fromfile(path, dtype=RECORD, offset=84)["corners"].astype(float)
    points, index = np.unique(np.round(corners.reshape(-1, 3) / grid).astype(np.int64), axis=0, return_inverse=True)
    points = points * grid
    tris = [tuple(t) for t in index.reshape(-1, 3).tolist()]

    def squashed(t):  # its height over its longest side is under a tenth of the grid
        a, b, c = points[t[0]], points[t[1]], points[t[2]]
        longest = max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c))
        return np.linalg.norm(np.cross(b - a, c - a)) < longest * grid / 10

    for _ in range(50):
        tris = [t for t in tris if len(set(t)) == 3]
        # flaps: two triangles on the same three corners
        seen = collections.Counter(frozenset(t) for t in tris)
        tris = [t for t in tris if seen[frozenset(t)] % 2 == 1 or seen[frozenset(t)] == 1]
        flat = [t for t in tris if squashed(t)]
        if not flat:
            break
        by_edge = collections.defaultdict(list)
        for i, t in enumerate(tris):
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                by_edge[frozenset((a, b))].append(i)
        drop, add = set(), []
        where = {t: i for i, t in enumerate(tris)}
        for t in flat:
            i = where[t]
            if i in drop:
                continue
            # the corner lying between the other two
            lengths = {k: np.linalg.norm(points[t[(k + 1) % 3]] - points[t[(k + 2) % 3]]) for k in range(3)}
            mid = max(lengths, key=lengths.get)           # opposite the longest side
            b, a, c = t[mid], t[(mid + 1) % 3], t[(mid + 2) % 3]
            beside = [j for j in by_edge[frozenset((a, c))] if j != i]
            if any(j in drop for j in beside):
                continue  # a neighbour was just split; take this one on the next pass
            drop.add(i)
            for j in beside:
                u = tris[j]
                k = [n for n in range(3) if {u[n], u[(n + 1) % 3]} == {a, c}][0]
                p0, p1, far = u[k], u[(k + 1) % 3], u[(k + 2) % 3]
                drop.add(j)
                add += [(p0, b, far), (b, p1, far)]
        tris = [t for i, t in enumerate(tris) if i not in drop] + add
    out = np.zeros(len(tris), dtype=RECORD)
    out["corners"] = points[np.array(tris)].astype("<f4")
    normal = np.cross(out["corners"][:, 1] - out["corners"][:, 0], out["corners"][:, 2] - out["corners"][:, 0])
    out["normal"] = normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]
    with open(path, "wb") as f:
        f.write(b"ribbon stick holder".ljust(80, b" "))
        f.write(np.uint32(len(out)).tobytes())
        f.write(out.tobytes())
    return before, flaws(path)


def ribbon_urdf(holder="v2", rebuild=False):
    """Path to the arm model with a holder, built if needed. None if the parts are missing."""
    stock = urdf_path("so101")
    swaps = {STOCK_JAW: JAW[holder], STOCK_BODY: [BODY]}
    files = [f for group in swaps.values() for f in group]
    if not stock.exists() or not all(f.exists() for f in files):
        return None
    out = stock.with_name(f"so101_ribbon_{holder}.urdf")
    newest = max(f.stat().st_mtime for f in files)
    if out.exists() and out.stat().st_mtime > newest and not rebuild:
        return out
    text = stock.read_text()
    for theirs, ours in swaps.items():
        name = f"ribbon_{holder}_{theirs}"
        _to_metres(ours, stock.parent / "assets" / name)
        assert theirs in text, theirs
        text = text.replace("assets/" + theirs, "assets/" + name)
    out.write_text(text)
    return out


if __name__ == "__main__":
    made = ribbon_urdf(sys.argv[1] if len(sys.argv) > 1 else "v2", rebuild=True)
    print(f"wrote {made}" if made else "missing the arm model or the holder's shapes; nothing written")
