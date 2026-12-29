"""Retaining walls (Dec 24, Jon: "what about retaining wall calculator? you
have concrete, cmu, and structural block"): the materials for a
segmental block, CMU or poured concrete retaining wall, with the base,
drainage, geogrid and the code lines that decide when it must be
engineered.

This is a take-off, not a design. Footing sizes and steel shown for CMU
and concrete walls are the inputs, or starting proportions to price
from; the wall's stability, footing and reinforcing come from an
engineer or the block maker's design charts. Sizes in feet and inches."""
import math

from . import calculators as mc
from . import tradecalc as tc

CY = 27.0

# segmental retaining wall (SRW) block: face length x height x depth, in,
# and the height a wall of it typically stands without geogrid (the maker's
# gravity chart decides; these are common starting points)
SRW = {
    "garden": ("Garden block 12 × 4 × 7", 12.0, 4.0, 7.0, 24.0),
    "standard": ("Standard block 16 × 6 × 12", 16.0, 6.0, 12.0, 36.0),
    "large": ("Large block 18 × 8 × 12", 18.0, 8.0, 12.0, 42.0),
    "commercial": ("Commercial block 18 × 8 × 21", 18.0, 8.0, 21.0, 54.0),
}
CAP_LEN_IN = 12.0             # cap unit length along the wall
BASE_DEPTH_IN = 6.0           # compacted crushed-stone leveling base
BASE_EXTRA_IN = 12.0          # base trench wider than the block (6" each side)
DRAIN_ZONE_IN = 12.0          # clean drainage stone behind the block
GRID_EVERY_IN = 16.0          # geogrid layers about every 16" of height
GRID_LEN_RATIO = 0.6          # geogrid at least 60% of the wall height...
GRID_LEN_MIN = 48.0           # ...and 4 ft
GRID_ROLL_SF = 1800.0         # a 6 ft × 300 ft roll
STONE_TONS_PER_CY = 1.4       # crushed stone, about

# code lines (2021/2024 IBC and IRC)
PERMIT_FREE_FT = 4.0          # IBC 105.2 / IRC R105.2: not over 4 ft
GUARD_DROP_IN = 30.0          # IRC R312.1 / IBC 1015.2: drop over 30"
IRC_UNBALANCED_IN = 48.0      # IRC R404.4: over 48" of unbalanced fill...
IRC_SURCHARGE_IN = 24.0       # ...or over 24" tall holding a surcharge

WALL_TYPES = {"srw": "Segmental block (dry stack)",
              "cmu": "CMU block (grouted, reinforced)",
              "concrete": "Poured concrete (cantilever)"}


class RetainingError(ValueError):
    pass


def _pos(v, what, zero=False):
    v = float(v)
    if v != v or v < 0 or (v == 0 and not zero):
        raise RetainingError(f"{what} must be more than zero.")
    return v


def _cy(cf, waste):
    cyw = cf * (1 + waste / 100) / CY
    return {"cf": cf, "cy": cf / CY, "cy_with_waste": cyw,
            "order_cy": math.ceil(round(cyw * 4, 9)) / 4}


def _checks(total_in, exposed_in, surcharge, terraced):
    """The lines that decide whether the wall needs a permit, an engineer,
    a guard. total_in: bottom of footing (or buried course) to the top."""
    c = []
    over4 = total_in > PERMIT_FREE_FT * 12 + 1e-9
    if over4 or surcharge:
        c.append((None, "A permit and an engineered design are likely: the "
                  + ("wall is over 4 ft from the bottom of the footing to "
                     "the top" if over4 else "wall holds up a surcharge "
                     "(a slope, driveway, building or other load)"),
                  "IBC 105.2 / IRC R105.2"))
    else:
        c.append((True, "4 ft or less from the bottom of the footing to the "
                  "top with no surcharge: often permit-exempt (check "
                  "locally)", "IBC 105.2 / IRC R105.2"))
    if exposed_in > IRC_UNBALANCED_IN or (surcharge and
                                         exposed_in > IRC_SURCHARGE_IN):
        c.append((None, ("More than 48\" of soil held back" if
                         exposed_in > IRC_UNBALANCED_IN else
                         "Over 24\" tall and holding a surcharge")
                  + ": design it to accepted engineering practice "
                  "(overturning, sliding, bearing, water uplift; safety "
                  "factor 1.5)", "IRC R404.4 / IBC 1807.2.3"))
    if exposed_in > GUARD_DROP_IN:
        c.append((None, "Drop over 30\": a guard (42\" commercial, 36\" "
                  "residential) is needed where people walk within 36\" "
                  "of the top edge", "IRC R312.1 / IBC 1015.2"))
    if terraced:
        c.append((None, "Terraced walls closer than about twice the lower "
                  "wall's height load each other: design them together",
                  "Engineering practice"))
    c.append((None, "Drainage: clean stone and a perforated drain at the "
              "base, daylighted or to a drain, so water doesn't build up "
              "behind the wall", "Good practice / maker"))
    return c


