"""How cold the glass gets, how fast, and how long the heater pads take to clear it.

    python frost/thermal.py --steady                  coldest the glass gets, four ways of setting up
    python frost/thermal.py --steady --thickness-mm 3
    python frost/thermal.py --under-fan 1.5 --hood    one cycle: cool, melt, cool again; opens Rerun

A slice through the middle of the pane: heat flows through the glass's
thickness and along its width. Below, the cooler's cold air and its cold
walls; above, room air or the hood's air, and whatever the glass sees.
Natural and fan-driven air are worked out from the textbook flat-plate
formulas; glass radiates to what it faces.

These are predictions, not measurements. The weakest guesses: how much air
leaks through the hood (--hood-leak), that the cooler's walls sit at its air
temperature, and that the hood's walls sit halfway between its air and the
room's. The glass test is what checks them.

Writes runs/<run id>.rrd and runs/<run id>.json.
"""
import argparse
import dataclasses
import datetime
import json
import pathlib
import subprocess
import sys

import numpy as np

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
GLASS_K, GLASS_RHO, GLASS_C = 1.0, 2500.0, 840.0  # soda-lime glass: W/m K, kg/m3, J/kg K
EMISSIVITY = 0.9
SIGMA = 5.67e-8
AIR_K, AIR_NU, AIR_ALPHA, PR = 0.024, 1.4e-5, 2.0e-5, 0.71  # air near 0 C
PAD_LONG, PAD_WIDE = 0.10, 0.05  # Adafruit 1481, m
PAD_W = 3.7  # each, at 5 V: 0.74 A (Adafruit's guide). Not measured here.


@dataclasses.dataclass
class Rig:
    width: float = 0.15          # pane, square, m
    thickness: float = 0.006     # m
    cooler: float = -22.0        # air and walls inside, C
    room: float = 20.0           # C
    room_rh: float = 0.40
    hood: bool = False
    hood_fan: float = 0.0        # air speed across the top, m/s
    hood_leak: float = 0.2       # W/K from hood air to the room, through foam and gaps: a guess
    under_fan: float = 0.0       # air speed across the underside, m/s
    pad_w: float = PAD_W
    pads: int = 2                # under each end

    def label(self):
        return f"{self.thickness * 1000:g}mm-{'hood' if self.hood else 'open'}-fan{self.under_fan:g}"


def h_still(surface, air, size, faces_up):
    """Heat moved by still air over a flat plate, W/m2 K. Warm air rising off a plate stirs it; cold air pooling does not."""
    rise = surface - air
    if abs(rise) < 1e-6:
        return 0.0
    ra = 9.81 / (273.15 + (surface + air) / 2) * abs(rise) * size ** 3 / (AIR_NU * AIR_ALPHA)
    stirring = (rise > 0) == faces_up
    nu = (0.54 if stirring else 0.27) * ra ** 0.25
    return nu * AIR_K / size


def h_moving(speed, length):
    """Air blown along a plate, laminar."""
    if speed <= 0:
        return 0.0
    return 0.664 * np.sqrt(speed * length / AIR_NU) * PR ** (1 / 3) * AIR_K / length


def h_air(surface, air, rig, speed, faces_up):
    size = rig.width / 4  # area over perimeter, for a square
    return (h_still(surface, air, size, faces_up) ** 3 + h_moving(speed, rig.width) ** 3) ** (1 / 3)


def radiate(surface, seen):
    """W/m2 into the surface from what it faces."""
    return EMISSIVITY * SIGMA * ((seen + 273.15) ** 4 - (surface + 273.15) ** 4)


def hood_air(rig, top_mean, h_top):
    """The hood's air settles where heat in from the room meets heat out to the glass."""
    if not rig.hood:
        return rig.room
    glass = h_top * rig.width ** 2
    return (glass * top_mean + rig.hood_leak * rig.room) / (glass + rig.hood_leak)


def top_seen(rig, air):
    return rig.room if not rig.hood else (air + rig.room) / 2


def pad_flux(rig, x):
    """W/m2 under the glass at each x, from the pads at the ends, spread over the pane's depth."""
    flux = np.zeros_like(x)
    if rig.pads:
        strip = rig.pad_w * min(1.0, PAD_LONG / rig.width) / (PAD_WIDE * min(PAD_LONG, rig.width))
        ends = (x < PAD_WIDE) | (x > rig.width - PAD_WIDE) if rig.pads == 2 else x < PAD_WIDE
        flux[ends] = strip
    return flux


