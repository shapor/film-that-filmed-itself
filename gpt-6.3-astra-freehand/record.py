"""Append just my shell calls and file versions to a local edit log."""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

root = Path(__file__).resolve().parent
out = Path.home() / '.local/share/tmux-rc/scratch/selffilm-freehand-astra-6-3'
log = root / 'steps.jsonl'


def events():
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def record(journal):
    seen = {row['key'] for row in events()}
    rows = []
    for line in journal.read_text().splitlines():
        row = json.loads(line)
        if row['kind'] == 'user' and not row['turn']:
            rows.append(dict(key='start', time=row['ts'], lines=0))
        if row['kind'] == 'tool_call':
            command = json.loads(row['args'])['command']
            rows.append(dict(key=f"call:{row['turn']}", time=row['ts'],
                             command=command, lines=len(command.splitlines())))
    for folder in (root, out):
        for path in folder.iterdir():
            if not path.is_file() or path == log:
                continue
            stat = path.stat()
            name = ('build/' if folder == root else 'export/') + path.name
            key = f'{name}:{stat.st_mtime_ns}'
            if key in seen:
                continue
            text = '' if path.suffix in {'.png','.mp4','.raw','.tmp'} else path.read_text()
            entry = dict(key=key, file=name, time=stat.st_mtime, lines=len(text.splitlines()), bytes=stat.st_size)
            if path.suffix in {'.py','.html','.sh'}:
                entry['source'] = text
            rows.append(entry)
    with log.open('a') as stream:
        for row in sorted(rows, key=lambda r: r['time']):
            if row['key'] not in seen:
                row['iso'] = datetime.fromtimestamp(row['time'], timezone.utc).isoformat()
                print(json.dumps(row), file=stream)


if __name__ == '__main__':
    record(Path(sys.argv[1]))
    print(len(events()), 'events')
