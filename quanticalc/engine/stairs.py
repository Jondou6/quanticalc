"""Stair layout to the residential (IRC) or commercial (IBC) code (Dec 24,
Jon: "residential and commercial are completely different").

plan() lays out a straight, L-shaped or U-shaped stair from the floor-to-
floor height: risers, treads, flights and landings, the stringers, the
stairwell opening the headroom needs, and a check of every limit the code
sets, each with its section. diagram() draws it as an SVG elevation (and a
plan view for L and U stairs).

All sizes are inches. The limits are the model codes' (2021 and 2024
IRC / IBC); the local code and its amendments decide."""
import math

# Every limit the calculator checks, by code. None = no such limit.
RULES = {
    "irc": dict(
        name="Residential (IRC)", short="IRC",
        riser_max=7.75, riser_min=None, tread_min=10.0,
        width_min=36.0, headroom=80.0, flight_rise_max=151.0,
        landing_min=36.0, nosing_min=0.75, nosing_max=1.25,
        nosing_needed_below=11.0, handrail=(34.0, 38.0), guard=36.0,
        sec=dict(width="R311.7.1", headroom="R311.7.2",
                 rise="R311.7.3", riser="R311.7.5.1", tread="R311.7.5.2",
                 nosing="R311.7.5.3", landing="R311.7.6",
                 handrail="R311.7.8.1", guard="R312.1.2")),
    "ibc": dict(
        name="Commercial (IBC)", short="IBC",
        riser_max=7.0, riser_min=4.0, tread_min=11.0,
        width_min=44.0, width_min_small=36.0, headroom=80.0,
        flight_rise_max=144.0, landing_min=None, landing_cap=48.0,
        nosing_min=None, nosing_max=1.25, nosing_needed_below=None,
        handrail=(34.0, 38.0), guard=42.0,
        sec=dict(width="1011.2", headroom="1011.3", rise="1011.8",
                 riser="1011.5.2", tread="1011.5.2", nosing="1011.5.5",
                 landing="1011.6", handrail="1014.2", guard="1015.3")),
}
LAYOUTS = {"straight": "Straight", "L": "L-shaped (one 90° landing)",
           "U": "U-shaped (one 180° landing)"}
STOCK_FT = (8, 10, 12, 14, 16, 18, 20)
# cut (notched) stringers, from deck guidance (AWC DCA 6 and the state
# codes built on it): at least 5" of solid wood below the notches, no more
# than 18" apart, and a horizontal span of 6' or less
THROAT_MIN = 5.0
CUT_SPAN_MAX = 72.0
CUT_SPACING_MAX = 18.0


class StairError(ValueError):
    pass


def _pos(v, what):
    v = float(v)
    if v != v or v <= 0:
        raise StairError(f"{what} must be more than zero.")
    return v


def rules(code):
    return RULES.get(code, RULES["irc"])


def _landing_depth(r, width, layout):
    """The smallest landing the code allows, measured in the direction of
    travel."""
    if r["short"] == "IRC":
        # at least 36", and an L landing is as deep as the stair is wide
        return max(r["landing_min"], width if layout == "L" else 0.0)
    # IBC: as deep as the stair is wide; on a straight run it need not be
    # more than 48"
    return min(width, r["landing_cap"]) if layout == "straight" else width


