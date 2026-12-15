import os, sys, json, time, subprocess, datetime, hashlib
from pathlib import Path
dest = Path.home()/'.local/share/tmux-rc/scratch/astra63-timelapse'
log = Path("session.json")
def iso(t):
    return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat(timespec='milliseconds')
def append(rows):
    if not log.exists(): log.write_text('[\n]\n')
    rows[-1]['journal'] = dict(file=log.name,at=iso(time.time()),
                               lines=len(json.loads(log.read_text()))+len(rows)+1)
    with log.open('r+') as f:
        f.seek(0,2)
        pos = f.tell()-2
        f.seek(pos)
        for row in rows:
            if f.tell()>2: f.write(',\n')
            f.write(json.dumps(row, ensure_ascii=True))
        f.write(']\n')
def main():
    cmd = sys.argv[1]
    before = json.loads(log.read_text()) if log.exists() else []
    prior = json.loads(sys.argv[2]) if not before else []
    seq = sum('command' in e for e in before+prior)+1
    append(prior + [dict(at=iso(time.time()), command=cmd, lines=len(cmd.splitlines()), id=seq)])
    ret = subprocess.run(['timeout','240','bash','-c',cmd],env=dict(os.environ, OUT=str(dest),PYTHONDONTWRITEBYTECODE='1')).returncode
    known = {e['file']:e['mtime'] for e in before if 'file' in e}
    changes = []
    for path in [*Path('.').rglob('*'),*dest.glob('*')]:
        if path == log or not path.is_file(): continue
        key = ('delivery/' if path.is_absolute() else '')+str(path.name if path.is_absolute() else path)
        m = path.stat().st_mtime_ns
        if known.get(key)==m: continue
        data = path.read_bytes()
        source = data.decode() if path.suffix in ('.py','.html','.json','.css','.sh','.txt') else None
        changes.append(dict(at=iso(m/1e9),file=key,lines=len(source.splitlines()) if source!=None else None,
             source=source,mtime=m,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),id=seq))
    append(sorted(changes,key=lambda e:e["mtime"])+[dict(at=iso(time.time()),exit=ret,id=seq)])
    sys.exit(ret)
main()
