"""Show your work for the rest of the calculators (Dec 24, Jon: "good
idea. continue"). Each function is a tab's work(): the steps of its
answer with the numbers in them, [(step, section or "")], worked from the
same result() the answer comes from, so the two can't disagree.
install() attaches them; calculators_ui calls it once."""
import math


def _n(x, d=2):
    """A number to read: 1,234.5 / 12 / 0.33."""
    s = f"{x:,.{d}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s or "0"


def _ft(feet):
    from ..engine import ftin
    return ftin.feet_inches(feet * 12)


def masonry(self):
    r = self.result()
    w = self.waste.value()
    steps = []
    if self.area.value():
        steps.append((f"Wall: {_n(self.area.value())} SF typed − "
                      f"{_n(self.openings.value())} SF openings = "
                      f"{_n(r['net_sf'])} SF", ""))
    else:
        steps.append((f"Wall: {_n(self.length.value())} ft × "
                      f"{_n(self.height.value())} ft − "
                      f"{_n(self.openings.value())} SF openings = "
                      f"{_n(r['net_sf'])} SF", ""))
    j = self.joint.value()
    steps += [
        (f"Units per SF: 144 ÷ ((unit length + {_n(j, 3)}\" joint) × (unit "
         f"height + {_n(j, 3)}\")) = {_n(r['per_sf'], 3)}", ""),
        (f"Units: {_n(r['net_sf'])} SF × {_n(r['per_sf'], 3)}"
         + (f" × {self.wythes.value()} wythes" if self.wythes.value() > 1
            else "") + f" = {_n(r['units'], 0)}, + {_n(w)}% waste = "
         f"{r['units_with_waste']:,}", ""),
        (f"Mortar: {r['units_with_waste']:,} ÷ 1,000 × "
         f"{_n(self.mortar.value())} bags = {r['mortar_bags']} bags, rounded up",
         ""),
        (f"Sand: {r['units_with_waste']:,} ÷ 1,000 × "
         f"{_n(self.sand.value())} tons = {_n(r['sand_tons'])} tons", "")]
    g = r.get("grout")
    if g and g["cf"]:
        steps.append((f"Grout: {_n(r['net_sf'])} SF × {_n(g['cf_per_sf'], 3)} "
                      f"cu ft/SF + bond beams = {_n(g['cf'])} cu ft ÷ 27 = "
                      f"{_n(g['cy'])} CY, + waste = {_n(g['cy_with_waste'])} "
                      f"CY, order {_n(g['order_cy'])} CY", ""))
    return steps


def roofing(self):
    r = self.result()
    p = self.pitch.value()
    steps = []
    if self.sloped.value():
        steps.append((f"Roof area typed: {_n(r['sloped_sf'])} SF", ""))
    else:
        steps += [(f"Slope factor: √(12² + {_n(p)}²) ÷ 12 = "
                   f"{_n(r['factor'], 3)}", ""),
                  (f"Roof area: {_n(self.plan.value())} SF of plan × "
                   f"{_n(r['factor'], 3)} = {_n(r['sloped_sf'])} SF", "")]
    steps += [(f"Squares: {_n(r['sloped_sf'])} ÷ 100 = {_n(r['squares'])}, "
               f"+ {_n(self.waste.value())}% waste = "
               f"{_n(r['squares_with_waste'])}, ordered by the 1/3 square = "
               f"{_n(r['order_squares'])}", "")]
    if r["bundles"]:
        steps.append((f"Bundles: {_n(r['squares_with_waste'])} squares × "
                      f"{_n(self.rates['bundles_per_square'].value())} = "
                      f"{r['bundles']}, rounded up", ""))
    steps.append((f"Underlayment: {_n(r['squares_with_waste'])} squares ÷ "
                  f"{_n(self.rates['underlay_sq_per_roll'].value())} a roll = "
                  f"{r['underlay_rolls']} roll(s)", ""))
    if r["drip_lf"]:
        steps.append((f"Drip edge: {_n(r['drip_lf'])} LF of eaves and rakes "
                      f"+ 5% laps ÷ {_n(self.rates['drip_piece_ft'].value())}' "
                      f"pieces = {r['drip_pieces']}", ""))
    return steps


