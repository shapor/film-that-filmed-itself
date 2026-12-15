"""Interpolate between real saves, not an imagined keystroke trace."""
import json
from functools import lru_cache
from math import sqrt
from pathlib import Path
from PIL import Image, ImageDraw
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String
from ink import W,H,jet,panel,ink,lime,lilac,white,grey,pink,peach,wire,box,text,ease,plain
from record import events, root


def stamp(t):
    return f'{int(t//60):02}:{int(t%60):02}.{int(t*10)%10}'


def paint(token):
    for kind, color in [(Comment,grey),(Keyword,pink),(Name.Builtin,lilac),
                        (Name.Function,lime),(String,lime),(Operator,pink),
                        (Number,peach),(Name.Class,lilac)]:
        if token in kind:
            return color
    return white


@lru_cache(None)
def listing(source):
    rows = [[]]
    for kind, run in lex(source, PythonLexer()):
        for i, part in enumerate(run.split('\n')):
            if i:
                rows.append([])
            if part:
                rows[-1].append((part,paint(kind)))
    return rows


@lru_cache(256)
def strip(number, row):
    line = Image.new('RGBA',(952,48))
    d = ImageDraw.Draw(line)
    text(d,70,34,str(number),26,'#9087A9',plain,'rs')
    x = 101
    for run,color in row:
        text(d,round(x),35,run,32,color)
        x += 19.203125*len(run)
    return line, min(round(x),935)


