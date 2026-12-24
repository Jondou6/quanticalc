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


def diagram(p, fmt=None, colors=None):
    """An SVG elevation of the stair (flights unfolded, landings between
    them) with the floor above, the stairwell opening and the headroom
    line; L and U stairs get a plan view beside it. fmt turns inches into
    the text shown (feet-inches by default)."""
    fmt = fmt or _fi
    c = {"line": "#888", "step": "#2f9e44", "floor": "#999",
         "text": "currentColor", "warn": "#e03131", "head": "#1c7ed6"}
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
    margin = max(rise, run_end) * 0.12 + 24
    floor_y = rise
    W = run_end + margin * 2 + 36
    H = rise + p["headroom"] * 0.35 + margin * 2
    lab_w = max(W, H) / 640 * 22 * 8                # room for "Rise 8' 10-1/2""
    W += lab_w
    ox, oy = margin + lab_w, H - margin             # origin: bottom of flight 1

    def X(v):
        return ox + v

    def Y(v):
        return oy - v

    s = max(W, H) / 640                              # text and stroke scale
    fs, sw = 22 * s, 2.4 * s
    out = []
    # the steps
    path = " ".join(f"{'M' if i == 0 else 'L'}{X(a):.1f},{Y(b):.1f}"
                    for i, (a, b) in enumerate(pts))
    out.append(f'<path d="{path}" fill="none" stroke="{c["step"]}" '
               f'stroke-width="{sw * 1.6:.1f}"/>')
    # ground and the floor above with its opening
    out.append(f'<line x1="{X(-margin * 0.6):.1f}" y1="{Y(0):.1f}" '
               f'x2="{X(run_end + 24):.1f}" y2="{Y(0):.1f}" '
               f'stroke="{c["floor"]}" stroke-width="{sw:.1f}"/>')
    ft = p["floor_thick"]
    open_len = p["opening"] if p.get("opening") else p["opening_needed"]
    edge = run_end - open_len                       # where the floor stops
    out.append(f'<rect x="{X(run_end):.1f}" y="{Y(floor_y):.1f}" '
               f'width="{margin * 0.9:.1f}" height="{ft:.1f}" '
               f'fill="{c["floor"]}" fill-opacity=".35" stroke="{c["floor"]}" '
               f'stroke-width="{sw / 2:.1f}"/>')
    if edge > -margin * 0.6:
        left = -margin * 0.6
        out.append(f'<rect x="{X(left):.1f}" y="{Y(floor_y):.1f}" '
                   f'width="{max(0.0, edge - left):.1f}" height="{ft:.1f}" '
                   f'fill="{c["floor"]}" fill-opacity=".35" '
                   f'stroke="{c["floor"]}" stroke-width="{sw / 2:.1f}"/>')
    # headroom line: parallel to the nosings of the top flight
    top = p["flights"][-1]
    x0 = run_end - top["run"]
    y0 = top["base"] + riser
    hr = p["headroom"]
    # it runs up from the bottom nosing until it meets the underside of the
    # floor above: from there to the top the floor has to be open
    slope = riser / tread
    under = floor_y - ft
    x_hit = x0 + max(0.0, under - (y0 + hr)) / slope
    x_hit = min(max(x_hit, x0), run_end)
    out.append(f'<line x1="{X(x0):.1f}" y1="{Y(y0 + hr):.1f}" '
               f'x2="{X(x_hit):.1f}" y2="{Y(y0 + hr + (x_hit - x0) * slope):.1f}" '
               f'stroke="{c["head"]}" stroke-width="{sw:.1f}" '
               f'stroke-dasharray="{6 * s:.1f},{4 * s:.1f}"/>')
    out.append(f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x0):.1f}" '
               f'y2="{Y(min(y0 + hr, under)):.1f}" stroke="{c["head"]}" '
               f'stroke-width="{sw / 2:.1f}"/>')

    def label(x_, y_, text, anchor="middle", color=None):
        out.append(f'<text x="{x_:.1f}" y="{y_:.1f}" font-size="{fs:.1f}" '
                   f'text-anchor="{anchor}" fill="{color or c["text"]}" '
                   f'font-family="system-ui,sans-serif">{text}</text>')

    # dimensions
    label(X(run_end / 2), Y(0) + fs * 1.6,
          f"Total run {fmt(p['run'])}" + (f" + {p['landings']} landing"
                                          f"{'s' if p['landings'] > 1 else ''}"
                                          if p["landings"] else ""))
    label(fs * 0.3, Y(rise / 2), f"Rise {fmt(rise)}", "start")
    label(X(tread / 2), Y(riser) - fs * 0.6,
          f"{p['risers']} × {fmt(riser)}", "start")
    label(X(edge + open_len / 2), Y(floor_y) - fs * 0.6,
          f"Opening {fmt(open_len)}", "middle",
          c["warn"] if p.get("opening") and p["opening"] < p["opening_needed"]
          - 1e-9 else c["head"])
    label(X(x0) + fs * 0.4, Y(y0 + min(hr, under - y0) / 2),
          f"{fmt(hr)} headroom", "start", c["head"])
    # each landing's height, written on it
    xl = 0.0
    for i, f in enumerate(p["flights"][:-1]):
        xl += f["run"]
        h = f["base"] + f["rise"]
        label(X(xl + land / 2), Y(h) - fs * 0.5, f"Landing {fmt(h)}", "middle")
        xl += land
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} '
           f'{H:.0f}" width="100%" role="img" aria-label="Stair elevation">']
    svg += out
    svg.append("</svg>")
    if p["layout"] == "straight":
        return "".join(svg)
    return "".join(svg) + plan_view(p, fmt, c)


