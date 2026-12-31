"""Drawings for the Concrete calculator (Dec 31, Jon: "do something like this
with the concrete calculator too"): each shape drawn two or three ways - a
plan, a side or section and a 3D view - as separate SVGs that the apps show
one at a time under a switch and print together. Sizes come in inches;
labels are feet-inches. Every view carries QuantiCalc's mark."""
import math

from .stairs import _fi, _mark, _svg_open

INK = "currentColor"
LINE = "#888"
EDGE = "#6f6f6f"
FILL = "#9a9a9a"                       # concrete, in plan and section
FACES = ("#d4d4d4", "#a9a9a9", "#8b8b8b")   # 3D: top, front, side
C30, S30 = 0.866, 0.5
LONG = 10.0                            # longer than this many widths: shortened


class _Canvas:
    """One view: shapes in inches, text sized to the drawing."""

    def __init__(self, fs):
        self.fs, self.sw, self.out = fs, fs / 9, []
        self.xs, self.ys = [], []

    def _seen(self, *pts):
        for x, y in pts:
            self.xs.append(x)
            self.ys.append(y)

    def rect(self, x, y, w, h, fill=FILL, op=".35", stroke=EDGE, sw=1.6):
        self._seen((x, y), (x + w, y + h))
        self.out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" '
                        f'height="{h:.2f}" fill="{fill}" fill-opacity="{op}" '
                        f'stroke="{stroke}" stroke-width="{self.sw * sw:.2f}"/>')

    def line(self, x1, y1, x2, y2, color=LINE, sw=1.0, dash=False):
        self._seen((x1, y1), (x2, y2))
        d = (f' stroke-dasharray="{self.fs * .5:.2f},{self.fs * .3:.2f}"'
             if dash else "")
        self.out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" '
                        f'y2="{y2:.2f}" stroke="{color}" '
                        f'stroke-width="{self.sw * sw:.2f}"{d}/>')

    def poly(self, pts, fill, stroke="#ffffff", sw=0.6, op=None):
        self._seen(*pts)
        o = f' fill-opacity="{op}"' if op else ""
        self.out.append('<polygon points="' + " ".join(
            f"{x:.2f},{y:.2f}" for x, y in pts) + f'" fill="{fill}"{o} '
            f'stroke="{stroke}" stroke-width="{self.sw * sw:.2f}"/>')

    def path(self, d, fill, stroke=EDGE, sw=1.2, op=None, pts=()):
        self._seen(*pts)
        o = f' fill-opacity="{op}"' if op else ""
        self.out.append(f'<path d="{d}" fill="{fill}"{o} stroke="{stroke}" '
                        f'stroke-width="{self.sw * sw:.2f}"/>')

    def text(self, x, y, t, anchor="middle", size=1.0, bold=False, color=INK,
             seen=True):
        if seen:
            w = len(t) * 0.56 * self.fs * size
            x0 = x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)
            self._seen((x0, y - self.fs * size), (x0 + w, y + self.fs * 0.3))
        b = ' font-weight="700"' if bold else ""
        self.out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="'
                        f'{self.fs * size:.2f}" text-anchor="{anchor}" '
                        f'fill="{color}" font-family="system-ui,sans-serif"{b}>'
                        f'{t}</text>')

    def hdim(self, x1, x2, y, label, below=True):
        t = self.fs * .35
        self.line(x1, y, x2, y)
        for x in (x1, x2):
            self.line(x, y - t, x, y + t)
        self.text((x1 + x2) / 2, y + (self.fs * 1.35 if below else -self.fs * .5),
                  label, bold=True)

    def vdim(self, x, y1, y2, label, right=True):
        t = self.fs * .35
        self.line(x, y1, x, y2)
        for y in (y1, y2):
            self.line(x - t, y, x + t, y)
        self.text(x + (self.fs * .6 if right else -self.fs * .6),
                  (y1 + y2) / 2 + self.fs * .35, label,
                  "start" if right else "end", bold=True)

    def zigzag(self, x, y1, y2):
        """A break line across a shortened piece."""
        h = y2 - y1
        a = self.fs * .6
        pts = [(x, y1 - a), (x, y1 + h * .38), (x - a, y1 + h * .45),
               (x + a, y1 + h * .55), (x, y1 + h * .62), (x, y2 + a)]
        self.out.append('<polyline points="' + " ".join(
            f"{p:.2f},{q:.2f}" for p, q in pts) + f'" fill="none" stroke="{INK}" '
            f'stroke-width="{self.sw * 1.2:.2f}"/>')

    def svg(self, label, caption):
        x0, x1 = min(self.xs), max(self.xs)
        y1 = max(self.ys)
        self.text(x0, y1 + self.fs * 1.8, caption, "start", size=.85)
        self.out.append(_mark(max(self.xs), y1 + self.fs * 1.6 + self.fs * 1.5,
                              self.fs * .6))
        self.ys.append(y1 + self.fs * 3.6)
        x0, x1 = min(self.xs), max(self.xs)
        y0, y1 = min(self.ys), max(self.ys)
        m = self.fs * 1.2
        return (_svg_open(x0 - m, y0 - m, x1 - x0 + 2 * m, y1 - y0 + 2 * m, label)
                + "".join(self.out) + "</svg>")


