"""Replay saved files and shell history on a pocket-sized desktop."""
import json
from datetime import datetime
from pathlib import Path
from loop import *

def stamp_time(row):
    return datetime.fromisoformat(row['at']).timestamp()

def history():
    events = json.loads(Path('session.json').read_text())
    start = stamp_time(events[0])
    for row in events:
        row['elapsed'] = stamp_time(row)-start
    return events

def clock_text(t):
    return f'{int(t//60):02}:{int(t%60):02}'

def meter(im,t,total,lines):
    d = ImageDraw.Draw(im)
    d.ellipse((48,61,211,224),BLACK)
    d.ellipse((64,77,195,208),YELLOW)
    for i in range(12):
        a = i*TAU/12
        x,y = 130+55*cos(a),143+55*sin(a)
        d.ellipse((x-3,y-3,x+3,y+3),BLACK)
    for a,r,width in [(t/60,52,8),(t/3600,36,13)]:
        x,y = 130+r*sin(TAU*a),143-r*cos(TAU*a)
        d.line((130,143,x,y),BLACK,width)
    d.ellipse((120,133,140,153),BLACK)
    for x,c in zip([233,349,469,523,639],clock_text(t)):
        width = {':':36,'1':60,'4':109}.get(c,103)
        title(im,c,x+(111-width)//2 if c!=':' else x,
              95 if c==':' else 64,width,92 if c==':' else 155,HEAD)
    d.rounded_rectangle((788,65,1028,222),24,BLACK)
    label(im,(908,108),'LINES',30,WHITE,BOLD,'mm')
    label(im,(908,167),str(lines),73,YELLOW,BOLD,'mm')
    for i in range(61):
        x = 52+16*i
        d.rounded_rectangle((x,257,x+10,280),3,BLACK if i<=t/total*60 else '#ceaa11')

