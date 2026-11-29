"""A six-piece burr puzzle in MuJoCo, for playing with.

    python burr.py view            open the puzzle in the interactive viewer
    python burr.py drop            drop it on the floor: does it hold together?
    python burr.py probe           push each piece each way, others held: which can move?
                                   (also reports pieces that twist free)
    python burr.py slack           repeat the probe at several clearances
    python burr.py labyrinth       grid search: is the way in one path, or a maze?
    python burr.py xml             write burr.xml

Add --gap 0.4 (millimetres) to any command to change the clearance between
pieces, and --remove X1,Z2 to leave pieces out as if already taken off.
Needs: pip install mujoco numpy

Each piece is a set of unit cubes on a 6 x 6 x 6 grid; one cube is 10 mm.
The design is solid (no internal holes) and was found by a small search
program, then checked with a grid solver. The grid solution is:

    1. X1 (the plain stick) slides out along +x.
    2. Z2 moves one step along -y, then slides out along +x.
    3. Y2 slides out along +x.
    4. X2 lifts out along +z.
    5. Y1 slides out along +x, leaving Z1.
"""
import argparse
import itertools

import mujoco
import numpy as np

CUBE = 0.010  # metres per grid cube

PIECES = {
    "X1": "012 013 022 023 112 113 122 123 212 213 222 223 312 313 322 323 "
          "412 413 422 423 512 513 522 523",
    "X2": "032 033 042 043 142 143 242 243 333 343 442 443 532 533 542 543",
    "Y1": "201 202 211 221 231 232 241 251 252 301 302 311 321 331 341 342 "
          "351 352",
    "Y2": "203 204 214 244 253 254 303 304 314 324 334 344 353 354",
    "Z1": "120 121 124 125 130 131 132 133 134 135 220 224 225 230 233 234 "
          "235",
    "Z2": "320 325 330 332 335 420 421 424 425 430 431 432 433 434 435",
}
COLORS = {
    "X1": "0.95 0.45 0.10 1", "X2": "0.98 0.80 0.10 1",
    "Y1": "0.10 0.70 0.85 1", "Y2": "0.55 0.30 0.80 1",
    "Z1": "0.20 0.70 0.35 1", "Z2": "0.80 0.80 0.80 1",
}
AXES = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0),
        "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def cubes(name):
    return np.array([[int(c) for c in tok] for tok in PIECES[name].split()], float)


def build_xml(gap_mm=0.2, floor=True, gravity=True, lift_mm=2.0, free=None, remove=()):
    """Return the MJCF text. gap_mm is the clearance between touching pieces.

    free: names of the pieces that can move (default all); the rest are fixed.
    remove: names of pieces to leave out, as if already taken off.
    """
    half = CUBE / 2 - gap_mm / 2000.0
    g = "0 0 -9.81" if gravity else "0 0 0"
    out = [
        '<mujoco model="six_piece_burr">',
        f'  <option timestep="0.001" gravity="{g}" cone="elliptic" impratio="10"/>',
        '  <visual><headlight ambient="0.4 0.4 0.4"/></visual>',
        '  <default><geom type="box" density="500" friction="0.3 0.005 0.0001" '
        'condim="4" solref="0.003 1"/></default>',
        '  <worldbody>',
        '    <light pos="0.1 -0.2 0.4" dir="-0.2 0.4 -1"/>',
    ]
    if floor:
        out.append('    <geom name="floor" type="plane" size="0.5 0.5 0.01" '
                   'rgba="0.25 0.25 0.28 1" density="0"/>')
    for name in PIECES:
        if name in remove:
            continue
        c = (cubes(name) + 0.5) * CUBE
        c[:, 2] += lift_mm / 1000.0
        centre = c.mean(axis=0)
        out.append(f'    <body name="{name}" pos="{centre[0]:.5f} {centre[1]:.5f} {centre[2]:.5f}">')
        if free is None or name in free:
            out.append('      <freejoint/>')
        for p in c - centre:
            out.append(f'      <geom pos="{p[0]:.5f} {p[1]:.5f} {p[2]:.5f}" '
                       f'size="{half:.5f} {half:.5f} {half:.5f}" rgba="{COLORS[name]}"/>')
        out.append('    </body>')
    out += ['  </worldbody>', '</mujoco>']
    return "\n".join(out)