def plan(total_rise, code="irc", riser_max=None, tread=None, nosing=None,
         tread_thick=1.0, width=None, occupants_50=True, layout="straight",
         landing_at=None, landing_depth=None, floor_thick=10.0,
         opening=None, board_depth=11.25, stringer_spacing=16.0,
         space=None, landings_wanted=None):
    """Lay out a stair. Returns the flights, the totals, the stringers, the
    headroom and opening, and `checks`: (ok, what, section) for each limit,
    where ok is True, False (fails) or None (advice)."""
    r = rules(code)
    rise = _pos(total_rise, "Floor-to-floor height")
    riser_max = _pos(riser_max or r["riser_max"], "Largest riser")
    tread = _pos(tread or r["tread_min"], "Tread depth")
    width_min = r["width_min"]
    if r["short"] == "IBC" and not occupants_50:
        width_min = r["width_min_small"]
    width = _pos(width or width_min, "Stair width")
    nosing = r["nosing_min"] if nosing is None and r["nosing_min"] else \
        float(nosing or 0)
    layout = layout if layout in LAYOUTS else "straight"

    n = max(1, math.ceil(rise / riser_max - 1e-9))
    if r["riser_min"] and rise / n < r["riser_min"] and n > 1:
        n = max(1, int(rise // r["riser_min"]))
    riser = rise / n

    # flights: a landing for L and U stairs, and on a straight run whenever
    # one flight would rise more than the code allows
    flights = [n]
    if layout in ("L", "U") and n >= 2:
        lower = int(landing_at) if landing_at else n // 2
        lower = min(max(1, lower), n - 1)
        flights = [lower, n - lower]
    elif layout == "straight" and landings_wanted and n >= 2:
        # a straight run with landings chosen: the first after landing_at
        # risers if given, the rest split as evenly as the risers allow
        want = min(int(landings_wanted), n - 1)
        if landing_at and want == 1:
            lower = min(max(1, int(landing_at)), n - 1)
            flights = [lower, n - lower]
        else:
            base_k, extra = divmod(n, want + 1)
            flights = [base_k + (1 if i < extra else 0) for i in range(want + 1)]
    max_k = max(1, int(r["flight_rise_max"] // riser))
    auto_landings = 0
    while any(k > max_k for k in flights):
        i = max(range(len(flights)), key=lambda j: flights[j])
        k = flights[i]
        flights[i:i + 1] = [k // 2 + k % 2, k // 2]
        auto_landings += 1
    landings = len(flights) - 1
    land = float(landing_depth) if landing_depth else \
        _landing_depth(r, width, layout)

    fl = []
    base = 0.0
    for k in flights:
        treads = k - 1                      # the landing or floor is the last
        run = treads * tread
        f_rise = k * riser
        fl.append({"risers": k, "treads": treads, "rise": f_rise,
                   "run": run, "base": base,
                   "line": math.hypot(f_rise, run) if run else f_rise,
                   "span": run})
        base += f_rise
    for f in fl:
        f["stock"] = next((st for st in STOCK_FT if st * 12 >= f["line"] + board_depth),
                          math.ceil((f["line"] + board_depth) / 12))
    # each landing: its height above the lower floor (the walking surface,
    # a whole number of risers up), the frame under it and its size
    land_list = []
    for i, f in enumerate(fl[:-1]):
        h = f["base"] + f["rise"]
        size_w = 2 * width if layout == "U" else width
        land_list.append({"after": sum(x["risers"] for x in fl[:i + 1]),
                          "height": h, "frame": h - tread_thick,
                          "width": size_w, "depth": land})
    # every stairway needs a landing (clear floor) at the top and bottom
    end_depth = r["landing_min"] if r["short"] == "IRC" else min(width, r["landing_cap"])
    total_treads = sum(f["treads"] for f in fl)
    total_run = sum(f["run"] for f in fl)
    if layout == "straight":
        length, depth = total_run + landings * land, width
    elif layout == "L":
        length = fl[0]["run"] + width
        depth = width + sum(f["run"] for f in fl[1:]) + \
            max(0, landings - 1) * land
    else:                                   # U: two flights side by side
        length = max(f["run"] for f in fl) + land
        depth = 2 * width

    # stringers
    notch = riser * tread / math.hypot(riser, tread)
    throat = board_depth - notch
    spacing = _pos(stringer_spacing, "Stringer spacing")
    count = max(2, math.ceil(width / spacing - 1e-9) + 1)
    longest = max(f["line"] for f in fl)
    stock = next((s for s in STOCK_FT if s * 12 >= longest + board_depth),
                 math.ceil((longest + board_depth) / 12))

    # headroom: where the line of nosings comes within the headroom of the
    # underside of the floor above, the floor has to be open
    top = fl[-1]
    slope = riser / tread
    clear = rise - floor_thick - r["headroom"] - top["base"] - riser
    x_crit = clear / slope
    open_need = max(0.0, top["run"] - x_crit)
    if open_need > top["run"]:
        open_need = top["run"]

    checks = []
    sec = r["sec"]

    def check(ok, text, key):
        checks.append((ok, text, f"{r['short']} {sec[key]}"))

    check(riser <= r["riser_max"] + 1e-9,
          f"Risers {riser:.3f}\" (at most {r['riser_max']:g}\")", "riser")
    if r["riser_min"]:
        check(riser >= r["riser_min"] - 1e-9,
              f"Risers at least {r['riser_min']:g}\"", "riser")
    check(tread >= r["tread_min"] - 1e-9,
          f"Treads {tread:g}\" (at least {r['tread_min']:g}\")", "tread")
    if r["nosing_needed_below"] and tread < r["nosing_needed_below"]:
        check(r["nosing_min"] - 1e-9 <= nosing <= r["nosing_max"] + 1e-9,
              f"Nosing {nosing:g}\" (3/4\" to 1-1/4\" where treads are under "
              f"{r['nosing_needed_below']:g}\")", "nosing")
    elif nosing:
        check(nosing <= r["nosing_max"] + 1e-9,
              f"Nosing {nosing:g}\" (at most {r['nosing_max']:g}\")", "nosing")
    who = "" if r["short"] == "IRC" else (
        " for 50 or more people" if occupants_50 else " for fewer than 50 people")
    check(width >= width_min - 1e-9,
          f"Width {width:g}\" (at least {width_min:g}\"{who})", "width")
    worst = max(f["rise"] for f in fl)
    check(worst <= r["flight_rise_max"] + 1e-9,
          f"Each flight rises {worst / 12:.2f}' (at most "
          f"{r['flight_rise_max']:g}\" between landings)", "rise")
    if landings:
        need = _landing_depth(r, width, layout)
        check(land >= need - 1e-9,
              f"Landing {land:g}\" deep (at least {need:g}\")", "landing")
    check(None, f"A landing at the top and bottom: clear floor at least "
          f"{end_depth:g}\" deep and as wide as the stair", "landing")
    if opening is not None and opening > 0:
        check(opening >= open_need - 1e-9,
              f"Stairwell opening {opening:g}\" long gives "
              f"{r['headroom']:g}\" headroom (needs {open_need:.1f}\")",
              "headroom")
    check(None, f"Handrail {r['handrail'][0]:g}\" to {r['handrail'][1]:g}\" "
          "above the nosings", "handrail")
    check(None, f"Guards at least {r['guard']:g}\" high on open sides more "
          "than 30\" above the floor", "guard")
    if space:
        checks.append((length <= space + 1e-9,
                       f"Fits the {space:g}\" of space available"
                       + ("" if length <= space + 1e-9 else
                          f" (needs {length - space:.1f}\" more)"),
                       "Space"))
    comfort = 2 * riser + tread
    advice = []
    if not 24 <= comfort <= 25.5:
        advice.append(f"2 risers + 1 tread is {comfort:.1f}\"; 24\" to 25\" "
                      "feels best.")
    if throat < THROAT_MIN:
        advice.append(f"Only {throat:.1f}\" of stringer is left below the "
                      f"notches; cut stringers want {THROAT_MIN:g}\" - use a "
                      "deeper board or solid stringers.")
    if max(f["span"] for f in fl) > CUT_SPAN_MAX:
        advice.append("A cut stringer spanning more than 6' horizontally "
                      "needs a mid support or solid stringers (deck guides).")
    if spacing > CUT_SPACING_MAX:
        advice.append("Cut stringers more than 18\" apart: check the treads' "
                      "span.")

    # marks along the stringer's top edge, all from one zero at the bottom
    step = math.hypot(riser, tread)
    marks = [round(step * i, 4) for i in range(1, max(f["risers"] for f in fl))]

    return {
        "landing_list": land_list, "end_depth": end_depth,
        "length_with_ends": length + (2 * end_depth if layout == "straight"
                                      else end_depth * 2),
        "step_on_stringer": step, "marks": marks, "space": space,
        "code": r["name"], "short": r["short"], "rules": r,
        "layout": layout, "layout_name": LAYOUTS[layout],
        "risers": n, "riser": riser, "tread": tread, "treads": total_treads,
        "nosing": nosing, "width": width, "rise": rise, "run": total_run,
        "flights": fl, "landings": landings, "auto_landings": auto_landings,
        "landing_depth": land if landings else 0.0,
        "length": length, "depth": depth,
        "angle": math.degrees(math.atan2(riser, tread)),
        "first_riser_cut": riser - tread_thick, "tread_thick": tread_thick,
        "stringers": count, "stringer_line": longest, "stringer_stock": stock,
        "notch": notch, "throat": throat, "board_depth": board_depth,
        "opening_needed": open_need, "opening": opening,
        "floor_thick": floor_thick, "headroom": r["headroom"],
        "comfort": comfort, "checks": checks, "advice": advice,
        "ok": all(c[0] is not False for c in checks)}


# ---- the drawing ---------------------------------------------------------

def _fi(inches):
    from .ftin import feet_inches
    return feet_inches(inches, 16)


COLORS = {"line": "#888", "step": "#2f9e44", "fill": "#2f9e44",
          "floor": "#999", "text": "currentColor", "warn": "#e03131",
          "head": "#1c7ed6", "landing": "#1c7ed6"}


def _mark(x, y, fs, anchor="end"):
    """QuantiCalc's mark on every drawing (Dec 31, Jon: in case of a
    screenshot): small and faint, in a corner."""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{fs:.1f}" '
            f'text-anchor="{anchor}" fill="#888" fill-opacity=".55" '
            f'font-family="system-ui,sans-serif">Made with QuantiCalc</text>')


def _svg_open(x, y, w, h, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:.0f} {y:.0f} '
            f'{w:.0f} {h:.0f}" width="100%" role="img" aria-label="{label}">')


def diagram(p, fmt=None, colors=None):
    """The stair drawn three ways (Dec 31), each its own SVG: the side view
    (flights unfolded, landings between, the floor above, the opening and
    headroom), the plan (every tread numbered, the UP arrow, the landings and
    the overall size) and a 3D view. The apps show one at a time with a
    Side / Plan / 3D switch, and print all three. fmt turns inches into the
    text shown (feet-inches by default)."""
    return side_view(p, fmt, colors) + plan_view(p, fmt, colors) + \
        iso_view(p, fmt, colors)


def side_view(p, fmt=None, colors=None):
    """The elevation: the steps (flights unfolded, landings between them),
    the floor above with its opening, the headroom line and dimensions."""
    fmt = fmt or _fi
    c = dict(COLORS)
    c.update(colors or {})
    rise, riser, tread = p["rise"], p["riser"], p["tread"]
    land = p["landing_depth"]
    # elevation coordinates (inches): x along travel, y up
    pts = [(0.0, 0.0)]
    x = 0.0
    for i, f in enumerate(p["flights"]):
        y = f["base"]
        for _ in range(f["treads"]):
            y += riser
            pts.append((x, y))
            x += tread
            pts.append((x, y))
        y += riser
        pts.append((x, y))
        if i < len(p["flights"]) - 1:
            x += land
            pts.append((x, y))
    run_end = x
    fs = max(rise, run_end) / 24                    # text size, in inches
    sw = fs / 9
    left = fs * 9                                   # room for "Rise 10' 1/2""
    over = fs * 3                                   # floor past each end
    x_min, x_max = -left, run_end + over
    top = rise + max(p["headroom"] * 0.25, fs * 2.5)
    y_min, y_max = -fs * 3.2, top                   # dimensions below

    def X(v):
        return v

    def Y(v):
        return -v

    out = []
    # the stair, shaded underneath, and its steps
    solid = " ".join(f"L{X(a):.1f},{Y(b):.1f}" for a, b in pts[1:])
    out.append(f'<path d="M{X(0):.1f},{Y(0):.1f} {solid} L{X(run_end):.1f},'
               f'{Y(0):.1f} Z" fill="{c["fill"]}" fill-opacity=".12" '
               f'stroke="none"/>')
    path = " ".join(f"{'M' if i == 0 else 'L'}{X(a):.1f},{Y(b):.1f}"
                    for i, (a, b) in enumerate(pts))
    out.append(f'<path d="{path}" fill="none" stroke="{c["step"]}" '
               f'stroke-width="{sw * 2.2:.1f}"/>')
    # ground and the floor above with its opening
    out.append(f'<line x1="{X(-over):.1f}" y1="{Y(0):.1f}" x2="{X(x_max):.1f}" '
               f'y2="{Y(0):.1f}" stroke="{c["floor"]}" stroke-width="{sw * 1.5:.1f}"/>')
    ft = p["floor_thick"]
    open_len = p["opening"] if p.get("opening") else p["opening_needed"]
    edge = run_end - open_len                       # where the floor stops
    out.append(f'<rect x="{X(run_end):.1f}" y="{Y(rise):.1f}" '
               f'width="{over:.1f}" height="{ft:.1f}" fill="{c["floor"]}" '
               f'fill-opacity=".35" stroke="{c["floor"]}" stroke-width="{sw:.1f}"/>')
    if edge > -over:
        out.append(f'<rect x="{X(-over):.1f}" y="{Y(rise):.1f}" '
                   f'width="{max(0.0, edge + over):.1f}" height="{ft:.1f}" '
                   f'fill="{c["floor"]}" fill-opacity=".35" '
                   f'stroke="{c["floor"]}" stroke-width="{sw:.1f}"/>')
    # headroom line: parallel to the nosings of the top flight, up from its
    # bottom nosing until it meets the underside of the floor above
    topf = p["flights"][-1]
    x0 = run_end - topf["run"]
    y0 = topf["base"] + riser
    hr = p["headroom"]
    slope = riser / tread
    under = rise - ft
    x_hit = x0 + max(0.0, under - (y0 + hr)) / slope
    x_hit = min(max(x_hit, x0), run_end)
    dash = f'stroke-dasharray="{fs * 0.5:.1f},{fs * 0.3:.1f}"'
    out.append(f'<line x1="{X(x0):.1f}" y1="{Y(y0 + hr):.1f}" '
               f'x2="{X(x_hit):.1f}" y2="{Y(y0 + hr + (x_hit - x0) * slope):.1f}" '
               f'stroke="{c["head"]}" stroke-width="{sw * 1.3:.1f}" {dash}/>')
    out.append(f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x0):.1f}" '
               f'y2="{Y(min(y0 + hr, under)):.1f}" stroke="{c["head"]}" '
               f'stroke-width="{sw:.1f}"/>')

    def label(x_, y_, text, anchor="middle", color=None, size=1.0, bold=False):
        out.append(f'<text x="{x_:.1f}" y="{y_:.1f}" font-size="{fs * size:.1f}" '
                   f'text-anchor="{anchor}" fill="{color or c["text"]}" '
                   f'font-family="system-ui,sans-serif"'
                   f'{" font-weight=\"700\"" if bold else ""}>{text}</text>')

    def dim(x1, y1, x2, y2):
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" '
                   f'y2="{y2:.1f}" stroke="{c["line"]}" stroke-width="{sw:.1f}"/>')
        t = fs * 0.35
        if y1 == y2:
            for xx in (x1, x2):
                out.append(f'<line x1="{xx:.1f}" y1="{y1 - t:.1f}" x2="{xx:.1f}" '
                           f'y2="{y1 + t:.1f}" stroke="{c["line"]}" stroke-width="{sw:.1f}"/>')
        else:
            for yy in (y1, y2):
                out.append(f'<line x1="{x1 - t:.1f}" y1="{yy:.1f}" x2="{x1 + t:.1f}" '
                           f'y2="{yy:.1f}" stroke="{c["line"]}" stroke-width="{sw:.1f}"/>')

    # the rise, on the left
    dx = -fs * 1.2
    dim(X(dx), Y(0), X(dx), Y(rise))
    label(X(dx) - fs * 0.5, Y(rise / 2) - fs * 0.15, "Rise", "end", size=0.9)
    label(X(dx) - fs * 0.5, Y(rise / 2) + fs * 1.0, fmt(rise), "end", bold=True)
    # the run, underneath
    dim(X(0), Y(0) + fs * 1.0, X(run_end), Y(0) + fs * 1.0)
    label(X(run_end / 2), Y(0) + fs * 2.5,
          f"Total run {fmt(p['run'])}" + (f" + {p['landings']} landing"
                                          f"{'s' if p['landings'] > 1 else ''}"
                                          if p["landings"] else ""))
    # risers and treads: up in the open space to the left of the first flight
    n_t = sum(f["treads"] for f in p["flights"])
    label(X(0), Y(rise * 0.62), f"{p['risers']} risers × {fmt(riser)}", "start")
    label(X(0), Y(rise * 0.62) + fs * 1.4, f"{n_t} treads × {fmt(tread)}", "start")
    # the opening, over the floor
    short = p.get("opening") and p["opening"] < p["opening_needed"] - 1e-9
    label(X(edge + open_len / 2), Y(rise) - fs * 0.6,
          f"Opening {fmt(open_len)}", "middle", c["warn"] if short else c["head"])
    # headroom, to the left of its line
    label(X(x0) - fs * 0.4, Y(y0 + min(hr, under - y0) * 0.55),
          f"{fmt(hr)} headroom", "end", c["head"], size=0.85)
    # each landing's height, over the stairs below it (never on the next flight)
    xl = 0.0
    for f in p["flights"][:-1]:
        xl += f["run"]
        h = f["base"] + f["rise"]
        label(X(xl + land) - fs * 0.7, Y(h) - fs * 0.5, f"Landing {fmt(h)}",
              "end", c["landing"], size=0.85)
        xl += land
    out.append(_mark(X(x_max), Y(0) + fs * 2.5, fs * 0.6))
    return (_svg_open(x_min, -y_max, x_max - x_min, y_max - y_min, "Side view")
            + "".join(out) + "</svg>")