def earthwork(self):
    r = self.result()
    steps = []
    if self.kind.currentData() == "cut":
        if self.area.value():
            steps.append((f"Bank: {_n(self.area.value())} SF × "
                          f"{_n(self.depth.value())} ft ÷ 27 = "
                          f"{_n(r['bank_cy'])} CY", ""))
        else:
            steps.append((f"Bank: {_n(self.length.value())} × "
                          f"{_n(self.wide.value())} × {_n(self.depth.value())}"
                          f" ft ÷ 27 = {_n(r['bank_cy'])} CY", ""))
    else:
        steps.append((f"Bank: the trench's cross-section × its length ÷ 27"
                      f" = {_n(r['bank_cy'])} CY", ""))
    steps.append((f"Loose (dug, it swells {_n(self.swell.value())}%): "
                  f"{_n(r['bank_cy'])} × {1 + self.swell.value() / 100:.2f} = "
                  f"{_n(r['loose_cy'])} CY", ""))
    if "compacted_cy" in r and hasattr(self, "shrink"):
        steps.append((f"Compacted (shrinks {_n(self.shrink.value())}%): "
                      f"{_n(r['bank_cy'])} × "
                      f"{1 - self.shrink.value() / 100:.2f} = "
                      f"{_n(r['compacted_cy'])} CY", ""))
    if "loads" in r:
        steps.append((f"Loads: {_n(r['loose_cy'])} loose CY ÷ "
                      f"{_n(self.truck.value())} CY a truck = {r['loads']}, "
                      "rounded up", ""))
    return steps


def aggregate(self):
    r = self.result()
    return [(f"Volume: {_n(self.area.value())} SF × {_n(self.thick.value())} "
             f"in ÷ 12 ÷ 27 = {_n(r['cy'])} CY", ""),
            (f"+ {_n(self.waste.value())}% waste = {_n(r['cy_with_waste'])} CY",
             ""),
            (f"Tons: {_n(r['cy_with_waste'])} CY × "
             f"{_n(self.density.value())} tons/CY = {_n(r['tons'])} tons", "")]


def drywall(self):
    r = self.result()
    from ..engine import sitecalc
    bsf = sitecalc.BOARD_SF[self.board.currentData()]
    steps = [(f"Face: {_n(self.walls.value())} SF walls + "
              f"{_n(self.ceil.value())} SF ceilings − "
              f"{_n(self.openings.value())} SF openings = "
              f"{_n(r['face_sf'])} SF", "")]
    if self.layers.value() > 1:
        steps.append((f"× {self.layers.value()} layers = {_n(r['net_sf'])} SF",
                      ""))
    steps += [(f"Boards: {_n(r['net_sf'])} SF + {_n(self.waste.value())}% "
               f"waste ÷ {_n(bsf)} SF a board = {r['boards']}, rounded up", ""),
              (f"Tape: {_n(r['face_sf'])} ÷ 1,000 × {_n(self.tape.value())} LF"
               f" = {_n(r['tape_lf'], 0)} LF", ""),
              (f"Compound: {_n(r['face_sf'])} ÷ 1,000 × {_n(self.mud.value())} "
               f"lb = {_n(r['compound_lb'], 0)} lb", ""),
              (f"Screws: {_n(r['net_sf'])} ÷ 1,000 × "
               f"{_n(self.screws.value())} = {r['screws']:,}", "")]
    return steps


def paint(self):
    r = self.result()
    a, w = self.area.value(), 1 + self.waste.value() / 100
    steps = [(f"Finish: {_n(a)} SF × {self.coats.value()} coats × {w:.2f} "
              f"(waste) ÷ {_n(self.cover.value())} SF/gal = "
              f"{_n(a * self.coats.value() * w / self.cover.value())}, "
              f"rounded up = {r['finish_gal']} gal "
              f"({r['finish_pails']} pails + {r['finish_extra']} gal)", "")]
    if r["primer_gal"]:
        steps.append((f"Primer: {_n(a)} SF × {self.primer.value()} coat(s) × "
                      f"{w:.2f} ÷ {_n(self.pcover.value())} SF/gal = "
                      f"{r['primer_gal']} gal", ""))
    return steps


