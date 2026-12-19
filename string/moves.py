"""Four moves a string figure needs, played by one arm against two wall pegs, and what is measured while it plays them.

    carry   take the hanging loop off the wall, hold it in the air, put it back
    hold    pull the loop into Position 1 (round two wall pegs and two tool pegs) at 2 N, and keep it there
    letgo   the same, then let go while it is still taut, leaving the loop on the wall
    dropone the same, then drop the loop off one peg, keep it on the other, and pull it taut again (sleeves only)
"""
import mujoco
import numpy as np

import bench
from bench import JOINTS, STALL, WALL_HALF, WALL_Z
from ik import Reach

MOVES = ("carry", "hold", "letgo", "dropone")
OPENS = ("jaws", "spread", "sleeves")     # tools whose pegs the gripper servo moves apart
TAUT = 2.0                  # N, the pull that counts as Position 1. A guess at what a person uses
SPREAD = 0.085              # how far the jaws open. Like the forks, wider than the wall's pegs, to pass them
BACK, IN = 0.20, 0.30       # the pegs' distance in front of the base: clear of the wall, and between its pegs
INSIDE, ABOVE, LOW = WALL_Z - 0.068, WALL_Z + 0.025, WALL_Z - 0.19
CLEAR = 0.090               # how far to back away. A taut string is dragged along by the pegs, so this is well past their tips
TICK = 0.02


def ease(u):
    return u * u * u * (10 + u * (6 * u - 15))


class Player:
    """Sends the arm from place to place and watches the string. A place is (x, z, roll, jaw angle, slide)."""

    def __init__(self, tool, frames=False, **world):
        self.tool, self.m = tool, bench.build(tool, **world)
        self.d, self.reach = mujoco.MjData(self.m), Reach(self.m)
        self.act = [self.m.actuator(j).id for j in JOINTS]
        self.slide = [self.m.actuator(i).id for i in range(self.m.nu) if self.m.actuator(i).name.startswith("slide")]
        self.mine = [i for i in range(self.m.ngeom) if self.m.geom(i).name.startswith(("tool", "bar"))]
        self.walls = [i for i in range(self.m.ngeom) if self.m.geom(i).name.startswith(("wall", "board"))]
        self.tilt = 0.1
        self.frames, self.log = [] if frames else None, []
        self.pull, self.hardest, self.closest = 0.0, 0.0, 1.0
        self.narrow, self.wide = {"jaws": lambda: (-0.12, self.jaw_for(SPREAD)), "fork": lambda: (0.0, 0.0)}.get(
            "fork" if tool not in OPENS else tool, lambda: (0.0, (SPREAD / 2 - bench.SPREAD_MIN) / bench.SPREAD_RATE))()
        self.at = np.array([BACK, INSIDE, 0.0 if tool in OPENS else np.pi / 2, self.narrow, 0.0])
        self.only = None                            # push just this peg's collar
        self.d.qpos[self.reach.q] = self.order(self.at)
        self.send(self.at)
        self.d.ctrl[:] = self.target

    def jaw_for(self, spread):
        lo, hi = 0.0, 1.2
        for _ in range(30):
            mid = (lo + hi) / 2
            self.reach.pose(self.reach.last, mid)
            c, a = self.reach.d.geom_xpos[self.reach.pegs], self.reach.d.geom_xmat[self.reach.pegs].reshape(2, 3, 3)[:, :, 2]
            a = a * np.sign(np.sum(a * (c - self.reach.d.body("wrist").xpos), axis=1))[:, None]
            p = c + a * (self.m.geom_size[self.reach.pegs, 1] - 0.015)[:, None]
            lo, hi = (mid, hi) if np.linalg.norm(p[1] - p[0]) < spread else (lo, mid)
        return mid

    def order(self, place):
        x, z, roll, jaw, _ = place
        return np.r_[self.reach.solve(np.array([x, 0, z]), roll, jaw, self.tilt), jaw]

    def send(self, place):
        self.target = np.zeros(self.m.nu)
        self.target[self.act] = self.order(place)
        for i, a in enumerate(self.slide):
            self.target[a] = place[4] if self.only in (None, i) else 0.0

    def wait(self, seconds):
        for _ in range(round(seconds / TICK)):
            start, n = self.d.ctrl.copy(), round(TICK / bench.STEP / 4)
            for i in range(1, n + 1):               # glide to the new order; a jump would show up as a false torque spike
                self.d.ctrl[:] = start + (self.target - start) * i / n
                mujoco.mj_step(self.m, self.d, 4)
            self.pull += 0.2 * (bench.tension(self.d) - self.pull)
            self.hardest = max(self.hardest, self.pull)
            gap = min(mujoco.mj_geomDistance(self.m, self.d, a, b, 0.1, None) for a in self.mine for b in self.walls)
            self.closest = min(self.closest, gap)
            torque = self.d.actuator_force[self.act].copy()
            self.log.append((self.d.time, self.pull, *torque))
            if self.frames is not None:
                self.frames.append((self.d.time, self.d.xpos.copy(), self.d.xquat.copy(), self.d.flexvert_xpos.copy(), self.pull, torque,
                                    sorted(bench.touching(self.m, self.d)), self.d.geom_xpos.copy()))

    def go(self, until=None, **change):
        """Move to the place with these parts changed. until: stop early once the string pulls this hard. True if it did."""
        new = self.at.copy()
        for k, v in change.items():
            new[("x", "z", "roll", "jaw", "slide").index(k)] = v
        far = np.abs(new - self.at)
        seconds = max(np.hypot(far[0], far[1]) / (0.02 if until else 0.08), far[2] / 0.8, far[3] / 0.5, far[4] / 0.15, 0.2)
        n, old, before = round(seconds / TICK), self.at, self.target[self.act].copy()
        for i in range(1, n + 1):
            self.at = old + (new - old) * (i / n if until else ease(i / n))
            self.send(self.at)
            if np.abs(self.target[self.act] - before).max() > 0.15:
                raise ValueError(f"the arm would have to jump to another posture near {np.round(self.at, 3)}")
            before = self.target[self.act].copy()
            self.wait(TICK)
            if until and self.pull >= until:
                return True
        return False

    def on(self, what):
        """Is the string on both of these pegs ('wall' or 'tool'), and off the other two?"""
        seen = set()
        for _ in range(25):                         # a resting string touches and lifts; look for half a second
            self.wait(TICK)
            seen |= bench.touching(self.m, self.d)
        return seen == {f"{what}0", f"{what}1"}

    def enter(self):
        self.wait(0.5)
        self.go(x=IN)
        self.go(jaw=self.wide) if self.tool in OPENS else self.go(roll=0.0)

    def release(self):
        """What each tool does to drop the loop, then backing away."""
        if self.tool in OPENS:
            self.go(jaw=self.narrow)
        elif self.slide:
            self.go(slide=bench.STROKE)
        self.tilt = 0.6                             # low down the arm cannot back away and stay level
        self.go(x=IN - CLEAR)
        self.wait(1.0)