def _pieces(p):
    """The stair laid out on the floor (plan inches, y down the page): each
    flight as (rect, travel direction, base height, treads) and each landing
    as (rect, height). Every layout starts at the bottom left going right."""
    w, tread, land, riser = p["width"], p["tread"], p["landing_depth"], p["riser"]
    fl = p["flights"]
    flights, landings = [], []
    lay = p["layout"] if len(fl) > 1 else "straight"
    if lay == "straight":
        x = 0.0
        for i, f in enumerate(fl):
            flights.append(((x, 0.0, f["run"], w), (1, 0), f))
            x += f["run"]
            if i < len(fl) - 1:
                landings.append(((x, 0.0, land, w), f["base"] + f["rise"]))
                x += land
    elif lay == "L":
        # flight 1 along the bottom to a corner landing, the rest go up the page
        D = w + sum(f["run"] for f in fl[1:]) + max(0, len(fl) - 2) * land
        r0 = fl[0]["run"]
        flights.append(((0.0, D - w, r0, w), (1, 0), fl[0]))
        landings.append(((r0, D - w, w, w), fl[0]["base"] + fl[0]["rise"]))
        y = D - w
        for i, f in enumerate(fl[1:], 1):
            flights.append(((r0, y - f["run"], w, f["run"]), (0, -1), f))
            y -= f["run"]
            if i < len(fl) - 1:
                landings.append(((r0, y - land, w, land), f["base"] + f["rise"]))
                y -= land
    else:
        # U: flight 1 along the bottom to the landing at the right, flight 2
        # back along the top (any more flights carry on to the left)
        xl = max(fl[0]["run"], fl[1]["run"])
        flights.append(((xl - fl[0]["run"], w, fl[0]["run"], w), (1, 0), fl[0]))
        landings.append(((xl, 0.0, land, 2 * w), fl[0]["base"] + fl[0]["rise"]))
        x = xl
        for i, f in enumerate(fl[1:], 1):
            flights.append(((x - f["run"], 0.0, f["run"], w), (-1, 0), f))
            x -= f["run"]
            if i < len(fl) - 1:
                landings.append(((x - land, 0.0, land, w), f["base"] + f["rise"]))
                x -= land
    # each tread: (rect, number, top height)
    treads, n = [], 0
    for (x, y, a, b), (dx, dy), f in flights:
        for k in range(f["treads"]):
            n += 1
            z = f["base"] + (k + 1) * riser
            if dx == 1:
                r = (x + k * tread, y, tread, b)
            elif dx == -1:
                r = (x + a - (k + 1) * tread, y, tread, b)
            else:                                   # up the page
                r = (x, y + b - (k + 1) * tread, a, tread)
            treads.append((r, n, z, (dx, dy)))
    xs = [r[0] for r, *_ in flights + landings] + \
        [r[0] + r[2] for r, *_ in flights + landings]
    ys = [r[1] for r, *_ in flights + landings] + \
        [r[1] + r[3] for r, *_ in flights + landings]
    return {"flights": flights, "landings": landings, "treads": treads,
            "box": (min(xs), min(ys), max(xs), max(ys))}


