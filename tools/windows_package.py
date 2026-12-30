"""The QuantiCalc Windows app's package (Dec 29, Jon: "Build a separate app
for windows"; chief: MSIX for the Microsoft Store).

    python tools/windows_package.py assets OUT        tile and Store logos
    python tools/windows_package.py layout APP ARCH OUT [--name N] [--publisher P]
                                                      an MSIX folder for makeappx

APP is the built app (QuantiCalc.exe, its DLLs and www/). ARCH is x64 or
arm64. The package identity comes from Partner Center; until chief sends
it the defaults below are placeholders, fine for a test build but not for
the Store upload (MSIX_IDENTITY_NAME / MSIX_PUBLISHER repository variables
in CI). Every image is drawn from assets/icon-1024.png, the red Quanti tile.
"""
import os
import shutil
import sys
from xml.sax.saxutils import escape, quoteattr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

ICON = os.path.join(ROOT, "assets", "icon-1024.png")
NAME = "AllstateServicesLLC.QuantiCalc"          # placeholder until Partner Center
PUBLISHER = "CN=Allstate Services LLC"           # placeholder until Partner Center
# Must match the Partner Center account's publisher display name exactly or
# the Store rejects the package (Dec 30: 0.6.9 was rejected for "Allstate
# Services LLC"). Store manifest only: the app itself says Allstate Services
# LLC (About, copyright, website). tools/guardrails.py and the CI windows-store
# job both fail if this changes.
PUBLISHER_DISPLAY = "Jon Dougherty"
DISPLAY = "QuantiCalc"
DESCRIPTION = "Construction calculators: concrete, block, framing, stairs, ramps and more"
BG = "#1b1c1f"                                    # the app's own dark background
MIN_WINDOWS = "10.0.17763.0"                      # Windows 10 1809: WebView2's floor
TESTED_WINDOWS = "10.0.26100.0"

# (base name, [(qualifier, width, height, icon share of the height)])
SCALES = (100, 125, 150, 200, 400)
TILES = [
    ("Square44x44Logo", [(f"scale-{s}", round(44 * s / 100), round(44 * s / 100), 1.0) for s in SCALES]
     + [(f"targetsize-{t}", t, t, 1.0) for t in (16, 24, 32, 48, 256)]
     + [(f"targetsize-{t}_altform-unplated", t, t, 1.0) for t in (16, 24, 32, 48, 256)]
     + [(f"targetsize-{t}_altform-lightunplated", t, t, 1.0) for t in (16, 24, 32, 48, 256)]),
    ("Square150x150Logo", [(f"scale-{s}", round(150 * s / 100), round(150 * s / 100), 0.66) for s in SCALES]),
    ("Wide310x150Logo", [(f"scale-{s}", round(310 * s / 100), round(150 * s / 100), 0.66) for s in SCALES]),
    ("SmallTile", [(f"scale-{s}", round(71 * s / 100), round(71 * s / 100), 0.7) for s in SCALES]),
    ("LargeTile", [(f"scale-{s}", round(310 * s / 100), round(310 * s / 100), 0.6) for s in SCALES]),
    ("StoreLogo", [(f"scale-{s}", round(50 * s / 100), round(50 * s / 100), 1.0) for s in SCALES]),
    ("SplashScreen", [(f"scale-{s}", round(620 * s / 100), round(300 * s / 100), 0.6) for s in (100, 125, 150, 200)]),
]
# Partner Center's Store listing logos (square box art and the 2:3 poster)
STORE_LOGOS = [("Store-logo-300", 300, 300, 0.9, None), ("Store-logo-1080", 1080, 1080, 0.82, None),
               ("Store-logo-2160", 2160, 2160, 0.82, None), ("Store-poster-720x1080", 720, 1080, 0.5, BG)]