def _iso(boxes, fs_div=26):
    """3D blocks (x, y, a, b, z0, z1) in plan inches (y toward you), seen
    from the front left; drawn far to near."""
    def P(x, y, z):
        return ((x + y) * C30, (y - x) * S30 - z)
    pts = [P(x + dx, y + dy, z) for x, y, a, b, z0, z1 in boxes
           for dx in (0, a) for dy in (0, b) for z in (z0, z1)]
    W = max(p[0] for p in pts) - min(p[0] for p in pts)
    H = max(p[1] for p in pts) - min(p[1] for p in pts)
    cv = _Canvas(max(W, H, 24) / fs_div)
    top, front, side = FACES
    for x, y, a, b, z0, z1 in sorted(boxes, key=lambda q: (q[1] + q[3] / 2)
                                     - (q[0] + q[2] / 2)):
        cv.poly([P(x, y, z1), P(x + a, y, z1), P(x + a, y + b, z1),
                 P(x, y + b, z1)], top)
        cv.poly([P(x, y, z0), P(x, y + b, z0), P(x, y + b, z1), P(x, y, z1)],
                front)
        cv.poly([P(x, y + b, z0), P(x + a, y + b, z0), P(x + a, y + b, z1),
                 P(x, y + b, z1)], side)
    return cv, P


def _short(length, width):
    """A long piece is drawn shortened (with a break) to LONG widths."""
    return min(length, max(width, 1.0) * LONG)


def _caption(name, qty, extra):
    q = f" × {qty}" if qty and qty > 1 else ""
    return f"{name}{q}" + (f" · {extra}" if extra else "")


def _plan_rect(L, W, name, qty, extra, fmt):
    Ld = _short(L, W)
    cv = _Canvas(max(Ld, W, 24) / 22)
    cv.rect(0, 0, Ld, W)
    if Ld < L:
        cv.zigzag(Ld / 2, 0, W)
    cv.hdim(0, Ld, W + cv.fs * 1.1, f"{fmt(L)}")
    cv.vdim(Ld + cv.fs * 1.1, 0, W, f"{fmt(W)}")
    return cv.svg("Plan view", _caption(f"Plan: {name}", qty, extra))


def _box3d(L, W, H, name, qty, extra, fmt, z0=0.0):
    Ld = _short(L, max(W, H))
    cv, P = _iso([(0, 0, Ld, W, z0, z0 + H)])
    note = f"{fmt(L)} × {fmt(W)} × {fmt(H)}"
    if Ld < L:
        note += " (shortened to fit)"
    return cv.svg("3D view", _caption(f"3D: {note}", qty, extra))


