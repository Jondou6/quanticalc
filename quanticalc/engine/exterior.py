"""Siding and trim (Dec 23, autopilot): squares, panels or boards, starter
strip, J-channel, corner posts and nails. Lengths in feet, sizes in inches;
counts round up. Exposure and piece lengths are typical; the maker's
installation guide wins."""
import math

KINDS = {
    # name, piece length (ft), exposure (in), nails lb per square
    "vinyl": ("Vinyl, double 4\" (8\" panel)", 12.0, 8.0, 1.0),
    "vinyl5": ("Vinyl, double 5\" (10\" panel)", 12.0, 10.0, 1.0),
    "fiber": ("Fiber cement lap, 7\" exposure", 12.0, 7.0, 1.5),
    "wood": ("Wood lap, 6\" exposure", 16.0, 6.0, 1.5),
}
OPENING_SF = 15.0           # a typical window or door, for the area
OPENING_LF = 16.0           # and its perimeter, for J-channel


def _up(x):
    return int(math.ceil(x - 1e-9))


def siding(perimeter, height, gables=0, gable_width=0.0, gable_rise=0.0,
           openings=0, opening_sf=OPENING_SF, opening_lf=OPENING_LF,
           outside_corners=4, inside_corners=0, kind="vinyl",
           waste_pct=10.0, rake_lf=None):
    perimeter, height = float(perimeter or 0), float(height or 0)
    if perimeter <= 0 or height <= 0:
        raise ValueError("Wall perimeter and height must be more than zero.")
    name, piece_ft, exposure_in, nail_lb = KINDS.get(kind, KINDS["vinyl"])
    gables = int(max(0, gables))
    gable_sf = gables * max(0.0, gable_width) * max(0.0, gable_rise) / 2
    openings = int(max(0, openings))
    net = max(0.0, perimeter * height + gable_sf - openings * opening_sf)
    with_waste = net * (1 + waste_pct / 100)
    squares = with_waste / 100
    pieces = _up(with_waste / (piece_ft * exposure_in / 12))
    rake = (gables * 2 * math.hypot(max(0.0, gable_width) / 2,
                                    max(0.0, gable_rise))
            if rake_lf is None else max(0.0, rake_lf))
    j_lf = openings * opening_lf + rake
    corner_pieces = _up(height / 10) if height else 0
    return {"name": name, "net_sf": net, "squares": squares,
            "squares_up": _up(squares), "pieces": pieces,
            "piece_ft": piece_ft, "exposure_in": exposure_in,
            "starter_pieces": _up(perimeter / 12),
            "j_lf": j_lf, "j_pieces": _up(j_lf / 12.5) if j_lf else 0,
            "outside_posts": int(max(0, outside_corners)) * corner_pieces,
            "inside_posts": int(max(0, inside_corners)) * corner_pieces,
            "nails_lb": _up(squares * nail_lb), "gable_sf": gable_sf}