def steady(rig, tries=200):
    """The pane far from the pads, once settled: (top, bottom, hood air), C."""
    top = bottom = (rig.room + rig.cooler) / 2
    for _ in range(tries):
        h_top = h_air(top, hood_air(rig, top, 4.0), rig, rig.hood_fan, True)
        air = hood_air(rig, top, h_top)
        h_top = h_air(top, air, rig, rig.hood_fan, True)
        rad_top = radiate(top, top_seen(rig, air)) / (top_seen(rig, air) - top + 1e-9)
        h_bot = h_air(bottom, rig.cooler, rig, rig.under_fan, False)
        rad_bot = radiate(bottom, rig.cooler) / (rig.cooler - bottom + 1e-9)
        # Two sources above (air, what it sees), conduction through, two below (both at the cooler's temperature).
        above = (h_top * air + rad_top * top_seen(rig, air)) / (h_top + rad_top)
        r = 1 / (h_top + rad_top) + rig.thickness / GLASS_K + 1 / (h_bot + rad_bot)
        flow = (above - rig.cooler) / r
        top, bottom = 0.5 * top + 0.5 * (above - flow / (h_top + rad_top)), 0.5 * bottom + 0.5 * (rig.cooler + flow / (h_bot + rad_bot))
    return top, bottom, air


def simulate(rig, plan, start=None, nx=60, nz=6, every=10.0):
    """Step the slice through a plan of (name, minutes, pads on, fan under the glass on). Returns times, phase names, top and
    bottom temperatures across the width at each logged time, hood air, and the x positions."""
    dx, dz = rig.width / nx, rig.thickness / nz
    x = (np.arange(nx) + 0.5) * dx
    alpha = GLASS_K / (GLASS_RHO * GLASS_C)
    dt = 0.2 / alpha / (1 / dx ** 2 + 1 / dz ** 2)
    temp = np.full((nz, nx), rig.room if start is None else start, float)
    flux_on = pad_flux(rig, x)
    log = {"t": [], "phase": [], "top": [], "bottom": [], "air": []}
    t, next_log = 0.0, 0.0
    for name, minutes, pads, fan in plan:
        under = rig.under_fan if fan else 0.0
        end = t + minutes * 60
        while t < end - 1e-9:
            top, bottom = temp[-1], temp[0]
            mean_top = float(top.mean())
            h_top = h_air(mean_top, hood_air(rig, mean_top, 4.0), rig, rig.hood_fan, True)
            air = hood_air(rig, mean_top, h_top)
            seen = top_seen(rig, air)
            q_top = np.array([h_air(s, air, rig, rig.hood_fan, True) for s in top]) * (air - top) + radiate(top, seen)
            q_bot = np.array([h_air(s, rig.cooler, rig, under, False) for s in bottom]) * (rig.cooler - bottom) \
                + radiate(bottom, rig.cooler) + (flux_on if pads else 0)
            if t >= next_log - 1e-9:
                for key, value in (("t", t), ("phase", name), ("top", top.copy()), ("bottom", bottom.copy()), ("air", air)):
                    log[key].append(value)
                next_log += every
            padded = np.pad(temp, 1, mode="edge")  # the edges sit on the cooler's rim: no flow out sideways
            lap = (padded[1:-1, 2:] - 2 * temp + padded[1:-1, :-2]) / dx ** 2 + (padded[2:, 1:-1] - 2 * temp + padded[:-2, 1:-1]) / dz ** 2
            change = alpha * lap
            change[-1] += q_top / (GLASS_RHO * GLASS_C * dz)
            change[0] += q_bot / (GLASS_RHO * GLASS_C * dz)
            temp = temp + dt * change
            t += dt
    for key, value in (("t", t), ("phase", plan[-1][0]), ("top", temp[-1].copy()), ("bottom", temp[0].copy()), ("air", air)):
        log[key].append(value)  # and where it ended
    return {k: np.array(v) if k != "phase" else v for k, v in log.items()} | {"x": x}


def vapour_water(c):
    return 611.2 * np.exp(17.62 * c / (243.12 + c))


def vapour_ice(c):
    return 611.15 * np.exp(22.46 * c / (272.62 + c))


def _solve(curve, pa, lo, hi):
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if curve(mid) < pa else (lo, mid)
    return (lo + hi) / 2