def editor(im, file, pos, focus):
    d = ImageDraw.Draw(im)
    rows = listing(file['source'])
    n = file['lines']
    line = int(pos)
    box(d,(54,692,1026,1402),panel,30,wire)
    box(d,(54,692,1026,770),lilac,26)
    d.rectangle((54,730,1026,770),lilac)
    text(d,88,743,'</>',34,ink)
    text(d,182,744,Path(file['file']).name,39,ink)
    text(d,987,743,f'Ln {line}',32,ink,anchor='rs')
    pane = Image.new('RGB',(952,590),panel)
    top = max(0, (pos-11)*48)
    for num in range(max(1,int(top//48)),line+1):
        y = round((num-1)*48-top)
        tile,x = strip(num,tuple(rows[num-1]))
        if num == line:
            pad = ImageDraw.Draw(pane)
            box(pad,(8,y,945,y+47),'#413654',7)
            width = x if line == n else round(101+(x-101)*(pos-line))
            pad.rectangle((width+1,y+5,width+9,y+41),lime)
            tile = tile.crop((0,0,width,48))
        pane.paste(tile,(0,y),tile)
    im.paste(pane,(64,791))
    if focus:
        # A moving loupe makes one real source line readable on a phone.
        snippet = file['source'].splitlines()[line-1].strip()
        size = min(62, int(1470/max(1,len(snippet))))
        y = 1306
        band = Image.new('RGB',(1008,105),lime)
        text(ImageDraw.Draw(band),504,51,snippet,size,ink,anchor='mm')
        height = max(1,round(focus*105))
        im.paste(band.resize((1008,height)),(36,y-height//2))


def tree(d, files, active, output):
    # The branches grow in the order the files were written.
    box(d,(54,302,1026,662),panel,30,wire)
    box(d,(91,338,134,367),lilac,6)
    box(d,(91,331,112,349),lilac,4)
    text(d,158,364,'build/',38)
    text(d,981,362,'LINES',26,grey,anchor='rs')
    for i,item in enumerate(files):
        y = 410+43*i
        d.line((111,y-52 if i else 377,111,y-10,147,y-10),grey,3)
        selected = i == active
        if selected:
            box(d,(158,y-40,994,y+3),'#413654',8)
        text(d,174,y-5,Path(item['file']).name,33,lime if selected else white)
        if item['lines']:
            text(d,978,y-5,str(item['lines']),31,lime if selected else grey,anchor='rs')
            length = round(345*min(1,item['lines']/210))
            box(d,(533,y-19,533+length,y-12),lime if selected else lilac,3)
        elif output:
            text(d,974,y-5,'MP4',28,lime,anchor='rs')


def shell(im, commands, slide):
    d = ImageDraw.Draw(im)
    box(d,(54,1432,1026,1785),jet,31,wire)
    text(d,94,1493,'>_',39,lime)
    text(d,168,1491,'TERMINAL',30,grey)
    d.line((92,1515,986,1515),wire,2)
    pane = Image.new('RGB',(909,231),jet)
    pen = ImageDraw.Draw(pane)
    for i,command in enumerate(reversed(commands[-5:])):
        y = 209-i*55+round(55*(1-slide))
        text(pen,3,y,'$',34,lime)
        text(pen,49,y,command,33,white if not i else grey)
    im.paste(pane,(87,1532))


def clock(d, t, duration, calls):
    d.ellipse((66,75,87,96),pink)
    text(d,109,98,'ELAPSED',32,white)
    text(d,62,214,stamp(t),113,lime)
    text(d,1007,98,'/ '+stamp(duration),32,grey,anchor='rs')
    for i in range(60):
        x = 594+7*i
        h = max([7+(i%5==0)*8]+[min(87,15+int(6*sqrt(count)))
                for when,count in calls if int(59*when/duration)==i])
        d.line((x,211-h,x,211),lilac if t/duration >= i/60 else wire,4)
    edge = 65 + round(t/duration*947)
    box(d,(65,253,1012,261),wire,4)
    box(d,(65,253,edge,261),lime,4)
    d.ellipse((edge-10,247,edge+10,267),lime)


class Timeline:
    def __init__(self):
        # Keep the original saves for changed files. A replay needs neither
        # the private session log nor the first, already encoded draft.
        reel = root / 'reel.json'
        if reel.exists():
            self.__dict__.update(json.loads(reel.read_text()))
            for item in self.files:
                if item['lines'] and 'source' not in item:
                    item['source'] = (root / Path(item['file']).name).read_text()
            return
        log = events()
        zero = log[0]['time']
        self.duration = log[-1]['time']-zero
        self.calls, self.commands, self.files = [], [], []
        seen = set()
        for event in log:
            t = event['time']-zero
            if 'command' in event:
                self.calls.append((t,event['lines']))
                for line in event['command'].splitlines():
                    if line.startswith('mkdir -p build;'):
                        line = line.split(';')[0]
                    if line.startswith('nohup timeout 180 python -B build/film.py '):
                        line = line.split(' > ')[0]
                    if line.startswith(('mkdir -p build','cat > build/','cat >> build/',
                                        'wc -l build/', 'python -B build/film.py', 'nohup timeout',
                                        'ls -lh build/', 'python -B -m pygments')) and len(line)<=43:
                        self.commands.append((t,line))
            name = event.get('file','')
            if name == 'build/video.mp4' and event['bytes'] != Path(__file__).with_name('video.mp4').stat().st_size:
                continue
            if name in ('build/record.py','build/ink.py','build/player.py',
                        'build/editor.py','build/film.py','build/video.mp4') and name not in seen:
                self.files.append(dict(event,t=t))
                seen.add(name)
        self.saves = [entry['t'] for entry in self.files] + [self.duration]
        self.minutes = f'{self.duration/60:.1f}'.removesuffix('.0')

    def frame(self, f):
        # Spend a little longer on the larger files. The wall clock is
        # sampled between their actual timestamps, even across jump cuts.
        cuts = [74,124,187,267,352,428,462]
        part = min(len(self.files)-1,max(0,sum(f>=x for x in cuts)-1))
        a,b = cuts[part:part+2]
        p = min(1,max(0,(f-a)/(b-a)))
        t = self.saves[part]*(1-p)+self.saves[part+1]*p
        if f<89:
            t *= ease((f-80)/9)
        current = self.files[part]
        output = not current['lines']
        im = Image.new('RGB',(W,H),ink)
        d = ImageDraw.Draw(im)
        clock(d,t,self.duration,self.calls)
        tree(d,self.files[:part+1],part,output)
        # Hold on a definition, then race to the end of its source.
        first = [22,26,2,2,2,1][part]
        mark = [23,38,77,113,84,1][part]
        last = self.files[part-output]['lines']
        pos = first + (mark-first)*ease(p/.33) + (last-mark)*ease((p-.68)/.30)
        focus = ease((p-.33)/.055)*ease((.68-p)/.055)
        editor(im,self.files[part-output],last if output else pos,0 if output else focus)
        history = [(at,cmd) for at,cmd in self.commands if at<=t]
        slide = ease((t-history[-1][0])/2) if history else 1
        shell(im,[cmd for _,cmd in history],slide)
        return im
