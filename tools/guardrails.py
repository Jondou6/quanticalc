"""Standing rules, checked on every PR (Dec 24, Jon via chief-of-staff:
"put standing rules in CI, not just prose").

    python3 -I tools/guardrails.py          # all checks; non-zero on a failure

1. names    no real pilot or customer company name anywhere in the repo.
            The names to block come from the BLOCKED_NAMES secret
            (comma-separated), so the list itself is never committed.
2. secrets  no API key, token, private key or password committed.
3. public   the public example pages (calc.quantisheet.com and the
            quantisheet.com/tools builder) have no working calculator:
            no form controls, no Python, no engine.
4. brand    the version is the same everywhere it is written, and every
            icon the app lists exists.

Each check is quick and uses only the standard library."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".py", ".js", ".mjs", ".ts", ".json", ".md", ".html", ".css", ".yml",
        ".yaml", ".toml", ".txt", ".svg", ".webmanifest", ".xml", ".cfg",
        ".ini", ".sh", ".gradle", ".plist", ".pbxproj", ".kt", ".swift"}
SECRETS = [
    ("AWS access key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("GitHub token", r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b"),
    ("GitHub fine-grained token", r"\bgithub_pat_[A-Za-z0-9_]{40,}\b"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    ("Google API key", r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ("Stripe live key", r"\b(?:sk|rk)_live_[0-9A-Za-z]{16,}\b"),
    ("OpenAI/Anthropic-style key", r"\bsk-(?:ant-)?[A-Za-z0-9_\-]{32,}\b"),
    ("private key", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"),
    ("Supabase service key", r"\beyJhbGciOi[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{20,}"),
    ("password in code", r"""(?i)\b(?:password|passwd|pwd)\s*[:=]\s*["'][^"'\s$]{6,}["']"""),
]
# this file and its own test spell the patterns out
SELF = {"tools/guardrails.py", "tests/test_guardrails.py"}


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                         text=True, check=True).stdout.split()
    return [p for p in out if Path(p).suffix.lower() in TEXT
            and (ROOT / p).is_file()]


def read(p):
    try:
        return (ROOT / p).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


def check_names(files, names):
    names = [n.strip() for n in names if n.strip()]
    hits = []
    for p in files:
        if p in SELF:
            continue
        low = read(p).lower()
        for n in names:
            if re.search(r"(?<![a-z0-9])" + re.escape(n.lower()) + r"(?![a-z0-9])", low):
                hits.append(f"{p}: a blocked company name (#{names.index(n) + 1})")
    return hits


def check_secrets(files):
    hits = []
    for p in files:
        if p in SELF:
            continue
        text = read(p)
        for what, pat in SECRETS:
            for m in re.finditer(pat, text):
                line = text.count("\n", 0, m.start()) + 1
                hits.append(f"{p}:{line}: looks like a {what}")
    return hits


# the example picker is radio buttons styled as tabs (no script): allowed.
# anything you could type a size into, or the engine itself, is not
FORM = re.compile(r"<input\b(?![^>]*type=[\"']?radio)|<(select|textarea|form)\b|"
                  r"pyodide|quanticalc\.zip|loadPyodide|webcalc", re.I)


def check_public():
    """Build both public example sites and look for a working calculator."""
    hits = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_web.py"),
                            str(tmp / "site")], cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            return [f"calc.quantisheet.com build failed: {r.stderr.strip()[-300:]}"]
        # the quantisheet.com/tools builder, against a minimal copy of the site
        site = tmp / "qs"
        (site / "js").mkdir(parents=True)
        sys.path.insert(0, str(ROOT / "tools" / "site_calculators"))
        sys.path.insert(0, str(ROOT))
        import build as qs                                   # noqa: E402
        (site / "free-pdf-redaction-and-ocr.html").write_text(
            '<html><head><meta name="theme-color" content="#fff">\n'
            '<link rel="stylesheet" href="css/site.css">\n</head>\n<body>\n'
            '<a class="brand" href="index.html">QuantiSheet</a>\n'
            '<main id="content" class="page">x</main>\n<footer class="site-foot">\n'
            '  <div class="wrap">\n    <nav class="foot-links" aria-label="Footer">\n'
            '      <a href="privacy.html">Privacy</a>\n    </nav>\n  </div>\n</footer>\n'
            '</body>\n</html>\n', encoding="utf-8")
        (site / "js" / "all-cta.js").write_text("(function () {\n" + qs.CTA_JS_WAS + "})();\n",
                                                encoding="utf-8")
        (site / "sitemap.xml").write_text("<urlset>\n</urlset>\n", encoding="utf-8")
        qs.main(str(site), str(tmp / "tools"))
        for page in list((tmp / "site").rglob("*.html")) + list((tmp / "tools").rglob("*.html")):
            m = FORM.search(page.read_text(encoding="utf-8"))
            if m:
                hits.append(f"public page {page.relative_to(tmp)} has a working "
                            f"calculator ({m.group(0)!r})")
    return hits


def check_brand():
    hits = []
    versions = {}
    m = re.search(r'^version = "([^"]+)"', read("pyproject.toml"), re.M)
    versions["pyproject.toml"] = m and m.group(1)
    m = re.search(r'__version__ = "([^"]+)"', read("quanticalc/__init__.py"))
    versions["quanticalc/__init__.py"] = m and m.group(1)
    try:
        versions["apps/mobile/package.json"] = json.loads(
            read("apps/mobile/package.json")).get("version")
    except ValueError:
        versions["apps/mobile/package.json"] = None
    if len(set(versions.values())) != 1:
        hits.append("versions differ: " + ", ".join(f"{k} {v}" for k, v in versions.items()))
    try:
        man = json.loads(read("apps/web/manifest.webmanifest"))
    except ValueError:
        return hits + ["apps/web/manifest.webmanifest is not JSON"]
    if man.get("name") != "QuantiCalc":
        hits.append(f"manifest name is {man.get('name')!r}, not 'QuantiCalc'")
    for icon in man.get("icons", []):
        if not (ROOT / "apps" / "web" / icon["src"]).is_file():
            hits.append(f"manifest icon missing: {icon['src']}")
    for p in ("assets/icon.svg", "assets/icon-1024.png", "assets/icon.ico"):
        if not (ROOT / p).is_file():
            hits.append(f"icon missing: {p}")
    if re.search(r"QuantiCalc \d+\.\d+\.\d+", read("apps/web/index.html")):
        hits.append("apps/web/index.html writes a version by hand; use __VERSION__")
    return hits + check_colors()


# Dec 29, Jon: the outside brand is QuantiSheet red - "red is fine on the
# outside for icons", "the branding is for the outside. icons website etc" -
# and the app inside keeps its green. So this checks only what people see
# outside the app: icons and logos, Windows tiles and the installer, store
# art and listings, the snap's desktop entry and the websites. The in-app
# screens (apps/web, quanticalc/ui, the drawings) are not checked.
COLOR_DIRS = ("assets", "apps/site", "tools/site_calculators", "snap",
              "apps/windows/store", "apps/mobile/store",
              "apps/mobile/android/app/src/main/res/drawable",
              "apps/mobile/android/app/src/main/res/mipmap-anydpi-v26",
              "apps/mobile/ios/App/App/Assets.xcassets",
              "tools/windows_package.py", "apps/web/manifest.webmanifest",
              "tools/example_page.py")
COLOR_EXT = (".py", ".css", ".js", ".html", ".xml", ".svg", ".cs", ".json",
             ".desktop", ".yaml", ".webmanifest", ".md")
HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
# the same colours written as rgb()/rgba() or hsl()/hsla() (Dec 29: a teal
# focus glow, rgba(61,187,169,.25), slipped past the hex check)
RGB = re.compile(r"rgba?\(\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*[, ]\s*(\d{1,3})", re.I)
HSL = re.compile(r"hsla?\(\s*(-?\d+(?:\.\d+)?)(?:deg)?\s*[, ]\s*(\d+(?:\.\d+)?)%\s*[, ]\s*(\d+(?:\.\d+)?)%", re.I)


def _off_hls(hue_deg, light, sat):
    return sat > 0.25 and 0.12 < light < 0.92 and 75 <= hue_deg % 360 <= 260


def off_brand(hex_digits):
    """A colour in the green-to-blue range, saturated enough to read as a
    colour (greys and near-white or near-black pass)."""
    h = hex_digits if len(hex_digits) == 6 else "".join(c * 2 for c in hex_digits)
    return off_brand_rgb(*(int(h[i:i + 2], 16) for i in (0, 2, 4)))


def off_brand_rgb(r, g, b):
    import colorsys
    hue, light, sat = colorsys.rgb_to_hls(min(r, 255) / 255, min(g, 255) / 255, min(b, 255) / 255)
    return _off_hls(hue * 360, light, sat)


def off_brand_hsl(h, s, l):
    return _off_hls(float(h), float(l) / 100, float(s) / 100)


def check_colors():
    hits = []
    for d in COLOR_DIRS:
        base = ROOT / d
        if not base.exists():
            continue
        for p in ([base] if base.is_file() else base.rglob("*")):
            rel = p.relative_to(ROOT).as_posix()
            if (not p.is_file() or not rel.endswith(COLOR_EXT) or "node_modules" in rel
                    or "/www/" in rel or rel.startswith("tools/guardrails")):
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for n, line in enumerate(text.splitlines(), 1):
                for m in HEX.finditer(line):
                    if off_brand(m.group(1)):
                        hits.append(f"{rel}:{n}: #{m.group(1)} is blue, teal or green "
                                    "(the outside brand is QuantiSheet red)")
                for m in RGB.finditer(line):
                    if off_brand_rgb(*(int(x) for x in m.groups())):
                        hits.append(f"{rel}:{n}: {m.group(0)}…) is blue, teal or green "
                                    "(the outside brand is QuantiSheet red)")
                for m in HSL.finditer(line):
                    if off_brand_hsl(*m.groups()):
                        hits.append(f"{rel}:{n}: {m.group(0)}…) is blue, teal or green "
                                    "(the outside brand is QuantiSheet red)")
    return hits


STORE_PUBLISHER = "Jon Dougherty"     # the Partner Center account's display name


def check_store_publisher():
    """The Microsoft Store rejects an MSIX whose PublisherDisplayName isn't
    the Partner Center account's (Dec 30, 0.6.9). Store manifest only."""
    import xml.dom.minidom
    sys.path.insert(0, str(ROOT / "tools"))
    import windows_package as wp
    doc = xml.dom.minidom.parseString(wp.manifest("1.0.0", "x64"))
    got = doc.getElementsByTagName("PublisherDisplayName")[0].firstChild.data
    if got != STORE_PUBLISHER:
        return [f"tools/windows_package.py: PublisherDisplayName is {got!r}, "
                f"Partner Center needs {STORE_PUBLISHER!r}"]
    return []


def main(argv=None):
    files = tracked()
    names = os.environ.get("BLOCKED_NAMES", "")
    results = {}
    if names.strip():
        results["names"] = check_names(files, names.split(","))
    else:
        print("names: skipped (the BLOCKED_NAMES secret is not set)")
    results["secrets"] = check_secrets(files)
    results["public"] = check_public()
    results["brand"] = check_brand()
    results["store publisher"] = check_store_publisher()
    bad = 0
    for k, hits in results.items():
        print(f"{k}: {'ok' if not hits else 'FAILED'}")
        for h in hits:
            print(f"  {h}")
        bad += len(hits)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