def tiles(self):
    r = self.result()
    L, W, J = self.val("tile_l"), self.val("tile_w"), self.val("joint")
    cell = (L + J) * (W + J) / 144
    steps = [(f"Area: {_n(r['net_sf'])} SF + {_n(self.waste.value())}% waste ="
              f" {_n(r['sf_with_waste'])} SF", ""),
             (f"One tile with its joint: ({_n(L, 3)} + {_n(J, 3)}) × "
              f"({_n(W, 3)} + {_n(J, 3)}) ÷ 144 = {_n(cell, 4)} SF", ""),
             (f"Tiles: {_n(r['sf_with_waste'])} ÷ {_n(cell, 4)} = "
              f"{r['tiles']:,}, rounded up", "")]
    if r["boxes"]:
        by = "SF" if self.box_by.currentData() == "sf" else "tiles"
        steps.append((f"Boxes: ÷ {_n(self.per_box.value())} {by} a box = "
                      f"{r['boxes']}, rounded up", ""))
    if r["adhesive_bags"]:
        steps.append((f"Adhesive: {_n(r['sf_with_waste'])} SF ÷ "
                      f"{_n(self.adhesive.value())} SF a bag = "
                      f"{r['adhesive_bags']} bags", ""))
    if r["grout_lb"]:
        steps.append(("Grout: joint volume (tile length + width) × joint × "
                      f"tile thickness per tile, × 110 lb/cu ft + 10% = "
                      f"{r['grout_lb']} lb", ""))
    return steps


def framing(self):
    r = self.result()
    k = self.kind.currentData()
    w = 1 + self.waste.value() / 100 if hasattr(self, "waste") else 1
    if k == "wall":
        L, s = self.val("length"), self.spacing.currentData()
        base = math.ceil(L * 12 / s - 1e-9) + 1
        return [(f"Studs on layout: {_n(L)} ft × 12 ÷ {s}\" = "
                 f"{_n(L * 12 / s)}, rounded up, + 1 = {base}", ""),
                (f"+ {self.openings.value()} openings × 4 (kings, jacks, "
                 f"cripples) + {self.corners.value()} corners × 2, + "
                 f"{_n(self.waste.value())}% waste = {r['studs']}", ""),
                (f"Plates: {_n(L)} ft × (1 bottom + "
                 f"{self.plates.currentData()} top) × {w:.2f} = "
                 f"{_n(r['plate_lf'], 1)} LF", ""),
                (f"Headers: {self.openings.value()} × (opening + 6\") × 2 "
                 f"plies × {w:.2f} = {_n(r['header_lf'], 1)} LF", "")]
    if k == "joists":
        S, Wd, s = self.val("span"), self.val("width"), self.spacing.currentData()
        return [(f"Joists: {_n(Wd)} ft × 12 ÷ {s}\" rounded up + 1, × "
                 f"{w:.2f} waste = {r['joists']}", ""),
                (f"Joist length: {r['joists']} × {_n(S)} ft = "
                 f"{_n(r['joist_lf'], 1)} LF", ""),
                (f"Rim: 2 × {_n(Wd)} ft × {w:.2f} = {_n(r['rim_lf'], 1)} LF", "")]
    if k == "bf":
        t, wd = self.nominal.currentData()
        return [(f"Board feet: {self.pieces.value()} pieces × {_n(t)}\" × "
                 f"{_n(wd)}\" × {_n(self.val('piece_l'))} ft ÷ 12 = "
                 f"{_n(r['bf'])} BF", "")]
    return []


def triangle(self):
    r = self.result()
    D = self.D
    return [(f"Diagonal: √({D(r['rise'])}² + {D(r['run'])}²) = "
             f"{D(r['diagonal'])}", "Pythagoras"),
            (f"Angle: atan(rise ÷ run) = {r['angle']:.2f}°; the other is 90° "
             f"− that = {r['other_angle']:.2f}°", ""),
            (f"Pitch: rise ÷ run × 12 = {_n(r['pitch'], 3)} in 12", ""),
            (f"Area: rise × run ÷ 2 = {_n(r['area_sf'])} SF", "")]


def rafter(self):
    r = self.result()
    D = self.D
    p = self.pitch.value()
    run = self.inches("span") / 2 - self.inches("ridge") / 2
    return [(f"Run: half the {D(self.inches('span'))} span − half the "
             f"{D(self.inches('ridge'))} ridge board = {D(run)}", ""),
            (f"Length per foot of run: √(12² + {_n(p)}²) = "
             f"{_n(r['per_foot'], 3)}\"", ""),
            (f"Rafter to the plate: {D(run)} × {_n(r['per_foot'], 3)} ÷ 12 = "
             f"{D(r['body'])}", ""),
            (f"Tail: {D(self.inches('over'))} overhang × "
             f"{_n(r['per_foot'], 3)} ÷ 12 = {D(r['tail'])}; in all "
             f"{D(r['length'])}", ""),
            (f"Plumb cut: atan({_n(p)} ÷ 12) = {r['plumb_angle']:.2f}°; seat "
             f"cut 90° − that = {r['seat_angle']:.2f}°", ""),
            (f"Rise: {D(run)} × {_n(p)} ÷ 12 = {D(r['rise'])}", "")]


