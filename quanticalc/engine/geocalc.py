"""Stairs, right triangles (rafters, pitch, squaring) and circles and arcs.

All lengths are inches in and out unless named _ft; angles are degrees.

    stairs(106.5)                    -> 14 risers of 7-5/8", 13 treads ...
    triangle(rise=48, run=96)        -> diagonal 107.33", pitch 6/12 ...
    rafter(run_in=144, pitch=6, overhang_in=12)
    circle(diameter=36)              -> area, circumference
    arc_from_chord(chord=120, rise=12)"""
import math

# IRC R311.7 for houses: risers 7-3/4" at most, treads 10" at least,
# headroom 6'-8". Commercial (IBC 1011.5): risers 4" to 7", treads 11".
CODES = {"irc": ("Residential (IRC)", 7.75, 10.0, None),
         "ibc": ("Commercial (IBC)", 7.0, 11.0, 4.0)}


class GeoError(ValueError):
    pass


def _pos(v, what):
    if v is None or v != v or v <= 0:
        raise GeoError(f"{what} must be more than zero.")
    return float(v)


def stairs(total_rise, max_riser=7.75, tread=10.0, code="irc",
           tread_thick=1.0):
    """Risers, treads, run, angle and stringer length for a straight stair
    from floor to floor (total_rise, inches)."""
    rise = _pos(total_rise, "Total rise")
    max_riser = _pos(max_riser, "Largest riser")
    tread = _pos(tread, "Tread depth")
    n = max(1, math.ceil(rise / max_riser - 1e-9))
    riser = rise / n
    treads = n - 1
    run = treads * tread
    angle = math.degrees(math.atan2(riser, tread))
    # a stringer runs from the floor to the top landing: one riser more
    # than the treads, measured along the line of the nosings
    stringer = math.hypot(rise, run + tread)
    name, code_riser, code_tread, min_riser = CODES.get(code, CODES["irc"])
    notes = []
    if riser > code_riser + 1e-9:
        notes.append(f"Risers are over {code_riser:g}\" - add a riser.")
    if min_riser and riser < min_riser - 1e-9:
        notes.append(f"Risers are under {min_riser:g}\".")
    if tread < code_tread - 1e-9:
        notes.append(f"Treads are under {code_tread:g}\".")
    comfort = 2 * riser + tread
    if not 24 <= comfort <= 25.5:
        notes.append(f"2 risers + 1 tread is {comfort:.1f}\"; 24\" to 25\" "
                     "feels best.")
    return {"risers": n, "riser": riser, "treads": treads, "tread": tread,
            "run": run, "angle": angle, "stringer": stringer,
            "first_riser_cut": riser - tread_thick, "comfort": comfort,
            "code": name, "ok": not any("over" in x or "under" in x
                                         for x in notes), "notes": notes}


def triangle(rise=None, run=None, diagonal=None, pitch=None, angle=None):
    """A right triangle from any two of: rise, run, diagonal (inches),
    pitch (rise per 12 of run) or angle (degrees from level)."""
    if pitch is not None:
        angle = math.degrees(math.atan(_pos(pitch, "Pitch") / 12))
    given = [x is not None for x in (rise, run, diagonal, angle)]
    if sum(given) != 2:
        raise GeoError("Give two of rise, run, diagonal and pitch or angle.")
    if angle is not None and not 0 < angle < 90:
        raise GeoError("The angle must be between 0 and 90 degrees.")
    if rise is not None and run is not None:
        rise, run = _pos(rise, "Rise"), _pos(run, "Run")
        diagonal = math.hypot(rise, run)
    elif rise is not None and diagonal is not None:
        rise, diagonal = _pos(rise, "Rise"), _pos(diagonal, "Diagonal")
        if rise >= diagonal:
            raise GeoError("The diagonal must be longer than the rise.")
        run = math.sqrt(diagonal ** 2 - rise ** 2)
    elif run is not None and diagonal is not None:
        run, diagonal = _pos(run, "Run"), _pos(diagonal, "Diagonal")
        if run >= diagonal:
            raise GeoError("The diagonal must be longer than the run.")
        rise = math.sqrt(diagonal ** 2 - run ** 2)
    else:
        a = math.radians(angle)
        if run is not None:
            run = _pos(run, "Run")
            rise, diagonal = run * math.tan(a), run / math.cos(a)
        elif rise is not None:
            rise = _pos(rise, "Rise")
            run, diagonal = rise / math.tan(a), rise / math.sin(a)
        else:
            diagonal = _pos(diagonal, "Diagonal")
            rise, run = diagonal * math.sin(a), diagonal * math.cos(a)
    ang = math.degrees(math.atan2(rise, run))
    return {"rise": rise, "run": run, "diagonal": diagonal, "angle": ang,
            "other_angle": 90 - ang, "pitch": 12 * rise / run,
            "area_sf": rise * run / 2 / 144}


