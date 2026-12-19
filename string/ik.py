"""Joint angles that put a tool's two pegs where they are wanted.

The SO-101 has five joints to place six things, so the sideways (yaw) aim of the pegs is left to fall where it may.
"""
import mujoco
import numpy as np

from bench import JOINTS


class Reach:
    def __init__(self, m):
        self.m, self.d = m, mujoco.MjData(m)
        self.q = [m.joint(j).qposadr[0] for j in JOINTS]
        self.lo, self.hi = np.array([m.joint(j).range for j in JOINTS[:5]]).T
        self.pegs = [m.geom(f"tool{i}").id for i in (0, 1)]
        self.last = np.array([0, -0.6, 0.8, 0.0, np.pi / 2])

    def pose(self, q5, grip):
        """Middle of the two pegs, the unit vector from one to the other, and the way they point. Measured near their tips."""
        self.d.qpos[self.q] = [*q5, grip]
        mujoco.mj_kinematics(self.m, self.d)
        c, along = self.d.geom_xpos[self.pegs], self.d.geom_xmat[self.pegs].reshape(2, 3, 3)[:, :, 2]
        along = along * np.sign(np.sum(along * (c - self.d.body("wrist").xpos), axis=1))[:, None]
        p = c + along * (self.m.geom_size[self.pegs, 1] - 0.015)[:, None]
        across, point = p[1] - p[0], along.sum(0)
        return p.mean(0), across / np.linalg.norm(across), point / np.linalg.norm(point)

    def solve(self, at, roll=0.0, grip=0.0, tilt=0.1):
        """at: where the middle of the pegs goes. roll: 0 is side by side, pi/2 is one above the other.
        tilt: how far from level the pegs may point (sine of the angle)."""
        level = 1.0 if tilt <= 0.1 else 0.1
        want = np.array([0, np.cos(roll), np.sin(roll)])
        side = np.array([0, -np.sin(roll), np.cos(roll)])

        def miss(q):
            mid, across, point = self.pose(q, grip)
            return np.r_[(mid - at) * 20, across @ side, 0.3 * (across @ want - 1), level * point[2], 0.02 * (q - self.last)]
        best = None
        for start in (self.last, np.array([0, -0.6, 0.8, 0.0, np.pi / 2 - roll]), np.array([0, 0.3, 0.3, -0.6, np.pi / 2 - roll]),
                      np.array([0, -0.6, 0.8, 0.0, -np.pi / 2 - roll])):
            q, damp = start.copy(), 1e-3
            e = miss(q)
            for _ in range(60):
                J = np.array([(miss(q + h) - e) / 1e-5 for h in np.eye(5) * 1e-5]).T
                new = np.clip(q - np.linalg.solve(J.T @ J + damp * np.eye(5), J.T @ e), self.lo, self.hi)
                f = miss(new)
                if f @ f < e @ e:
                    done = np.abs(new - q).max() < 1e-6
                    q, e, damp = new, f, damp / 3
                    if done:
                        break
                else:
                    damp *= 5
                    if damp > 1e6:
                        break
            if best is None or e @ e < best[0] - 1e-9:
                best = (e @ e, q)
            mid, across, point = self.pose(best[1], grip)
            if np.linalg.norm(mid - at) < 0.002 and abs(across @ side) < 0.05 and across @ want > 0.9 and abs(point[2]) < tilt:
                self.last = best[1]
                return best[1]
        raise ValueError(f"cannot reach {np.round(at, 3)} at roll {roll:.2f}: off by {np.linalg.norm(mid - at) * 1000:.0f} mm, "
                         f"roll by {abs(across @ side):.2f}, pitch by {abs(point[2]):.2f}")
