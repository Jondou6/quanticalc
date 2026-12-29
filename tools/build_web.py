"""Build calc.quantisheet.com, or the pages inside the phone apps.

    python tools/build_web.py [OUT_DIR]        (default dist/web)
    python tools/build_web.py --app OUT_DIR

Without --app, OUT_DIR gets the public site: worked examples and where to
get the software, with no calculator, engine or Pyodide in it
(tools/example_page.py and apps/site). Cloudflare Pages runs this one.

With --app, OUT_DIR gets the working calculators for the iPhone, iPad and
Android apps: the page (apps/web), the quanticalc package as
py/quanticalc.zip, and Pyodide's core files in pyodide/. Pyodide comes
from its GitHub release, checked against the sha256 below, and is kept in
.cache/ so the next build doesn't fetch it again. Don't put this build on
the web. Only the standard library is needed: the calculators import
nothing else."""
import hashlib
import os
import shutil
import sys
import tarfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from quanticalc import __version__  # noqa: E402

PYODIDE_VERSION = "0.29.5"            # Python 3.13; QuantiSheet's web build uses the same
PYODIDE_CORE = f"pyodide-core-{PYODIDE_VERSION}.tar.bz2"
PYODIDE_SHA = "ab08aafc11a3c9a0fe73825eb2cec78bda9464348dd17414e7ec0132ef3451e8"
PYODIDE_URL = ("https://github.com/pyodide/pyodide/releases/download/"
               f"{PYODIDE_VERSION}/{PYODIDE_CORE}")
CORE_FILES = ("pyodide.js", "pyodide.mjs", "pyodide.asm.js",
              "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")
STAMPED = ("index.html", "sw.js")     # __VERSION__ replaced


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def pyodide_core():
    cache = os.path.join(ROOT, ".cache")
    os.makedirs(cache, exist_ok=True)
    p = os.path.join(cache, PYODIDE_CORE)
    if not os.path.isfile(p) or sha256(p) != PYODIDE_SHA:
        print("fetching", PYODIDE_URL)
        urllib.request.urlretrieve(PYODIDE_URL, p)
    got = sha256(p)
    if got != PYODIDE_SHA:
        os.remove(p)
        raise SystemExit(f"{PYODIDE_CORE}: sha256 {got} is not the expected "
                         f"{PYODIDE_SHA} - not built")
    return p


def package_zip(dest):
    """quanticalc/ as a zip the page unpacks into Pyodide (the source: it
    is AGPL and public)."""
    src = os.path.join(ROOT, "quanticalc")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for d, dirs, files in os.walk(src):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            for f in sorted(files):
                if f.endswith(".py"):
                    full = os.path.join(d, f)
                    z.write(full, os.path.relpath(full, ROOT))


def build_site(out):
    """The public page: examples only."""
    if os.path.commonpath([out, os.path.join(ROOT, "apps", "mobile")]) == os.path.join(ROOT, "apps", "mobile"):
        raise SystemExit("The phone apps need the working calculators: add --app")
    # the headless stand-in, as in the phone apps, even where real Qt is installed
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from example_page import page
    if os.path.isdir(out):
        shutil.rmtree(out)
    shutil.copytree(os.path.join(ROOT, "apps", "site"), out)
    for name in ("app.css", "icon-192.png"):
        shutil.copyfile(os.path.join(ROOT, "apps", "web", name), os.path.join(out, name))
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page())
    with open(os.path.join(out, "_headers"), "w", encoding="utf-8") as f:
        f.write("/sw.js\n  Cache-Control: no-cache\n/index.html\n  Cache-Control: no-cache\n"
                "/robots.txt\n  Content-Type: text/plain; charset=utf-8\n"
                "/sitemap.xml\n  Content-Type: application/xml; charset=utf-8\n")
    print(f"QuantiCalc {__version__} examples site: {out}")


HOME_PY = """
import json, sys
sys.path.insert(0, sys.argv[1])
from quanticalc.ui import webqt
webqt.install(force=True)
from quanticalc.ui import webcalc
st = webcalc.open(units="imperial")
print(json.dumps({"cards": st["cards"], "tabs": st["tabs"]}))
"""


def home_json():
    """The card home's cards and tab names as JSON, for the page to draw
    before Python has loaded (made in a fresh Python with the headless Qt
    stand-in, as the phones run it)."""
    import subprocess
    r = subprocess.run([sys.executable, "-c", HOME_PY, ROOT], check=True,
                       capture_output=True, text=True)
    # inside <script type="application/json">: keep "</" out of it
    return r.stdout.strip().replace("</", "<\\/")


def build_app(out):
    if os.path.isdir(out):
        shutil.rmtree(out)
    web = os.path.join(ROOT, "apps", "web")
    shutil.copytree(web, out)
    for name in STAMPED:
        p = os.path.join(out, name)
        with open(p, encoding="utf-8") as f:
            text = f.read()
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace("__VERSION__", __version__))
    # the card home, worked out now so the page shows it at once while
    # Python loads (Dec 23: "faster start-up")
    p = os.path.join(out, "index.html")
    with open(p, encoding="utf-8") as f:
        text = f.read()
    with open(p, "w", encoding="utf-8") as f:
        f.write(text.replace("__HOME__", home_json()))
    os.makedirs(os.path.join(out, "py"))
    package_zip(os.path.join(out, "py", "quanticalc.zip"))
    pyo = os.path.join(out, "pyodide")
    os.makedirs(pyo)
    with tarfile.open(pyodide_core(), "r:bz2") as t:
        for name in CORE_FILES:
            m = t.getmember("pyodide/" + name)
            with t.extractfile(m) as f, open(os.path.join(pyo, name), "wb") as g:
                shutil.copyfileobj(f, g)
    total = sum(os.path.getsize(os.path.join(d, f))
                for d, _, fs in os.walk(out) for f in fs)
    print(f"QuantiCalc {__version__} app build: {out} ({total / 1e6:.1f} MB)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--app"]
    app = "--app" in sys.argv
    if len(args) > 1 or (app and not args) or any(a.startswith("-") for a in args):
        raise SystemExit(__doc__)
    (build_app if app else build_site)(os.path.abspath(args[0] if args else os.path.join(ROOT, "dist", "web")))
