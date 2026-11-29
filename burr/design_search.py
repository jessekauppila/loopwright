"""Find a solid six-piece burr (2x2x6 sticks) that can be taken apart.

Scratch tool: random assignment of the contested cubes, checked with a small
disassembly solver. Prints the piece voxel lists for burr.py.
"""
import itertools
import json
import random
import sys
from collections import deque

R = range
STICKS = {
    "X1": [(x, y, z) for x in R(6) for y in (1, 2) for z in (2, 3)],
    "X2": [(x, y, z) for x in R(6) for y in (3, 4) for z in (2, 3)],
    "Y1": [(x, y, z) for y in R(6) for z in (1, 2) for x in (2, 3)],
    "Y2": [(x, y, z) for y in R(6) for z in (3, 4) for x in (2, 3)],
    "Z1": [(x, y, z) for z in R(6) for x in (1, 2) for y in (2, 3)],
    "Z2": [(x, y, z) for z in R(6) for x in (3, 4) for y in (2, 3)],
}
NAMES = list(STICKS)
DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def connected(vox):
    vox = set(vox)
    if not vox:
        return False
    seen = {next(iter(vox))}
    dq = deque(seen)
    while dq:
        x, y, z = dq.popleft()
        for dx, dy, dz in DIRS:
            n = (x + dx, y + dy, z + dz)
            if n in vox and n not in seen:
                seen.add(n)
                dq.append(n)
    return len(seen) == len(vox)


def shifted(vox, off):
    ox, oy, oz = off
    return {(x + ox, y + oy, z + oz) for x, y, z in vox}


def solve(pieces):
    """Return list of moves (subset names, direction, removed?) or None."""
    names = tuple(sorted(pieces))
    if len(names) <= 1:
        return []
    start = tuple((0, 0, 0) for _ in names)
    seen = {start}
    dq = deque([(start, [])])
    while dq:
        state, path = dq.popleft()
        cur = {n: shifted(pieces[n], o) for n, o in zip(names, state)}
        for k in range(1, len(names) // 2 + 1 if len(names) % 2 == 0 else len(names)):
            for sub in itertools.combinations(names, k):
                rest = [n for n in names if n not in sub]
                if not rest:
                    continue
                rest_vox = set().union(*(cur[n] for n in rest))
                for d in DIRS:
                    # how far can the subset travel?
                    steps = 0
                    for s in range(1, 13):
                        off = (d[0] * s, d[1] * s, d[2] * s)
                        if any(shifted(cur[n], off) & rest_vox for n in sub):
                            break
                        steps = s
                    if steps == 12:  # free: split into two groups
                        a = {n: cur[n] for n in sub}
                        b = {n: cur[n] for n in rest}
                        ra, rb = solve(a), solve(b)
                        if ra is not None and rb is not None:
                            return path + [(sub, d, True)] + ra + rb
                        continue
                    if steps >= 1:
                        new = list(state)
                        for i, n in enumerate(names):
                            if n in sub:
                                o = new[i]
                                new[i] = (o[0] + d[0], o[1] + d[1], o[2] + d[2])
                        # normalise to first piece
                        b0 = new[0]
                        new = tuple((o[0] - b0[0], o[1] - b0[1], o[2] - b0[2]) for o in new)
                        if new not in seen and all(max(map(abs, o)) <= 4 for o in new):
                            seen.add(new)
                            dq.append((new, path + [(sub, d, False)]))
    return None


def main(seed):
    rng = random.Random(seed)
    owners = {}
    for n, vox in STICKS.items():
        for v in vox:
            owners.setdefault(v, []).append(n)
    contested = [v for v, o in owners.items() if len(o) > 1]
    key = "X1"
    for attempt in range(20000):
        pieces = {n: set() for n in NAMES}
        for v, o in owners.items():
            if len(o) == 1 or key in o:
                pieces[key if key in o else o[0]].add(v)
            else:
                pieces[rng.choice(o)].add(v)
        if not all(connected(p) for p in pieces.values()):
            continue
        # avoid flimsy pieces
        if min(len(p) for p in pieces.values()) < 14:
            continue
        sol = solve(pieces)
        if sol is not None:
            print("attempt", attempt, "contested", len(contested), file=sys.stderr)
            print("sizes", {n: len(p) for n, p in pieces.items()}, file=sys.stderr)
            for step in sol:
                print("  ", step, file=sys.stderr)
            print(json.dumps({n: sorted(p) for n, p in pieces.items()}))
            return
    print("none found", file=sys.stderr)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
