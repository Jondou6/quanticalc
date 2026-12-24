"""Accessible ramps (2010 ADA Standards 405 and IBC 1012) and means of
egress (IBC Chapter 10): occupant load, egress width, number of exits,
exit separation and travel distance (Dec 24, Jon: "ADA ramp requirements
and egress?").

Sizes are inches and areas square feet unless named otherwise. The limits
are the model documents'; the local code, its amendments and the building
official decide, and state accessibility codes can be stricter (exterior
ramps 48" wide in some states)."""
import math

# ---- ramps ---------------------------------------------------------------
# 2010 ADA Standards 405 / IBC 1012
RAMP_RISE_MAX = 30.0          # per run (405.6, 1012.4)
LANDING_LEN = 60.0            # landing length (405.7.3, 1012.6)
TURN_LANDING = 60.0           # 60" x 60" where a ramp turns (405.7.4)
CLEAR_WIDTH = 36.0            # between handrails (405.5, 1012.5.1)
HANDRAIL_RISE = 6.0           # handrails both sides above this rise (405.8)
HANDRAIL = (34.0, 38.0)       # handrail height (505.4)
HANDRAIL_EXT = 12.0           # extensions at top and bottom (505.10)
SLOPES = {                    # running slope: (1 in N, the most rise allowed)
    "1:12": (12.0, None, "1:12, the steepest allowed for new work"),
    "1:16": (16.0, None, "1:16, gentler"),
    "1:20": (20.0, None, "1:20 (shallower is a walk, not a ramp)"),
    "1:10": (10.0, 6.0, "1:10, existing sites where space is limited (6\" rise max)"),
    "1:8": (8.0, 3.0, "1:8, existing sites where space is limited (3\" rise max)"),
}
RAMP_LAYOUTS = {"straight": "Straight", "L": "L-shaped (90° turns)",
                "U": "Switchback (180° turns)"}


class AccessError(ValueError):
    pass


def _pos(v, what):
    v = float(v)
    if v != v or v <= 0:
        raise AccessError(f"{what} must be more than zero.")
    return v


def ramp(total_rise, slope="1:12", width=CLEAR_WIDTH, layout="straight",
         landing=LANDING_LEN, space=None):
    """An accessible ramp: runs of at most 30" rise, 60" landings between
    them (60" x 60" where it turns) and at the top and bottom, handrails
    and edge protection when the rise is over 6"."""
    rise = _pos(total_rise, "Total rise")
    n_in, cap, slope_name = SLOPES.get(slope, SLOPES["1:12"])
    width = _pos(width, "Clear width")
    landing = _pos(landing, "Landing length")
    runs = max(1, math.ceil(rise / RAMP_RISE_MAX - 1e-9))
    run_rise = rise / runs
    run_len = run_rise * n_in
    mids = runs - 1
    layout = layout if layout in RAMP_LAYOUTS else "straight"
    turn = layout in ("L", "U")
    mid_len = max(landing, TURN_LANDING) if turn else landing
    if layout == "straight":
        length, depth = runs * run_len + mids * landing, width
    elif layout == "U":
        # runs go back and forth side by side; the turning landings span
        # both runs at the ends
        per_side = math.ceil(runs / 2)
        length = per_side * run_len + (mid_len if mids else 0)
        depth = 2 * width if runs > 1 else width
    else:
        # each turn is 90°: alternate the runs between two directions
        a = sum(run_len for i in range(runs) if i % 2 == 0)
        b = sum(run_len for i in range(runs) if i % 2 == 1)
        corners = mids                        # one 60" x 60" landing a turn
        length = a + math.ceil(corners / 2) * mid_len
        depth = max(width, b + math.ceil(corners / 2) * mid_len)
    total_len = runs * run_len + mids * mid_len + 2 * LANDING_LEN
    checks = []
    checks.append((cap is None or rise <= cap + 1e-9,
                   f"Slope {slope}" + (f" (only for a total rise up to {cap:g}\")"
                                       if cap else ""), "ADA 405.2"))
    checks.append((run_rise <= RAMP_RISE_MAX + 1e-9,
                   f"Each run rises {run_rise:.2f}\" (at most 30\")",
                   "ADA 405.6 / IBC 1012.4"))
    checks.append((width >= CLEAR_WIDTH - 1e-9,
                   f"Clear width {width:g}\" between handrails (at least 36\")",
                   "ADA 405.5 / IBC 1012.5.1"))
    checks.append((landing >= LANDING_LEN - 1e-9,
                   f"Landings {landing:g}\" long (at least 60\"), as wide as "
                   "the ramp, at the top, bottom and between runs",
                   "ADA 405.7 / IBC 1012.6"))
    if turn and mids:
        checks.append((mid_len >= TURN_LANDING - 1e-9,
                       "Where the ramp turns, landings at least 60\" × 60\"",
                       "ADA 405.7.4"))
    rails = rise > HANDRAIL_RISE + 1e-9
    checks.append((None, ("Handrails on both sides, 34\" to 38\" high, "
                          "extending 12\" past the top and bottom of each run"
                          if rails else
                          "No handrails needed: the rise is 6\" or less"),
                   "ADA 405.8 / 505"))
    checks.append((None, "Cross slope 1:48 at most; firm, stable, slip-"
                   "resistant surface; edge protection on runs and landings",
                   "ADA 405.3, 405.4, 405.9"))
    if space:
        checks.append((length <= space + 1e-9,
                       f"Fits the {space:g}\" of space available"
                       + ("" if length <= space + 1e-9 else
                          f" (needs {length - space:.0f}\" more)"), "Space"))
    return {"rise": rise, "slope": slope, "slope_name": slope_name,
            "ratio": n_in, "percent": 100 / n_in,
            "angle": math.degrees(math.atan(1 / n_in)),
            "runs": runs, "run_rise": run_rise, "run_len": run_len,
            "mid_landings": mids, "mid_len": mid_len, "landing": landing,
            "width": width, "layout": layout,
            "layout_name": RAMP_LAYOUTS[layout], "length": length,
            "depth": depth, "total_len": total_len,
            "handrails": rails, "rail_lf": (2 * (runs * math.hypot(run_len, run_rise)
                                                + runs * 2 * HANDRAIL_EXT)
                                           if rails else 0.0),
            "checks": checks, "ok": all(c[0] is not False for c in checks)}