def tree(files,selected,now):
    panel = window(978,307,MINT,PAPER,68)
    d = ImageDraw.Draw(panel)
    d.rounded_rectangle((157,20,182,43),4,BLACK)
    d.rounded_rectangle((157,26,202,50),4,BLACK)
    label(panel,(219,34),'build/',35,BLACK,BOLD)
    label(panel,(943,34),str(len(files)).zfill(2),33,BLACK,BOLD,'rm')
    for i,(name,created) in enumerate(files.items()):
        x = 44+469*(i//4)
        y = 111+51*(i%4)
        hot = name==selected
        d.line((x,y-(26 if i%4==0 else 51),x,y,x+29,y),BLACK,4)
        x += 43
        if hot:
            d.rounded_rectangle((x,y-23,x+383,y+23),10,BLACK)
        x += int(24*(1-ease((now-created)/3)))
        if name.endswith('.mp4'):
            play(d,x+34,y,16,YELLOW if hot else BLACK)
            x += 47
        label(panel,(x+19,y-1),name,34,WHITE if hot else BLACK,BOLD)
    return panel

def terminal(commands,now,settle=0):
    im = window(978,343,PINK,WHITE,70)
    label(im,(157,35),'Terminal',32,BLACK,HEAD)
    label(im,(937,35),clock_text(now),32,BLACK,BOLD,'rm')
    dy = 59*(1-ease((now-commands[-1][0]+settle)/3))
    for i,(at,cmd) in enumerate(commands[-5:][::-1]):
        y = round(294-i*59+dy)
        if y<105 or y>321: continue
        label(im,(34,y),'$',35,BLACK,BOLD)
        label(im,(82,y),cmd,33,BLACK,MONO)
        if i==0:
            x = 86+20*len(cmd)
            ImageDraw.Draw(im).rectangle((x,y-19,x+14,y+18),BLACK)
    return im

def command_line(command):
    first = command.splitlines()[0]
    if first.startswith('mkdir -p build '): return first.split(' &&')[0]
    if first.startswith('wc -l record.py '): return first.split(' "$')[0]
    if first.startswith('python3 movie.py |') and len(first)>42:
        return first.split(' |')[0]
    if len(first)<=42 and '$OUT' not in first and '/' not in first:
        return first
    return None

# Output frame, first save, line to pause on, and last output frame.
CUTS = [(92,'record.py','def append'), (127,'ink.py','YELLOW ='),
        (183,'editor.py','def syntax'), (229,'loop.py','def tunnel'),
        (289,'desktop.py','def terminal'), (348,'movie.py','def playback')]

def timeline(events,frame):
    shots = [(f,k,q,next(e['elapsed'] for e in events if e.get('file')==k))
             for f,k,q in CUTS]
    end = events[-1]['elapsed']
    written = next(e['elapsed'] for e in events if e.get('file')=='video.mp4')
    shots.append((418,None,None,written))
    for (a,name,find,begin),(b,_,_,finish) in zip(shots,shots[1:]):
        if frame<92:
            return name,find,0,begin*ease((frame-82)/10)
        if frame<b:
            u = clamp((frame-a)/(b-a))
            return name,find,u,begin+(finish-begin)*u
    return 'movie.py','',1,written+(end-written)*ease((frame-418)/58)

def replay(events,frame):
    name,find,u,t = timeline(events,frame)
    started = next(e['elapsed'] for e in events if e.get('file')=='record.py')
    files = {'session.json':started} if t>=started else {}
    sources = {}
    commands = []
    for e in events:
        if e['elapsed']>t: continue
        if 'command' in e:
            cmd = command_line(e['command'])
            if cmd: commands.append((e['elapsed'],cmd))
        key = e.get('file','')
        if key.endswith('.py'):
            files.setdefault(key,e['elapsed'])
            sources[key] = e['source']
        if key=='video.mp4':
            files.setdefault(key,e['elapsed'])
    source = sources.get(name,'')
    count = sum(len(s.splitlines()) for s in sources.values())
    return files,commands,name,source,count,find,u,t

def pull_quote(im,phrase,y,accent,amount):
    if amount<=.005: return
    content = phrase.strip()
    w = min(900,60+len(content)*32)
    slip = Image.new('RGBA',(w+14,121))
    d = ImageDraw.Draw(slip)
    d.rounded_rectangle((12,12,w+11,119),17,BLACK)
    d.rounded_rectangle((0,0,w,107),17,accent,BLACK,6)
    label(slip,(w//2,50),content,min(54,int((w-45)/(.6*len(content)))),BLACK,BOLD,'mm')
    k = .72+.28*amount
    slip = slip.resize((round(slip.width*k),round(slip.height*k)),Image.Resampling.LANCZOS)
    slip.putalpha(slip.getchannel('A').point(lambda a:a*clamp(amount*1.6)))
    place(im,slip,W/2,y+60*(1-amount),3*amount)

def desktop(events,frame):
    files,commands,name,source,count,find,u,t = replay(events,frame)
    lines = source.splitlines()
    last = len(lines)-1
    target = next((i for i,s in enumerate(lines) if find in s),0)
    pos = target*ease(u/.34)+(last-target)*ease((u-.67)/.33)
    if name=='record.py': pos = 15+(last-15)*ease(u**1.6)
    if frame>=418:
        pos = last - (last - lines.index('def render():')-1)*ease((frame-418)/23)
    im = paper().copy()
    meter(im,t,events[-1]['elapsed'],count)
    if frame<92:
        stamp(im,tree(files,None,t),45,318)
        return im
    selected = 'video.mp4' if frame>=477 and 'video.mp4' in files else name
    stamp(im,tree(files,selected,t),45,318)
    stamp(im,terminal(commands,t,max(0,frame-476)*.55),45,1544)
    slide = 88*(1-ease(u/.12))
    pane = editor(name,source,pos)
    # Use a short vertical shutter on fast scrolls to limit strobing.
    if name!='record.py' and frame<418:
        z = clamp(u/.34) if u<.5 else clamp((u-.67)/.33)
        speed = z*(1-z)*(target if u<.5 else last-target)
        if speed>1:
            area = (28,91,890,829)
            code = pane.crop(area)
            smoothed = code.resize((862,round(738/min(speed,10))),Image.Resampling.BOX)
            stamp(pane,smoothed.resize(code.size,Image.Resampling.BILINEAR),28,91)
    stamp(im,pane,45+slide,662)
    if find and name!='record.py':
        pop = spring((u-.27)/.15)*(1-ease((u-.61)/.1))
        accent = {'ink.py':YELLOW,'editor.py':BLUE,'desktop.py':PINK,
                  'loop.py':MINT,'movie.py':YELLOW}[name]
        pull_quote(im,lines[target],1120,accent,pop)
    elif frame>=418:
        pop = spring((frame-418)/9)*(1-ease((frame-448)/8))
        pull_quote(im,lines[-1],1110,MINT,pop)
    return im
