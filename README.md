# QuantiCalc

QuantiSheet's construction calculators as an app of their own: Concrete, Brick & Block, Steel & Rebar, Plaster & Stucco, Tiles & Flooring, Paint, Drywall, Roofing, Earthwork & Haul, Aggregate / Asphalt, Framing & Lumber, Structural, MEP, Unit Converter and More. The home screen has a search box, and every calculator works in Imperial or Metric.

**One engine, two apps.** This package is the only copy of the calculators. [QuantiSheet](https://quantisheet.com) installs it and re-exports it under its old module names (`app/calculators.py` and the rest), so a new calculator, formula change or bug fix made here reaches QuantiSheet and QuantiCalc together.

| Platform | How it runs |
|---|---|
| Windows, Mac, Linux | `apps/desktop`: a PySide6 window around the shared Qt forms |
| Web (calc.quantisheet.com) | `apps/web`: the same Python in the browser through Pyodide, with the forms headless (`webqt`) |
| iPhone, iPad, Android | Capacitor apps that wrap the web build (next milestone) |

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
apps/web/      the web page (and the phone apps' contents)
tools/build_web.py   builds dist/web (fetches Pyodide 0.29.5, checks its sha256)
tests/
```

## Run it

```
pip install -e ".[qt,test]"
pytest
python apps/desktop/quanticalc_app.py      # the desktop app
python tools/build_web.py                  # dist/web; serve it with any static server
```

## How QuantiSheet uses it

QuantiSheet pins a release in `requirements.txt` (`quanticalc @ git+https://github.com/Jondou6/quanticalc@vX.Y.Z`). Its `app/calculators.py`, `app/calculators_ui.py` and the other moved modules each replace themselves in `sys.modules` with the quanticalc module of the same name, so `from . import calculators` still works everywhere and gives the same module object. `app/calc_host.py` installs QuantiSheet as the host, which brings back its theme, From takeoff, Import Roof Report and Add to Estimate. To ship a calculator change to both apps, merge it here, tag a release, and bump the pin in QuantiSheet.

## License

QuantiCalc is dual-licensed by Allstate Services LLC:

- **Open source:** Source code in this repository is licensed under **GNU AGPL-3.0-or-later** (see [`LICENSE`](LICENSE)).
- **Apple App Store / proprietary builds:** Official builds published by Allstate Services LLC on the Apple App Store are distributed under Allstate Services LLC's proprietary App Store license (Apple's Standard EULA), not the AGPL.

See [`LICENSING.md`](LICENSING.md) for full details, third-party notices, and contributor (CLA) requirements. © 2026 Allstate Services LLC.