def _image(w, h, share, bg=None):
    from PIL import Image
    icon = Image.open(ICON).convert("RGBA")
    side = max(1, round(min(w, h) * share))
    icon = icon.resize((side, side), Image.LANCZOS)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0) if bg is None else
                       tuple(int(bg[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    canvas.alpha_composite(icon, ((w - side) // 2, (h - side) // 2))
    return canvas


def assets(out):
    """The MSIX's tile images, every scale (makepri picks per screen)."""
    os.makedirs(out, exist_ok=True)
    n = 0
    for base, sizes in TILES:
        for q, w, h, share in sizes:
            _image(w, h, share).save(os.path.join(out, f"{base}.{q}.png"))
            n += 1
    return n


def store_logos(out):
    os.makedirs(out, exist_ok=True)
    for name, w, h, share, bg in STORE_LOGOS:
        _image(w, h, share, bg).save(os.path.join(out, name + ".png"))


def version():
    """QuantiCalc's version, read from quanticalc/__init__.py (no import:
    CI on Windows runs this without the package installed)."""
    import re
    with open(os.path.join(ROOT, "quanticalc", "__init__.py"), encoding="utf-8") as f:
        m = re.search(r'__version__\s*=\s*"([^"]+)"', f.read())
    if not m:
        raise SystemExit("no __version__ in quanticalc/__init__.py")
    return m.group(1)


def msix_version(v):
    """0.6.5 -> 0.6.5.0: four parts, the last 0 (the Store keeps it)."""
    parts = [int(p) for p in v.split(".")[:3]]
    parts += [0] * (3 - len(parts))
    return ".".join(str(p) for p in parts) + ".0"


def manifest(version, arch, name=NAME, publisher=PUBLISHER):
    a = quoteattr
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name={a(name)} Publisher={a(publisher)} Version="{msix_version(version)}" ProcessorArchitecture="{arch}"/>
  <Properties>
    <DisplayName>{escape(DISPLAY)}</DisplayName>
    <PublisherDisplayName>{escape(PUBLISHER_DISPLAY)}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="{MIN_WINDOWS}" MaxVersionTested="{TESTED_WINDOWS}"/>
  </Dependencies>
  <Resources>
    <Resource Language="en-us"/>
  </Resources>
  <Applications>
    <Application Id="QuantiCalc" Executable="QuantiCalc.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{escape(DISPLAY)}" Description={a(DESCRIPTION)}
                          BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png"
                          Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png"
                         Square71x71Logo="Assets\\SmallTile.png"
                         Square310x310Logo="Assets\\LargeTile.png"
                         ShortName="{escape(DISPLAY)}"/>
        <uap:SplashScreen Image="Assets\\SplashScreen.png" BackgroundColor="{BG}"/>
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust"/>
  </Capabilities>
</Package>
"""


def layout(app, arch, out, name=NAME, publisher=PUBLISHER):
    """APP plus the tile images and the manifest, ready for makepri and
    makeappx."""
    __version__ = version()
    if arch not in ("x64", "arm64"):
        raise SystemExit("ARCH: x64 or arm64")
    if not os.path.isfile(os.path.join(app, "QuantiCalc.exe")):
        raise SystemExit(f"{app}: no QuantiCalc.exe")
    if not os.path.isfile(os.path.join(app, "www", "index.html")):
        raise SystemExit(f"{app}: no www/index.html")
    if os.path.isdir(out):
        shutil.rmtree(out)
    shutil.copytree(app, out, ignore=shutil.ignore_patterns("*.pdb", "*.xml"))
    assets(os.path.join(out, "Assets"))
    with open(os.path.join(out, "AppxManifest.xml"), "w", encoding="utf-8") as f:
        f.write(manifest(__version__, arch, name, publisher))
    return out


def main(argv):
    if len(argv) >= 2 and argv[0] == "assets":
        print(assets(argv[1]), "tile images")
        store_logos(os.path.join(argv[1], "store"))
        return
    if len(argv) >= 4 and argv[0] == "layout":
        rest = argv[4:]
        kw = {}
        for flag, key in (("--name", "name"), ("--publisher", "publisher")):
            if flag in rest:
                kw[key] = rest[rest.index(flag) + 1] or (NAME if key == "name" else PUBLISHER)
        print(layout(argv[1], argv[2], argv[3], **kw))
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
