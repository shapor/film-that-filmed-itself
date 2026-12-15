"""Render the journal through its first finished encode."""
from collections import deque
from datetime import datetime
from pathlib import Path
import json
import subprocess
import shlex
from record import command

from editor import workspace
from player import DELAY, LOOP, VIEW, enter, playback, preview
from ink import *

BUILD = Path('build')
FPS = 30
SECONDS = 20
CUTS = [
    # Screen time, saved file, first and last lines to follow.
    (2.34, 'record.py', 21, 38),
    (4.06, 'ink.py',    44, 68),
    (5.86, 'title.py',  36, 61),
    (7.96, 'editor.py', 66, 93),
    (10.1, 'player.py', 8, 34),
    (12.3, 'film.py',   78, 103),
]


def read_log():
    log = json.loads((BUILD / 'session.json').read_text())
    start = datetime.fromisoformat(log[1]['at'])
    saves, commands = {}, []
    for entry in log[1:]:
        at = (datetime.fromisoformat(entry['at'])-start).total_seconds()
        entry['time'] = at
        if entry.get('folder') == 'build':
            saves.setdefault(entry['file'],entry)
            if entry['file'] == 'video.mp4':
                break
        if 'command' in entry and (not commands or not commands[-1][1].startswith('timeout ')):
            # Show shell lines only. Heredoc bodies appear in the editor.
            for line in entry['command'].splitlines():
                if len(line) < 43 and line.startswith(('cat > build/', 'timeout ', 'python3 ', 'wc ', 'date ', 'mkdir -p build', 'ffprobe ')):
                    if not commands or line != commands[-1][1]:
                        commands.append((at,line))
                if '<<' in line:
                    break
    return saves,commands,at


def terminal(commands, now):
    result = []
    for i,(at,line) in enumerate(commands):
        gap = at-commands[i-1][0] if i else 0
        if at <= now:
            result.append(line)
        elif at-now < min(8,gap):
            result.append(line[:round(len(line)*(1-(at-now)/min(8,gap)))])
            break
    return result


def desk_at(t, saves, commands, duration):
    files = ['meta.json']
    for index,(beat, name, a, b) in enumerate(CUTS):
        files.append(name)
        event = saves[name]
        if index+1 < len(CUTS):
            end, target, *_ = CUTS[index+1]
            stop = saves[target]['time']
        else:
            end, stop = 14.99, duration
        if t < end:
            break
    f = clamp((t-beat)/(end-beat))
    elapsed = event['time'] + (stop-event['time'])*f
    focus = a + (b-a)*ease(f)
    if t >= 14.99:
        files.append('video.mp4')
    page = workspace(elapsed,duration,files,event,focus,terminal(commands,elapsed),int(t*5)%2)
    preview(page,name,f,elapsed)
    return page


def frames():
    saves, commands, duration = read_log()
    minutes = round(duration/60)
    print(f'{duration:.2f} seconds of work. {minutes} minutes rounded.',flush=True)
    history = deque(maxlen=DELAY)
    for i in range(FPS*SECONDS):
        t = i/FPS
        if t < 2.7:
            desk = desk_at(t,saves,commands,duration) if t >= 2.23 else None
            frame = enter(t,minutes,desk)
        elif t < 14.55:
            frame = desk_at(t,saves,commands,duration)
        else:
            desk = desk_at(t,saves,commands,duration)
            frame = playback(t,desk,history[0] if history else None,minutes)
            if t < LOOP:
                history.append(frame.resize(VIEW,Image.Resampling.BICUBIC))
        yield frame


def encode():
    # Feed pixels directly into the encoder, keeping only the delay line.
    ffmpeg = [
        'ffmpeg','-loglevel','warning','-y',
        '-f','rawvideo','-pix_fmt','rgb24',
        '-video_size',f'{W}x{H}','-r',str(FPS),
        '-i','pipe:0','-an','-c:v','libopenh264',
        '-b:v','2700k','-pix_fmt','yuv420p',
        '-profile:v','high','-threads','3',
        '-g','90','-movflags','+faststart',
        'build/video.mp4'
    ]
    command(shlex.join(ffmpeg))
    with subprocess.Popen(ffmpeg,stdin=subprocess.PIPE) as movie:
        for i, frame in enumerate(frames()):
            movie.stdin.write(frame.tobytes())
            if i % 90 == 0:
                print('Frame',i,flush=True)
    if movie.returncode:
        raise SystemExit(movie.returncode)


if __name__ == '__main__':
    encode()