def frost_point(pa):
    """Where air holding this much water vapour first wets or frosts a surface cooling down, C.

    Returns (temperature, "dew" or "frost"). Dew above freezing means a film of
    water forms first and then freezes: the milky crust, not ferns."""
    dew = _solve(vapour_water, pa, -60.0, 60.0)
    return (dew, "dew") if dew > 0 else (_solve(vapour_ice, pa, -80.0, 0.0), "frost")


# From the handoff, recalled from Nakaya's diagram and not yet checked against Libbrecht.
BANDS = [(0, -3, "thin plates"), (-3, -8, "needles and columns"), (-8, -10, "between bands"),
         (-10, -20, "plates, or fern-like dendrites when damp (best near -15)"), (-20, -99, "small plates and columns")]


def band(c):
    if c >= 0:
        return "no frost: above freezing"
    return next(words for hi, lo, words in BANDS if lo < c <= hi)


def first_below(t, values, limit):
    hits = np.nonzero(values < limit)[0]
    return float(t[hits[0]]) if len(hits) else None


def summarise(rig, run, plan):
    t, top = run["t"], run["top"]
    middle = top[:, top.shape[1] // 2]
    phases = np.array(run["phase"])
    out = {"middle_top_end_of_first_cool_c": round(float(middle[phases == plan[0][0]][-1]), 1)}
    for limit in (0, -10, -15):
        hit = first_below(t, middle, limit)
        out[f"minutes_to_{abs(limit)}_below" if limit else "minutes_to_freezing"] = None if hit is None else round(hit / 60, 1)
    melting = phases == "melt"
    if melting.any() and top[melting][0].max() < 0:
        start = t[melting][0]
        clear = []
        for column in top[melting].T:
            warm = np.nonzero(column > 1.0)[0]
            clear.append((t[melting][warm[0]] - start) / 60 if len(warm) else np.nan)
        clear = np.array(clear)
        out["melt_minutes_over_pads"] = round(float(np.nanmin(clear)), 1) if np.isfinite(clear).any() else None
        out["melt_minutes_whole_pane"] = round(float(clear.max()), 1) if np.isfinite(clear).all() else None
        out["share_cleared_by_end_of_melt"] = round(float(np.isfinite(clear).mean()), 2)
        out["middle_top_end_of_melt_c"] = round(float(top[melting][-1, top.shape[1] // 2]), 1)
    point, kind = frost_point(rig.room_rh * vapour_water(rig.room))
    out[f"room_air_{kind}_point_c"] = round(point, 1)
    return out


def table(rigs):
    lines = ["| Set-up | Top of the glass | Underside | Hood air | Frost from room air? | Band (from the handoff) |", "| --- | --- | --- | --- | --- | --- |"]
    for name, rig in rigs:
        top, bottom, air = steady(rig)
        pa = rig.room_rh * vapour_water(rig.room)
        point, kind = frost_point(pa)
        grows = "no" if top >= 0 or vapour_ice(top) >= pa else ("yes, but water first" if kind == "dew" else "yes")
        lines.append(f"| {name} | {top:.1f} C | {bottom:.1f} C | {air:.1f} C | {grows} | {band(top)} |")
    return "\n".join(lines)


def four_ways(rig):
    out = []
    for hood in (False, True):
        for fan in (0.0, rig.under_fan or 1.5):
            setup = dataclasses.replace(rig, hood=hood, under_fan=fan)
            out.append((f"{'hood' if hood else 'open top'}, {'fan under the glass' if fan else 'no fan'}", setup))
    return out


def colour(t, lo=-25.0, hi=20.0):
    """Blue below freezing, white at it, orange above."""
    f = np.clip(np.where(t < 0, t / lo, t / hi), 0, 1)[..., None]
    white, blue, orange = np.array([245, 248, 250]), np.array([30, 110, 190]), np.array([235, 110, 40])
    return (white + (np.where(t[..., None] < 0, blue, orange) - white) * f).astype(np.uint8)


def log_rerun(rig, run, plan, scores, path, run_id):
    import rerun as rr
    import rerun.blueprint as rrb

    blueprint = rrb.Blueprint(rrb.Horizontal(
        rrb.Vertical(rrb.TimeSeriesView(origin="/temperature", name="Temperature (C)"),
                     rrb.Spatial2DView(origin="/across", name="Top of the glass, across the pane: blue is below freezing")),
        rrb.Vertical(rrb.Spatial2DView(origin="/history", name="Top of the glass over time: across, left to right; time, top to bottom"),
                     rrb.TextDocumentView(origin="/run", name="Run")), column_shares=[3, 2]), collapse_panels=True)
    rr.init("loopwright_frost_thermal", recording_id=run_id)
    rr.save(path, default_blueprint=blueprint)
    x_cm = run["x"] * 100
    middle, pad = len(x_cm) // 2, 2
    frost, kind = frost_point(rig.room_rh * vapour_water(rig.room))
    for i, t in enumerate(run["t"]):
        rr.set_time("time", duration=float(t))
        for name, value in (("top_middle", run["top"][i, middle]), ("top_over_a_pad", run["top"][i, pad]),
                            ("underside_middle", run["bottom"][i, middle]), ("hood_air" if rig.hood else "room_air", run["air"][i]),
                            (f"room_air_{kind}_point", frost)):
            rr.log(f"temperature/{name}", rr.Scalars(float(value)))
        line = np.stack([x_cm * 10, -run["top"][i] * 10], axis=1)
        rr.log("across/top", rr.LineStrips2D([line], colors=[[30, 110, 190]], radii=1.5))
        rr.log("across/freezing", rr.LineStrips2D([[[0, 0], [x_cm[-1] * 10, 0]]], colors=[[150, 150, 150]], radii=0.5))
    picture = np.repeat(np.repeat(colour(run["top"]), 1, axis=0), 6, axis=1)
    rr.log("history/top", rr.Image(picture), static=True)
    doc = [f"# {run_id}", "", "A prediction, not a measurement.", "", "| | |", "| --- | --- |"]
    doc += [f"| {k} | {v} |" for k, v in {**dataclasses.asdict(rig), "plan": plan, **scores}.items()]
    rr.log("run/summary", rr.TextDocument("\n".join(doc), media_type="text/markdown"), static=True)
    rr.disconnect()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--steady", action="store_true", help="print how cold the glass settles, four ways, and stop")
    ap.add_argument("--thickness-mm", type=float, default=6)
    ap.add_argument("--width-cm", type=float, default=15)
    ap.add_argument("--cooler", type=float, default=-22, help="air inside the cooler, C")
    ap.add_argument("--room", type=float, default=20, help="C")
    ap.add_argument("--room-rh", type=float, default=40, help="percent")
    ap.add_argument("--hood", action="store_true")
    ap.add_argument("--hood-fan", type=float, default=0, help="air speed over the top, m/s")
    ap.add_argument("--hood-leak", type=float, default=0.2, help="W/K, hood air to room: a guess")
    ap.add_argument("--under-fan", type=float, default=0, help="air speed under the glass, inside the cooler, m/s")
    ap.add_argument("--pad-w", type=float, default=PAD_W, help="each pad's power, W")
    ap.add_argument("--cool", type=float, default=40, help="minutes cooling from room temperature")
    ap.add_argument("--melt", type=float, default=8, help="minutes with the pads on, and the fan under the glass off")
    ap.add_argument("--after", type=float, default=20, help="minutes cooling again")
    ap.add_argument("--no-view", action="store_true")
    args = ap.parse_args()
    rig = Rig(width=args.width_cm / 100, thickness=args.thickness_mm / 1000, cooler=args.cooler, room=args.room,
              room_rh=args.room_rh / 100, hood=args.hood, hood_fan=args.hood_fan, hood_leak=args.hood_leak,
              under_fan=args.under_fan, pad_w=args.pad_w)
    if args.steady:
        print(f"{args.thickness_mm:g} mm glass, cooler {args.cooler:g} C, room {args.room:g} C at {args.room_rh:g}% humidity. Predicted, not measured.\n")
        print(table(four_ways(rig)))
        return
    plan = [("cool", args.cool, False, True), ("melt", args.melt, True, False), ("cool again", args.after, False, True)]
    run = simulate(rig, plan)
    scores = summarise(rig, run, plan)
    run_id = f"thermal-{datetime.datetime.now():%Y%m%d-%H%M%S}-{rig.label()}"
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{run_id}.rrd"
    log_rerun(rig, run, plan, scores, path, run_id)
    (RUNS / f"{run_id}.json").write_text(json.dumps({"run_id": run_id, "kind": "frost thermal prediction",
                                                     "settings": {**dataclasses.asdict(rig), "plan": plan}, "scores": scores}, indent=2))
    print(f"run {run_id} (a prediction, not a measurement)")
    for k, v in scores.items():
        print(f"  {k.replace('_', ' ')}: {'never, in this run' if v is None else v}")
    print(f"  recording: {path}")
    if not args.no_view:
        subprocess.Popen([str(pathlib.Path(sys.executable).parent / "rerun"), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
