"""Even spacing (balusters, pickets, slats, deck boards, studs) and lumber:
board feet and a cut list that packs the cuts into stock lengths (Dec 24,
Jon: "deep dive this website too for other things besides stairs").

Sizes are inches unless named _ft."""
import math
import re

# guards: no opening may pass a 4" sphere (IRC R312.1.3, IBC 1015.4)
SPHERE = 4.0
NOMINAL = {                                  # nominal -> actual (in)
    "1x4": (0.75, 3.5), "1x6": (0.75, 5.5), "1x8": (0.75, 7.25),
    "1x10": (0.75, 9.25), "1x12": (0.75, 11.25), "2x3": (1.5, 2.5),
    "2x4": (1.5, 3.5), "2x6": (1.5, 5.5), "2x8": (1.5, 7.25),
    "2x10": (1.5, 9.25), "2x12": (1.5, 11.25), "4x4": (3.5, 3.5),
    "4x6": (3.5, 5.5), "6x6": (5.5, 5.5),
}
STOCK_FT = (8, 10, 12, 14, 16, 18, 20)


class LayoutError(ValueError):
    pass


def _pos(v, what, zero_ok=False):
    v = float(v)
    if v != v or v < 0 or (v == 0 and not zero_ok):
        raise LayoutError(f"{what} must be more than zero.")
    return v


# ---- even spacing ----------------------------------------------------------

def spacing(length, member, count=None, max_gap=SPHERE, ends="posts",
            angle=0.0):
    """Members spaced evenly along `length` (inches, measured level).

    ends "posts": the run is between two posts or walls, so there is a gap
    at each end (count + 1 gaps). ends "boards": a member sits at each end
    (count - 1 gaps), as with fence boards or deck boards across a frame.
    Without a count, the fewest members that keep every gap under max_gap.
    angle: a stair rail's slope; the marks are then measured along the
    rail. Marks run from one zero at the start."""
    L = _pos(length, "Length")
    w = _pos(member, "Member width")
    if w >= L:
        raise LayoutError("The members are wider than the run.")
    gaps_for = (lambda n: n + 1) if ends == "posts" else (lambda n: n - 1)
    if count:
        n = int(count)
        if n < (1 if ends == "posts" else 2):
            raise LayoutError("Too few members.")
    else:
        g_max = _pos(max_gap, "Largest gap")
        n = 1 if ends == "posts" else 2
        while (L - n * w) / gaps_for(n) >= g_max - 1e-9:
            n += 1
            if n > 10000:
                raise LayoutError("That needs more than 10,000 members.")
    k = gaps_for(n)
    gap = (L - n * w) / k
    if gap < 0:
        raise LayoutError(f"{n} members don't fit in the run.")
    along = 1 / math.cos(math.radians(angle)) if angle else 1.0
    start = gap if ends == "posts" else 0.0
    near = [(start + i * (gap + w)) * along for i in range(n)]
    centers = [(start + i * (gap + w) + w / 2) * along for i in range(n)]
    return {"count": n, "gap": gap, "gaps": k, "on_center": gap + w,
            "near": near, "centers": centers, "along": along,
            "rail_gap": gap * along, "ok": gap < SPHERE - 1e-9,
            "ends": ends, "length": L, "member": w}


# ---- lumber ------------------------------------------------------------------

def board_feet(thick, width, length_ft, qty=1):
    """Board feet from nominal sizes: t × w × length(ft) ÷ 12."""
    return thick * width * length_ft / 12 * qty


def parse_cuts(text, parse_len):
    """'6 x 8\\' 6", 4 @ 32"' -> [(102.0, 6), (32.0, 4)]. parse_len reads
    one length (inches) in the chosen units."""
    cuts = []
    for part in re.split(r"[,;\n]+", str(text or "")):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^(\d+)\s*(?:x|×|@|pcs?|\*)\s*(.+)$", part, re.I)
        qty, size = (int(m.group(1)), m.group(2)) if m else (1, part)
        cuts.append((parse_len(size), qty))
    if not cuts:
        raise LayoutError("Type the cuts, e.g. 6 x 8' 6\", 4 x 32\".")
    return cuts


def cut_list(cuts, stock_ft=STOCK_FT, kerf=0.125, trim=0.0):
    """Pack the cuts into stock boards: longest cuts first into the first
    board with room (first fit decreasing), then each board is bought as
    the shortest stock length its cuts fit. Returns the boards, each with
    its cuts and offcut, and the shopping list."""
    stock = sorted(_pos(s, "Stock length") * 12 for s in stock_ft)
    longest = stock[-1]
    pieces = []
    for length, qty in cuts:
        length = _pos(length, "Cut length")
        if length + trim > longest + 1e-9:
            raise LayoutError(f"A {length:g}\" cut is longer than the "
                              f"longest board ({longest / 12:g}').")
        pieces += [length] * int(qty)
    pieces.sort(reverse=True)
    bins = []                                   # [used, [cuts]]
    for p in pieces:
        need = p + kerf
        for b in bins:
            if b[0] + need <= longest + kerf + 1e-9:
                b[0] += need
                b[1].append(p)
                break
        else:
            bins.append([trim + need, [p]])
    boards = []
    for used, cs in bins:
        real = trim + sum(cs) + kerf * (len(cs) - 1)
        size = next(s for s in stock if s >= real - 1e-9)
        boards.append({"stock_in": size, "cuts": cs, "offcut": size - real})
    shop = {}
    for b in boards:
        shop[b["stock_in"]] = shop.get(b["stock_in"], 0) + 1
    bought = sum(b["stock_in"] for b in boards)
    used = sum(pieces)
    return {"boards": boards, "shopping": sorted(shop.items()),
            "count": len(boards), "bought_in": bought, "used_in": used,
            "waste_pct": (1 - used / bought) * 100 if bought else 0.0,
            "pieces": len(pieces)}
