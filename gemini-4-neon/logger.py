#!/usr/bin/env python3
"""Honest session logger for the self-filming timelapse."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent
ROOT_DIR = BUILD_DIR.parent
LOG_PATH = BUILD_DIR / "session_log.json"
MODEL_NAME = "Gemini 4 Neon"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def sanitize(text: str) -> str:
    """Strip host-specific paths and local usernames so nothing private appears."""
    root_str = str(ROOT_DIR)
    home_path = Path.home()
    home_str = str(home_path)
    uname = home_path.name
    out = text.replace(root_str + "/", "").replace(root_str, ".")
    out = out.replace(home_str + "/.local/share/tmux-rc/scratch/selffilm-gemini-neon", "out")
    out = out.replace(home_str, "~")
    out = re.sub(r"/home/[A-Za-z0-9_.-]+", "~", out)
    if uname:
        out = re.sub(rf"\b{re.escape(uname)}\b", "agent", out)
    return out


def load_log() -> dict:
    if LOG_PATH.exists():
        return json.loads(LOG_PATH.read_text(encoding="utf-8"))
    now = utc_now()
    return {"model": MODEL_NAME, "started": now, "events": []}


def save_log(data: dict) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def append_event(event: dict) -> dict:
    data = load_log()
    ts = event.setdefault("ts", utc_now())
    elapsed = max(0.0, round(parse_iso(ts) - parse_iso(data["started"]), 2))
    event["elapsed_s"] = elapsed
    data["events"].append(event)
    save_log(data)
    return event


def cmd_init(args: argparse.Namespace) -> int:
    started = args.started or utc_now()
    data = {"model": MODEL_NAME, "started": started, "events": []}
    save_log(data)
    print(f"initialized {LOG_PATH.relative_to(ROOT_DIR)} started={started}")
    return 0


def cmd_write(args: argparse.Namespace) -> int:
    target = (ROOT_DIR / args.path).resolve()
    if not target.exists():
        print(f"error: {args.path} does not exist", file=sys.stderr)
        return 1
    raw = target.read_bytes()
    lines = raw.count(b"\n") + (0 if raw.endswith(b"\n") or not raw else 1)
    digest = hashlib.sha256(raw).hexdigest()[:8]
    rel = str(target.relative_to(ROOT_DIR)) if target.is_relative_to(ROOT_DIR) else args.path
    ev = append_event(
        {
            "kind": "write",
            "path": rel,
            "lines": lines,
            "bytes": len(raw),
            "sha": digest,
            "note": args.note or "",
        }
    )
    print(f"[+{ev['elapsed_s']:6.1f}s] write {rel} ({lines} lines, {len(raw)} B)")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    command = " ".join(args.command)
    t0 = time.monotonic()
    proc = subprocess.run(
        command,
        shell=True,
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
    )
    dt = round(time.monotonic() - t0, 2)
    combined = (proc.stdout or "") + (proc.stderr or "")
    lines = [sanitize(line) for line in combined.splitlines()[:12]]
    ev = append_event(
        {
            "kind": "cmd",
            "cmd": sanitize(command),
            "exit_code": proc.returncode,
            "duration_s": dt,
            "output": lines,
        }
    )
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    print(f"[+{ev['elapsed_s']:6.1f}s] cmd exit={proc.returncode} ({dt}s)")
    return proc.returncode


def cmd_record(args: argparse.Namespace) -> int:
    out_lines = [sanitize(x) for x in args.out.splitlines()] if args.out else []
    ev = {
        "kind": "cmd",
        "cmd": sanitize(args.cmd),
        "exit_code": args.exit_code,
        "duration_s": args.duration,
        "output": out_lines,
    }
    if args.ts:
        ev["ts"] = args.ts
    ev = append_event(ev)
    print(f"[+{ev['elapsed_s']:6.1f}s] recorded: {ev['cmd']}")
    return 0


def cmd_summary(_args: argparse.Namespace) -> int:
    data = load_log()
    events = data["events"]
    files: dict[str, int] = {}
    cmds = 0
    for ev in events:
        if ev["kind"] == "write":
            files[ev["path"]] = ev["lines"]
        elif ev["kind"] == "cmd":
            cmds += 1
    elapsed = events[-1]["elapsed_s"] if events else 0.0
    print(
        f"model={data['model']} events={len(events)} cmds={cmds} "
        f"files={len(files)} lines={sum(files.values())} elapsed={elapsed:.1f}s"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Honest session logger")
    sub = parser.add_subparsers(dest="sub", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--started", default="")
    p_init.set_defaults(func=cmd_init)

    p_write = sub.add_parser("write")
    p_write.add_argument("path")
    p_write.add_argument("--note", default="")
    p_write.set_defaults(func=cmd_write)

    p_run = sub.add_parser("run")
    p_run.add_argument("command", nargs=argparse.REMAINDER)
    p_run.set_defaults(func=cmd_run)

    p_rec = sub.add_parser("record")
    p_rec.add_argument("--cmd", required=True)
    p_rec.add_argument("--out", default="")
    p_rec.add_argument("--ts", default="")
    p_rec.add_argument("--exit-code", type=int, default=0)
    p_rec.add_argument("--duration", type=float, default=0.1)
    p_rec.set_defaults(func=cmd_record)

    p_sum = sub.add_parser("summary")
    p_sum.set_defaults(func=cmd_summary)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