def ramp_diagram(r, fmt, colors=None):
    """A side elevation of the ramp unfolded: runs, landings, rise."""
    c = {"ramp": "#2f9e44", "floor": "#999", "text": "currentColor"}
    c.update(colors or {})
    pts, x, y = [(0.0, 0.0)], LANDING_LEN, 0.0
    pts.append((x, y))
    for i in range(r["runs"]):
        x += r["run_len"]
        y += r["run_rise"]
        pts.append((x, y))
        x += r["mid_len"] if i < r["runs"] - 1 else LANDING_LEN
        pts.append((x, y))
    W0, H0 = x, max(r["rise"], 1.0)
    # the rise is small next to the length: draw it 4x taller to read it
    vs = max(1.0, min(4.0, W0 / 8 / H0))
    H0 *= vs
    m = W0 * 0.05 + 12
    W, H = W0 + 2 * m, H0 + 2 * m + W0 * 0.06
    s = W / 640
    fs = 20 * s

    def X(v):
        return m + v

    def Y(v):
        return H - m - v * vs

    path = " ".join(f"{'M' if i == 0 else 'L'}{X(a):.1f},{Y(b):.1f}"
                    for i, (a, b) in enumerate(pts))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} '
           f'{H:.0f}" width="100%" role="img" aria-label="Ramp elevation">',
           f'<path d="{path}" fill="none" stroke="{c["ramp"]}" '
           f'stroke-width="{3 * s:.1f}"/>',
           f'<line x1="{X(0):.1f}" y1="{Y(0):.1f}" x2="{X(W0):.1f}" '
           f'y2="{Y(0):.1f}" stroke="{c["floor"]}" stroke-width="{1.5 * s:.1f}"/>']

    def label(x_, y_, t, anchor="middle"):
        out.append(f'<text x="{x_:.1f}" y="{y_:.1f}" font-size="{fs:.1f}" '
                   f'text-anchor="{anchor}" fill="{c["text"]}" '
                   f'font-family="system-ui,sans-serif">{t}</text>')

    label(X(W0 / 2), Y(0) + fs * 1.4,
          f"{fmt(r['total_len'])} overall, unfolded (height drawn ×{vs:.0f})"
          if vs > 1 else f"{fmt(r['total_len'])} overall, unfolded")
    label(X(LANDING_LEN + r["run_len"] / 2), Y(r["run_rise"] / 2) - fs * 0.6,
          f"{fmt(r['run_len'])} per run")
    label(X(W0) - fs * 0.3, Y(r["rise"]) - fs * 0.6, f"Rise {fmt(r['rise'])}", "end")
    out.append("</svg>")
    return "".join(out)


