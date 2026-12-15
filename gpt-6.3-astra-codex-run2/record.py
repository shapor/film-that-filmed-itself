"""Journal one shell submission and its writes. The journal excludes its own bookkeeping."""
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import subprocess
import sys

root = Path("build")
journal = root / "session.json"
dest = Path.home() / ".local/share/tmux-rc/scratch/selffilm-codex-gpt-6"


def stamp(seconds=None):
    return (datetime.now(timezone.utc) if seconds is None else
            datetime.fromtimestamp(seconds, timezone.utc)).isoformat(timespec="milliseconds")


def append(event):
    if not journal.exists():
        journal.write_text("[]\n")
    with journal.open("r+b") as stream:
        end = stream.seek(-2, 2)
        stream.write((b",\n" if end > 1 else b"") + json.dumps(event).encode() + b"]\n")


def snapshot():
    return {p: p.stat().st_mtime_ns for d in (root, dest) if d.is_dir()
            for p in d.iterdir() if p.is_file() and p != journal}


def record(path):
    info = path.stat()
    row = dict(at=stamp(info.st_mtime), file=path.name, bytes=info.st_size,
               folder="build" if path.parent == root else "hand-in", lines=None)
    if path.suffix not in (".mp4", ".png", ".jpg", ".webp"):
        content = path.read_text()
        row.update(lines=len(content.splitlines()), source=content)
    append(row)


def command(cmd, time=None):
    append(dict(at=time or stamp(), command=cmd, lines=len(cmd.splitlines())))


if __name__ == "__main__":
    cmd = sys.stdin.read().rstrip()
    if not journal.exists():
        command(os.environ["FIRST"], "2026-12-14T19:22:05+00:00")
        command(os.environ["SECOND"], "2026-12-14T19:22:23.123+00:00")
        record(root / "meta.json")
        command("cat > build/record.py <<'PY'\n" + Path(__file__).read_text() + "PY")
        record(root / "record.py")
    before = snapshot()
    command(cmd)
    rc = subprocess.call(["bash", "-eo", "pipefail", "-c", cmd], env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(root.resolve())))
    for path, changed in sorted(snapshot().items(), key=lambda item: item[1]):
        if before.get(path) != changed:
            record(path)
    append(dict(at=stamp(), exit=rc))
    sys.exit(rc)
