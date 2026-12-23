"""Pavers, and parking lot upkeep: sealcoat, crack fill and line striping
(Dec 23, autopilot). Lengths in feet, sizes in inches; counts round up.

Coverage rates are typical starting points (the manufacturer's sheet wins):
sealcoat about 80 sq ft per gallon per coat, traffic paint about 320 LF of
4-inch line per gallon, hot-pour crack filler about 69 lb per cubic foot."""
import math

GRAVEL_T_CY = 1.40          # compacted crushed stone base, tons per CY
SAND_T_CY = 1.35            # bedding sand, tons per CY
FILLER_LB_CF = 69.0         # hot-pour rubberized crack filler
SEAL_SF_GAL = 80.0
PAINT_LF_GAL = 320.0


def _pos(v, what, zero_ok=False):
    v = float(v or 0)
    if v != v or v < 0 or (v == 0 and not zero_ok):
        raise ValueError(f"{what} must be more than zero.")
    return v


def _up(x):
    return int(math.ceil(x - 1e-9))


def pavers(area_sf, paver_l_in=8.0, paver_w_in=4.0, joint_in=0.125,
           waste_pct=10.0, base_in=6.0, sand_in=1.0, edge_lf=0.0,
           pattern="running"):
    """Pavers, compacted base and bedding sand for a patio or walk.
    Herringbone and basketweave add 5% waste for the cuts."""
    area = _pos(area_sf, "Area")
    L, W = _pos(paver_l_in, "Paver length"), _pos(paver_w_in, "Paver width")
    j = max(0.0, joint_in)
    per_sf = 144 / ((L + j) * (W + j))
    waste = waste_pct + (5 if pattern in ("herringbone", "basketweave") else 0)
    count = _up(area * per_sf * (1 + waste / 100))
    base_cy = area * _pos(base_in, "Base depth", True) / 12 / 27
    sand_cy = area * _pos(sand_in, "Sand depth", True) / 12 / 27
    return {"pavers": count, "per_sf": per_sf, "waste_pct": waste,
            "base_cy": base_cy, "base_tons": base_cy * GRAVEL_T_CY,
            "sand_cy": sand_cy, "sand_tons": sand_cy * SAND_T_CY,
            "edge_lf": max(0.0, edge_lf), "edge_pieces": _up(max(0.0, edge_lf) / 8),
            "polymeric_bags": _up(area / 60)}   # about 60 SF per 50 lb bag at 1/8" joints


def parking_lot(area_sf, coats=2, seal_sf_gal=SEAL_SF_GAL, stalls=0, rows=1,
                stall_line_ft=18.0, extra_lf=0.0, paint_lf_gal=PAINT_LF_GAL,
                crack_lf=0.0, crack_w_in=0.5, crack_d_in=0.5, ada_stalls=0,
                arrows=0):
    """Sealcoat, crack filler and striping for a lot."""
    area = _pos(area_sf, "Lot area")
    coats = int(max(1, coats))
    seal = _up(area * coats / _pos(seal_sf_gal, "Sealcoat coverage"))
    stalls = int(max(0, stalls))
    rows = int(max(1, rows)) if stalls else 0
    # each row of stalls has one line more than stalls
    lines = stalls + rows
    stripe_lf = lines * _pos(stall_line_ft, "Stall line length") + max(0.0, extra_lf)
    paint = stripe_lf / _pos(paint_lf_gal, "Paint coverage") if stripe_lf else 0.0
    crack_cf = max(0.0, crack_lf) * crack_w_in * crack_d_in * 12 / 1728
    filler_lb = crack_cf * FILLER_LB_CF
    return {"seal_gal": seal, "seal_drums": _up(seal / 55), "seal_pails": _up(seal / 5),
            "coats": coats, "lines": lines, "stripe_lf": stripe_lf,
            "paint_gal": _up(paint) if paint else 0, "paint_exact": paint,
            "filler_lb": filler_lb, "filler_boxes": _up(filler_lb / 30) if filler_lb else 0,
            "ada_symbols": int(max(0, ada_stalls)), "arrows": int(max(0, arrows))}
