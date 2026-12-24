"""The phone apps' page shows the card home before Python loads (Dec 23)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_home_is_ready_made():
    spec = importlib.util.spec_from_file_location("bw", ROOT / "tools" / "build_web.py")
    bw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bw)
    text = bw.home_json()
    assert "</" not in text
    home = json.loads(text)
    keys = [c["key"] for c in home["cards"]]
    assert len(keys) == 24 and keys[0] == "calc" and "stairs" in keys
    assert "Stairs" in home["tabs"] and all("svg" in c for c in home["cards"])
    page = (ROOT / "apps" / "web" / "index.html").read_text(encoding="utf-8")
    assert '<script id="qchome" type="application/json">__HOME__</script>' in page