def load(**kw):
    model = mujoco.MjModel.from_xml_string(build_xml(**kw))
    return model, mujoco.MjData(model)


def body_ids(model):
    ids = {n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n) for n in PIECES}
    return {n: i for n, i in ids.items() if i >= 0}


def spread(model, data):
    """Pairwise distances between piece centres: unchanged if the puzzle moves as one."""
    ids = body_ids(model)
    pos = {n: data.xpos[i].copy() for n, i in ids.items()}
    return np.array([np.linalg.norm(pos[a] - pos[b])
                     for a, b in itertools.combinations(pos, 2)])


def drop(gap_mm, remove=(), seconds=3.0):
    model, data = load(gap_mm=gap_mm, lift_mm=20.0, remove=remove)
    mujoco.mj_forward(model, data)
    before = spread(model, data)
    while data.time < seconds:
        mujoco.mj_step(model, data)
    change = np.abs(spread(model, data) - before).max() * 1000
    verdict = "held together" if change < 2.0 else "came apart"
    print(f"drop from 20 mm, gap {gap_mm} mm: {verdict} "
          f"(largest shift between pieces {change:.2f} mm)")
    return change


def probe(gap_mm, remove=(), force=0.01, seconds=1.5, quiet=False):
    """Push each piece each way with the other pieces held still, in zero gravity.

    Returns (piece, direction, mm moved, degrees turned) for every push that
    moved the piece at least half a cube. Moves that need two pieces to travel
    together are not found by this test.
    """
    found = []
    names = [n for n in PIECES if n not in remove]
    for name, (label, axis) in itertools.product(names, AXES.items()):
        model, data = load(gap_mm=gap_mm, floor=False, gravity=False,
                           free={name}, remove=remove)
        bid = body_ids(model)[name]
        axis = np.array(axis, float)
        mujoco.mj_forward(model, data)
        start = data.xpos[bid].copy()
        data.xfrc_applied[bid, :3] = force * axis
        moved = turned = 0.0
        while data.time < seconds and moved < 80:
            mujoco.mj_step(model, data)
            moved = float(np.dot(data.xpos[bid] - start, axis)) * 1000
            w = min(1.0, abs(float(data.xquat[bid][0])))
            turned = max(turned, 2 * np.degrees(np.arccos(w)))
        if moved >= CUBE * 500:
            found.append((name, label, moved, turned))
            if not quiet:
                print("  " + describe(name, label, moved, turned))
    if not quiet and not found:
        print("  no single piece can move")
    return found


def describe(name, label, moved, turned):
    if moved < 60:
        return f"{name} shifts about {moved:.0f} mm along {label}, then stops"
    if turned > 10:
        return (f"{name} comes out along {label} by twisting "
                f"(a move the grid solver does not allow)")
    return f"{name} slides straight out along {label}"


def slack(remove=(), gaps=(0.1, 0.2, 0.4, 0.8, 1.2)):
    for g in gaps:
        print(f"gap {g} mm:")
        found = probe(g, remove=remove, quiet=True)
        for item in found:
            print("  " + describe(*item))
        if not found:
            print("  no single piece can move")


