"""How cold a black plate on one cheap Peltier module gets, in a shallow box, and how fast.

    python frost/peltier.py                      plate sizes against heatsinks, at the best current
    python frost/peltier.py --volts 12           the same, wired straight to a 12 V supply
    python frost/peltier.py --run --plate-cm 8   one cycle in Rerun: cool, hold, melt by reversing

One TEC1-12706 under an aluminium plate (black, 3 mm), the plate's sides and
underside in foam, its top in a shallow closed box. The module is worked out
from its datasheet's four numbers, the usual way; cheap modules often do
worse than their sheet. The heatsink is one number, how many degrees its fins
rise for each watt: about 0.15 for a good tower cooler, 0.3 for a small CPU
cooler, 0.5 for the fin block in a cheap kit (guides, not measured).

Predictions, not measurements. Writes runs/<run id>.rrd and .json with --run.
"""
import argparse
import dataclasses
import datetime
import json
import pathlib
import subprocess
import sys

import numpy as np

import thermal as th

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
KELVIN = 273.15
# TEC1-12706, typical sheet: hot side at 25 C. Sellers' sheets differ a little.
V_MAX, I_MAX, DT_MAX, T_SHEET = 15.4, 6.4, 66.0, 25.0 + KELVIN


def sheet(dt_max=DT_MAX):
    """The module's Seebeck coefficient (V/K), resistance (ohm) and conductance (W/K), from its sheet.
    A cheap module that does worse than its sheet is best matched by a smaller dt_max."""
    return (V_MAX / T_SHEET, V_MAX / I_MAX * (T_SHEET - dt_max) / T_SHEET,
            I_MAX * V_MAX * (T_SHEET - dt_max) / (2 * T_SHEET * dt_max))


SEEBECK, RESIST, CONDUCT = sheet()
PASTE = 0.1  # K/W across thermal paste on a 40 mm module, each side
AL_RHO, AL_C = 2700.0, 900.0
FOAM_K, FOAM_T = 0.035, 0.02


@dataclasses.dataclass
class Plate:
    size: float = 0.10         # square, m
    thick: float = 0.003
    sink: float = 0.3          # K/W
    room: float = 20.0
    room_rh: float = 0.40
    box: bool = True
    box_leak: float = 0.3      # W/K from the box's air to the room: a guess
    dt_max: float = DT_MAX     # the module's largest temperature difference, K: 66 on the sheet


def module(i, cold, hot, dt_max=DT_MAX):
    """Heat the module draws from its cold face, puts out of its hot face, and the volts it needs. Kelvin, amps.
    Negative current runs it backwards: the cold face heats."""
    SEEBECK, RESIST, CONDUCT = sheet(dt_max)
    pull = SEEBECK * i * cold - 0.5 * i * i * RESIST - CONDUCT * (hot - cold)
    push = SEEBECK * i * hot + 0.5 * i * i * RESIST - CONDUCT * (hot - cold)
    return pull, push, SEEBECK * (hot - cold) + i * RESIST


def load(p, plate_c):
    """Heat leaking into the plate, W, and the box's air temperature."""
    area = p.size ** 2
    rig = th.Rig(width=p.size, room=p.room, hood=p.box, hood_leak=p.box_leak)
    h = th.h_air(plate_c, th.hood_air(rig, plate_c, 3.0), rig, 0.0, True)
    air = th.hood_air(rig, plate_c, h)
    h = th.h_air(plate_c, air, rig, 0.0, True)
    seen = th.top_seen(rig, air)
    foam = FOAM_K / FOAM_T * (area + 4 * p.size * p.thick)
    return area * (h * (air - plate_c) + th.radiate(plate_c, seen)) + foam * (p.room - plate_c), air