def circle(self):
    r = self.result()
    D = self.D
    if r.get("kind") == "circle":
        return [(f"Radius: {D(r['radius'])}; diameter 2 × that = "
                 f"{D(r['diameter'])}", ""),
                (f"Circumference: π × {D(r['diameter'])} = "
                 f"{D(r['circumference'])}", ""),
                (f"Area: π × ({_n(r['radius'] / 12, 4)} ft)² = "
                 f"{_n(r['area_sf'])} SF", "")]
    steps = []
    if self.how.currentData() == "chord":
        c, h = r["chord"], r["rise"]
        steps.append((f"Radius: ({D(c)}² ÷ 4 + {D(h)}²) ÷ (2 × {D(h)}) = "
                      f"{D(r['radius'])}", ""))
        steps.append((f"Angle: 2 × asin(chord ÷ 2 ÷ radius) = "
                      f"{r['angle']:.2f}°", ""))
    else:
        steps.append((f"Chord: 2 × {D(r['radius'])} × sin({r['angle']:.2f}° ÷ "
                      f"2) = {D(r['chord'])}", ""))
    steps += [(f"Arc length: {D(r['radius'])} × {r['angle']:.2f}° × π ÷ 180 = "
               f"{D(r['length'])}", ""),
              (f"Rise: radius − √(radius² − (chord ÷ 2)²) = {D(r['rise'])}", "")]
    return steps


def fence(self):
    r = self.result()
    D = self.D
    L = self.inches("length")
    sp = self.inches("spacing")
    steps = [(f"Fence without gates: {D(L)} − {self.gates.value()} × "
              f"{D(self.inches('gate'))} = {_n(r['run'], 1)} ft", ""),
             (f"Sections: {_n(r['run'], 1)} ft ÷ {D(sp)} = "
              f"{_n(r['run'] * 12 / sp)}, rounded up = {r['sections']}", ""),
             (f"Posts: {r['sections']} sections + 1 for each straight run "
              f"(gates split runs) = {r['posts']}", ""),
             (f"Rails: {r['sections']} × {r['rails_per_section']} = "
              f"{r['rails']}", ""),
             (f"Boards: {_n(r['run'], 1)} ft × 12 ÷ (board + gap), + 5% = "
              f"{r['boards']}", ""),
             (f"Post holes: a third of the fence height + 6\" = "
              f"{D(r['hole_depth_in'])} deep; {r['posts']} holes = "
              f"{_n(r['concrete_cf'], 1)} cu ft = {r['bags']} × "
              f"{r['bag_lb']} lb bags", "Rule of thumb")]
    return steps


def deck(self):
    r = self.result()
    D = self.D
    L, W = self.inches("length"), self.inches("width")
    sp = self.spacing.currentData()
    return [(f"Area: {D(L)} × {D(W)} = {_n(r['area_sf'])} SF", ""),
            (f"Joists: {D(L)} ÷ {_n(sp)}\" rounded up + 1 = {r['joists']}, "
             f"each {_n(r['joist_length'])} ft", ""),
            (f"Board rows: {D(W)} ÷ (board + gap) = {r['rows']}, rounded up",
             ""),
            (f"Boards: {r['rows']} rows × {D(L)} ÷ {r['board_length']}' boards "
             f"rounded up, + {_n(r['waste_pct'])}% = {r['boards']}", ""),
            (f"Screws: {r['rows']} rows × {r['joists']} joists × 2 = "
             f"{r['screws']:,}", ""),
            (f"Posts: {r['beams']} beam(s) × ({D(L)} ÷ 8' rounded up + 1) = "
             f"{r['posts']}", "")]


def pavers(self):
    r = self.result()
    D = self.D
    a = self.val("area")
    return [(f"Pavers per SF: 144 ÷ ((length + joint) × (width + joint)) = "
             f"{_n(r['per_sf'], 3)}", ""),
            (f"Pavers: {_n(a)} SF × {_n(r['per_sf'], 3)} + "
             f"{_n(r['waste_pct'])}% = {r['pavers']:,}", ""),
            (f"Base: {_n(a)} SF × {D(self.inches('base'))} ÷ 12 ÷ 27 = "
             f"{_n(r['base_cy'])} CY ({_n(r['base_tons'])} tons)", ""),
            (f"Bedding sand: {_n(a)} SF × {D(self.inches('sand'))} ÷ 12 ÷ 27 = "
             f"{_n(r['sand_cy'])} CY", ""),
            (f"Polymeric sand: {_n(a)} SF ÷ 60 SF a bag = "
             f"{r['polymeric_bags']} bags", "")]


