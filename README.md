# QuantiCalc

QuantiSheet's construction calculators as an app of their own: Concrete, Brick & Block, Steel & Rebar, Plaster & Stucco, Tiles & Flooring, Paint, Drywall, Roofing, Earthwork & Haul, Aggregate / Asphalt, Framing & Lumber, Structural, MEP, Unit Converter and More. The home screen has a search box, and every calculator works in Imperial or Metric.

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
            calcunits, calchome (the 15 cards + search), datecalc, dmoney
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
            (worked examples computed by the engine; no calculators on the site)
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

## How QuantiSheet uses it

QuantiSheet pins a release in `requirements.txt` (`quanticalc @ git+https://github.com/Jondou6/quanticalc@vX.Y.Z`). Its `app/calculators.py`, `app/calculators_ui.py` and the other moved modules each replace themselves in `sys.modules` with the quanticalc module of the same name, so `from . import calculators` still works everywhere and gives the same module object. `app/calc_host.py` installs QuantiSheet as the host, which brings back its theme, From takeoff, Import Roof Report and Add to Estimate. To ship a calculator change to both apps, merge it here, tag a release, and bump the pin in QuantiSheet.

## Signing

GitHub Actions signs a build only when the repository secrets for it are set. Without them, the build still comes out, unsigned.

| Build | Secrets | What CI does |
|---|---|---|
| Android | `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` | Signs the release APK (attached to the GitHub release) and the Play bundle `QuantiCalc-Android-Play.aab` (kept as a workflow artifact, for the Play Console) |
| Mac | `MACOS_CERT_P12_BASE64`, `MACOS_CERT_PASSWORD`, plus the App Store Connect key below | Signs with Developer ID under the hardened runtime, notarizes with `notarytool` and staples the ticket |
| iOS | `IOS_DIST_CERT_P12_BASE64`, `IOS_DIST_CERT_PASSWORD`, `IOS_PROFILE_BASE64` (profile "QuantiCalc App Store"), `APPLE_TEAM_ID` | Archives and exports an App Store `.ipa`; on a `v*` tag, uploads it to TestFlight |
| Apple, shared | `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8_BASE64` | Used for notarization and the TestFlight upload |
| Windows | none yet | Unsigned |

Version numbers: Android's `versionCode` and iOS's build number are the workflow run number, and the version name is `quanticalc.__version__`.

## License

QuantiCalc is dual-licensed by Allstate Services LLC:

- **Open source:** Source code in this repository is licensed under **GNU AGPL-3.0-or-later** (see [`LICENSE`](LICENSE)).
- **Apple App Store / proprietary builds:** Official builds published by Allstate Services LLC on the Apple App Store are distributed under Allstate Services LLC's proprietary App Store license (Apple's Standard EULA), not the AGPL.

See [`LICENSING.md`](LICENSING.md) for full details, third-party notices, and contributor (CLA) requirements. © 2026 Allstate Services LLC.