def labyrinth(remove=(), limit=20000):
    """Map every position the pieces can reach on the grid before one comes off.

    A labyrinth is a single path with no choices; a maze branches. This counts
    positions, branch points and dead ends, working in one-cube steps. It is a
    grid search, with no physics, so twisting moves are not included.
    """
    from collections import deque
    names = [n for n in PIECES if n not in remove]
    vox = {n: {tuple(int(c) for c in t) for t in PIECES[n].split()} for n in names}
    dirs = list(AXES.values())
    subsets = [c for k in range(1, len(names))
               for c in itertools.combinations(names[1:], k)]

    def placed(state):
        return {n: {(x + o[0], y + o[1], z + o[2]) for x, y, z in vox[n]}
                for n, o in zip(names, state)}

    def travel(cur, sub, d, most):
        rest = set().union(*(cur[n] for n in names if n not in sub))
        for s in range(1, most + 1):
            for n in sub:
                if any((x + d[0] * s, y + d[1] * s, z + d[2] * s) in rest
                       for x, y, z in cur[n]):
                    return s - 1
        return most

    start = tuple((0, 0, 0) for _ in names)
    graph, exits = {start: set()}, set()
    queue = deque([start])
    while queue and len(graph) < limit:
        state = queue.popleft()
        cur = placed(state)
        for sub, d in itertools.product(subsets, dirs):
            reach = travel(cur, sub, d, 12)
            if reach == 12:
                exits.add(state)
                continue
            if reach >= 1:
                new = tuple((o[0] + d[0], o[1] + d[1], o[2] + d[2]) if n in sub else o
                            for n, o in zip(names, state))
                if new not in graph:
                    graph[new] = set()
                    queue.append(new)
                graph[state].add(new)
                graph[new].add(state)

    # shortest route from the start to a position where something comes off
    dist, queue, goal = {start: 0}, deque([start]), None
    while queue:
        state = queue.popleft()
        if state in exits:
            goal = state
            break
        for nxt in graph[state]:
            if nxt not in dist:
                dist[nxt] = dist[state] + 1
                queue.append(nxt)
    steps = dist[goal] if goal is not None else None
    branches = sum(1 for st, nb in graph.items() if len(nb) >= 3)
    dead = sum(1 for st, nb in graph.items()
               if len(nb) <= 1 and st != start and st not in exits)

    if steps is None:
        kind = "no piece ever comes off (or the search limit was reached)"
    elif steps == 0:
        kind = "trivial: a piece comes off straight away"
    elif branches == 0 and dead == 0 and len(graph) == steps + 1:
        kind = "labyrinth: one path, no choices"
    elif branches == 0 and dead == 0:
        kind = "one path with no branches, but it runs on past the first release"
    else:
        kind = "maze: the path has side branches"
    print(f"pieces: {', '.join(names)}")
    print(f"positions reachable before a piece comes off: {len(graph)}")
    print(f"steps to the first release: {steps}")
    if steps is not None:
        print(f"positions off the direct route: {len(graph) - steps - 1}")
    print(f"branch points: {branches}   dead ends: {dead}")
    print(f"verdict: {kind}")
    return {"positions": len(graph), "steps": steps, "branches": branches,
            "dead_ends": dead, "verdict": kind}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["view", "drop", "probe", "slack", "labyrinth", "xml"])
    ap.add_argument("--gap", type=float, default=0.2, help="clearance in mm (default 0.2)")
    ap.add_argument("--remove", default="", help="pieces already taken off, e.g. X1,Z2")
    args = ap.parse_args()
    remove = tuple(n for n in args.remove.split(",") if n)
    for n in remove:
        if n not in PIECES:
            ap.error(f"unknown piece {n}; choose from {', '.join(PIECES)}")
    if args.command == "xml":
        with open("burr.xml", "w") as f:
            f.write(build_xml(gap_mm=args.gap, remove=remove))
        print("wrote burr.xml")
    elif args.command == "view":
        import mujoco.viewer
        model, data = load(gap_mm=args.gap, remove=remove)
        mujoco.viewer.launch(model, data)
    elif args.command == "drop":
        drop(args.gap, remove)
    elif args.command == "probe":
        print(f"probe at gap {args.gap} mm:")
        probe(args.gap, remove)
    elif args.command == "slack":
        slack(remove)
    elif args.command == "labyrinth":
        labyrinth(remove)


if __name__ == "__main__":
    main()