def siding(self):
    r = self.result()
    w = 1 + self.waste.value() / 100
    return [(f"Walls: perimeter × height + gables (width × rise ÷ 2) − "
             f"openings = {_n(r['net_sf'])} SF", ""),
            (f"Squares: {_n(r['net_sf'])} × {w:.2f} (waste) ÷ 100 = "
             f"{_n(r['squares'])}, rounded up = {r['squares_up']}", ""),
            (f"Pieces: {_n(r['net_sf'] * w)} SF ÷ ({_n(r['piece_ft'])}' × "
             f"{_n(r['exposure_in'])}\" exposure ÷ 12) = {r['pieces']:,}", ""),
            (f"J-channel: openings and rakes = {_n(r['j_lf'], 0)} LF ÷ 12.5' = "
             f"{r['j_pieces']} pieces", "")]


def spacing(self):
    r = self.result()
    D = self.D
    return [(f"Open space: {D(r['length'])} between "
             + ("posts" if r["ends"] == "posts" else "ends") + f", "
             f"{r['count']} pieces {D(r['member'])} wide take "
             f"{D(r['count'] * r['member'])}", ""),
            (f"Gaps: {r['gaps']} (one more than the pieces between posts)", ""),
            (f"Each gap: ({D(r['length'])} − {D(r['count'] * r['member'])}) ÷ "
             f"{r['gaps']} = {D(r['gap'])}", ""),
            (f"On center: gap + piece = {D(r['on_center'])}", "")]


def lumber(self):
    r = self.result()
    return [(f"Cuts: {r['pieces']} pieces, longest first, each into the first "
             "board it fits (first fit, longest first), with a 1/8\" saw kerf "
             "per cut", ""),
            (f"Each board then trimmed to the shortest stock that holds its "
             f"cuts: {r['count']} boards", ""),
            (f"Waste: ({_n(r['bought_in'] / 12, 1)}' bought − "
             f"{_n(r['used_in'] / 12, 1)}' used) ÷ bought = "
             f"{_n(r['waste_pct'], 1)}%", ""),
            (f"Board feet: thickness × width (in) × length (ft) ÷ 12 = "
             f"{_n(r['bf'], 1)} BF", "")]


MAP = {
    "MasonryTab": masonry, "RoofingTab": roofing, "EarthworkTab": earthwork,
    "AggregateTab": aggregate, "DrywallTab": drywall, "PaintTab": paint,
    "TilesTab": tiles, "FramingTab": framing, "TriangleTab": triangle,
    "RafterTab": rafter, "CircleTab": circle, "FenceTab": fence,
    "DeckTab": deck, "PaversTab": pavers, "SidingTab": siding,
    "SpacingTab": spacing, "LumberTab": lumber,
}


# ---- Dec 29: the rest of the calculators -----------------------------------
def rebar(self):
    r = self.result()
    from ..engine import structcalc as sc
    bar = self.bar.currentData()
    lbft = sc.BARS[int(bar)][1]
    m = self.mode.currentData()
    steps = []
    if m == "grid":
        c = self.cover.value()
        steps.append((f"Bars: across the slab less {_n(c)}\" cover each side, "
                      f"÷ {_n(self.spacing.value())}\" spacing, + 1"
                      + (", both ways" if self.each_way.currentIndex() == 0
                         else "") + f" = {r['bars']}", ""))
    elif m == "area":
        steps.append((f"Bars: {_n(self.area.value())} SF at "
                      f"{_n(self.spacing.value())}\" spacing = {r['bars']}", ""))
    else:
        steps.append((f"Bars: {r['bars']} runs", ""))
    if r["laps"]:
        steps.append((f"Laps: a bar longer than {_n(self.stock.value())}' "
                      f"stock is spliced, {_n(self.lap.value())} bar "
                      f"diameters a lap = {r['laps']} laps", "ACI 318 / plans"))
    steps += [(f"Length: {_n(r['lf'], 1)} LF with laps", ""),
              (f"Weight: {_n(r['lf'], 1)} LF × {lbft} lb/ft (#{bar}) = "
               f"{_n(r['lb'], 1)} lb, + {_n(self.waste.value())}% = "
               f"{_n(r['lb_with_waste'], 1)} lb ({_n(r['tons'], 3)} tons)",
               "ASTM A615"),
              (f"Sticks: {_n(r['lf'], 1)} LF + waste ÷ "
               f"{_n(self.stock.value())}' = {r['sticks']}, rounded up", "")]
    return steps


