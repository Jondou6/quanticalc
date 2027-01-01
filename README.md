# QuantiCalc

QuantiSheet's construction calculators as an app of their own: a Calculator card (Basic, Scientific and a Feet-Inch keypad for tape-measure lengths), Concrete, Brick & Block, Steel & Rebar, Plaster & Stucco, Tiles & Flooring, Paint, Drywall, Roofing, Earthwork & Haul, Aggregate / Asphalt, Framing & Lumber, Structural, MEP, Stairs, Triangles & Rafters, Circles & Arcs, Fence & Deck, Pavers & Parking, Siding & Trim, Spacing & Balusters, Lumber & Cut List, Retaining Walls (segmental block, CMU or poured concrete), Ramps (ADA 405 / IBC 1012), Egress (IBC Chapter 10 occupant load, exits and widths), Unit Converter and Date & Time. The home screen has a search box with the recently used cards first, every calculator works in Imperial or Metric, and My List keeps answers to copy or share together.

**One engine, two apps.** This package is the only copy of the calculators. [QuantiSheet](https://quantisheet.com) installs it and re-exports it under its old module names (`app/calculators.py` and the rest), so a new calculator, formula change or bug fix made here reaches QuantiSheet and QuantiCalc together.

| Platform | How it runs |
|---|---|
| Windows, Mac, Linux | `apps/desktop`: a PySide6 window around the shared Qt forms |
| iPhone, iPad, Android | Capacitor apps around `apps/web`: the same Python run by Pyodide, with the forms headless (`webqt`) |
| calc.quantisheet.com | Worked examples only, with links to the software: no working calculator is on the web |

## Layout

```
quanticalc/
  engine/   the math: standard library only, no Qt, no app imports
            calculators, sitecalc, structcalc, tradecalc, mepcalc, haul,
            calcunits, calchome (the cards, search, recently used),
            datecalc, dmoney, keypad (Basic and Scientific), ftin
            (Feet-Inch), geocalc (stairs, triangles, rafters, circles),
            outdoor (fence, deck), paving (pavers, parking lots),
            exterior (siding and trim), stairs (IRC and IBC stair
            layout and drawing), layout (spacing, board feet, cut lists),
            disclaimer (the one wording shown everywhere),
            joblist (My List)
  ui/       the forms: card home and every calculator tab (Qt)
            host.py     what the host app plugs in (theme, takeoff,
                        roof reports, Add to Estimate); standalone defaults
            webqt.py    a headless stand-in for Qt, used on the web
            webcalc.py  the calls the web page makes
apps/desktop/  QuantiCalc for Windows, Mac and Linux
apps/web/      the phone apps' page, with the working calculators
apps/site/     calc.quantisheet.com's styles and service worker
tools/example_page.py  calc.quantisheet.com's page: an example of every calculator
tools/build_web.py   builds dist/web, the examples site; with --app, the phone
            apps' contents (fetches Pyodide 0.29.5, checks its sha256)
tools/site_calculators/  the calculator example pages on quantisheet.com/tools/
            (worked examples only, computed by the engine at build time)
tests/
```

## Run it

```
pip install -e ".[qt,test]"
pytest
python apps/desktop/quanticalc_app.py      # the desktop app
python tools/build_web.py                  # dist/web: calc.quantisheet.com, examples only
python tools/build_web.py --app dist/app   # the phone apps' page; serve it with any static server
```

## How it's worked out

As of 0.6.11, these calculators show their steps ("Show your work") under the answer. The steps use the same numbers as the result.

Concrete, Brick & Block, Roofing, Earthwork, Aggregate / Asphalt, Drywall, Paint, Tiles & Flooring, Framing & Lumber, Right Triangle, Rafter, Circles & Arcs, Fence, Deck, Pavers, Siding, Spacing, Lumber & Cut List, Stairs, Ramp (ADA), Egress, Retaining Wall, Rebar, Beam / Header, Column / Post, Footing Size, Metal Studs, Structural Steel, Electrical, Ductwork, Haul, Plaster & Stucco, Steel & Rebar Weight, Parking Lot.

The Calculator keypad and the Unit Converter do not.

## Drawings

As of 0.6.11, some calculators also draw what you're building, with a switch to change views. On wide screens the drawing sits to the left of the inputs; on phones it's at the top. Print / PDF includes every view, and each view carries a faint "Made with QuantiCalc" mark.

- Stairs: side, plan (numbered treads, UP arrow, landing sizes) and 3D, for straight, L and U stairs
- Concrete: slab, footing, wall, column, pier and steps, each in plan, side or section, and 3D
- Brick & Block: elevation with the running bond, section, a close-up plan of one course (CMU cells, with grouted ones filled) and 3D
- Ramp (ADA) and Retaining Walls: one drawing each

## How QuantiSheet uses it

QuantiSheet pins a release in `requirements.txt` (`quanticalc @ git+https://github.com/Jondou6/quanticalc@vX.Y.Z`). Its `app/calculators.py`, `app/calculators_ui.py` and the other moved modules each replace themselves in `sys.modules` with the quanticalc module of the same name, so `from . import calculators` still works everywhere and gives the same module object. `app/calc_host.py` installs QuantiSheet as the host, which brings back its theme, From takeoff, Import Roof Report and Add to Estimate. To ship a calculator change to both apps, merge it here, tag a release, and bump the pin in QuantiSheet.

## Signing

GitHub Actions signs a build only when the repository secrets for it are set. Without them, the build still comes out, unsigned.

| Build | Secrets | What CI does |
|---|---|---|
| Android | `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` | Signs the release APK and the Play bundle `QuantiCalc-Android-Play.aab` (for the Play Console). A `v*` tag puts both on the draft release |
| Mac | `MACOS_CERT_P12_BASE64`, `MACOS_CERT_PASSWORD`, plus the App Store Connect key below | Signs with Developer ID under the hardened runtime, notarizes with `notarytool` and staples the ticket |
| iOS | `IOS_DIST_CERT_P12_BASE64`, `IOS_DIST_CERT_PASSWORD`, `IOS_PROFILE_BASE64` (profile "QuantiCalc App Store"), `APPLE_TEAM_ID` | Archives and exports an App Store `.ipa`; on a `v*` tag, uploads it to TestFlight |
| Apple, shared | `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8_BASE64` | Used for notarization and the TestFlight upload |
| Windows | none yet | Unsigned |

Version numbers: Android's `versionCode` and iOS's build number are the workflow run number, and the version name is `quanticalc.__version__`.

## QuantiCalc for Windows (Microsoft Store)

`apps/windows` is a separate Windows app for tablets and PCs: the phone apps' touch screens (`apps/web`) in a small Microsoft Edge WebView2 shell on .NET Framework 4.8. Both come with Windows 10 and 11, so the app installs no runtime of its own. Every file is served from the app itself, so it works offline. Touch, mouse and keyboard all work, and screens 1100 px or wider put the inputs on the left and the answer on the right.

CI's `windows-store` job builds the shell, launches it (`QuantiCalc.exe --check`: Python loads and Concrete answers), and then packages it:
- `QuantiCalc-Windows-Store.msixbundle`: x64 and Arm64, unsigned, for Partner Center
- `QuantiCalc-Windows-Tablet.zip`: unzip and run `QuantiCalc.exe` to test on a PC

It install-tests the x64 package with a throwaway certificate and writes SHA-256 hashes. The package identity comes from the repository variables `MSIX_IDENTITY_NAME` and `MSIX_PUBLISHER` (from Partner Center). The Store listing (descriptions, age rating, logos, screenshots) is in `apps/windows/store`. `tools/windows_package.py` draws the tile images; `tools/store_screenshots.js` takes the screenshots.

## QuantiCalc on the Snap Store (Linux)

`snap/snapcraft.yaml` packages the Linux desktop app (PyInstaller on Ubuntu 22.04) as a strictly confined snap on core22 with the GNOME extension. It's offline: no network plug. CI's `snap` job builds it, installs it, runs `quanticalc --check` from the installed snap, and puts `QuantiCalc-Linux.snap` and its SHA-256 on the draft release. If a `SNAPCRAFT_STORE_CREDENTIALS` secret is set, a tag also pushes it to the `edge` channel. The snap name `quanticalc` must be registered on snapcraft.io first.

## Releasing the apps

People get the apps after they sign up, from Calculators in QuantiOps, which reads them from private storage. This repository is public, so the built apps are never published here.

1. Push a `v*` tag. CI builds the apps, puts them on a **draft** GitHub release and deletes its own copies. Leave the draft unpublished: only people who can push to this repository can see it.
2. Copy the files to the private storage and change the version in QuantiOps (workorder-desk README, the QuantiCalc downloads section).

## License

QuantiCalc is dual-licensed by Allstate Services LLC:

- **Open source:** Source code in this repository is licensed under **GNU AGPL-3.0-or-later** (see [`LICENSE`](LICENSE)).
- **Apple App Store / proprietary builds:** Official builds published by Allstate Services LLC on the Apple App Store are distributed under Allstate Services LLC's proprietary App Store license (Apple's Standard EULA), not the AGPL.

See [`LICENSING.md`](LICENSING.md) for full details, third-party notices, and contributor (CLA) requirements. © 2026 Allstate Services LLC.

## QuantiCalc Connect (MCP)

Other tools and AI chats can run QuantiCalc's own calculators instead of doing the math themselves. `quanticalc-mcp` (or `python -m quanticalc.mcp_server`) is an MCP server over stdio that needs no Qt and nothing else installed. Its tools are `list_calculators`, `describe_calculator` (fields, values and options) and `run_calculator` (fill the fields by label and get the answer, details, code checks and disclaimer). In Claude Desktop:

```json
{"mcpServers": {"quanticalc": {"command": "quanticalc-mcp"}}}
```

From Python: `from quanticalc import connect; connect.run("Stairs", {"Code": "IBC", "Floor to floor": "12 ft"})`.