def plan_view(p, fmt=None, colors=None):
    """A plan of an L or U stair: the flights' treads and the landing."""
    fmt = fmt or _fi
    c = {"step": "#2f9e44", "line": "#888", "text": "currentColor"}
    c.update(colors or {})
    w, tread, land = p["width"], p["tread"], p["landing_depth"]
    f1, f2 = p["flights"][0], p["flights"][-1]
    rects, lines = [], []
    if p["layout"] == "L":
        W_, H_ = f1["run"] + w, w + f2["run"]
        # flight 1 runs left to right along the bottom, landing at the right,
        # flight 2 runs up from the landing
        rects.append((0, H_ - w, f1["run"], w))
        rects.append((f1["run"], H_ - w, w, w))           # landing
        rects.append((f1["run"], 0, w, f2["run"]))
        for i in range(1, f1["treads"]):
            lines.append((i * tread, H_ - w, i * tread, H_))
        for i in range(1, f2["treads"]):
            y = H_ - w - i * tread
            lines.append((f1["run"], y, f1["run"] + w, y))
    else:
        W_, H_ = max(f1["run"], f2["run"]) + land, 2 * w
        rects.append((land, w, f1["run"], w))             # flight 1, bottom
        rects.append((0, 0, land, 2 * w))                 # landing at the left
        rects.append((land, 0, f2["run"], w))             # flight 2, top
        for i in range(1, f1["treads"]):
            x = land + f1["run"] - i * tread
            lines.append((x, w, x, 2 * w))
        for i in range(1, f2["treads"]):
            x = land + i * tread
            lines.append((x, 0, x, w))
    m = max(W_, H_) * 0.1 + 12
    s = max(W_ + 2 * m, H_ + 2 * m) / 400
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-m:.0f} {-m:.0f} '
           f'{W_ + 2 * m:.0f} {H_ + 2 * m:.0f}" width="60%" role="img" '
           f'aria-label="Stair plan">']
    for x, y, a, b in rects:
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{a:.1f}" '
                   f'height="{b:.1f}" fill="none" stroke="{c["step"]}" '
                   f'stroke-width="{2 * s:.1f}"/>')
    for x1, y1, x2, y2 in lines:
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" '
                   f'y2="{y2:.1f}" stroke="{c["line"]}" '
                   f'stroke-width="{s:.1f}"/>')
    fs = 26 * s
    out.append(f'<text x="{W_ / 2:.1f}" y="{H_ + m * 0.7:.1f}" '
               f'font-size="{fs:.1f}" text-anchor="middle" fill="{c["text"]}" '
               f'font-family="system-ui,sans-serif">Plan: {fmt(p["length"])} × '
               f'{fmt(p["depth"])}</text>')
    out.append("</svg>")
    return "".join(out)
