"""The page on calc.quantisheet.com: every calculator with a worked example,
and where to get the software. It has no working calculator on it (Jon,
Dec 21: "no free version unless they have the software", "examples only").

The answers are the engine's own, worked out here at build time from the
sizes each calculator opens with, so they match the apps."""
import html
import re

from quanticalc import __version__
from quanticalc.engine.disclaimer import FULL as DISCLAIMER_FULL, SHORT as DISCLAIMER_SHORT
from quanticalc.ui import webcalc

SOFTWARE = "https://quantisheet.com/#platforms"
SIGN_UP = "https://quantiops.com/app/?signup#calculators"
TITLE = "QuantiCalc: construction calculator examples"
URL = "https://calc.quantisheet.com/"
# no QuantiCalc share image yet: QuantiSheet's (chief, Dec 28 SEO notes)
SHARE_IMAGE = "https://quantisheet.com/og-preview.png"
SHARE_DESC = ("Worked examples from QuantiSheet's construction calculators: concrete, brick and block, rebar, roofing, "
              "drywall, paint, earthwork, framing and more.")
DESC = ("Worked examples from QuantiSheet's construction calculators: concrete, brick and block, rebar, roofing, "
        "drywall, paint, earthwork, framing and more. Sign up to run your own numbers.")


def e(s):
    return html.escape(str(s), quote=True)


def example(typed, answer):
    rows = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in typed)
    return (f'<div class="ex"><div class="typed"><h3>Example</h3><dl>{rows}</dl></div>'
            f'<div class="result"><h3>Answer</h3>{answer}</div></div>')


def typed_rows(rows):
    """What the form is filled in with: the boxes in use, as label and value."""
    out = []
    for r in rows:
        v = r.get("value")
        if r["kind"] not in ("choice", "number", "text", "textarea") or not r.get("label") or not r.get("enabled", True):
            continue
        if r["label"] == "Point load at":
            continue                    # the example has no point load
        if r["kind"] == "choice":
            v = r["options"][v]
        elif r["kind"] == "number":
            if not v:
                continue                # a size left out
            unit = re.sub(r"^ %", "%", (r.get("suffix") or "").split(" (0 =")[0])
            v = f"{v:,.4f}".rstrip("0").rstrip(".") + unit
        v = str(v).strip().replace("\n", "; ")
        if v:
            out.append((r["label"].rstrip(": "), v))
    return out


def card_example(card, tabs):
    if card["key"] == "calc":
        webcalc.keypad_open()
        for k in "1250×1.0825=":
            p = webcalc.keypad_press(k)
        out = example([("Type", "1250 × 1.0825")], f'<div class="big">{e(p["value"])}</div>')
        webcalc.ftin_open()
        f = webcalc.ftin_set("12' 6-3/8\" + 4' 9-1/2\"")
        out += '<h3 class="name">Feet-Inch</h3>' + example(
            [("Type", "12' 6-3/8\" + 4' 9-1/2\"")],
            f'<div class="big">{e(f["value"])}</div><p>{e(" · ".join(f["lines"][:2]))}</p>')
        return out
    if card["key"] == "more":
        # fixed dates: the page is the same whatever day it is built
        m = webcalc.more_open()
        for i, day in enumerate(("2027-03-01", "2027-04-15")):
            m = webcalc.more_set([r for r in m["rows"] if r["kind"] == "date"][i]["id"], day)
        return example([("Start date", "March 1, 2027"), ("End date", "April 15, 2027")], m["result"])
    out = []
    for i in card["tabs"]:
        t = webcalc.tab(i)
        name = f'<h3 class="name">{e(tabs[i])}</h3>' if len(card["tabs"]) > 1 else ""
        out.append(name + example(typed_rows(t["rows"]), t["result"]))
    return "".join(out)


def get_block():
    return ('<div class="get"><b>Use it with your own numbers.</b>'
            "<p>The calculators are in QuantiSheet and in QuantiOps. Sign up for QuantiOps to use them in your browser.</p>"
            f'<div class="btns"><a class="btn" href="{SIGN_UP}">Sign up</a>'
            f'<a href="{SOFTWARE}">Get QuantiSheet</a></div></div>')


