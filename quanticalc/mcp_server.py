"""QuantiCalc Connect as an MCP server (Dec 24): Claude and other AI chats
run QuantiCalc's own calculators instead of doing the math themselves.

    quanticalc-mcp            (or: python -m quanticalc.mcp_server)

It speaks MCP over stdio (JSON-RPC 2.0, one message per line) with the
standard library only, so it needs no Qt and nothing else installed. In
Claude Desktop's settings:

    {"mcpServers": {"quanticalc": {"command": "quanticalc-mcp"}}}"""
import json
import sys

from . import __version__, connect
from .engine import disclaimer

PROTOCOL = "2025-06-18"

INSTRUCTIONS = (
    "QuantiCalc's construction calculators (concrete, block, framing, "
    "roofing, stairs to IRC/IBC, ADA ramps, egress and more). Do not work "
    "the numbers out yourself: call run_calculator and report its answer, "
    "including any code check marked FAILS, and pass on the disclaimer. "
    "Call describe_calculator first to see a calculator's fields; lengths "
    "can be typed as feet-inches (8' 10 1/2\"). " + disclaimer.SHORT)

TOOLS = [
    {"name": "list_calculators",
     "title": "List QuantiCalc calculators",
     "description": "Every QuantiCalc calculator, grouped by card.",
     "inputSchema": {"type": "object", "properties": {}},
     "annotations": {"readOnlyHint": True}},
    {"name": "describe_calculator",
     "title": "Describe a calculator",
     "description": "A calculator's fields: type, current value, unit and "
                    "the options of each choice.",
     "inputSchema": {"type": "object", "required": ["calculator"],
                     "properties": {
                         "calculator": {"type": "string",
                                        "description": "Its name, e.g. Stairs"},
                         "units": {"type": "string",
                                   "enum": ["imperial", "metric"]}}},
     "annotations": {"readOnlyHint": True}},
    {"name": "run_calculator",
     "title": "Run a calculator",
     "description": "Fill a calculator's fields and get its answer, details "
                    "and code checks. Fields left out take the app's defaults. "
                    "Field names are the labels describe_calculator gives; "
                    "a choice takes its option text.",
     "inputSchema": {"type": "object", "required": ["calculator"],
                     "properties": {
                         "calculator": {"type": "string"},
                         "inputs": {"type": "object",
                                    "description": "Field label to value",
                                    "additionalProperties": True},
                         "units": {"type": "string",
                                   "enum": ["imperial", "metric"]},
                         "drawing": {"type": "boolean",
                                     "description": "Also return the SVG "
                                     "drawing where there is one"}}},
     "annotations": {"readOnlyHint": True}},
]


def call(name, args):
    if name == "list_calculators":
        return connect.list_calculators()
    if name == "describe_calculator":
        return connect.describe(args["calculator"],
                                args.get("units") or "imperial")
    if name == "run_calculator":
        return connect.run(args["calculator"], args.get("inputs") or {},
                           args.get("units") or "imperial",
                           bool(args.get("drawing")))
    raise KeyError(name)


def handle(msg):
    """One JSON-RPC message in, the reply out (None for notifications)."""
    mid, method = msg.get("id"), msg.get("method")
    params = msg.get("params") or {}

    def ok(result):
        return {"jsonrpc": "2.0", "id": mid, "result": result}

    if mid is None:                     # notifications/initialized etc.
        return None
    if method == "initialize":
        return ok({"protocolVersion": params.get("protocolVersion", PROTOCOL)
                   if params.get("protocolVersion") in (PROTOCOL, "2025-03-26",
                                                         "2024-11-05")
                   else PROTOCOL,
                   "capabilities": {"tools": {"listChanged": False}},
                   "serverInfo": {"name": "quanticalc", "title": "QuantiCalc",
                                  "version": __version__},
                   "instructions": INSTRUCTIONS})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        try:
            data = call(name, params.get("arguments") or {})
        except KeyError as e:
            if name not in {t["name"] for t in TOOLS}:
                return {"jsonrpc": "2.0", "id": mid,
                        "error": {"code": -32602, "message": f"Unknown tool {name}"}}
            return ok({"content": [{"type": "text",
                                    "text": f"Missing argument {e}"}],
                       "isError": True})
        except (ValueError, ZeroDivisionError) as e:
            return ok({"content": [{"type": "text", "text": str(e)}],
                       "isError": True})
        text = json.dumps(data, ensure_ascii=False, indent=1)
        res = {"content": [{"type": "text", "text": text}]}
        if isinstance(data, dict):
            res["structuredContent"] = data
        return ok(res)
    return {"jsonrpc": "2.0", "id": mid,
            "error": {"code": -32601, "message": f"Unknown method {method}"}}


def main(stdin=None, stdout=None):
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None,
                     "error": {"code": -32700, "message": "Parse error"}}
        else:
            try:
                reply = handle(msg)
            except Exception as e:                       # noqa: BLE001
                reply = {"jsonrpc": "2.0", "id": msg.get("id"),
                         "error": {"code": -32603, "message": str(e)}}
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


if __name__ == "__main__":
    main()