def srw(length_ft, exposed_in, block="standard", buried_in=None,
        cap=True, waste_pct=5.0, surcharge=False, terraced=False,
        block_l=None, block_h=None, block_d=None):
    """A dry-stacked segmental block wall: block and cap count, leveling
    base, drainage stone, drain pipe, and geogrid layers when it is taller
    than the block's gravity height."""
    L = _pos(length_ft, "Wall length") * 12
    H = _pos(exposed_in, "Height above grade")
    name, bl, bh, bd, gravity = SRW.get(block, SRW["standard"])
    bl = block_l or bl
    bh = block_h or bh
    bd = block_d or bd
    if block not in SRW:
        name = f"Block {bl:g} × {bh:g} × {bd:g}"
    # bury at least one course, or about an inch per foot of wall + 6"
    bury = buried_in if buried_in is not None else max(bh, H / 12 + 6)
    total = H + bury
    courses = math.ceil(total / bh - 1e-9)
    per_course = math.ceil(L / bl - 1e-9)
    blocks = courses * per_course
    caps = math.ceil(L / CAP_LEN_IN - 1e-9) if cap else 0
    w = 1 + waste_pct / 100
    base_w = bd + BASE_EXTRA_IN
    base = _cy(L * base_w * BASE_DEPTH_IN / 1728, waste_pct)
    drain = _cy(L * DRAIN_ZONE_IN * total / 1728, waste_pct)
    excav = _cy(L * (base_w + DRAIN_ZONE_IN) * (bury + BASE_DEPTH_IN) / 1728, 0)
    grid_layers = 0
    grid_len = 0.0
    if total > gravity + 1e-9:
        grid_layers = max(1, math.floor((total - bh) / GRID_EVERY_IN + 1e-9))
        grid_len = max(GRID_LEN_RATIO * total, GRID_LEN_MIN)
    grid_sf = grid_layers * grid_len / 12 * L / 12
    checks = _checks(total + BASE_DEPTH_IN, H, surcharge, terraced)
    if grid_layers:
        checks.insert(0, (None, f"Taller than about {gravity / 12:g} ft for "
                          "this block: geogrid reinforcement, sized by the "
                          "block maker's chart or an engineer", "Maker"))
    return {"type": "srw", "type_name": WALL_TYPES["srw"], "block_name": name,
            "length": L, "exposed": H, "buried": bury, "total": total,
            "face_sf": L * H / 144, "courses": courses,
            "per_course": per_course, "blocks": blocks,
            "blocks_with_waste": math.ceil(blocks * w), "caps": caps,
            "caps_with_waste": math.ceil(caps * w) if caps else 0,
            "block_d": bd, "base_width": base_w, "base": base,
            "base_tons": base["cy_with_waste"] * STONE_TONS_PER_CY,
            "drain": drain,
            "drain_tons": drain["cy_with_waste"] * STONE_TONS_PER_CY,
            "pipe_lf": L / 12, "excavation": excav,
            "grid_layers": grid_layers, "grid_len": grid_len,
            "grid_sf": grid_sf, "grid_rolls": math.ceil(grid_sf * w / GRID_ROLL_SF)
            if grid_sf else 0,
            "gravity": gravity, "checks": checks}


def proportions(total_in):
    """Starting proportions for a cantilever wall from its height (bottom
    of footing to top): footing about 0.6 H wide and H/10 thick (10"
    least), toe a third of the footing. For pricing, not design."""
    H = total_in
    fw = max(24.0, math.ceil(0.6 * H / 2) * 2)
    ft = max(10.0, math.ceil(H / 10))
    return {"footing_w": fw, "footing_t": ft, "toe": math.ceil(fw / 3)}