def page():
    st = webcalc.open(units="imperial")
    tiles, parts = "", ""
    for c in st["cards"]:
        title, sub = c["title"], c["subtitle"]
        if c["key"] == "more":          # the page shows this card's date calculator
            title, sub = "Date & Time", "Days between dates, workdays, hours"
        tiles += (f'\n    <a class="card" href="#{c["key"]}"><span class="ic" aria-hidden="true">{c["svg"]}</span>'
                  f"<span><b>{e(title)}</b><small>{e(sub)}</small></span></a>")
        parts += (f'\n  <section class="one" id="{c["key"]}"><a class="all" href="#home">&#8249; All calculators</a>'
                  f"<h2>{e(title)}</h2>{card_example(c, st['tabs'])}{get_block()}</section>")
    import json
    LD = json.dumps({
        "@context": "https://schema.org", "@type": "SoftwareApplication", "name": "QuantiCalc", "url": URL,
        "applicationCategory": "BusinessApplication", "operatingSystem": "Web, Windows, Android, iOS",
        "description": ("Construction calculator examples: concrete, brick and block, rebar, roofing, drywall, "
                        "paint, earthwork, framing and more."),
        "publisher": {"@type": "Organization", "name": "QuantiSheet", "url": "https://quantisheet.com/"}},
        ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(TITLE)}</title>
<meta name="description" content="{e(DESC)}">
<link rel="canonical" href="{URL}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="QuantiCalc">
<meta property="og:title" content="{e(TITLE)}">
<meta property="og:description" content="{e(SHARE_DESC)}">
<meta property="og:url" content="{URL}">
<meta property="og:image" content="{SHARE_IMAGE}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(TITLE)}">
<meta name="twitter:description" content="{e(SHARE_DESC)}">
<meta name="twitter:image" content="{SHARE_IMAGE}">
<script type="application/ld+json">
{LD}
</script>
<meta name="theme-color" content="#1b1c1f">
<link rel="icon" href="/icon-192.png">
<link rel="apple-touch-icon" href="/icon-192.png">
<link rel="stylesheet" href="/app.css?v={__version__}-site">
<link rel="stylesheet" href="/site.css?v={__version__}-site">
</head>
<body>
<header class="bar"><span class="brand"><img src="/icon-192.png" alt="" width="26" height="26"> QuantiCalc</span></header>
<main>
  <section id="home">
    <h1>Construction calculators</h1>
    <p class="sub">Click a calculator to see an example.</p>
    <div class="cards">{tiles}
    </div>
    {get_block()}
  </section>{parts}
  <p class="aid">Examples only. {e(DISCLAIMER_SHORT)}</p>
  <details class="aid"><summary>Disclaimer</summary>{"".join(f"<p>{e(x)}</p>" for x in DISCLAIMER_FULL)}</details>
</main>
<footer class="foot">
  QuantiCalc {__version__} · the calculators from <a href="https://quantisheet.com">QuantiSheet</a> ·
  <a href="https://github.com/Jondou6/quanticalc">source (AGPL-3.0)</a> · © 2026 Allstate Services LLC
</footer>
<script>
(function () {{
  // one example at a time; without JavaScript they are all listed
  var home = document.getElementById("home"), all = document.querySelectorAll(".one");
  function show(ev) {{
    var one = location.hash.length > 1 && document.getElementById(location.hash.slice(1));
    if (!one || !one.classList.contains("one")) one = null;
    home.hidden = !!one;
    all.forEach(function (x) {{ x.hidden = x !== one; }});
    if (one || ev) scrollTo(0, 0);
  }}
  addEventListener("hashchange", show);
  show();
  // clears the working copy an earlier visit left in this browser (sw.js)
  if ("serviceWorker" in navigator) navigator.serviceWorker.getRegistration().then(function (r) {{ if (r) r.update(); }}).catch(function () {{}});
}})();
</script>
</body>
</html>
"""