def _walk(pc, w):
    """The UP arrow's path: down the middle of each flight, into the middle
    of each landing, turning there toward the next flight."""
    def ends(r, d):
        x, y, a, b = r
        if d[0] == 1:
            return (x, y + b / 2), (x + a, y + b / 2)
        if d[0] == -1:
            return (x + a, y + b / 2), (x, y + b / 2)
        return (x + a / 2, y + b), (x + a / 2, y)
    pts = []
    fl = pc["flights"]
    for i, (r, d, f) in enumerate(fl):
        s_, e = ends(r, d)
        if i:
            (lx, ly, la, lb), _ = pc["landings"][i - 1]
            cx, cy = lx + la / 2, ly + lb / 2
            px, py = pts[-1]
            pd = fl[i - 1][1]
            a_ = (cx, py) if pd[1] == 0 else (px, cy)
            b_ = (a_[0], s_[1]) if d[1] == 0 else (s_[0], a_[1])
            pts += [a_, b_]
        pts += [s_, e]
    out = [pts[0]]
    for q in pts[1:]:
        if abs(q[0] - out[-1][0]) > 1e-6 or abs(q[1] - out[-1][1]) > 1e-6:
            out.append(q)
    return out


def plan_view(p, fmt=None, colors=None):
    """The plan: every tread numbered from the bottom, the UP arrow, each
    landing with its size, and the stair's width and overall size."""
    fmt = fmt or _fi
    c = dict(COLORS)
    c.update(colors or {})
    w = p["width"]
    pc = _pieces(p)
    x0, y0, x1, y1 = pc["box"]
    L, Dp = x1 - x0, y1 - y0
    fs = max(L, Dp, 72) / 26
    sw = fs / 9
    out = []
    for (x, y, a, b), h in pc["landings"]:
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{a:.1f}" height="{b:.1f}" '
                   f'fill="{c["landing"]}" fill-opacity=".10" stroke="{c["step"]}" '
                   f'stroke-width="{sw * 2:.1f}"/>')
    for (x, y, a, b), d, f in pc["flights"]:
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{a:.1f}" height="{b:.1f}" '
                   f'fill="{c["fill"]}" fill-opacity=".06" stroke="{c["step"]}" '
                   f'stroke-width="{sw * 2:.1f}"/>')
    nfs = min(fs * 0.75, p["tread"] * 0.55)
    for (x, y, a, b), n, z, (dx, dy) in pc["treads"]:
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{a:.1f}" height="{b:.1f}" '
                   f'fill="none" stroke="{c["line"]}" stroke-width="{sw:.1f}"/>')
        # the number off the arrow's line, a quarter of the way across
        if dy == 0:                                 # travelling across the page
            tx, ty = x + a / 2, y + b * 0.27 + nfs * 0.35
        else:
            tx, ty = x + a * 0.27, y + b / 2 + nfs * 0.35
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" font-size="{nfs:.1f}" '
                   f'font-weight="700" text-anchor="middle" fill="{c["text"]}" '
                   f'fill-opacity=".7" font-family="system-ui,sans-serif">{n}</text>')
    # the UP arrow
    pts = _walk(pc, w)
    out.append('<polyline points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
               + f'" fill="none" stroke="{c["text"]}" stroke-width="{sw * 1.6:.1f}"/>')
    (ax, ay), (bx, by) = pts[-2], pts[-1]
    ln = max(1e-9, ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5)
    ux, uy = (bx - ax) / ln, (by - ay) / ln
    hl, hw = fs * 1.0, fs * 0.5
    out.append(f'<polygon points="{bx:.1f},{by:.1f} {bx - ux * hl - uy * hw:.1f},'
               f'{by - uy * hl + ux * hw:.1f} {bx - ux * hl + uy * hw:.1f},'
               f'{by - uy * hl - ux * hw:.1f}" fill="{c["text"]}"/>')
    sx, sy = pts[0]
    out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{fs * 0.3:.1f}" fill="{c["text"]}"/>')
    out.append(f'<text x="{sx - fs * 0.5:.1f}" y="{sy + fs * 0.35:.1f}" '
               f'font-size="{fs:.1f}" font-weight="700" text-anchor="end" '
               f'fill="{c["text"]}" font-family="system-ui,sans-serif">UP</text>')
    # each landing's size, in it: in the biggest clear part of the landing,
    # off the arrow
    segs = list(zip(pts, pts[1:]))

    def clear(bx0, by0, bx1, by1):
        for (ax_, ay_), (bx_, by_) in segs:
            if min(ax_, bx_) <= bx1 and max(ax_, bx_) >= bx0 and \
                    min(ay_, by_) <= by1 and max(ay_, by_) >= by0:
                return False
        return True

    for (x, y, a, b), h in pc["landings"]:
        lines = ("Landing", f"{fmt(a)} × {fmt(b)}")
        chars = max(len(t) for t in lines)
        best = None
        for fx, fy, fw, fh in ((0, 0, 1, 1), (0, 0, 1, .5), (0, .5, 1, .5),
                               (0, 0, .5, 1), (.5, 0, .5, 1), (0, 0, .5, .5),
                               (.5, 0, .5, .5), (0, .5, .5, .5), (.5, .5, .5, .5)):
            rx, ry, rw, rh = x + fx * a, y + fy * b, fw * a, fh * b
            lfs = min(fs * 0.8, rw * 0.9 / (0.58 * chars), rh * 0.9 / 2.6)
            tw, th = 0.58 * chars * lfs, 2.4 * lfs
            cx, cy = rx + rw / 2, ry + rh / 2
            if clear(cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2) and \
                    (best is None or lfs > best[0] * 1.01):
                best = (lfs, cx, cy)
        lfs, cx, cy = best or (min(fs * 0.6, a / 7), x + a / 2, y + b / 2)
        for k, t in enumerate(lines):
            out.append(f'<text x="{cx:.1f}" y="{cy + (k - 0.25) * lfs * 1.25:.1f}" '
                       f'font-size="{lfs:.1f}" text-anchor="middle" '
                       f'fill="{c["landing"]}" font-family="system-ui,sans-serif">{t}</text>')
    # overall size: length under, depth on the right, the stair's width
    def dim(xa, ya, xb, yb):
        out.append(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" '
                   f'stroke="{c["line"]}" stroke-width="{sw:.1f}"/>')
        t = fs * 0.35
        for xx, yy in ((xa, ya), (xb, yb)):
            if ya == yb:
                out.append(f'<line x1="{xx:.1f}" y1="{yy - t:.1f}" x2="{xx:.1f}" '
                           f'y2="{yy + t:.1f}" stroke="{c["line"]}" stroke-width="{sw:.1f}"/>')
            else:
                out.append(f'<line x1="{xx - t:.1f}" y1="{yy:.1f}" x2="{xx + t:.1f}" '
                           f'y2="{yy:.1f}" stroke="{c["line"]}" stroke-width="{sw:.1f}"/>')

    def text(x_, y_, t, anchor="middle", size=1.0, bold=False):
        out.append(f'<text x="{x_:.1f}" y="{y_:.1f}" font-size="{fs * size:.1f}" '
                   f'text-anchor="{anchor}" fill="{c["text"]}" '
                   f'font-family="system-ui,sans-serif"'
                   f'{" font-weight=\"700\"" if bold else ""}>{t}</text>')

    dim(x0, y1 + fs * 1.2, x1, y1 + fs * 1.2)
    text((x0 + x1) / 2, y1 + fs * 2.7, f"{fmt(L)} long", bold=True)
    dim(x1 + fs * 1.2, y0, x1 + fs * 1.2, y1)
    text(x1 + fs * 1.9, (y0 + y1) / 2 + fs * 0.35, f"{fmt(Dp)}", "start", bold=True)
    n = len(pc["treads"])
    caption = (f"Plan: {n} tread{'s' if n != 1 else ''}, {p['risers']} risers, "
               f"{fmt(w)} wide")
    text(x0, y1 + fs * 4.4, caption, "start", size=0.85)
    out.append(_mark(x1 + fs * 6, y1 + fs * 4.4, fs * 0.6))
    mx_l, mx_r = fs * 3.2, fs * 6.5
    top = fs * 1.8
    return (_svg_open(x0 - mx_l, y0 - top, L + mx_l + mx_r, Dp + top + fs * 5.4,
                      "Plan view") + "".join(out) + "</svg>")