def beam(self):
    r = self.result()
    sec, rect = self.section()
    L, w, P = self.span.value(), self.w.value(), self.p.value()
    a = self.a.value() if P else L / 2
    steps = [(f"Reactions: w × L ÷ 2 + P × (distance to the other end) ÷ L = "
              f"{_n(r['R1'], 0)} lb and {_n(r['R2'], 0)} lb", "Statics")]
    if w and not P:
        steps.append((f"Moment: w × L² ÷ 8 = {_n(w)} × {_n(L)}² ÷ 8 = "
                      f"{_n(r['Mmax'], 0)} ft-lb at midspan", ""))
    else:
        steps.append((f"Moment: R1 × x − w × x² ÷ 2 − P past {_n(a)}', "
                      f"largest = {_n(r['Mmax'], 0)} ft-lb at "
                      f"{_n(r['x_Mmax'], 2)}'", ""))
    if "fb" in r:
        steps.append((f"Bending: fb = M × 12 ÷ S = {_n(r['Mmax'], 0)} × 12 ÷ "
                      f"{_n(sec['S'], 2)} in³ = {_n(r['fb'], 0)} psi (allowed "
                      f"{_n(self.Fb.value(), 0)})", "NDS 3.3"))
    if "fv" in r:
        k = "1.5 × " if rect else ""
        steps.append((f"Shear: fv = {k}V ÷ A = {k}{_n(r['Vmax'], 0)} ÷ "
                      f"{_n(sec['A'], 2)} in² = {_n(r['fv'], 0)} psi (allowed "
                      f"{_n(self.Fv.value(), 0)})", "NDS 3.4"))
    if "defl_in" in r:
        steps.append((f"Deflection: 5wL⁴ ÷ 384EI (+ the point load's) = "
                      f"{_n(r['defl_in'], 3)}\" against L ÷ "
                      f"{_n(self.limit.value(), 0)} = "
                      f"{_n(r['allow_defl_in'], 3)}\"", "IBC Table 1604.3"))
    return steps


def column(self):
    r = self.result()
    if self.kind.currentData() != "wood":
        return [(f"Allowed load: from KL ÷ r and Fy by "
                 f"{self.method.currentText()}", "AISC 360 Chapter E")]
    return [(f"Slenderness: K × height × 12 ÷ least side = "
             f"{_n(r['le_d'], 1)}" + (" (50 most)" if r["slender_ok"] else
                                     " - over 50"), "NDS 3.7.1.4"),
            (f"Buckling: FcE = 0.822 × Emin ÷ (le/d)² = {_n(r['FcE'], 0)} psi",
             "NDS 3.7.1"),
            (f"Column factor: Cp from FcE ÷ Fc (c = 0.8) = {_n(r['Cp'], 3)}",
             "NDS 3.7.1"),
            (f"Allowed load: Fc × Cp × area = {_n(self.Fc.value(), 0)} × "
             f"{_n(r['Cp'], 3)} × {_n(r['A'], 2)} in² = "
             f"{_n(r['P_allow_lb'], 0)} lb", "")]


def footing(self):
    r = self.result()
    from ..engine import structcalc as sc
    t = self.thick.value()
    net = self.soil.value() - sc.CONCRETE_PCF * t / 12
    steps = [(f"Soil left after the footing's own weight: "
              f"{_n(self.soil.value(), 0)} psf − 150 pcf × {_n(t)}\" ÷ 12 = "
              f"{_n(net, 0)} psf", "IBC Table 1806.2")]
    if "side_ft" in r:
        steps += [(f"Side: √({_n(self.load.value(), 0)} lb ÷ {_n(net, 0)} psf)"
                   f" = {_n(math.sqrt(self.load.value() / net), 3)}', rounded "
                   f"up to {_n(self.round.value())}\" = "
                   f"{_ft(r['side_ft'])}", ""),
                  (f"Bearing: load ÷ area + footing weight = "
                   f"{_n(r['bearing_psf'], 0)} psf", ""),
                  (f"Concrete: side² × thickness ÷ 27 = {_n(r['cy'], 2)} CY", "")]
    else:
        steps += [(f"Width: {_n(self.load.value(), 0)} plf ÷ {_n(net, 0)} psf, "
                   f"rounded up = {_ft(r['width_ft'])}", ""),
                  (f"Concrete per 100 LF: width × thickness × 100 ÷ 27 = "
                   f"{_n(r['cy'], 2)} CY", "")]
    return steps


