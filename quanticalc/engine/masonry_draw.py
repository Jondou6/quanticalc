"""Drawings for the Brick & CMU calculator (Dec 31, Jon: "then do brick and
CMU"): the wall in elevation with its running bond, a section, a plan of
one course (CMU cells, the grouted ones filled) and a 3D view, each its own
SVG for the apps' view switch. Sizes in inches; labels feet-inches. Every
view carries QuantiCalc's mark."""
from .concrete_draw import _Canvas, _iso, C30, S30   # noqa: F401
from .stairs import _fi

MORTAR = "#ddd6ca"
GROUT = "#474747"
COLORS = {"brick": {"unit": "#b0533c", "faces": ("#c9705a", "#a5462f", "#84361f")},
          "cmu": {"unit": "#a9a9a6", "faces": ("#d2d2cf", "#acaca8", "#8c8c88")}}
FACE_SHELL = 1.25            # CMU face shell, in
WEB = 1.0                    # CMU web, in
MAX_JOINTS = 3000            # past this many units the bond isn't drawn


def _courses(H, ch):
    return max(1, int(H / ch + 1e-6))


def _bond(cv, x0, y_top, L, H, ul, ch, offset_half=True, sw=0.7):
    """Course lines and head joints of a running bond over L × H, as two
    paths (so a big wall stays small)."""
    n = _courses(H, ch)
    units = n * (L / ul + 1)
    beds, heads = [], []
    for k in range(1, n + 1):
        y = y_top + H - k * ch
        if y > y_top + 1e-6:
            beds.append(f"M{x0:.2f},{y:.2f}H{x0 + L:.2f}")
    if units <= MAX_JOINTS:
        for k in range(n):
            yb = y_top + H - k * ch
            yt = max(y_top, yb - ch)
            x = x0 + ((ul / 2) if (offset_half and k % 2) else ul)
            while x < x0 + L - 1e-6:
                heads.append(f"M{x:.2f},{yb:.2f}V{yt:.2f}")
                x += ul
    for d in (beds, heads):
        if d:
            cv.out.append(f'<path d="{"".join(d)}" fill="none" stroke="{MORTAR}" '
                          f'stroke-width="{cv.sw * sw:.2f}"/>')
    return n, units <= MAX_JOINTS


