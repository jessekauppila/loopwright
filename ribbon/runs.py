"""List the runs in runs/, and open any of them together in one Rerun viewer.

    python ribbon/runs.py                      list every run, newest last
    python ribbon/runs.py --kind arm           only one kind: predict, arm, read or compare
    python ribbon/runs.py --last 10            only the ten newest
    python ribbon/runs.py --open 41            open run 41
    python ribbon/runs.py --open 38 41 42      open several; switch between them in the viewer's left panel
    python ribbon/runs.py --open latest        open the newest of each kind
    python ribbon/runs.py --note 41 "sags at the top of the loop"

The number in the first column is the run's place in the full list by age,
so it stays the same whatever filter is used, until a run is deleted.
A note is your own judgment of a run, kept in its .json file.
"""
import argparse
import json
import pathlib
import subprocess
import sys

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
KINDS = {"chain": "predict", "mount": "arm", "read": "read", "compare": "compare"}
ABOUT = {"predict": "both ribbon models on a flat pattern", "arm": "the arm, stick and physics ribbon",
         "read": "a video with what the reader found", "compare": "both models drawn over a video"}


def summary(kind, d):
    """The few settings and scores worth a glance, as one line."""
    s = {**d.get("settings", {}), **d.get("scores", {}), **d.get("results", {})}

    def pick(*keys):
        out = []
        for key, label, unit in keys:
            v = s.get(key)
            if v is not None:
                v = f"{round(v, 2):g}" if isinstance(v, float) else v
                out.append(f"{label} {v}{unit}".strip())
        return ", ".join(out)

    if kind == "predict":
        return pick(("pattern", "", ""), ("size_cm", "", " cm"), ("speed_m_s", "", " m/s"),
                    ("physics_weight_g_m2", "", " g/m2"), ("physics_droop_mean", "droop", ""),
                    ("memory_gap_mm_mean", "chain gap", " mm"))
    if kind == "arm":
        return pick(("arm", "", ""), ("mount", "", ""), ("pattern", "", ""), ("size_cm", "", " cm"),
                    ("tip_speed_shown_m_s", "shown at", " m/s"), ("max_tip_speed_m_s", "max", " m/s"),
                    ("limiting_joint", "limit", ""))
    if kind == "read":
        return pick(("video", "", ""), ("tip_speed_median_m_s", "tip", " m/s"),
                    ("tip_speed_median_px_s", "tip", " px/s"), ("frames_with_tip", "tip found in", " frames"))
    return pick(("video", "", ""), ("chain_gap_mm_mean", "chain gap", " mm"),
                ("physics_gap_mm_mean", "physics gap", " mm"), ("frames_scored", "over", " frames"))


def runs():
    """Every run with a recording, oldest first: number, id, kind, when, summary, note."""
    out = []
    for path in sorted(RUNS.glob("*.rrd"), key=lambda p: p.stem.split("-")[1:3]):
        parts = path.stem.split("-")
        kind = KINDS.get(parts[0])
        if kind is None or len(parts) < 3:
            continue
        record = path.with_suffix(".json")
        d = json.loads(record.read_text()) if record.exists() else {}
        when = f"{parts[1][4:6]}-{parts[1][6:8]} {parts[2][:2]}:{parts[2][2:4]}"
        out.append({"n": len(out) + 1, "id": path.stem, "kind": kind, "when": when, "path": path,
                    "record": record, "summary": summary(kind, d) if d else "(no settings file)",
                    "note": d.get("note", "")})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kind", choices=list(ABOUT), help="list only this kind")
    ap.add_argument("--last", type=int, help="list only the newest N")
    ap.add_argument("--open", nargs="+", metavar="N", help="run numbers to open, or 'latest'")
    ap.add_argument("--note", nargs=2, metavar=("N", "TEXT"), help="write your note on a run")
    args = ap.parse_args()
    every = runs()
    by_number = {r["n"]: r for r in every}

    if args.note:
        r = by_number.get(int(args.note[0]))
        if r is None:
            ap.error(f"no run numbered {args.note[0]}")
        d = json.loads(r["record"].read_text()) if r["record"].exists() else {"run_id": r["id"]}
        d["note"] = args.note[1]
        r["record"].write_text(json.dumps(d, indent=2))
        print(f"noted on {r['id']}")
        return

    if args.open:
        if args.open == ["latest"]:
            chosen = [[r for r in every if r["kind"] == k][-1] for k in ABOUT if any(r["kind"] == k for r in every)]
        else:
            missing = [n for n in args.open if not n.isdigit() or int(n) not in by_number]
            if missing:
                ap.error(f"no run numbered {', '.join(missing)}")
            chosen = [by_number[int(n)] for n in args.open]
        for r in chosen:
            print(f"opening {r['n']:>3}  {r['kind']:<8}{r['id']}")
        viewer = pathlib.Path(sys.executable).parent / "rerun"
        subprocess.Popen([str(viewer)] + [str(r["path"]) for r in chosen],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return

    shown = [r for r in every if not args.kind or r["kind"] == args.kind]
    if args.last:
        shown = shown[-args.last:]
    print(f"{'#':>3}  {'when':<12}{'kind':<9}what")
    for r in shown:
        print(f"{r['n']:>3}  {r['when']:<12}{r['kind']:<9}{r['summary']}")
        if r["note"]:
            print(f"{'':<26}note: {r['note']}")
    print("\nkinds: " + "; ".join(f"{k} = {v}" for k, v in ABOUT.items()))


if __name__ == "__main__":
    main()
