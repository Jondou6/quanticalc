"""QuantiCalc for Windows (Dec 29): the MSIX layout, manifest and images.
The shell itself is built and launched by CI on Windows (windows-store)."""
import os
import xml.dom.minidom

import pytest

from tools import windows_package as wp  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_msix_version():
    assert wp.msix_version("0.6.5") == "0.6.5.0"
    assert wp.msix_version("1.2") == "1.2.0.0"


def test_manifest():
    m = wp.manifest("0.6.5", "arm64", "123Allstate.QuantiCalc", "CN=ABC-123")
    doc = xml.dom.minidom.parseString(m)
    ident = doc.getElementsByTagName("Identity")[0]
    assert ident.getAttribute("Name") == "123Allstate.QuantiCalc"
    assert ident.getAttribute("Publisher") == "CN=ABC-123"
    assert ident.getAttribute("Version") == "0.6.5.0"
    assert ident.getAttribute("ProcessorArchitecture") == "arm64"
    app = doc.getElementsByTagName("Application")[0]
    assert app.getAttribute("Executable") == "QuantiCalc.exe"
    assert app.getAttribute("EntryPoint") == "Windows.FullTrustApplication"
    assert "runFullTrust" in m
    # the Partner Center account's publisher display name, exactly
    assert doc.getElementsByTagName("PublisherDisplayName")[0].firstChild.data == "Jon Dougherty"
    assert wp.msix_version("0.6.10") == "0.6.10.0"
    # no blue anywhere: the splash is the app's own dark background
    assert 'BackgroundColor="#1b1c1f"' in m


def test_layout_and_images(tmp_path):
    from PIL import Image
    app = tmp_path / "app"
    (app / "www").mkdir(parents=True)
    (app / "www" / "index.html").write_text("<!DOCTYPE html>")
    (app / "QuantiCalc.exe").write_bytes(b"MZ")
    (app / "QuantiCalc.pdb").write_bytes(b"x")
    out = wp.layout(str(app), "x64", str(tmp_path / "lay"))
    names = set(os.listdir(os.path.join(out, "Assets")))
    for want in ("Square44x44Logo.scale-200.png", "Square44x44Logo.targetsize-48_altform-unplated.png",
                 "Square150x150Logo.scale-100.png", "Wide310x150Logo.scale-200.png",
                 "StoreLogo.scale-100.png", "SplashScreen.scale-200.png", "LargeTile.scale-400.png"):
        assert want in names, want
    assert not os.path.exists(os.path.join(out, "QuantiCalc.pdb"))
    with Image.open(os.path.join(out, "Assets", "Wide310x150Logo.scale-200.png")) as im:
        assert im.size == (620, 300) and im.mode == "RGBA"
        r, g, b, a = im.getpixel((225, 150))       # the red tile, left of the calculator
        assert a == 255 and r > 150 and b < 100
    with pytest.raises(SystemExit):
        wp.layout(str(app), "x86", str(tmp_path / "bad"))


def test_store_listing_is_ready():
    store = os.path.join(ROOT, "apps", "windows", "store")
    for f in ("Store-logo-300.png", "Store-logo-1080.png", "Store-logo-2160.png",
              "Store-poster-720x1080.png", "listing.md"):
        assert os.path.isfile(os.path.join(store, f)), f
    shots = sorted(os.listdir(os.path.join(store, "screenshots")))
    assert 3 <= len(shots) <= 10                  # the Store takes up to 10
    from PIL import Image
    for s in shots:
        with Image.open(os.path.join(store, "screenshots", s)) as im:
            assert im.size in ((1920, 1080), (1080, 1920)), s
    text = open(os.path.join(store, "listing.md"), encoding="utf-8").read()
    from quanticalc.engine import disclaimer
    assert disclaimer.SHORT in text                 # legal review: in the Store description
    assert "QuickBooks" not in text


def test_web_app_knows_the_windows_shell():
    js = open(os.path.join(ROOT, "apps", "web", "app.js"), encoding="utf-8").read()
    assert "window.chrome.webview" in js and "qcReady" in js
    cs = open(os.path.join(ROOT, "apps", "windows", "MainForm.cs"), encoding="utf-8").read()
    assert "qcReady" in cs and "https://quanticalc.example/" in cs
    assert "AreDevToolsEnabled = checkLog != null" in cs


def test_amazon_fire_listing_is_ready():
    from PIL import Image
    from quanticalc.engine import disclaimer
    d = os.path.join(ROOT, "apps", "mobile", "store", "amazon")
    for f, size in (("icon-512.png", (512, 512)), ("icon-114.png", (114, 114)),
                    ("promo-1024x500.png", (1024, 500))):
        with Image.open(os.path.join(d, f)) as im:
            assert im.size == size, f
    shots = sorted(os.listdir(os.path.join(d, "screenshots")))
    assert 3 <= len(shots) <= 10
    for s in shots:
        with Image.open(os.path.join(d, "screenshots", s)) as im:
            assert im.size in ((1920, 1200), (1200, 1920)), s
    text = open(os.path.join(d, "listing.md"), encoding="utf-8").read()
    assert disclaimer.SHORT in text and "Fire tablets" in text


def test_snap():
    """The Snap Store package (Dec 29): snap/snapcraft.yaml."""
    import yaml
    from PIL import Image
    y = yaml.safe_load(open(os.path.join(ROOT, "snap", "snapcraft.yaml"), encoding="utf-8"))
    assert y["name"] == "quanticalc" and y["confinement"] == "strict" and y["base"] == "core22"
    assert len(y["summary"]) <= 78 and "use at your own risk" in y["description"]
    assert y["license"] == "AGPL-3.0-or-later"
    app = y["apps"]["quanticalc"]
    assert app["command"] == "QuantiCalc/QuantiCalc" and "gnome" in app["extensions"]
    assert {"x11", "wayland", "opengl"} <= set(app["plugs"])
    assert "network" not in app["plugs"]                      # offline
    with Image.open(os.path.join(ROOT, "snap", "gui", "quanticalc.png")) as im:
        assert im.size == (512, 512)
    desk = open(os.path.join(ROOT, "snap", "gui", "quanticalc.desktop"), encoding="utf-8").read()
    assert "Icon=${SNAP}/meta/gui/quanticalc.png" in desk and "Exec=quanticalc" in desk


def test_ios_store_screenshots():
    """The App Store's iPhone 6.9" and iPad 13" sizes (Dec 30)."""
    from PIL import Image
    d = os.path.join(ROOT, "apps", "mobile", "store", "ios", "screenshots")
    sizes = {f: Image.open(os.path.join(d, f)).size for f in os.listdir(d)}
    assert sizes["iphone-6.9-construction.png"] == (1320, 2868)
    assert sizes["ipad-13-construction.png"] == (2064, 2752)