def diagram(unit, dims, L_ft, H_ft, wythes=1, joint=0.375, grout="none",
            openings_sf=0.0, extra="", fmt=None):
    """unit: the calculator's unit name; dims (length, height, depth) of
    the unit in inches; the wall's length and height in feet."""
    fmt = fmt or _fi
    if not (L_ft and H_ft) or L_ft <= 0 or H_ft <= 0:
        return ""
    ul_, uh, ud = dims
    j = joint
    ul, ch = ul_ + j, uh + j                      # unit and course pitch
    kind = "cmu" if "CMU" in unit else "brick"
    col = COLORS[kind]
    L, H = L_ft * 12.0, H_ft * 12.0
    T = wythes * ud + (wythes - 1) * j
    tail = f" · {extra}" if extra else ""
    less = f", less {openings_sf:,.0f} sq ft of openings" if openings_sf else ""

    # elevation: the whole wall, the bond drawn when it isn't too many units
    cv = _Canvas(max(L, H, 36) / 24)
    cv.rect(0, 0, L, H, col["unit"], "1", col["unit"], 1.2)
    n, drawn = _bond(cv, 0, 0, L, H, ul, ch, sw=max(0.35, min(1.0, ch / cv.fs * .35)))
    cv.line(-cv.fs * 2, H, L + cv.fs * 2, H, "#6f6f6f", 1.4)
    cv.hdim(0, L, H + cv.fs * 1.1, fmt(L))
    cv.vdim(L + cv.fs * 1.1, 0, H, fmt(H))
    note = f"{n} courses at {fmt(ch)}" + ("" if drawn else " (bond not drawn: too many units)")
    elev = cv.svg("Elevation view", f"Elevation: {unit}, {note}{less}{tail}")

    # section: the bottom courses through the wall
    show = min(n, 12 if kind == "brick" else 8)
    hs = show * ch
    cv = _Canvas(max(T * 3.2, hs) / 16)
    grouted = grout and grout != "none"
    for k in range(show):
        yb = hs - k * ch
        for w in range(wythes):
            x = w * (ud + j)
            if kind == "cmu":
                # cut through a cell: two face shells, the cell grouted or open
                cv.rect(x, yb - uh, FACE_SHELL, uh, col["unit"], "1", "#6f6f6f", .8)
                cv.rect(x + ud - FACE_SHELL, yb - uh, FACE_SHELL, uh, col["unit"],
                        "1", "#6f6f6f", .8)
                if grouted:
                    cv.rect(x + FACE_SHELL, yb - ch, ud - 2 * FACE_SHELL, ch,
                            GROUT, ".85", "none", 0)
            else:
                cv.rect(x, yb - uh, ud, uh, col["unit"], "1", "#6f6f6f", .8)
    cv.line(-T * .8, hs, T * 1.8, hs, "#6f6f6f", 1.4)
    cv.hdim(0, T, hs + cv.fs * 1.1, fmt(T))
    cv.vdim(T + cv.fs * 1.1, 0, hs, f"{show} courses, {fmt(hs)}")
    g = (" (cells grouted)" if grout == "solid" else
         f" (cut through a grouted cell)" if grouted else "")
    sec = cv.svg("Section view", f"Section: {wythes} wythe{'s' if wythes > 1 else ''}"
                 f", {fmt(T)} thick{g if kind == 'cmu' else ''}{tail}")

    # plan of one course: units, joints; CMU cells, the grouted ones filled
    # a close-up of a few units, so the cells and joints read
    Ls = min(L, ul * (3 if kind == "cmu" else 4) - j)
    cv = _Canvas(max(Ls, T * 4, 36) / 22)
    pitch = 8.0
    every = {"none": 0, "solid": 1}.get(grout, int(grout) // 8 if str(grout).isdigit()
                                         else 0)
    for w in range(wythes):
        y = w * (ud + j)
        x = 0.0
        while x < Ls - 1e-6:
            a = min(ul_, Ls - x)
            cv.rect(x, y, a, ud, col["unit"], "1", "#6f6f6f", .7)
            if kind == "cmu" and a > ul_ * .6:
                cw = (ul_ - 3 * WEB) / 2
                for c in range(2):
                    cx = x + WEB + c * (cw + WEB)
                    idx = int(round((cx + cw / 2) / pitch - 0.5))
                    fill = GROUT if every and idx % every == 0 else "#ffffff"
                    op = ".9" if fill == GROUT else ".55"
                    cv.rect(cx, y + FACE_SHELL, cw, ud - 2 * FACE_SHELL, fill,
                            op, "#6f6f6f", .5)
            x += ul
    cv.hdim(0, Ls, T + cv.fs * 1.1, fmt(Ls))
    cv.vdim(Ls + cv.fs * 1.1, 0, T, fmt(T))
    if kind == "cmu":
        gtxt = {"none": "no grout", "solid": "every cell grouted"}.get(
            grout, f'grouted cells at {grout}" o.c.')
    else:
        gtxt = f"{wythes} wythe{'s' if wythes > 1 else ''}"
    plan = cv.svg("Plan view", f"Plan of one course, close-up: {gtxt}" +
                  (f" (wall {fmt(L)} long)" if Ls < L else "") + tail)

    # 3D: the wall with its courses
    Ld = min(L, max(H, 24.0) * 2)
    cv, P = _iso([(0, 0, Ld, T, 0, H)])
    # recolor the faces for the material
    top, front, side = col["faces"]
    for i, (old, new) in enumerate(zip(("#d4d4d4", "#a9a9a9", "#8b8b8b"),
                                       (top, front, side))):
        cv.out = [o.replace(f'fill="{old}"', f'fill="{new}"') for o in cv.out]
    beds, heads = [], []
    for k in range(1, n):
        z = k * ch
        for a, b in ((P(0, T, z), P(Ld, T, z)), (P(0, 0, z), P(0, T, z))):
            beds.append(f"M{a[0]:.2f},{a[1]:.2f}L{b[0]:.2f},{b[1]:.2f}")
    if n * (Ld / ul + 1) <= MAX_JOINTS:
        for k in range(n):
            x = (ul / 2) if k % 2 else ul
            while x < Ld - 1e-6:
                a, b = P(x, T, k * ch), P(x, T, min(H, (k + 1) * ch))
                heads.append(f"M{a[0]:.2f},{a[1]:.2f}L{b[0]:.2f},{b[1]:.2f}")
                x += ul
    for d in (beds, heads):
        if d:
            cv.out.append(f'<path d="{"".join(d)}" fill="none" stroke="{MORTAR}" '
                          f'stroke-width="{cv.sw * .5:.2f}"/>')
    note = f"{fmt(L)} × {fmt(H)}, {fmt(T)} thick"
    if Ld < L:
        note += " (shortened to fit)"
    iso = cv.svg("3D view", f"3D: {unit} wall, {note}{tail}")
    return elev + sec + plan + iso
