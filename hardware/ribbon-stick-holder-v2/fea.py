"""Linear static stress in the gripper body: where it is worked hardest, and how one body compares with another.

    ~/.venvs/cad/bin/python fea.py                 body A (body.py's gripper body)
    ~/.venvs/cad/bin/python fea.py a skeleton      several bodies side by side

Solid plastic, linear, small strains: good for comparing bodies and finding hot spots, not for a safety factor. A print
has infill and is roughly half as strong across its layers (z here, as it prints) as along them.

The body's own frame (z up, as it prints). It is held where the wrist roll's horn screws on (the bottom of the boss,
z < 1 mm, within 13 mm of the wrist axis). Three loads, each alone:
  servo    the gripper servo's stall torque, reacted through its four M2 screw holes
  stop_top the fork landing on the stop on the jaw's root (the flat at z = 38), IMPACT times stall torque over its arm
  stop_end the fork's horns landing on the end of the floor (x = 27 to 29), the same way
Stall torque: Feetech's figure for the 12 V STS3215, about 30 kg cm; not measured.
"""
import pathlib
import sys
import tempfile

import cadquery as cq
import gmsh
import numpy as np
import skfem
from skfem.models.elasticity import lame_parameters, linear_elasticity

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import body as bodies  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
E, NU = 3500.0, 0.36               # [MPa] PLA, solid
STALL = 30 * 9.81 * 10             # [N mm] about 30 kg cm
IMPACT = 2.0                       # a stop hit at speed, as a multiple of a static push (a guess)
AXIS = np.array([20.2, 24.35])     # the gripper servo's axis in the body's (x, z); it runs along y
WRIST = np.array([0.25, -0.25])    # the wrist roll's axis in the body's (x, y); it runs along z
SCREWS = [(-12.4, 18.0, 14.1), (-12.4, 18.0, 34.6), (-8.6, -18.4, 14.1), (-8.6, -18.4, 34.6)]   # the gripper servo's M2 holes
SIZE = 1.6                         # [mm] mesh size


def mesh(shape):
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "b.brep"             # a STEP file written by CadQuery reached gmsh as faces only
        shape.solids().vals()[0].exportBrep(str(path))
        gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.importShapes(str(path)); gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMin", SIZE * .5); gmsh.option.setNumber("Mesh.MeshSizeMax", SIZE)
        gmsh.model.mesh.generate(3)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        _, _, conn = gmsh.model.mesh.getElements(3)
        gmsh.finalize()
    index = {t: i for i, t in enumerate(tags)}
    p = xyz.reshape(-1, 3).T
    t = np.vectorize(index.get)(conn[0].reshape(-1, 4)).T
    used = np.unique(t)
    remap = -np.ones(p.shape[1], int); remap[used] = np.arange(used.size)
    return skfem.MeshTet(p[:, used], remap[t])


def tangent(x, z, sign):
    """Unit direction of turning about the servo axis at (x, z), in the (x, z) plane."""
    r = np.array([x, z]) - AXIS
    d = np.array([-r[1], r[0]]) * sign
    return d / np.linalg.norm(d)


def loads(m):
    """Nodal forces [N] for each load case, spread evenly over the nodes picked out."""
    x, y, z = m.p
    out = {}
    f = np.zeros((3, m.p.shape[1]))
    arms = [np.linalg.norm(np.array([sx, sz]) - AXIS) for sx, _, sz in SCREWS]
    for (sx, sy, sz), arm in zip(SCREWS, arms):
        near = (np.hypot(x - sx, z - sz) < 1.4) & (np.abs(y) > 14)
        near &= np.sign(y) == np.sign(sy)
        if not near.any():
            sys.exit(f"STOPPED: no nodes found at the screw hole {sx, sy, sz}")
        share = STALL * arm / sum(a * a for a in arms)          # each screw takes torque in proportion to its arm
        d = tangent(sx, sz, 1.0)
        f[0, near] += share * d[0] / near.sum(); f[2, near] += share * d[1] / near.sum()
    out["servo"] = f
    for name, pick, at in (("stop_top", (np.abs(z - 38.0) < .15) & (x > -19.9) & (x < 1.7), (-9.1, 38.0)),
                           ("stop_end", (x > 27.0 - .15) & (z > 5.9) & (z < 11.9), (28.0, 8.9))):
        if pick.sum() < 10:
            sys.exit(f"STOPPED: only {pick.sum()} nodes on the {name} face")
        push = IMPACT * STALL / np.linalg.norm(np.array(at) - AXIS)
        d = tangent(*at, -1.0 if name == "stop_top" else 1.0)
        f = np.zeros((3, m.p.shape[1]))
        f[0, pick] = push * d[0] / pick.sum(); f[2, pick] = push * d[1] / pick.sum()
        out[name] = f
    return out


def solve(shape, label):
    m = mesh(shape)
    e = skfem.ElementVector(skfem.ElementTetP1())
    basis = skfem.Basis(m, e)
    K = linear_elasticity(*lame_parameters(E, NU)).assemble(basis)
    x, y, z = m.p
    held = (z < 1.0) & (np.hypot(x - WRIST[0], y - WRIST[1]) < 13)
    dofs = basis.nodal_dofs[:, held].ravel()
    if held.sum() < 10:
        sys.exit("STOPPED: the wrist mount was not found")
    rows = {}
    for name, f in loads(m).items():
        rhs = np.zeros(basis.N)
        rhs[basis.nodal_dofs] = f
        u = skfem.solve(*skfem.condense(K, rhs, D=dofs))
        un = u[basis.nodal_dofs]
        vm = von_mises(m, un)
        rows[name] = (np.percentile(vm, 99.5), np.linalg.norm(un, axis=0).max(), vm)
    vol = shape.val().Volume()
    print(f"{label}: {m.t.shape[1]} elements, {vol / 1000:.1f} cm3 solid")
    for name, (s, d, _) in rows.items():
        print(f"  {name:9s} stress (99.5th percentile) {s:5.1f} MPa   largest movement {d * 1000:5.0f} um")
    return m, rows


def von_mises(m, u):
    """Per element, from the linear tets' constant strain."""
    X, U = m.p[:, m.t].transpose(2, 0, 1), u[:, m.t].transpose(2, 0, 1)       # (elements, 3, 4)
    J = X[:, :, 1:] - X[:, :, :1]
    G = (U[:, :, 1:] - U[:, :, :1]) @ np.linalg.inv(J)
    eps = .5 * (G + G.transpose(0, 2, 1))
    lam, mu = lame_parameters(E, NU)
    tr = np.trace(eps, axis1=1, axis2=2)[:, None, None]
    sig = lam * tr * np.eye(3) + 2 * mu * eps
    dev = sig - np.trace(sig, axis1=1, axis2=2)[:, None, None] / 3 * np.eye(3)
    return np.sqrt(1.5 * (dev * dev).sum(axis=(1, 2)))


VARIANTS = {"a": lambda: bodies.bevelled(bodies.cut_body()),
            "skeleton": lambda: bodies.skeleton(bodies.bevelled(bodies.cut_body())),
            "floor_only": lambda: bodies.skeleton(bodies.bevelled(bodies.cut_body()), core=False)}

if __name__ == "__main__":
    for name in sys.argv[1:] or ["a"]:
        solve(VARIANTS[name](), name)