def _steel(L, stem_h, footing_w, vert_bar, vert_sp, horiz_bar, horiz_sp,
           lap_in, faces=1):
    """Rebar take-off: verticals full height into the footing with a hook,
    horizontals along the wall with laps, and footing bars both ways."""
    hook = 12.0
    nv = math.floor(L / vert_sp) + 1
    v_len = stem_h + hook + footing_w * 0.5           # into the footing
    nh = math.floor(stem_h / horiz_sp) + 1
    pieces = math.ceil(L / (20 * 12))                 # 20 ft stock
    h_len = L + max(0, pieces - 1) * lap_in
    nf = math.floor(L / 12) + 1                       # footing: #4 @ 12"
    v = tc.rebar_weight(vert_bar, v_len / 12, nv * faces)
    h = tc.rebar_weight(horiz_bar, h_len / 12, nh * faces)
    f_cross = tc.rebar_weight(4, (footing_w - 6) / 12, nf)
    f_long = tc.rebar_weight(4, (L + max(0, pieces - 1) * lap_in) / 12, 3)
    lb = v["lb"] + h["lb"] + f_cross["lb"] + f_long["lb"]
    return {"vert": (nv * faces, v_len, vert_bar, vert_sp),
            "horiz": (nh * faces, h_len, horiz_bar, horiz_sp),
            "footing_cross": (nf, footing_w - 6), "footing_long": 3,
            "lf": v["lf"] + h["lf"] + f_cross["lf"] + f_long["lf"],
            "lb": lb, "tons": lb / 2000}


def cmu(length_ft, exposed_in, unit="8x8x16 CMU", below_in=12.0,
        footing_w=None, footing_t=None, vert_bar=5, vert_sp=16.0,
        horiz_bar=4, horiz_sp=16.0, grout="solid", waste_pct=5.0,
        surcharge=False, terraced=False):
    """A reinforced CMU cantilever wall on a concrete footing: block,
    mortar, grout, footing concrete, rebar, drainage."""
    L = _pos(length_ft, "Wall length") * 12
    H = _pos(exposed_in, "Height above grade")
    below = _pos(below_in, "Below grade", zero=True)
    stem = H + below
    p = proportions(stem + (footing_t or 12))
    fw = footing_w or p["footing_w"]
    ft = footing_t or p["footing_t"]
    total = stem + ft
    m = mc.masonry(L / 12, stem / 12, unit, waste_pct=waste_pct,
                   grout_spacing=grout)
    foot = _cy(L * fw * ft / 1728, waste_pct)
    steel = _steel(L, stem, fw, vert_bar, vert_sp, horiz_bar,
                   max(horiz_sp, 8.0), 48 * horiz_bar / 8)
    drain = _cy(L * DRAIN_ZONE_IN * stem / 1728, waste_pct)
    return {"type": "cmu", "type_name": WALL_TYPES["cmu"], "unit": unit,
            "length": L, "exposed": H, "below": below, "stem": stem,
            "total": total, "face_sf": L * stem / 144, "masonry": m,
            "footing_w": fw, "footing_t": ft, "footing": foot,
            "proportions": not (footing_w and footing_t),
            "steel": steel, "drain": drain,
            "drain_tons": drain["cy_with_waste"] * STONE_TONS_PER_CY,
            "pipe_lf": L / 12,
            "checks": _checks(total, H, surcharge, terraced)}


def concrete(length_ft, exposed_in, stem_t=8.0, below_in=12.0,
             footing_w=None, footing_t=None, vert_bar=5, vert_sp=12.0,
             horiz_bar=4, horiz_sp=12.0, key=False, waste_pct=5.0,
             surcharge=False, terraced=False):
    """A poured concrete cantilever wall: stem and footing concrete
    (and a shear key), formwork, rebar, drainage."""
    L = _pos(length_ft, "Wall length") * 12
    H = _pos(exposed_in, "Height above grade")
    below = _pos(below_in, "Below grade", zero=True)
    t = _pos(stem_t, "Stem thickness")
    stem = H + below
    p = proportions(stem + (footing_t or 12))
    fw = footing_w or p["footing_w"]
    ft = footing_t or p["footing_t"]
    total = stem + ft
    key_cf = L * t * t / 1728 if key else 0.0       # key t wide, t deep
    stem_c = _cy(L * t * stem / 1728, waste_pct)
    foot_c = _cy((L * fw * ft / 1728) + key_cf, waste_pct)
    all_c = _cy(L * t * stem / 1728 + L * fw * ft / 1728 + key_cf, waste_pct)
    form_sf = 2 * L * stem / 144 + 2 * L * ft / 144
    steel = _steel(L, stem, fw, vert_bar, vert_sp, horiz_bar, horiz_sp,
                   48 * horiz_bar / 8, faces=2 if t >= 10 else 1)
    drain = _cy(L * DRAIN_ZONE_IN * stem / 1728, waste_pct)
    return {"type": "concrete", "type_name": WALL_TYPES["concrete"],
            "length": L, "exposed": H, "below": below, "stem": stem,
            "stem_t": t, "total": total, "face_sf": L * stem / 144,
            "footing_w": fw, "footing_t": ft, "key": key,
            "proportions": not (footing_w and footing_t),
            "stem_concrete": stem_c, "footing_concrete": foot_c,
            "concrete": all_c, "form_sf": form_sf, "steel": steel,
            "drain": drain,
            "drain_tons": drain["cy_with_waste"] * STONE_TONS_PER_CY,
            "pipe_lf": L / 12,
            "checks": _checks(total, H, surcharge, terraced)}


