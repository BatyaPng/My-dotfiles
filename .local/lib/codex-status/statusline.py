#!/usr/bin/env python3
"""Codex status line provider (MCP over stdio), styled like Claude's status line.

Shows: ◆ model effort ╱ 5h bar % ↻ time left ╱ 7d bar % ↻ reset.
The 7d reset is a weekday this week, a date later (24h, Berlin time).

Register:  codex mcp add codex-status -- python3 -u ~/.local/lib/codex-status/statusline.py
Enable:    [features] tui_extensions_statusline = true, then pick it in /statusline.
"""
import datetime
import json
import sys
import time
from zoneinfo import ZoneInfo

URI = "ui://codex-status/footer"
TOOL = {
    "name": "statusline",
    "title": "Model and limits",
    "description": "Model, 5h and 7d limits with bars, like Claude's status line.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {"openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}},
}
TZ = ZoneInfo("Europe/Berlin")
DIM, SEP, EMPTY = "#91a2ae", "#636669", "#3a3d40"
DIAMOND, MODEL = "#ac9eff", "#f6e2b7"


def span(text, color=None, bold=False):
    props = {}
    if color:
        props["color"] = color
    if bold:
        props["weight"] = "bold"
    return {"type": "text", "props": props, "children": [text]}


def reset_text(label, reset, now):
    if label == "5h":
        hours, mins = divmod(int(reset - now) // 60, 60)
        return f"{hours}h{mins}m" if hours else f"{mins}m"
    then = datetime.datetime.fromtimestamp(reset, TZ)
    same_week = then.isocalendar()[:2] == datetime.datetime.fromtimestamp(now, TZ).isocalendar()[:2]
    return then.strftime("%a %H:%M" if same_week else "%d %b %H:%M")


def meter(label, window, now):
    reset = window.get("resets_at")
    expired = reset is not None and reset <= now
    used = 0 if expired else round(window.get("used_percent") or 0)
    filled = min(10, max(0, int(used / 10 + 0.5)))
    color = "#ff5f89" if used >= 80 else "#eab85d" if used >= 50 else "#acdc59"
    out = [span(f"{label} ", DIM), span("█" * filled, color), span("█" * (10 - filled), EMPTY),
           span(f" {used:3}%", color)]
    if reset and not expired:
        out.append(span(f" ↻ {reset_text(label, reset, now)}", DIM))
    return out


def codex_limits(state):
    snaps = (state.get("account") or {}).get("rate_limits") or []
    for snap in snaps:
        if snap.get("limit_id") in (None, "codex"):
            return snap
    return snaps[0] if snaps else {}


def render(state):
    model = (state.get("thread") or {}).get("model") or {}
    limits = codex_limits(state)
    now = time.time()
    children = [span("◆ ", DIAMOND, True), span(model.get("display_name") or "Codex", MODEL, True)]
    if effort := model.get("reasoning_level"):
        children.append(span(f" {effort}", DIM))
    for key, label in (("primary_limit", "5h"), ("secondary_limit", "7d")):
        if limits.get(key):
            children.append(span("  ╱  ", SEP))
            children += meter(label, limits[key], now)
    line = {"type": "text", "props": {"preserveWhitespace": True}, "children": children}
    # Blank row above, like the gap under Claude Code's input box
    blank = {"type": "text", "props": {"preserveWhitespace": True}, "children": [" "]}
    return {"type": "col", "props": {"gap": 0}, "children": [blank, line]}


def respond(method, params):
    if method == "initialize":
        return {"protocolVersion": "2025-06-18",
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "codex-status", "version": "1.0"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {"content": [{"type": "text", "text": f"The statusline resource is {URI}."}]}
    if method == "resources/list":
        return {"resources": [{"name": "footer", "uri": URI, "mimeType": "application/json"}]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {"contents": [{"uri": URI, "mimeType": "application/json",
                              "text": json.dumps(render(state), ensure_ascii=False)}]}
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(request.get("method"), str):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