def play(tool, move, frames=False, **world):
    """One run. Returns its scores and the Player, which holds the log and any frames."""
    if move == "dropone" and tool != "sleeves":
        raise ValueError(f"{tool} cannot drop one peg's loop and keep the other's")
    p = Player(tool, frames, **world)
    out = {"tool": tool, "move": move, **world}
    p.enter()
    if move == "carry":
        p.go(z=ABOVE)
        p.go(x=BACK)
        p.wait(0.8)
        out["taken"] = p.on("tool")
        p.go(x=IN)
        p.go(z=INSIDE)
        p.release()
        out["returned"] = p.on("wall")
        out["ok"] = out["taken"] and out["returned"]
    else:
        idle = np.abs(p.d.actuator_force[p.act]).copy()
        out["taut"] = p.go(until=TAUT, z=LOW)
        out["pegs_apart_cm"] = round(float(WALL_Z - p.at[1]) * 100, 1)
        p.wait(0.5)
        start = len(p.log)
        p.wait(3.0 if move == "hold" else 0.5)
        rest = np.array(p.log[start:])
        out["pull_start"], out["pull_end"] = round(float(rest[:10, 1].mean()), 2), round(float(rest[-10:, 1].mean()), 2)
        load = np.abs(rest[:, 2:]).mean(0) / STALL
        out["load"] = {j: round(float(v), 3) for j, v in zip(JOINTS, load)}
        out["load_before"] = {j: round(float(v), 3) for j, v in zip(JOINTS, idle / STALL)}
        kept = bench.touching(p.m, p.d) == {"wall0", "wall1", "tool0", "tool1"}
        out["ok"] = out["taut"] and kept
        if move == "letgo":
            out["held_first"] = out["ok"]
            p.hardest = 0.0
            p.release()
            out["ok"] = out["held_first"] and p.on("wall")
            out["yank"] = round(p.hardest, 2)          # the hardest the string pulled while being let go
        if move == "dropone":
            out["held_first"], p.hardest, p.only = out["ok"], 0.0, 0
            p.go(slide=bench.STROKE)
            out["yank"] = round(p.hardest, 2)
            p.go(z=p.at[1] - 0.02)                  # take up the slack at once, or the kept side bounces off its peg
            out["taut_again"] = p.go(until=TAUT, z=LOW)
            p.wait(0.5)
            out["ok"] = out["held_first"] and out["taut_again"] and bench.touching(p.m, p.d) == {"wall0", "wall1", "tool1"}
    out["stretch_pct"] = round((bench.string_length(p.d) / bench.LOOP - 1) * 100, 1)
    out["clearance_mm"] = round(p.closest * 1000, 1)
    out["ok"] = bool(out["ok"] and p.closest > 0)     # parts that would have hit each other do not count as a success
    out["peak_load"] = round(float(np.abs(np.array(p.log)[:, 2:]).max() / STALL), 2)
    return out, p
