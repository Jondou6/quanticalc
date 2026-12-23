"""Fences and decks: posts, rails, pickets and concrete; joists, decking,
screws, hangers and footings (Dec 23, autopilot: "keep building").

Lengths are feet and sizes inches unless named otherwise. Counts round up.
They are takeoff quantities, not a structural design: spans, footing sizes
and connections follow the local code (IRC R507 for decks) and the
lumber's span tables."""
import math

BAG_CF = {80: 0.60, 60: 0.45, 50: 0.375}      # premixed concrete, per bag


def _pos(v, what, zero_ok=False):
    v = float(v or 0)
    if v < 0 or (v == 0 and not zero_ok) or v != v:
        raise ValueError(f"{what} must be more than zero.")
    return v


def _up(x):
    return int(math.ceil(x - 1e-9))


def fence(length, height=6.0, post_spacing=8.0, gates=0, gate_width=4.0,
          board_in=5.5, gap_in=0.0, rails=None, hole_dia_in=10.0,
          bag_lb=80, waste_pct=5.0, corners=0):
    """A wood or vinyl board fence along `length` feet (gates included)."""
    length = _pos(length, "Fence length")
    height = _pos(height, "Height")
    spacing = _pos(post_spacing, "Post spacing")
    gates = int(max(0, gates))
    gate_w = _pos(gate_width, "Gate width") if gates else 0.0
    if gates * gate_w >= length:
        raise ValueError("The gates are as wide as the whole fence.")
    run = length - gates * gate_w
    # every straight run between ends, corners and gates is its own set of
    # sections; one more post per run, two per gate opening
    runs = 1 + int(max(0, corners)) + gates
    sections = max(runs, _up(run / spacing))
    posts = sections + runs                 # gate posts are the runs' ends
    rails = rails or (3 if height > 5 else 2)
    rail_pieces = sections * rails
    board = _pos(board_in, "Board width") + max(0.0, gap_in)
    boards = _up(run * 12 / board * (1 + waste_pct / 100))
    # a post hole a third of the post's height out of the ground, plus 6"
    depth_in = height * 12 / 3 + 6
    post_side = 3.5
    hole_cf = (math.pi * (hole_dia_in / 2) ** 2 - post_side ** 2) * depth_in / 1728
    bag = BAG_CF.get(int(bag_lb), BAG_CF[80])
    bags = _up(posts * hole_cf / bag)
    post_len = height + depth_in / 12
    stock = next((s for s in (8, 10, 12, 14, 16) if s >= post_len), _up(post_len))
    return {"posts": posts, "post_length": stock, "sections": sections,
            "rails": rail_pieces, "rails_per_section": rails,
            "boards": boards, "board_height": height, "gates": gates,
            "bags": bags, "bag_lb": int(bag_lb), "hole_depth_in": depth_in,
            "concrete_cf": posts * hole_cf, "nails": boards * rails * 2,
            "run": run}


def deck(length, width, joist_spacing=16.0, board_in=5.5, gap_in=0.125,
         board_length=16.0, attached=True, beam_post_spacing=8.0,
         waste_pct=10.0, diagonal=False):
    """A rectangular deck: `length` along the house (or the beam), `width`
    out from it - the way the joists run."""
    L = _pos(length, "Deck length")
    W = _pos(width, "Deck width")
    sp = _pos(joist_spacing, "Joist spacing")
    area = L * W
    joists = _up(L * 12 / sp) + 1
    rows = _up(W * 12 / (_pos(board_in, "Board width") + max(0, gap_in)))
    waste = waste_pct + (5 if diagonal else 0)
    per_row = _up(L / _pos(board_length, "Board length"))
    boards = _up(rows * per_row * (1 + waste / 100))
    beams = 1 if attached else 2
    posts = beams * (_up(L / _pos(beam_post_spacing, "Post spacing")) + 1)
    rim = 2 * W + (L if attached else 2 * L)        # band and end joists
    return {"area_sf": area, "joists": joists, "joist_length": W,
            "rows": rows, "boards": boards, "board_length": board_length,
            "screws": rows * joists * 2, "hangers": joists * (1 if attached
                                                              else 2),
            "beams": beams, "beam_length": L, "posts": posts,
            "footings": posts, "rim_lf": rim, "ledger_lf": L if attached
            else 0.0, "waste_pct": waste}
