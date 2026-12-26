"""Watch a move in Rerun.

    python string/view.py jaws carry
    python string/view.py pusher letgo --mu 0.5
    python string/view.py --all                 every tool and move, saved to runs/ without opening them
"""
import argparse
import datetime
import itertools
import json
import pathlib
import subprocess
import sys

import mujoco
import numpy as np
import rerun as rr
import rerun.blueprint as rrb

from bench import JOINTS, STALL, TOOLS
from moves import MOVES, TAUT, play

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
GRID = 0.001                # the arm is drawn on a 1 mm grid, which keeps the files small


def shape(m, mesh):
    """A mesh's triangles on a coarse grid, flat shaded."""
    v0, f0 = m.mesh_vertadr[mesh], m.mesh_faceadr[mesh]
    v = np.round(m.mesh_vert[v0:v0 + m.mesh_vertnum[mesh]] / GRID).astype(int)
    tri = (v * GRID)[m.mesh_face[f0:f0 + m.mesh_facenum[mesh]]].astype(np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(n, axis=1)
    keep = size > 1e-10
    return tri[keep].reshape(-1, 3), np.repeat(n[keep] / size[keep, None], 3, axis=0)


def draw(m, jawless=False):
    """jawless: leave out the fixed jaw, which is part of the gripper's shell and would be cut off."""
    for g in range(m.ngeom):
        kind, mesh, size = m.geom_type[g], m.geom_dataid[g], m.geom_size[g]
        if m.geom_group[g] == 3 or kind == mujoco.mjtGeom.mjGEOM_PLANE:
            continue
        b, colour = m.geom_bodyid[g], (m.geom_rgba[g] * 255).astype(int).tolist()
        name, place = f"scene/{b}/{g}", rr.Transform3D(translation=m.geom_pos[g], quaternion=np.roll(m.geom_quat[g], -1))
        if mesh >= 0:
            v, n = shape(m, mesh)
            if jawless and "wrist_roll_follower" in m.mesh(mesh).name:
                turn = np.zeros(9)
                mujoco.mju_quat2Mat(turn, m.geom_quat[g])
                z = (v @ turn.reshape(3, 3).T + m.geom_pos[g])[:, 2].reshape(-1, 3)
                keep = np.repeat(z.min(1) > -0.042, 3)
                v, n = v[keep], n[keep]
            rr.log(name, place, rr.Mesh3D(vertex_positions=v, vertex_normals=n, albedo_factor=[45, 47, 50] if "sts3215" in m.mesh(mesh).name else [222, 218, 206]), static=True)
        elif kind == mujoco.mjtGeom.mjGEOM_CAPSULE:
            rr.log(name, place, rr.Capsules3D(lengths=[2 * size[1]], radii=[size[0]], translations=[[0, 0, -size[1]]], colors=colour, fill_mode="solid"), static=True)
        elif kind == mujoco.mjtGeom.mjGEOM_SPHERE:
            rr.log(name, place, rr.Ellipsoids3D(half_sizes=[[size[0]] * 3], fill_mode="solid", colors=colour), static=True)
        elif kind == mujoco.mjtGeom.mjGEOM_BOX:
            rr.log(name, place, rr.Boxes3D(half_sizes=[size], fill_mode="solid", colors=colour), static=True)


def record(p, path):
    rr.init("string_bench", recording_id=path.stem)
    rr.save(path, default_blueprint=rrb.Blueprint(rrb.Vertical(
        rrb.Spatial3DView(origin="/", contents=["/scene/**", "/string"], name="String bench (metres)", background=[24, 26, 28], line_grid=False,
                          eye_controls=rrb.EyeControls3D(position=[0.02, -0.55, 0.50], look_target=[0.22, 0, 0.26], eye_up=[0, 0, 1])),
        rrb.Horizontal(rrb.TimeSeriesView(origin="/pull", name="String tension (N)"), rrb.TimeSeriesView(origin="/load", name="Joint load (% of stall)")),
        row_shares=[3, 1]), collapse_panels=True))
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    draw(p.m)
    rr.log("pull/position_1", rr.SeriesLines(colors=[120, 120, 120], names="Position 1"), static=True)
    for t, pos, quat, string, pull, torque, *_ in p.frames[::2]:
        rr.set_time("time", duration=t)
        for b in range(1, p.m.nbody):
            rr.log(f"scene/{b}", rr.Transform3D(translation=pos[b], quaternion=np.roll(quat[b], -1)))
        rr.log("string", rr.LineStrips3D([np.vstack([string, string[:1]])], colors=[255, 235, 60], radii=0.0012))
        rr.log("pull/string", rr.Scalars(pull))
        rr.log("pull/position_1", rr.Scalars(TAUT))
        for j, name in enumerate(JOINTS):
            rr.log(f"load/{name}", rr.Scalars(abs(float(torque[j])) / STALL * 100))
    rr.disconnect()


def record_pair(g, path):
    """The two-arm exchange from pair.py. Once the string is released the hands are drawn moving down out of the way."""
    rr.init("string_pair", recording_id=path.stem)
    rr.save(path, default_blueprint=rrb.Blueprint(rrb.Vertical(
        rrb.Spatial3DView(origin="/", contents=["/scene/**", "/string"], name="Two SO-101s take a cat's cradle", background=[24, 26, 28], line_grid=False,
                          eye_controls=rrb.EyeControls3D(position=[0.42, -0.22, 0.34], look_target=[0, 0, 0.0], eye_up=[0, 0, 1])),
        rrb.Horizontal(rrb.TimeSeriesView(origin="/pull", name="String tension (N)"), rrb.TimeSeriesView(origin="/load", name="Joint load, the harder-working arm (% of stall)")),
        row_shares=[3, 1]), collapse_panels=True))
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    draw(g.m, jawless=True)
    hands = [g.m.body(f"hand{n}").id for n in "LR"]
    for t, pos, quat, string, pull, load in g.frames[::2]:
        rr.set_time("time", duration=t)
        pos = pos.copy()
        pos[hands, 2] -= min(0.25, max(0.0, t - g.released) * 0.25)
        for b in range(1, g.m.nbody):
            rr.log(f"scene/{b}", rr.Transform3D(translation=pos[b], quaternion=np.roll(quat[b], -1)))
        rr.log("string", rr.LineStrips3D([np.vstack([string, string[:1]])], colors=[255, 235, 60], radii=0.0012))
        rr.log("pull/string", rr.Scalars(pull))
        for j, name in enumerate(JOINTS):
            rr.log(f"load/{name}", rr.Scalars(float(load[:, j].max()) * 100))
    rr.disconnect()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tool", nargs="?", choices=TOOLS, default="jaws")
    ap.add_argument("move", nargs="?", choices=MOVES, default="carry")
    ap.add_argument("--mu", type=float, default=0.3)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    RUNS.mkdir(exist_ok=True)
    for tool, move in itertools.product(TOOLS, MOVES) if a.all else [(a.tool, a.move)]:
        out, p = play(tool, move, frames=True, mu=a.mu)
        path = RUNS / f"string-{tool}-{move}-{datetime.datetime.now():%Y%m%d-%H%M%S}.rrd"
        record(p, path)
        path.with_suffix(".json").write_text(json.dumps({"run": path.stem, **out}, indent=1))
        print("worked" if out["ok"] else "failed", path, f"{path.stat().st_size / 1e6:.1f} MB")
    if not a.all:
        subprocess.Popen([str(pathlib.Path(sys.executable).parent / "rerun"), str(path)])