# ---- means of egress (IBC Chapter 10) --------------------------------------
# Table 1004.5, the common functions: (name, sq ft per occupant, gross/net,
# occupancy group for travel distance)
FUNCTIONS = {
    "business": ("Business (offices)", 150, "gross", "B"),
    "business_conc": ("Business, concentrated (call centers)", 50, "gross", "B"),
    "mercantile": ("Mercantile (retail sales)", 60, "gross", "M"),
    "storage": ("Storage, stock, shipping", 300, "gross", "S-1"),
    "warehouse": ("Warehouse", 500, "gross", "S-1"),
    "assembly_chairs": ("Assembly, chairs only (not fixed)", 7, "net", "A"),
    "assembly_standing": ("Assembly, standing space", 5, "net", "A"),
    "assembly_tables": ("Assembly, tables and chairs (restaurants)", 15, "net", "A"),
    "kitchen": ("Kitchen, commercial", 200, "gross", "A"),
    "classroom": ("Classroom", 20, "net", "E"),
    "daycare": ("Day care", 35, "net", "E"),
    "exercise": ("Exercise room", 50, "gross", "A"),
    "locker": ("Locker room", 50, "gross", "A"),
    "industrial": ("Industrial", 100, "gross", "F-1"),
    "residential": ("Residential", 200, "gross", "R"),
    "parking": ("Parking garage", 200, "gross", "S-2"),
    "mechanical": ("Accessory storage, mechanical room", 300, "gross", "S-1"),
}
# Table 1017.2: exit access travel distance, feet (without, with sprinklers)
TRAVEL = {"A": (200, 250), "E": (200, 250), "F-1": (200, 250),
          "M": (200, 250), "R": (200, 250), "S-1": (200, 250),
          "B": (200, 300), "F-2": (300, 400), "S-2": (300, 400),
          "U": (300, 400)}


def exits_needed(load):
    """Table 1006.3.3 (stories): 2 exits up to 500, 3 to 1,000, 4 above.
    A single exit is allowed only for small stories under 1006.3.3."""
    if load > 1000:
        return 4
    if load > 500:
        return 3
    return 2


def egress(spaces, sprinklered=False, voice_alarm=False, length_ft=0.0,
           width_ft=0.0, stairs=True):
    """spaces: [(function key, area sq ft)]. Returns the occupant load of
    each space and in all, the egress width the load needs (stairs and
    other components), the number of exits, their separation and the
    travel distance limit."""
    rows = []
    for key, area in spaces:
        if not area:
            continue
        name, factor, kind, group = FUNCTIONS[key]
        load = math.ceil(float(area) / factor - 1e-9)
        rows.append({"key": key, "name": name, "area": float(area),
                     "factor": factor, "kind": kind, "group": group,
                     "load": load})
    if not rows:
        raise AccessError("Give at least one space and its area.")
    load = sum(r["load"] for r in rows)
    reduced = sprinklered and voice_alarm          # 1005.3.1 / 1005.3.2 exceptions
    stair_f = 0.2 if reduced else 0.3
    other_f = 0.15 if reduced else 0.2
    stair_w = load * stair_f
    other_w = load * other_f
    n = exits_needed(load)
    min_stair = 44.0 if load >= 50 else 36.0       # 1011.2
    min_corr = 44.0 if load >= 50 else 36.0        # 1020.3
    diag = math.hypot(length_ft, width_ft) if length_ft and width_ft else 0.0
    sep = diag / (3 if sprinklered else 2) if diag else 0.0
    groups = {r["group"] for r in rows}
    travel = min(TRAVEL[g][1 if sprinklered else 0] for g in groups)
    single_ok = load <= 49
    return {"spaces": rows, "load": load, "stair_factor": stair_f,
            "other_factor": other_f, "stair_width": stair_w,
            "other_width": other_w, "exits": n, "single_exit_maybe": single_ok,
            "min_stair": min_stair, "min_corridor": min_corr,
            "stair_need": max(stair_w, min_stair) if stairs else 0.0,
            "corridor_need": max(other_w, min_corr),
            "per_exit_stair": max(stair_w / n, min_stair) if stairs else 0.0,
            "per_exit_door": max(other_w / n, 32.0),
            "diagonal": diag, "separation": sep, "travel": travel,
            "groups": sorted(groups), "sprinklered": sprinklered,
            "reduced": reduced}