def metal_studs(self):
    r = self.result()
    if self.kind.currentData() == "wall":
        L, s = self.length.value(), self.spacing.currentData()
        return [(f"Studs: {_n(L)} ft × 12 ÷ {s}\" rounded up + 1, + openings "
                 f"and corners, + {_n(self.waste.value())}% = {r['studs']}", ""),
                (f"Track: top and bottom, 2 × {_n(L)} ft + waste = "
                 f"{_n(r['track_lf'], 1)} LF = {r['track_pieces']} × 10' pieces",
                 ""),
                (f"Bridging: {r['bridging_rows']} row(s) (one every "
                 f"{_n(self.bridging.value())}' of height) × the wall = "
                 f"{_n(r['bridging_lf'], 1)} LF", ""),
                (f"Weight: each member's length × its lb/ft from the S-T-U-F "
                 f"designation = {_n(r['lb'], 0)} lb", "AISI S201")]
    return [(f"Joists: width ÷ spacing + 1, + waste = {r.get('joists', 0)}", "")]


def steel(self):
    r = self.result()
    return [("Each line: count × length × the shape's lb/ft (AISC Manual "
             "Table 1)", "AISC Manual"),
            (f"Total: {_n(r['lb'], 0)} lb, + {_n(self.extra.value())}% for "
             f"connections = {_n(r['lb_with_extra'], 0)} lb = "
             f"{_n(r['tons'], 3)} tons", "")]


def electrical(self):
    r = self.result()
    if self.kind.currentData() != "vd":
        return []
    from ..engine import mepcalc as mep
    size, metal = self.size.currentData(), self.metal.currentData()
    k = mep.K[mep._metal(metal)]
    ph = "2" if str(self.phase.currentData()) in ("1", "single") else "√3"
    sets = self.sets.value()
    return [(f"Voltage drop: {ph} × K × amps × length ÷ circular mils = {ph} × "
             f"{k} × {_n(self.amps.value())} A × {_n(self.length.value())} ft ÷ "
             f"{mep.CMIL[str(size)]:,}" + (f" × {sets} sets" if sets > 1 else "")
             + f" = {_n(r['volts'], 2)} V", "NEC Ch. 9 Table 8"),
            (f"Percent: {_n(r['volts'], 2)} ÷ {self.volts.currentData()} V = "
             f"{_n(r['pct'], 2)}% (3% branch, 5% in all recommended)",
             "NEC 210.19(A) Note"),
            (f"Ampacity: {size} {metal} at the {r['temp_c']}°C column = "
             f"{r['ampacity']} A", "NEC 310.16")]


def duct(self):
    r = self.result()
    shape = self.shape.currentData()
    per = ("π × diameter ÷ 12" if shape == "round"
           else "2 × (width + height) ÷ 12")
    return [(f"Perimeter: {per} = {_n(r['perimeter_ft'], 3)} ft", ""),
            (f"Sheet metal: {_n(r['perimeter_ft'], 3)} × "
             f"{_n(self.length.value())} ft + {_n(self.seams.value())}% seams "
             f"= {_n(r['sf'], 0)} SF", ""),
            (f"Gauge {r['gauge']} for the largest side, {_n(r['lb_sf'], 3)} "
             f"lb/SF: {_n(r['sf'], 0)} × {_n(r['lb_sf'], 3)} = "
             f"{_n(r['lb'], 0)} lb", "SMACNA"),
            (f"Joints: {_n(self.length.value())} ft ÷ "
             f"{_n(self.joint.value())}' = {r['joints']}", "")]