def rafter(run_in, pitch, overhang_in=0.0, ridge_in=1.5):
    """A common rafter: run_in is half the span (outside of wall to the
    ridge centre), pitch is inches of rise per 12. The ridge board's half
    thickness comes off the run."""
    run = _pos(run_in, "Run") - max(0.0, ridge_in) / 2
    if run <= 0:
        raise GeoError("The run must be more than half the ridge board.")
    pitch = _pos(pitch, "Pitch")
    slope = math.hypot(12, pitch) / 12          # rafter length per inch of run
    body = run * slope
    tail = max(0.0, overhang_in) * slope
    plumb = math.degrees(math.atan(pitch / 12))
    return {"length": body + tail, "body": body, "tail": tail,
            "rise": run * pitch / 12, "plumb_angle": plumb,
            "seat_angle": 90 - plumb, "per_foot": slope * 12}


def circle(diameter=None, radius=None, circumference=None, area_sf=None):
    """A circle from its diameter, radius, circumference (inches) or area
    (square feet)."""
    if radius is not None:
        r = _pos(radius, "Radius")
    elif diameter is not None:
        r = _pos(diameter, "Diameter") / 2
    elif circumference is not None:
        r = _pos(circumference, "Circumference") / (2 * math.pi)
    elif area_sf is not None:
        r = math.sqrt(_pos(area_sf, "Area") * 144 / math.pi)
    else:
        raise GeoError("Give a diameter, radius, circumference or area.")
    return {"radius": r, "diameter": 2 * r, "circumference": 2 * math.pi * r,
            "area_sf": math.pi * r * r / 144}


def arc_from_chord(chord, rise):
    """A curve from its chord (straight width) and rise (height of the
    curve at the middle): the radius, the length around the curve and the
    area under it - for curved walls, arched openings and radius forms."""
    c, h = _pos(chord, "Chord"), _pos(rise, "Rise")
    if h > c / 2 + 1e-9:
        raise GeoError("The rise can be at most half the chord (a half "
                       "circle).")
    r = (c * c / 4 + h * h) / (2 * h)
    theta = 2 * math.asin(min(1.0, c / (2 * r)))
    if h > r:                                   # more than a half circle
        theta = 2 * math.pi - theta
    seg = r * r / 2 * (theta - math.sin(theta))
    return {"radius": r, "angle": math.degrees(theta), "length": r * theta,
            "chord": c, "rise": h, "area_sf": seg / 144}


def arc_from_radius(radius, angle):
    """A curve from its radius and the angle it turns through."""
    r = _pos(radius, "Radius")
    a = _pos(angle, "Angle")
    if a > 360:
        raise GeoError("The angle can be at most 360 degrees.")
    t = math.radians(a)
    chord = 2 * r * math.sin(t / 2)
    rise = r * (1 - math.cos(t / 2))
    seg = r * r / 2 * (t - math.sin(t))
    return {"radius": r, "angle": a, "length": r * t, "chord": chord,
            "rise": rise, "area_sf": seg / 144}