def settle(p, i, tries=400):
    """Plate, module faces and heatsink once steady at this current. C."""
    plate = cold = p.room - 5
    hot = p.room + 5
    for _ in range(tries):
        leak, air = load(p, plate)
        pull, push, volts = module(i, cold + KELVIN, hot + KELVIN, p.dt_max)
        # Move each temperature toward where its heat balances, gently.
        plate += 0.2 * (leak - pull) * (PASTE + 0.5)
        cold = plate - pull * PASTE
        hot += 0.3 * ((p.room + push * (p.sink + PASTE)) - hot)
    leak, air = load(p, plate)
    pull, push, volts = module(i, cold + KELVIN, hot + KELVIN, p.dt_max)
    return {"plate_c": plate, "hot_c": hot, "air_c": air, "amps": i, "volts": volts, "watts": volts * i, "pulled_w": pull}


def coldest(p, volts=None):
    """The best current, or what a fixed supply pushes through."""
    if volts:
        i = 0.0
        for _ in range(60):
            state = settle(p, i)
            i = max(0.0, min(I_MAX, i + 0.5 * (volts - state["volts"]) / sheet(p.dt_max)[1]))
        return settle(p, i)
    return min((settle(p, i) for i in np.linspace(0.5, I_MAX, 24)), key=lambda s: s["plate_c"])


def cycle(p, i_cool, plan, dt=0.5):
    """Step through (name, seconds, amps or None for the cooling current). The heatsink is taken as settled at
    each moment, which is quick for a fan-cooled tower. Returns logged rows."""
    capacity = AL_RHO * AL_C * p.size ** 2 * p.thick + 20.0  # plate, plus about the module's own
    plate, hot = p.room, p.room
    rows, t = [], 0.0
    for name, seconds, amps in plan:
        i = i_cool if amps is None else amps
        end = t + seconds
        while t < end:
            leak, air = load(p, plate)
            cold = plate
            for _ in range(3):
                pull, push, volts = module(i, cold + KELVIN, hot + KELVIN, p.dt_max)
                cold = plate - pull * PASTE
                hot = p.room + push * (p.sink + PASTE)
            plate += dt * (leak - pull) / capacity
            if not rows or t - rows[-1]["t"] >= 2.0:
                rows.append({"t": t, "phase": name, "plate_c": plate, "hot_c": hot, "air_c": air, "amps": i, "watts": volts * i})
            t += dt
    return rows


def first(rows, test):
    hit = next((r for r in rows if test(r)), None)
    return None if hit is None else hit["t"]


