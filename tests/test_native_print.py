"""Print / PDF in the iPhone, iPad and Android apps (Dec 30): their web
views ignore window.print(), so the button goes through the QCPrint plugin."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOBILE = ROOT / "apps" / "mobile"


def test_button_uses_the_native_plugin_in_the_apps():
    js = (ROOT / "apps" / "web" / "app.js").read_text()
    assert 'registerPlugin("QCPrint")' in js
    assert '$("print").addEventListener("click", printPage)' in js
    assert "window.print()" in js            # browsers and Windows


def test_ios_registers_the_print_plugin():
    swift = (MOBILE / "ios" / "App" / "App" / "CapacitorView.swift").read_text()
    assert "QuantiCalcViewController()" in swift
    assert "registerPluginInstance(QCPrintPlugin())" in swift
    assert 'jsName = "QCPrint"' in swift
    assert 'CAPPluginMethod(name: "print"' in swift
    assert "viewPrintFormatter()" in swift
    assert "present(from:" in swift          # iPad needs an anchor


def test_android_registers_the_print_plugin():
    java = MOBILE / "android" / "app" / "src" / "main" / "java" / "com" / "quantisheet" / "QuantiCalc"
    act = (java / "MainActivity.java").read_text()
    plug = (java / "PrintPlugin.java").read_text()
    assert act.index("registerPlugin(PrintPlugin.class)") < act.index("super.onCreate")
    assert '@CapacitorPlugin(name = "QCPrint")' in plug
    assert "createPrintDocumentAdapter" in plug
