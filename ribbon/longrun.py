"""One long run that never stops: a figure-eight that keeps turning and breathing over the ball. On paper.

    python ribbon/longrun.py                          60 cm stick, 1.5 m ribbon, arm hung, 3 minutes
    python ribbon/longrun.py --stick 80 --ribbon 2 --minutes 5
    python ribbon/longrun.py --table

The figure-eight goes round without a break while the base winds it slowly
round the ball and back, and its size swells and shrinks. The two are timed so
that the pattern takes the whole run to repeat, and so that it ends where it
began: the run can be played again and again for as long as wanted.

Writes three things to runs/:
- long-<set-up>.rrd     the recording, with the ribbon as physics.py guesses it
- long-<set-up>.json    settings and figures, minute by minute
- long-<set-up>.csv     the joint angles in degrees, 60 a second, in this
                        model's own zero positions. NOT for sending to an arm
                        until those have been matched to its calibration.

It also adds the run to the local page. Nothing here was measured.
"""
import wild  # first: it holds the process to one thread

import argparse
import json

import numpy as np

import arm
import colours as colour
import jaw
import studies
from physics import gap_mm, simulate

PER_LOOP = 720
WINDS, SWELLS = 3, 5      # times round the ball and back, and times it swells, in the whole run


def line(stick, loops, small=0.6):
    """Joint angles for `loops` times round, swelling between `small` and all of the largest figure that fits."""
    big = wild.largest_ball(stick)
    sizes = np.linspace(small * big, big, 7)
    each = np.array([jaw.motion("sideways", stick, s, per_loop=PER_LOOP)[:-1] for s in sizes])
    n = loops * PER_LOOP + 1
    x = np.linspace(0, 1, n)
    swell = (1 - np.cos(2 * np.pi * SWELLS * x)) / 2 * (len(sizes) - 1)
    lo = np.minimum(swell.astype(int), len(sizes) - 2)
    part, where = (swell - lo)[:, None], np.arange(n) % PER_LOOP
    q = each[lo, where] * (1 - part) + each[lo + 1, where] * part
    q[:, 0] += np.radians(wild.WIND) * np.sin(2 * np.pi * WINDS * x)
    return q, big


