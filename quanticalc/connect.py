"""QuantiCalc Connect (Dec 24): the calculators for other tools and AI
chats. The caller sends the inputs and gets back QuantiCalc's own answer,
the same numbers, wording and code checks as the app, because this drives
the app's own forms (headless, as the web page does). An AI using it never
does the math itself.

    list_calculators()                     every calculator, by card
    describe(name, units)                  its fields, current values, options
    run(name, inputs, units)               fill the fields, get the answer

Fields are named by their label as the app shows it ("Floor to floor",
"Code"); a choice takes the option's text (or enough of it to be unique)
or its number. Every answer carries the short disclaimer."""
import html as _html
import re
from html.parser import HTMLParser

_READY = {"done": False}


def _calc():
    from .ui import webqt
    if not _READY["done"]:
        webqt.install(force=True)
        _READY["done"] = True
    from .ui import webcalc
    if webcalc.dialog() is None:
        webcalc.open(units="imperial")
    return webcalc


def _names(st):
    return st["tabs"]


def _find(st, name):
    names = _names(st)
    want = _norm(name)
    for i, n in enumerate(names):
        if _norm(n) == want:
            return i
    hits = [i for i, n in enumerate(names) if want and want in _norm(n)]
    if len(hits) == 1:
        return hits[0]
    raise ValueError(f"No calculator named {name!r}. Calculators: "
                     + ", ".join(names))


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def _label(r):
    return re.sub(r"\s+", " ", str(r.get("label") or "")).strip()


def _fields(st):
    """The fields a caller can set, keyed by label (repeats get (2), (3))."""
    out, seen = {}, {}
    for r in st["rows"]:
        if r.get("kind") not in ("number", "text", "choice", "textarea"):
            continue
        if not r.get("enabled", True):
            continue
        lab = _label(r)
        if not lab:
            continue
        seen[lab] = seen.get(lab, 0) + 1
        key = lab if seen[lab] == 1 else f"{lab} ({seen[lab]})"
        out[key] = r
    return out


def _describe_field(r):
    d = {"type": {"textarea": "text"}.get(r["kind"], r["kind"])}
    if r["kind"] == "choice":
        opts = r.get("options") or []
        d["options"] = opts
        v = r.get("value")
        d["value"] = opts[v] if isinstance(v, int) and 0 <= v < len(opts) else v
    else:
        d["value"] = r.get("value")
    if r["kind"] == "number":
        unit = (r.get("suffix") or "").strip()
        if unit:
            d["unit"] = unit
        d["min"], d["max"] = r.get("min"), r.get("max")
    if r.get("tip"):
        d["help"] = r["tip"]
    return d


class _Text(HTMLParser):
    """The answer's HTML as plain lines (tables as tab-separated rows)."""

    def __init__(self):
        super().__init__()
        self.lines, self.cur = [], []

    def _flush(self):
        line = " ".join(" ".join(self.cur).split())
        if line:
            self.lines.append(line)
        self.cur = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "tr", "p", "div", "table", "h1", "h2", "h3", "li"):
            self._flush()
        elif tag == "td":
            self.cur.append(" ")

    def handle_endtag(self, tag):
        if tag in ("tr", "p", "div", "table", "small"):
            self._flush()

    def handle_data(self, data):
        self.cur.append(data)

    def text(self):
        self._flush()
        return "\n".join(self.lines)


def plain(html_text):
    p = _Text()
    p.feed(html_text or "")
    return _html.unescape(p.text())


def list_calculators():
    """Every calculator, grouped by the app's cards."""
    w = _calc()
    st = w.home() if hasattr(w, "home") else w.state()
    names = _names(st)
    from .engine import calchome
    out = []
    for key, _emoji, title, sub, tabs, _words in calchome.CARDS:
        calcs = [t for t in tabs if t.replace("&&", "&") in names]
        if calcs:
            out.append({"card": title, "about": sub,
                        "calculators": [t.replace("&&", "&") for t in calcs]})
    listed = {c for g in out for c in g["calculators"]}
    rest = [n for n in names if n not in listed]
    if rest:
        out.append({"card": "More", "about": "", "calculators": rest})
    return out


def _open(name, units):
    """A fresh calculator each call: fields left out take the app's
    defaults, never the last caller's values."""
    w = _calc()
    st = w.open(units=units or "imperial")
    return w, w.tab(_find(st, name))


def describe(name, units="imperial"):
    """A calculator's fields with their current values and options."""
    w, st = _open(name, units)
    return {"calculator": st["tabs"][st["tab"]], "units": st["units"],
            "fields": {k: _describe_field(r) for k, r in _fields(st).items()}}


def _choice_index(r, value):
    opts = r.get("options") or []
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, int) and 0 <= value < len(opts):
        return value
    want = _norm(value)
    for i, o in enumerate(opts):
        if _norm(o) == want:
            return i
    hits = [i for i, o in enumerate(opts) if want and want in _norm(o)]
    if len(hits) == 1:
        return hits[0]
    raise ValueError(f"{_label(r)!r} takes one of: " + "; ".join(opts))


def _match(fields, key):
    if key in fields:
        return key
    want = _norm(key)
    for k in fields:
        if _norm(k) == want:
            return k
    hits = [k for k in fields if want and (want in _norm(k)
                                           or _norm(k).startswith(want))]
    if len(hits) == 1:
        return hits[0]
    return None


def run(name, inputs=None, units="imperial", drawing=False):
    """Fill the named fields and return the answer. Choices go first,
    since a choice can show or hide other fields (Code, Shape, Layout)."""
    from .engine import disclaimer
    w, st = _open(name, units)
    inputs = dict(inputs or {})
    unknown = []
    for pass_ in ("choice", "value"):
        for key in list(inputs):
            fields = _fields(st)
            k = _match(fields, key)
            if k is None:
                if pass_ == "value":
                    unknown.append(key)
                continue
            r = fields[k]
            if (r["kind"] == "choice") != (pass_ == "choice"):
                continue
            v = inputs.pop(key)
            if r["kind"] == "choice":
                v = _choice_index(r, v)
            elif r["kind"] == "number":
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    raise ValueError(f"{k!r} takes a number.") from None
            else:
                v = str(v)
            st = w.set(r["id"], v)
    if unknown:
        raise ValueError("No field " + ", ".join(repr(u) for u in unknown)
                         + f" on {st['tabs'][st['tab']]}. Fields: "
                         + ", ".join(_fields(st)))
    out = {"calculator": st["tabs"][st["tab"]], "units": st["units"],
           "answer": st["text"], "details": plain(st["result"]),
           "inputs": {k: _describe_field(r)["value"]
                      for k, r in _fields(st).items()},
           "work": [f"{t} ({ref})" if ref else t
                    for t, ref in getattr(w.dialog()._tab(), "work_lines",
                                         lambda: [])()],
           "disclaimer": disclaimer.SHORT}
    if drawing and st.get("svg"):
        out["drawing_svg"] = st["svg"]
    return out