def diagram(shape, v, qty=1, extra="", fmt=None):
    """The drawings for one concrete shape. v is the calculator's own
    inputs (feet and inches, as on the form); extra is a short note for the
    caption, such as the yards to order."""
    fmt = fmt or _fi
    ft = 12.0
    if shape == "slab":
        L, W, T = v["length"] * ft, v["width"] * ft, v["thick_in"]
        if min(L, W, T) <= 0:
            return ""
        area = v["length"] * v["width"]
        plan = _plan_rect(L, W, f"slab, {area:,.0f} sq ft", qty, extra, fmt)
        # section: a slice across the width, the thickness to scale
        Wd = min(W, T * 14)
        cv = _Canvas(max(Wd, T * 4) / 20)
        cv.rect(0, 0, Wd, T)
        cv.line(-cv.fs * 2, T, Wd + cv.fs * 2, T, EDGE, 1.4)
        cv.text(Wd / 2, T + cv.fs * 1.6, "compacted base", size=.75, color=LINE)
        if Wd < W:
            cv.zigzag(Wd * .5, 0, T)
        cv.vdim(Wd + cv.fs * 1.1, 0, T, f"{fmt(T)} thick")
        sec = cv.svg("Section view", _caption("Section through the slab", qty,
                                              extra))
        Ld, Wd3 = _short(L, W), _short(W, L)
        cv, P = _iso([(0, 0, Ld, Wd3, 0, T)], fs_div=30)
        note = f"{fmt(L)} × {fmt(W)} × {fmt(T)}"
        if Ld < L or Wd3 < W:
            note += " (shortened to fit)"
        return plan + sec + cv.svg("3D view", _caption(f"3D: {note}", qty, extra))
    if shape == "footing":
        L, W, D = v["length"] * ft, v["width_in"], v["depth_in"]
        if min(L, W, D) <= 0:
            return ""
        plan = _plan_rect(L, W, "continuous footing", qty, extra, fmt)
        # section: width by depth in the ground, grade above
        cv = _Canvas(max(W, D * 2.2) / 14)
        g = -min(D * 0.5, 12.0)
        cv.line(-W * .6, g, W * 1.6, g, EDGE, 1.4, dash=True)
        cv.text(W * 1.6, g - cv.fs * .4, "grade", "end", size=.75, color=LINE)
        cv.rect(0, 0, W, D)
        cv.hdim(0, W, D + cv.fs * 1.1, f"{fmt(W)} wide")
        cv.vdim(W + cv.fs * 1.1, 0, D, f"{fmt(D)} deep")
        sec = cv.svg("Section view", _caption("Section through the footing",
                                              qty, extra))
        return plan + sec + _box3d(L, W, D, "footing", qty, extra, fmt)
    if shape == "wall":
        L, H, T = v["length"] * ft, v["height"] * ft, v["thick_in"]
        if min(L, H, T) <= 0:
            return ""
        Ld = _short(L, H)
        cv = _Canvas(max(Ld, H, 24) / 22)
        cv.rect(0, 0, Ld, H)
        cv.line(-cv.fs * 2, H, Ld + cv.fs * 2, H, EDGE, 1.4)
        if Ld < L:
            cv.zigzag(Ld / 2, 0, H)
        cv.hdim(0, Ld, H + cv.fs * 1.1, fmt(L))
        cv.vdim(Ld + cv.fs * 1.1, 0, H, fmt(H))
        side = cv.svg("Side view", _caption("Elevation of the wall", qty, extra))
        cv = _Canvas(max(T * 3, H) / 18)
        cv.rect(0, 0, T, H)
        cv.line(-T * 1.5, H, T * 2.5, H, EDGE, 1.4)
        cv.hdim(0, T, H + cv.fs * 1.1, f"{fmt(T)}")
        cv.vdim(T + cv.fs * 1.1, 0, H, fmt(H))
        sec = cv.svg("Section view", _caption("Section through the wall", qty,
                                              extra))
        Ld = _short(L, H)
        cv, P = _iso([(0, 0, Ld, T, 0, H)])
        note = f"{fmt(L)} long × {fmt(H)} high × {fmt(T)}"
        if Ld < L:
            note += " (shortened to fit)"
        return side + sec + cv.svg("3D view", _caption(f"3D: {note}", qty, extra))
    if shape == "column":
        d, H = v["dia_in"], v["height"] * ft
        if min(d, H) <= 0:
            return ""
        r = d / 2
        Hd = min(H, d * LONG)
        cv = _Canvas(max(d * 3, Hd) / 18)
        cv.rect(0, 0, d, Hd)
        cv.line(r, -cv.fs, r, Hd + cv.fs, LINE, .8, dash=True)
        cv.line(-d, Hd, d * 2, Hd, EDGE, 1.4)
        cv.hdim(0, d, Hd + cv.fs * 1.1, f"Ø {fmt(d)}")
        cv.vdim(d + cv.fs * 1.1, 0, Hd, fmt(H))
        side = cv.svg("Side view", _caption("Round column" + (" (shortened to fit)"
                                            if Hd < H else ""), qty, extra))
        cv = _Canvas(d * 2.4 / 14)
        cv.path(f"M{-r:.2f},0 A{r:.2f},{r:.2f} 0 1 0 {r:.2f},0 "
                f"A{r:.2f},{r:.2f} 0 1 0 {-r:.2f},0 Z", FILL, op=".35",
                pts=[(-r, -r), (r, r)])
        cv.line(-r, 0, r, 0, LINE, .8, dash=True)
        cv.hdim(-r, r, r + cv.fs * 1.1, f"Ø {fmt(d)}")
        plan = cv.svg("Plan view", _caption(f"Plan: {math.pi * r * r / 144:,.2f}"
                                            " sq ft round", qty, extra))
        # 3D: an upright cylinder; a circle seen from here is a flat ellipse
        rx, ry = r * C30 * math.sqrt(2), r * S30 * math.sqrt(2)
        cv = _Canvas(max(2 * rx, Hd + 2 * ry) / 18)
        top, front, side_c = FACES
        cv.path(f"M{-rx:.2f},{-Hd:.2f} L{-rx:.2f},0 A{rx:.2f},{ry:.2f} 0 0 0 "
                f"{rx:.2f},0 L{rx:.2f},{-Hd:.2f} Z", front, stroke="#ffffff",
                sw=.6, pts=[(-rx, -Hd), (rx, ry)])
        cv.path(f"M{rx * .35:.2f},{-Hd + ry * .94:.2f} L{rx * .35:.2f},"
                f"{ry * .94:.2f} A{rx:.2f},{ry:.2f} 0 0 0 {rx:.2f},0 "
                f"L{rx:.2f},{-Hd:.2f} Z", side_c, stroke="none", sw=0)
        cv.path(f"M{-rx:.2f},{-Hd:.2f} A{rx:.2f},{ry:.2f} 0 1 0 {rx:.2f},"
                f"{-Hd:.2f} A{rx:.2f},{ry:.2f} 0 1 0 {-rx:.2f},{-Hd:.2f} Z",
                top, stroke="#ffffff", sw=.6, pts=[(-rx, -Hd - ry)])
        note = f"Ø {fmt(d)} × {fmt(H)} high"
        if Hd < H:
            note += " (shortened to fit)"
        return side + plan + cv.svg("3D view", _caption(f"3D: {note}", qty, extra))
    if shape == "pier":
        s, H = v["side_in"], v["height"] * ft
        if min(s, H) <= 0:
            return ""
        Hd = min(H, s * LONG)
        cv = _Canvas(max(s * 3, Hd) / 18)
        cv.rect(0, 0, s, Hd)
        cv.line(-s, Hd, s * 2, Hd, EDGE, 1.4)
        cv.hdim(0, s, Hd + cv.fs * 1.1, fmt(s))
        cv.vdim(s + cv.fs * 1.1, 0, Hd, fmt(H))
        side = cv.svg("Side view", _caption("Square pier", qty, extra))
        cv = _Canvas(s * 2.4 / 14)
        cv.rect(0, 0, s, s)
        cv.hdim(0, s, s + cv.fs * 1.1, fmt(s))
        cv.vdim(s + cv.fs * 1.1, 0, s, fmt(s))
        plan = cv.svg("Plan view", _caption("Plan: square pier", qty, extra))
        cv, P = _iso([(0, 0, s, s, 0, Hd)])
        note = f"{fmt(s)} × {fmt(s)} × {fmt(H)} high"
        if Hd < H:
            note += " (shortened to fit)"
        return side + plan + cv.svg("3D view", _caption(f"3D: {note}", qty, extra))
    if shape == "steps":
        W, rise, run = v["width"] * ft, v["rise_in"], v["run_in"]
        n = int(v["count"])
        if min(W, rise, run) <= 0 or n < 1:
            return ""
        # side: the solid profile, step 1 at the front
        L, Ht = n * run, n * rise
        cv = _Canvas(max(L, Ht, 24) / 18)
        pts = [(0, Ht)]
        for k in range(n):
            pts += [(k * run, Ht - (k + 1) * rise), ((k + 1) * run, Ht - (k + 1) * rise)]
        pts += [(L, Ht)]
        cv.poly(pts, FILL, EDGE, 1.6, op=".35")
        cv.line(-cv.fs * 2, Ht, L + cv.fs * 2, Ht, EDGE, 1.4)
        cv.hdim(0, L, Ht + cv.fs * 1.1, f"{n} × {fmt(run)} = {fmt(L)}")
        cv.vdim(L + cv.fs * 1.1, 0, Ht, f"{n} × {fmt(rise)} = {fmt(Ht)}")
        side = cv.svg("Side view", _caption("Steps, side", qty, extra))
        # plan: treads numbered from the bottom, UP arrow
        cv = _Canvas(max(L, W, 24) / 20)
        cv.rect(0, 0, L, W, FILL, ".2")
        for k in range(1, n):
            cv.line(k * run, 0, k * run, W, LINE)
        nfs = min(1.0, run / cv.fs * .55)
        for k in range(n):
            cv.text(k * run + run / 2, W * .27 + cv.fs * nfs * .35, str(k + 1),
                    size=nfs, bold=True, seen=False)
        cv.line(0, W / 2, L - cv.fs * .9, W / 2, INK, 1.6)
        cv.poly([(L, W / 2), (L - cv.fs, W / 2 - cv.fs * .5),
                 (L - cv.fs, W / 2 + cv.fs * .5)], INK, INK, .1)
        cv.text(-cv.fs * .5, W / 2 + cv.fs * .35, "UP", "end", bold=True)
        cv.hdim(0, L, W + cv.fs * 1.1, fmt(L))
        cv.vdim(L + cv.fs * 1.1, 0, W, f"{fmt(W)} wide")
        plan = cv.svg("Plan view", _caption(f"Plan: {n} step{'s' if n > 1 else ''}",
                                            qty, extra))
        boxes = [(k * run, 0, run, W, 0, (k + 1) * rise) for k in range(n)]
        cv, P = _iso(boxes)
        note = f"{n} steps, {fmt(rise)} rise × {fmt(run)} run, {fmt(W)} wide"
        return side + plan + cv.svg("3D view", _caption(f"3D: {note}", qty, extra))
    return ""
