#!/usr/bin/env python3
"""Honest step logger. Every command of this session runs through here.

    python3 build/step.py '<shell command>'      run it, log it
    python3 build/step.py --note look 'frame 30' log a non-shell step (a file I read)

Before and after each command it scans build/ and the hand-in folder for text
files that changed, and logs each as a write or an edit with its real mtime and
line count, keeping a snapshot so the film can show the code as it was then.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

B = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.expanduser("~/.local/share/tmux-rc/scratch/selffilm-fable-5-2")
LOG = os.path.join(B, "log.json")
SNAP = os.path.join(B, "snap")
TEXT = (".py", ".html", ".md", ".sh", ".json", ".txt")


def save(d):
    with open(LOG + ".tmp", "w") as f:
        json.dump(d, f, indent=1)
    os.replace(LOG + ".tmp", LOG)


def scan(d):
    """Log every text file that is new or changed since the last scan."""
    os.makedirs(SNAP, exist_ok=True)
    found = []
    for label, root in (("build", B), ("out", OUT)):
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            path = os.path.join(root, name)
            if name.endswith(TEXT) and os.path.isfile(path) and path != LOG:
                found.append((os.path.getmtime(path), f"{label}/{name}", path))
    for mtime, label, path in sorted(found):
        body = open(path, "rb").read()
        sha = hashlib.sha1(body).hexdigest()
        old = d["files"].get(label)
        if old and (old["sha"] == sha or label == "out/meta.json"):
            continue  # unchanged, or the scratch server stamping its own fields: not my edit
        lines = body.count(b"\n")
        snap = f"{len(d['events']):03d}-{label.replace('/', '_')}"
        shutil.copyfile(path, os.path.join(SNAP, snap))
        d["events"].append({
            "kind": "edit" if old else "write", "t": mtime, "file": label,
            "lines": lines, "delta": lines - (old["lines"] if old else 0),
            "snap": snap, "prev": old["snap"] if old else None,
        })
        d["files"][label] = {"sha": sha, "lines": lines, "snap": snap}


def main():
    d = json.load(open(LOG))
    scan(d)
    if sys.argv[1] == "--note":
        d["events"].append({"kind": sys.argv[2], "t": time.time(), "what": sys.argv[3]})
        save(d)
        return 0
    cmd = sys.argv[1]
    ev = {"kind": "cmd", "t": time.time(), "cmd": cmd, "dur": None, "exit": None, "out_lines": 0}
    d["events"].append(ev)
    save(d)  # logged before it runs, so the render command can see itself
    p = subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, env={**os.environ, "OUT": OUT})
    for line in p.stdout:
        ev["out_lines"] += 1
        sys.stdout.write(line)
    ev["exit"] = p.wait()
    ev["dur"] = round(time.time() - ev["t"], 2)
    scan(d)
    save(d)
    return ev["exit"]


if __name__ == "__main__":
    sys.exit(main())
