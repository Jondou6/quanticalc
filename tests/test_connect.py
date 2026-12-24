"""QuantiCalc Connect and its MCP server (Dec 24)."""
import io
import json
import subprocess
import sys
import textwrap

SCRIPT = textwrap.dedent(r'''
    import io, json
    from quanticalc import connect as c, mcp_server as m
    from quanticalc.engine import disclaimer

    cards = c.list_calculators()
    names = [n for g in cards for n in g["calculators"]]
    assert "Stairs" in names and "Retaining Wall" in names, names

    d = c.describe("Stairs")
    assert d["fields"]["Code"]["options"][1] == "Commercial (IBC)"

    r = c.run("Stairs", {"Code": "IBC", "Floor to floor": "12 ft"})
    assert r["answer"].startswith("Stairs - 21 risers"), r["answer"]
    assert "IBC 1011.5.2" in r["answer"] and r["disclaimer"] == disclaimer.SHORT
    assert r["work"][0].startswith("Risers: 12' floor to floor"), r["work"]
    assert "How it's worked out" in r["details"]

    r2 = c.run("Stairs")                                # fresh defaults
    assert "Residential (IRC)" in r2["answer"]

    r = c.run("concrete", {"Length": 40, "Width": 60, "Thickness": 6})
    assert "46.67 CY" in r["answer"], r["answer"]

    r = c.run("Retaining Wall", {"Wall": "poured", "Height above grade": "4 ft"},
              drawing=True)
    assert "Poured concrete" in r["answer"] and r["drawing_svg"].startswith("<svg")

    for bad in (("Nope", {}), ("Stairs", {"Colour": 1}), ("Stairs", {"Code": "XYZ"})):
        try:
            c.run(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)

    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "run_calculator", "arguments": {
                "calculator": "Ramp", "inputs": {"Total rise": "48"}}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
            "name": "run_calculator", "arguments": {"calculator": "Nope"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "nope"},
    ]
    out = io.StringIO()
    m.main(io.StringIO("\n".join(json.dumps(x) for x in msgs) + "\n"), out)
    rep = [json.loads(l) for l in out.getvalue().splitlines()]
    assert [x["id"] for x in rep] == [1, 2, 3, 4, 5]
    assert rep[0]["result"]["serverInfo"]["name"] == "quanticalc"
    assert {t["name"] for t in rep[1]["result"]["tools"]} == {
        "list_calculators", "describe_calculator", "run_calculator"}
    sc = rep[2]["result"]["structuredContent"]
    assert sc["answer"].startswith("Ramp (ADA) - 2 runs"), sc
    assert rep[3]["result"]["isError"]
    assert rep[4]["error"]["code"] == -32601
    print("ok")
''')


def test_connect_and_mcp_without_qt():
    # a clean process where PySide6 can't be imported: Connect needs no Qt
    code = ("import sys; sys.modules['PySide6'] = None\n" + SCRIPT)
    r = subprocess.run([sys.executable, "-c", code], capture_output=True,
                       text=True, timeout=120)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