def table(base, volts=None):
    out = ["| Plate | Heatsink | Plate settles at | Current | Supply | Power | Minutes to −10 °C |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for cm in (6, 8, 10, 15):
        for sink, what in ((0.15, "good tower"), (0.3, "small CPU"), (0.5, "kit fins")):
            p = dataclasses.replace(base, size=cm / 100, sink=sink)
            s = coldest(p, volts)
            rows = cycle(p, s["amps"], [("cool", 1800, None)])
            reach = first(rows, lambda r: r["plate_c"] < -10)
            out.append(f"| {cm} cm | {what}, {sink} K/W | {s['plate_c']:.1f} °C | {s['amps']:.1f} A | {s['volts']:.1f} V | {s['watts']:.0f} W"
                       f" | {'never' if reach is None else f'{reach / 60:.1f}'} |")
    return "\n".join(out)


def log_rerun(p, rows, scores, path, run_id):
    import rerun as rr
    import rerun.blueprint as rrb
    rr.init("loopwright_frost_peltier", recording_id=run_id)
    rr.save(path, default_blueprint=rrb.Blueprint(rrb.Horizontal(
        rrb.Vertical(rrb.TimeSeriesView(origin="/temperature", name="Temperature (C)"), rrb.TimeSeriesView(origin="/power", name="Power (W)")),
        rrb.TextDocumentView(origin="/run", name="Run"), column_shares=[3, 2]), collapse_panels=True))
    dew, kind = th.frost_point(p.room_rh * th.vapour_water(p.room))
    for r in rows:
        rr.set_time("time", duration=r["t"])
        for name in ("plate_c", "hot_c", "air_c"):
            rr.log(f"temperature/{name[:-2]}", rr.Scalars(r[name]))
        rr.log(f"temperature/room_air_{kind}_point", rr.Scalars(dew))
        rr.log("power/module", rr.Scalars(r["watts"]))
    doc = [f"# {run_id}", "", "A prediction, not a measurement.", "", "| | |", "| --- | --- |"]
    doc += [f"| {k} | {v} |" for k, v in {**dataclasses.asdict(p), **scores}.items()]
    rr.log("run/summary", rr.TextDocument("\n".join(doc), media_type="text/markdown"), static=True)
    rr.disconnect()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--volts", type=float, help="wire the module straight to this supply instead of setting the best current")
    ap.add_argument("--open", action="store_true", help="no box over the plate")
    ap.add_argument("--box-leak", type=float, default=0.3, help="W/K, the box's air to the room: a guess")
    ap.add_argument("--room", type=float, default=20)
    ap.add_argument("--room-rh", type=float, default=40)
    ap.add_argument("--run", action="store_true", help="one cycle to Rerun: cool 15 min, melt 2 min backwards, cool 10 min")
    ap.add_argument("--plate-cm", type=float, default=8)
    ap.add_argument("--sink", type=float, default=0.3, help="heatsink, K/W")
    ap.add_argument("--melt-amps", type=float, default=2.0)
    ap.add_argument("--dt-max", type=float, default=DT_MAX, help="the module's strength: 66 on the sheet; cheap ones may act like 45 to 55")
    ap.add_argument("--no-view", action="store_true")
    args = ap.parse_args()
    base = Plate(size=args.plate_cm / 100, sink=args.sink, room=args.room, room_rh=args.room_rh / 100, box=not args.open,
                 box_leak=args.box_leak, dt_max=args.dt_max)
    if not args.run:
        how = f"wired to {args.volts:g} V" if args.volts else "at the best current"
        print(f"One TEC1-12706 acting like dT max {args.dt_max:g} K, 3 mm black aluminium plate, {'open' if args.open else 'in a closed box'},"
              f" room {args.room:g} C, {how}. Predicted, not measured.\n")
        print(table(base, args.volts))
        return
    best = coldest(base, args.volts)
    plan = [("cool", 900, None), ("melt", 120, -args.melt_amps), ("cool again", 600, None)]
    rows = cycle(base, best["amps"], plan)
    melt_from = next(r["t"] for r in rows if r["phase"] == "melt")
    clear = first([r for r in rows if r["t"] >= melt_from], lambda r: r["plate_c"] > 1)
    scores = {"settles_at_c": round(best["plate_c"], 1), "amps": round(best["amps"], 2), "volts": round(best["volts"], 1),
              "minutes_to_freezing": None if first(rows, lambda r: r["plate_c"] < 0) is None else round(first(rows, lambda r: r["plate_c"] < 0) / 60, 1),
              "minutes_to_10_below": None if first(rows, lambda r: r["plate_c"] < -10) is None else round(first(rows, lambda r: r["plate_c"] < -10) / 60, 1),
              "plate_at_end_of_cool_c": round([r for r in rows if r["phase"] == "cool"][-1]["plate_c"], 1),
              "seconds_to_melt": None if clear is None else round(clear - melt_from)}
    run_id = f"peltier-{datetime.datetime.now():%Y%m%d-%H%M%S}-{args.plate_cm:g}cm-sink{args.sink:g}"
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{run_id}.rrd"
    log_rerun(base, rows, scores, path, run_id)
    (RUNS / f"{run_id}.json").write_text(json.dumps({"run_id": run_id, "kind": "frost peltier prediction",
                                                     "settings": {**dataclasses.asdict(base), "plan": plan}, "scores": scores}, indent=2))
    print(f"run {run_id} (a prediction, not a measurement)")
    for k, v in scores.items():
        print(f"  {k.replace('_', ' ')}: {'never' if v is None else v}")
    print(f"  recording: {path}")
    if not args.no_view:
        subprocess.Popen([str(pathlib.Path(sys.executable).parent / "rerun"), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
