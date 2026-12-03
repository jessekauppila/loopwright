"""Draw what the trailing-chain model predicts for one pattern. No arm, no camera.

    python ribbon/predict.py --pattern circle --size 20 --speed 1.5 --length 1.0

Writes runs/<run id>.rrd (the Rerun recording) and runs/<run id>.json (the
settings and scores), then opens the recording in the Rerun viewer.
"""
import argparse
import datetime
import json
import math
import pathlib
import subprocess
import sys

import numpy as np
import rerun as rr
import rerun.blueprint as rrb

from chain import path_memory, trail
from patterns import PATTERNS, tip_path

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"


def predict(pattern, size_cm, speed, length, links, seconds, fps, ramp):
    """Run the model. Returns per-frame arrays and the run's scores."""
    # The model is stepped more finely than it is shown, so the tip never
    # moves more than 2 mm or half a link between steps.
    step = min(0.002, length / links / 2)
    fine = max(1, math.ceil(speed / fps / step))
    t, tip, v = tip_path(pattern, size_cm / 100, speed, seconds, fps * fine, ramp)
    chain = trail(tip, length, links)[::fine]
    memory = path_memory(tip, length, links)[::fine]
    gap_mm = np.linalg.norm(chain - memory, axis=-1).mean(axis=1) * 1000

    # Settled: the tip is at full speed and has travelled two ribbon lengths,
    # so nothing of the hanging start is left in the ribbon.
    travelled = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(tip, axis=0), axis=1))])
    settled = (t >= ramp) & (travelled >= 2 * length)
    settled = settled[::fine]
    scores = {
        "settled_from_s": float(t[::fine][settled][0]) if settled.any() else None,
        "memory_gap_mm_mean": float(gap_mm[settled].mean()) if settled.any() else None,
        "memory_gap_mm_max": float(gap_mm[settled].max()) if settled.any() else None,
    }
    return {"t": t[::fine], "tip": tip[::fine], "speed": v[::fine], "chain": chain,
            "memory": memory, "gap_mm": gap_mm, "tip_fine": tip, "steps_per_frame": fine}, scores


def flip(points):
    """Rerun's 2D view has y pointing down; ours points up."""
    return np.asarray(points) * [1.0, -1.0]


def log_run(run_id, settings, scores, r):
    path = RUNS / f"{run_id}.rrd"
    lo = flip(r["chain"]).reshape(-1, 2).min(axis=0)
    hi = flip(r["chain"]).reshape(-1, 2).max(axis=0)
    pad = 0.05 * max(hi - lo)
    blueprint = rrb.Blueprint(
        rrb.Horizontal(
            rrb.Spatial2DView(
                origin="/", contents=["/ribbon/**", "/tip/**"], name="Ribbon (metres)",
                visual_bounds=rrb.VisualBounds2D(x_range=[lo[0] - pad, hi[0] + pad],
                                                 y_range=[lo[1] - pad, hi[1] + pad])),
            rrb.Vertical(
                rrb.TimeSeriesView(origin="/plots/tip_speed", name="Tip speed (m/s)"),
                rrb.TimeSeriesView(origin="/plots/memory_gap", name="Chain to path-memory gap (mm)"),
                rrb.TextDocumentView(origin="/run", name="Run"),
            ),
            column_shares=[3, 2],
        ),
        collapse_panels=True,
    )
    rr.init("loopwright_ribbon", recording_id=run_id)
    rr.save(path, default_blueprint=blueprint)

    lines = [f"# {run_id}", "", "Trailing-chain prediction. No arm, no camera, no physics.",
             "", "| Setting | Value |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in settings.items()]
    lines += ["", "| Score | Value |", "| --- | --- |"]
    lines += [f"| {k} | {v if v is None else round(v, 2)} |" for k, v in scores.items()]
    rr.log("run/settings", rr.TextDocument("\n".join(lines), media_type="text/markdown"), static=True)

    loop = r["tip_fine"][:: max(1, len(r["tip_fine"]) // 4000)]
    rr.log("tip/path", rr.LineStrips2D([flip(loop)], colors=[90, 90, 90], radii=0.001), static=True)
    rr.log("plots/tip_speed", rr.SeriesLines(names="tip speed"), static=True)
    rr.log("plots/memory_gap", rr.SeriesLines(names="mean gap"), static=True)

    for i, t in enumerate(r["t"]):
        rr.set_time("time", duration=float(t))
        rr.log("ribbon/memory", rr.LineStrips2D([flip(r["memory"][i])], colors=[70, 130, 255], radii=0.0015))
        rr.log("ribbon/chain", rr.LineStrips2D([flip(r["chain"][i])], colors=[255, 60, 200], radii=0.003))
        rr.log("tip/point", rr.Points2D([flip(r["tip"][i])], colors=[255, 255, 255], radii=0.006))
        rr.log("plots/tip_speed", rr.Scalars(float(r["speed"][i])))
        rr.log("plots/memory_gap", rr.Scalars(float(r["gap_mm"][i])))
    rr.disconnect()
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pattern", choices=list(PATTERNS), default="circle")
    ap.add_argument("--size", type=float, default=20, help="pattern size across, cm (default 20)")
    ap.add_argument("--speed", type=float, default=1.5, help="tip speed along the curve, m/s (default 1.5)")
    ap.add_argument("--length", type=float, default=1.0, help="ribbon length, m (default 1.0)")
    ap.add_argument("--links", type=int, default=200, help="links in the chain (default 200)")
    ap.add_argument("--seconds", type=float, default=10, help="run length, s (default 10)")
    ap.add_argument("--fps", type=int, default=60, help="frames a second shown (default 60)")
    ap.add_argument("--ramp", type=float, default=1.0, help="seconds to reach full speed (default 1)")
    ap.add_argument("--no-view", action="store_true", help="write the files but do not open the viewer")
    args = ap.parse_args()

    settings = {"pattern": args.pattern, "size_cm": args.size, "speed_m_s": args.speed,
                "ribbon_length_m": args.length, "links": args.links,
                "link_length_mm": round(args.length / args.links * 1000, 2),
                "seconds": args.seconds, "fps": args.fps, "ramp_s": args.ramp}
    r, scores = predict(args.pattern, args.size, args.speed, args.length, args.links,
                        args.seconds, args.fps, args.ramp)
    settings["model_steps_per_frame"] = r["steps_per_frame"]

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"chain-{stamp}-{args.pattern}-{args.size:g}cm-{args.links}links"
    RUNS.mkdir(exist_ok=True)
    path = log_run(run_id, settings, scores, r)
    (RUNS / f"{run_id}.json").write_text(json.dumps(
        {"run_id": run_id, "kind": "chain prediction", "settings": settings, "scores": scores}, indent=2))

    print(f"run {run_id}")
    for k, v in scores.items():
        print(f"  {k}: {v if v is None else round(v, 2)}")
    print(f"  recording: {path}")
    if not args.no_view:
        rerun = pathlib.Path(sys.executable).parent / "rerun"
        subprocess.Popen([str(rerun), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
