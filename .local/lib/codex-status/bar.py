#!/usr/bin/env python3
"""Codex status bar for tmux: model, 5h and 7d limits, like Claude's status line.

Usage: bar.py PANE_CWD [PANE_LEFT]

PANE_LEFT indents the bar so it starts under the Codex pane in a split.
"""
import datetime
import json
import os
import sqlite3
import sys
import time
import tomllib
from contextlib import closing
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
BG, EMPTY, DIM, SEP = "#121415", "#252628", "#91a2ae", "#636669"


def recent_events(path):
    """Yield limit and model events, newest first, without reading the whole log."""
    with open(path, "rb") as stream:
        pos = stream.seek(0, 2)
        tail = b""
        while pos:
            size = min(pos, 65536)
            pos -= size
            stream.seek(pos)
            lines = (stream.read(size) + tail).split(b"\n")
            tail = lines.pop(0) if pos else b""
            for line in reversed(lines):
                if b'"rate_limits"' in line or b'"turn_context"' in line:
                    try:
                        yield json.loads(line)
                    except ValueError:
                        continue


def threads(home, cwd):
    """Return (log of the newest thread in cwd, logs of the latest threads)."""
    uri = f"file:{home}/state_5.sqlite?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        here = db.execute("SELECT rollout_path FROM threads WHERE cwd=? "
                          "ORDER BY updated_at DESC LIMIT 1", (cwd,)).fetchone()
        latest = [r[0] for r in db.execute(
            "SELECT rollout_path FROM threads ORDER BY updated_at DESC LIMIT 8")]
    return here[0] if here else None, [p for p in latest if os.path.isfile(p)]


def find_model(path):
    if path and os.path.isfile(path):
        for event in recent_events(path):
            if event.get("type") == "turn_context":
                return event.get("payload", {}).get("model")
    return None


def find_limits(paths):
    """Limits are per account, so take the newest report from any thread."""
    best, best_at = None, ""
    for path in paths:
        for event in recent_events(path):
            stamp = event.get("timestamp", "")
            if stamp <= best_at:
                break
            rates = event.get("payload", {}).get("rate_limits")
            if rates and rates.get("limit_id") in (None, "codex") and rates.get("primary"):
                best, best_at = rates, stamp
                break
    return best or {}


def reset_text(label, reset, now):
    """5h: time left. 7d: weekday this week, date otherwise (24h, Berlin)."""
    if label == "5h":
        hours, mins = divmod(int(reset - now) // 60, 60)
        return f"{hours}h{mins}m" if hours else f"{mins}m"
    then = datetime.datetime.fromtimestamp(reset, TZ)
    same_week = then.isocalendar()[:2] == datetime.datetime.fromtimestamp(now, TZ).isocalendar()[:2]
    return then.strftime("%a %H:%M" if same_week else "%d %b %H:%M")


def meter(label, window, now):
    reset = window.get("resets_at")
    expired = reset is not None and reset <= now
    used = 0 if expired else round(window["used_percent"])
    filled = min(10, max(0, int(used / 10 + 0.5)))
    color = "#ff5f89" if used >= 80 else "#eab85d" if used >= 50 else "#acdc59"
    text = (f"#[fg={DIM}]{label} #[bg={color}]{' ' * filled}"
            f"#[bg={EMPTY}]{' ' * (10 - filled)}#[bg={BG},fg={color}] {used:3}%")
    if reset and not expired:
        text += f" #[fg={DIM}]↻ {reset_text(label, reset, now)}"
    return text


def main():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    cwd = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    left = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    try:
        here, latest = threads(home, cwd)
    except sqlite3.Error:
        here, latest = None, []
    model = find_model(here)
    if not model:
        try:
            with open(home / "config.toml", "rb") as config:
                model = tomllib.load(config).get("model")
        except (OSError, ValueError):
            pass
    limits = find_limits(latest)
    now = time.time()
    parts = [f"#[fg=#ac9eff,bold]◆ #[fg=#f6e2b7]{model or 'Codex'}#[nobold]"]
    for key, label in (("primary", "5h"), ("secondary", "7d")):
        if limits.get(key):
            parts.append(meter(label, limits[key], now))
    print(" " * left + f"   #[fg={SEP}]╱  ".join(parts))


if __name__ == "__main__":
    main()