def build(stick, minutes):
    """The run and its speed, with as many loops as fill the time."""
    loops = 40
    for _ in range(2):      # twice, because winding adds more to each loop of a short run than of a long one
        q, big = line(stick, loops)
        run = wild.Run(q, np.ones(len(q)), stick, samples=loops * 1000)
        peak = run.lasting(wild.MARGIN * run.fastest()[0])
        loops = max(20, round(minutes * 60 * peak / (run.length / loops)))
    q, big = line(stick, loops)
    run = wild.Run(q, np.ones(len(q)), stick, samples=loops * 1000)
    top, joint = run.fastest()
    if top < 0.1:
        raise ValueError(f"the {joint} servo cannot drive it")
    return run, round(run.lasting(wild.MARGIN * top), 2), loops, big, top, joint


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stick", type=float, default=60, help="cm")
    ap.add_argument("--ribbon", type=float, default=1.5, help="metres")
    ap.add_argument("--minutes", type=float, default=3)
    ap.add_argument("--table", action="store_true", help="arm on a table (default: hung)")
    args = ap.parse_args()
    stick, hung = args.stick / 100, not args.table
    studies.setup(stick, hung)
    run, peak, loops, big, top, joint = build(stick, args.minutes)
    t, angles, dq, ddq, v, s = run.at(peak, 60)
    assert wild.inside(angles), "the run leaves the joints' travel"
    print(f"{loops} loops, {t[-1] / 60:.1f} minutes, {run.length:.0f} m of line at {peak:.2f} m/s (servos allow {top:.2f}, {joint})", flush=True)

    tips = np.array([jaw.tip(a, stick) for a in angles])
    links = max(60, round(args.ribbon / 0.025))
    cloth, trail = simulate(tips, 60, args.ribbon, links=links, down=arm.A.down), studies.memory(tips, args.ribbon, links)
    gap = gap_mm(cloth, trail) / (args.ribbon * 10)
    hit = wild.through_arm(cloth, angles)
    on = run.steady(peak, t)
    torque = np.abs(jaw.torques(angles, dq, ddq, stick))
    load = run.load(peak)
    hot = int(load.argmax())
    minute = [{"minute": m + 1, "apart_percent": round(float(gap[pick].mean()), 1), "worst_percent": round(float(gap[pick].max()), 1),
               "through_arm_percent": round(float(hit[pick].mean() * 100), 1),
               "load_percent": round(float(np.sqrt((torque[pick] ** 2).mean(axis=0)).max() / wild.RATED * 100))}
              for m in range(int(np.ceil(t[on][-1] / 60))) if (pick := on & (t >= 60 * m) & (t < 60 * (m + 1))).sum() > 600]
    apart = [m["apart_percent"] for m in minute]
    covered = wild.covered(cloth[on][::6, ::6].reshape(-1, 3), stick)
    result = {
        "length": f"{t[-1] / 60:.1f} minutes, {loops} times round the figure-eight, {run.length:.0f} m of line, with no stops",
        "pattern": f"a figure-eight swelling from {0.6 * big:.0f} to {big:.0f} cm {SWELLS} times, while the base turns {wild.WIND} degrees each way {WINDS} times",
        "speed": f"{peak:.1f} m/s (the servos allow {top:.1f}, the {joint.replace('_', ' ')} servo running out first; estimate)",
        "ribbon from the tip's path": f"{gap[on].mean():.0f}% of its length on average, {gap[on].max():.0f}% at worst",
        "minute by minute": ", ".join(f"{a:.0f}%" for a in apart),
        "average torque": f"{load[hot] * 100:.0f}% of the maker's rated load, in the {jaw.NAMES[hot].replace('_', ' ')} servo (estimate)",
        "ribbon passes through the arm": f"in {hit[on].mean() * 100:.1f}% of the frames",
        "upper half of the ball covered by the ribbon": f"{covered * 100:.0f}% (within 10 cm)",
        "ribbon's furthest below the arm's mounting": f"{(cloth[on] @ arm.A.down).max():.1f} m"}
    steady = max(apart) - min(apart) < 3
    reading = (("The model shows no drift: the ribbon is as close to the path in the last minute as in the first. " if steady else
                "How closely the ribbon follows changes from minute to minute. ")
               + "The model has no twist and no knots, which are what a long run on the rig is most likely to show. "
               "It does not work out temperature either: the torque figure says only whether a servo is inside its rated load.")
    key = studies.key(stick, hung)
    about = f"**One long run.** {reading} Stick {args.stick:g} cm, ribbon {args.ribbon:g} m, arm {'hung upside down' if hung else 'on a table'}."
    path, _ = jaw._record(f"long-{key}", about, result, t, angles, stick, args.ribbon, [(np.array([jaw.tip(a, stick) for a in run.q[::20]]), colour.PATH_FREE)],
                          lines={"path_memory": (trail, colour.MEMORY)}, scores={"ribbon from the tip's path, % of length": gap})
    np.savetxt(studies.RUNS / f"long-{key}.csv", np.column_stack([t, np.degrees(angles)]), delimiter=",", fmt="%.3f",
               header="seconds," + ",".join(jaw.NAMES), comments="")
    (studies.RUNS / f"long-{key}.json").write_text(json.dumps(
        {"run_id": f"long-{key}", "kind": "long run, on paper", "settings": {"stick_cm": args.stick, "ribbon_m": args.ribbon, "hung": hung, "minutes": args.minutes,
         "peak_m_s": peak, "loops": loops}, "results": result, "minutes": minute}, indent=2))
    for k, val in result.items():
        print(f"  {k}: {val}")

    kept = studies.RUNS / "long.json"
    runs = [r for r in json.loads(kept.read_text()) if r["key"] != key] if kept.exists() else []
    runs.append({"key": key, "label": f"{studies.label(stick, hung)}, {args.ribbon:g} m ribbon", "stick_cm": args.stick, "hung": hung, "recording": path.name,
                 "result": result, "reading": reading, "headline": f"{t[-1] / 60:.0f} minutes without a stop at {peak:.1f} m/s, {gap[on].mean():.0f}% apart", "failed": ""})
    kept.write_text(json.dumps(runs, indent=2))
    record = studies.RUNS / "studies.json"
    studies.write_html(json.loads(record.read_text()) if record.exists() else {})
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
