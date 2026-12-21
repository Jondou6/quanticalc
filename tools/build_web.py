"""Build QuantiCalc for the web (calc.quantisheet.com) and the phone apps.

    python tools/build_web.py [OUT_DIR]        (default dist/web)

OUT_DIR gets the page (apps/web), the quanticalc package as
py/quanticalc.zip, and Pyodide's core files in pyodide/. Pyodide comes
from its GitHub release, checked against the sha256 below, and is kept in
.cache/ so the next build doesn't fetch it again. Only the standard
library is needed: the calculators import nothing else."""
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


def build(out):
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
    os.makedirs(os.path.join(out, "py"))
    package_zip(os.path.join(out, "py", "quanticalc.zip"))
    pyo = os.path.join(out, "pyodide")
    os.makedirs(pyo)
    with tarfile.open(pyodide_core(), "r:bz2") as t:
        for name in CORE_FILES:
            m = t.getmember("pyodide/" + name)
            with t.extractfile(m) as f, open(os.path.join(pyo, name), "wb") as g:
                shutil.copyfileobj(f, g)
    # Cloudflare Pages: the wasm and the cache rules
    with open(os.path.join(out, "_headers"), "w", encoding="utf-8") as f:
        f.write("/pyodide/*\n  Cache-Control: public, max-age=31536000, immutable\n"
                "/*.wasm\n  Content-Type: application/wasm\n"
                "/sw.js\n  Cache-Control: no-cache\n"
                "/index.html\n  Cache-Control: no-cache\n")
    total = sum(os.path.getsize(os.path.join(d, f))
                for d, _, fs in os.walk(out) for f in fs)
    print(f"QuantiCalc {__version__} web build: {out} ({total / 1e6:.1f} MB)")


PYODIDE_CDN = f"https://cdn.jsdelivr.net/npm/pyodide@{PYODIDE_VERSION}/"


def embed(out):
    """The calculators for another site to host on its own page (QuantiOps'
    /tools/calculators/): app.js, app.css and py/quanticalc.zip, plus
    EMBED.txt with the version and the Pyodide address to put on the page's
    <html data-pyodide="...">. No index.html, icons, service worker or
    Pyodide files: the host page supplies its own header and footer, and
    Pyodide comes from its CDN."""
    os.makedirs(os.path.join(out, "py"), exist_ok=True)
    web = os.path.join(ROOT, "apps", "web")
    for name in ("app.js", "app.css"):
        shutil.copyfile(os.path.join(web, name), os.path.join(out, name))
    package_zip(os.path.join(out, "py", "quanticalc.zip"))
    with open(os.path.join(out, "EMBED.txt"), "w", encoding="utf-8") as f:
        f.write(f"quanticalc {__version__}\npyodide {PYODIDE_CDN}\n"
                "Made by tools/build_web.py --embed in Jondou6/quanticalc. "
                "Don't edit these files here: rebuild them.\n")
    print(f"QuantiCalc {__version__} embed: {out} (Pyodide from {PYODIDE_CDN})")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--embed"]:
        if len(args) < 2:
            raise SystemExit("usage: build_web.py --embed OUT_DIR")
        embed(os.path.abspath(args[1]))
    else:
        build(os.path.abspath(args[0] if args else
                              os.path.join(ROOT, "dist", "web")))
