"""Writes the arm's wrist, as seen from the gripper at a set of roll angles, to ref/wrist-<angle>.stl: what the sideways hand must miss.

    python wrist.py          with the repo's own Python, which has MuJoCo
"""
import pathlib
import struct
import sys

import mujoco
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "string"))
from bench import SO101
from sideways_frame import to_jaw

m = mujoco.MjModel.from_xml_path(str(SO101))
d = mujoco.MjData(m)
for a in range(-150, 151, 30):
    d.joint("wrist_roll").qpos = np.radians(a)
    mujoco.mj_kinematics(m, d)
    g, out = d.body("gripper"), []
    for i in range(m.ngeom):
        if m.body(m.geom_bodyid[i]).name in ("wrist", "lower_arm") and m.geom_group[i] != 3:
            k = m.geom_dataid[i]
            v = m.mesh_vert[m.mesh_vertadr[k]:][:m.mesh_vertnum[k]] @ d.geom_xmat[i].reshape(3, 3).T + d.geom_xpos[i]
            v = to_jaw((v - g.xpos) @ g.xmat.reshape(3, 3) * 1000)
            out.append(v[m.mesh_face[m.mesh_faceadr[k]:][:m.mesh_facenum[k]]])
    t = np.concatenate(out).astype("<f4")
    rec = np.zeros(len(t), dtype=[("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    rec["v"] = t.reshape(-1, 9)
    (HERE / f"ref/wrist-{a}.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rec.tobytes())