def iso_view(p, fmt=None, colors=None):
    """A 3D view: solid steps and landings, the floor at the top, seen from
    the front left so every riser faces you."""
    fmt = fmt or _fi
    c = dict(COLORS)
    c.update(colors or {})
    pc = _pieces(p)
    riser, rise = p["riser"], p["rise"]
    boxes = []                                      # (x, y, a, b, z_top, kind)
    for (x, y, a, b), n, z, d in pc["treads"]:
        boxes.append((x, y, a, b, 0.0, z, "step"))
    for (x, y, a, b), h in pc["landings"]:
        boxes.append((x, y, a, b, 0.0, h, "landing"))
    # the floor at the top: past the end of the last flight
    (x, y, a, b), (dx, dy), f = pc["flights"][-1]
    deep = max(p["tread"] * 3, 36.0)
    if dx == 1:
        fr = (x + a, y, deep, b)
    elif dx == -1:
        fr = (x - deep, y, deep, b)
    else:
        fr = (x, y - deep, a, deep)
    if not pc["flights"][-1][2]["treads"] and not pc["treads"]:
        fr = (0.0, 0.0, deep, p["width"])
    boxes.append((*fr, max(0.0, rise - p["floor_thick"]), rise, "floor"))
    C, S = 0.866, 0.5

    def P(x_, y_, z_):
        # seen from the front left: x goes up to the right, y (down the
        # plan page) comes toward you
        return ((x_ + y_) * C, (y_ - x_) * S - z_)

    # far to near: the larger y - x, the nearer
    boxes.sort(key=lambda bx: (bx[1] + bx[3] / 2) - (bx[0] + bx[2] / 2))
    shade = {"step": ("#5cbf6c", "#2f9e44", "#237a35"),
             "landing": ("#74a7e6", "#1c7ed6", "#155fa0"),
             "floor": ("#c8c8c8", "#a0a0a0", "#808080")}
    out, xs, ys = [], [], []
    for x_, y_, a, b, z0, z, kind in boxes:
        top, front, side = shade[kind]
        faces = (
            ((x_, y_, z), (x_ + a, y_, z), (x_ + a, y_ + b, z), (x_, y_ + b, z), top),
            ((x_, y_, z0), (x_, y_ + b, z0), (x_, y_ + b, z), (x_, y_, z), front),
            ((x_, y_ + b, z0), (x_ + a, y_ + b, z0), (x_ + a, y_ + b, z), (x_, y_ + b, z), side),
        )
        for *q, col in faces:
            pts = [P(*v) for v in q]
            xs += [u for u, _ in pts]
            ys += [v for _, v in pts]
            out.append('<polygon points="' + " ".join(f"{u:.1f},{v:.1f}" for u, v in pts)
                       + f'" fill="{col}" stroke="#ffffff" stroke-width="'
                       f'{max(rise, 60) / 400:.2f}"/>')
    W, H = max(xs) - min(xs), max(ys) - min(ys)
    fs = max(W, H) / 26
    m = fs * 1.5
    n = len(pc["treads"])
    out.append(f'<text x="{min(xs):.1f}" y="{max(ys) + fs * 2.2:.1f}" '
               f'font-size="{fs * 0.85:.1f}" fill="{c["text"]}" '
               f'font-family="system-ui,sans-serif">3D: {p["risers"]} risers, '
               f'{n} treads, {fmt(p["width"])} wide, {fmt(rise)} rise</text>')
    out.append(_mark(max(xs), max(ys) + fs * 3.6, fs * 0.6))
    return (_svg_open(min(xs) - m, min(ys) - m, W + 2 * m, H + m + fs * 4.4,
                      "3D view") + "".join(out) + "</svg>")