def plaster(self):
    r = self.result()
    from ..engine import tradecalc as tc
    c, sa = tc.parse_mix(self.mix.text())
    return [(f"Wet volume: {_n(r['area_sf'])} SF × {_n(self.val('thick'), 3)}\" "
             f"÷ 12 + {_n(self.waste.value())}% = {_n(r['wet_cf'], 1)} cu ft",
             ""),
            (f"Dry volume: × {tc.PLASTER_DRY_FACTOR} (dry mix fills voids) = "
             f"{_n(r['dry_cf'], 1)} cu ft", ""),
            (f"Cement: {_n(r['dry_cf'], 1)} × {_n(c)} ÷ {_n(c + sa)} parts = "
             f"{_n(r['dry_cf'] * c / (c + sa), 2)} cu ft = {r['cement_bags']} "
             f"bags, rounded up", ""),
            (f"Sand: {_n(r['dry_cf'], 1)} × {_n(sa)} ÷ {_n(c + sa)} ÷ 27 = "
             f"{_n(r['sand_cy'], 2)} CY ({_n(r['sand_tons'], 2)} tons)", "")]


def steel_weight(self):
    r = self.result()
    if self.kind.currentData() == "plate":
        return [(f"Plate: thickness × width ÷ 144 × 490 lb/cu ft = "
                 f"{_n(r['lb_ft'], 3)} lb/ft (40.8 lb per SF per inch)", ""),
                (f"{_n(r['lb_ft'], 3)} lb/ft × {_n(self.val('length'))} ft × "
                 f"{self.count.value()} = {_n(r['lb'], 1)} lb", "")]
    from ..engine import structcalc as sc
    bar = self.bar.currentData()
    return [(f"#{bar} bar: {sc.BARS[int(bar)][1]} lb/ft", "ASTM A615"),
            (f"{_n(self.val('length'))} ft × {self.count.value()} × "
             f"{sc.BARS[int(bar)][1]} = {_n(r['lb'], 1)} lb", "")]


def parking(self):
    r = self.result()
    a = self.val("area")
    steps = [(f"Sealcoat: {_n(a)} SF × {r['coats']} coats ÷ "
              f"{_n(self.cover.value())} SF/gal = {r['seal_gal']} gal, rounded "
              f"up ({r['seal_drums']} drums or {r['seal_pails']} pails)", "")]
    if r["lines"]:
        steps += [(f"Stall lines: {self.stalls.value()} stalls + "
                   f"{self.prows.value()} row end(s) = {r['lines']} lines", ""),
                  (f"Striping: {r['lines']} × {self.D(self.inches('sline'))} + "
                   f"extra = {_n(r['stripe_lf'], 0)} LF ÷ "
                   f"{_n(self.paint.value(), 0)} LF/gal = "
                   f"{_n(r['paint_exact'], 2)}, rounded up = {r['paint_gal']} gal",
                   "")]
    if r["filler_lb"]:
        steps.append((f"Crack filler: length × width × depth × 69 lb/cu ft = "
                      f"{_n(r['filler_lb'], 1)} lb = {r['filler_boxes']} × 30 lb "
                      "boxes", ""))
    return steps


def haul(self):
    r = self.result()
    return [(f"Loose volume: bank CY × the swell = {_n(float(r['loose_cy']), 0)} "
             "CY", ""),
            (f"Cycle: load + haul + dump + return = "
             f"{_n(float(r['cycle_min']), 1)} min", ""),
            (f"One truck: its CY ÷ cycle × 60 × efficiency = "
             f"{_n(float(r['truck_cyhr']), 1)} CY/hr", ""),
            (f"Trucks to keep the loader busy: {r['trucks_needed']}; "
             f"using {r['trucks']}", ""),
            (f"Hours: {_n(float(r['loose_cy']), 0)} ÷ ({r['trucks']} × "
             f"{_n(float(r['truck_cyhr']), 1)}) = {_n(float(r['hours']), 1)}",
             ""),
            (f"Cost: hours × rates = ${float(r['cost']):,.2f}, "
             f"${float(r['per_bank_cy']):,.2f} a bank CY", "")]


MAP.update({
    "RebarTab": rebar, "BeamTab": beam, "ColumnTab": column,
    "FootingTab": footing, "MetalStudTab": metal_studs, "SteelTab": steel,
    "ElectricalTab": electrical, "DuctTab": duct, "PlasterTab": plaster,
    "SteelWeightTab": steel_weight, "ParkingTab": parking, "HaulTab": haul,
})


def install():
    from . import calculators_ui as cu, geocalc_ui as gu, tradecalc_ui as tu
    for mod in (cu, tu, gu):
        for name, fn in MAP.items():
            cls = getattr(mod, name, None)
            if cls is not None and "work" not in cls.__dict__:
                cls.work = fn