def section(r, fmt, colors=None):
    """A cross-section: wall, footing or base, drainage stone, grade."""
    c = {"wall": "#868e96", "conc": "#adb5bd", "stone": "#e9c46a",
         "soil": "#8d6e63", "text": "currentColor", "grid": "#2f9e44"}
    c.update(colors or {})
    if r["type"] == "srw":
        wall_w, wall_h = r["block_d"], r["total"]
        foot_w, foot_t = r["base_width"], BASE_DEPTH_IN
        below = r["buried"]
    else:
        wall_w = r.get("stem_t") or (mc.nominal_width(r["unit"]) or 8) - 0.375
        wall_h = r["stem"]
        foot_w, foot_t = r["footing_w"], r["footing_t"]
        below = r["below"]
    drain_w = DRAIN_ZONE_IN
    reach = (r["base_width"] - wall_w) / 2 + r["grid_len"] \
        if r["type"] == "srw" and r["grid_layers"] else 0
    W0 = max(foot_w, wall_w + drain_w, reach) + 40
    H0 = wall_h + foot_t + 12
    m = 0.08 * max(W0, H0) + 10
    W, Hh = W0 + 2 * m, H0 + 2 * m
    s = max(W, Hh) / 520
    fs = 18 * s

    def X(v):
        return m + 20 + v

    def Y(v):                     # v up from the bottom of the footing
        return Hh - m - v

    toe = (foot_w - wall_w) / 3 if r["type"] != "srw" else (foot_w - wall_w) / 2
    wx = toe
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} '
           f'{Hh:.0f}" width="100%" role="img" aria-label="Retaining wall section">']

    def rect(x, y, w, h, fill, extra=""):
        out.append(f'<rect x="{X(x):.1f}" y="{Y(y + h):.1f}" width="{w:.1f}" '
                   f'height="{h:.1f}" fill="{fill}" stroke="#333" '
                   f'stroke-width="{0.8 * s:.1f}" {extra}/>')

    rect(0, 0, foot_w, foot_t, c["stone"] if r["type"] == "srw" else c["conc"])
    rect(wx + wall_w, foot_t, drain_w, wall_h, c["stone"], 'fill-opacity="0.7"')
    rect(wx, foot_t, wall_w, wall_h, c["wall"])
    if r["type"] == "srw" and r["grid_layers"]:
        for i in range(r["grid_layers"]):
            y = foot_t + (i + 1) * GRID_EVERY_IN
            out.append(f'<line x1="{X(wx):.1f}" y1="{Y(y):.1f}" '
                       f'x2="{X(wx + r["grid_len"]):.1f}" y2="{Y(y):.1f}" '
                       f'stroke="{c["grid"]}" stroke-width="{1.6 * s:.1f}" '
                       f'stroke-dasharray="{4 * s:.1f}"/>')
    grade_lo = foot_t + below
    grade_hi = foot_t + wall_h
    out.append(f'<line x1="{X(-20):.1f}" y1="{Y(grade_lo):.1f}" x2="{X(wx):.1f}" '
               f'y2="{Y(grade_lo):.1f}" stroke="{c["soil"]}" stroke-width="{2 * s:.1f}"/>')
    out.append(f'<line x1="{X(wx + wall_w):.1f}" y1="{Y(grade_hi):.1f}" '
               f'x2="{X(W0 - 20):.1f}" y2="{Y(grade_hi):.1f}" stroke="{c["soil"]}" '
               f'stroke-width="{2 * s:.1f}"/>')
    out.append(f'<circle cx="{X(wx + wall_w + drain_w / 2):.1f}" '
               f'cy="{Y(foot_t + 3):.1f}" r="{2.5:.1f}" fill="none" '
               f'stroke="#333" stroke-width="{0.8 * s:.1f}"/>')

    def label(x, y, t, anchor="start"):
        out.append(f'<text x="{X(x):.1f}" y="{Y(y):.1f}" font-size="{fs:.1f}" '
                   f'text-anchor="{anchor}" fill="{c["text"]}" '
                   f'font-family="system-ui,sans-serif">{t}</text>')

    label(wx - 3, foot_t + below + (wall_h - below) / 2, f"{fmt(r['exposed'])}", "end")
    label(foot_w / 2, -fs * 1.1, f"{fmt(foot_w)} "
          + ("base" if r["type"] == "srw" else "footing"), "middle")
    label(wx + wall_w + drain_w + 3, foot_t + wall_h * 0.45, "drain stone")
    out.append("</svg>")
    return "".join(out)
