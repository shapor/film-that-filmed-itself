"""Replay the logged source snapshots, one save at a time."""
from functools import lru_cache
from math import floor
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token
from ink import *


def pigment(kind):
    for token, color in (
        (Token.Keyword, LILAC), (Token.Name.Builtin, MINT),
        (Token.Name.Function, GOLD), (Token.Literal.Number, MINT),
        (Token.Literal.String, GOLD), (Token.Comment, GREY),
        (Token.Operator, '#FF8567')
    ):
        if kind in token:
            return color
    return PAPER


@lru_cache(12)
def syntax(source):
    lines = [[]]
    for kind, token in lex(source, PythonLexer()):
        for i, segment in enumerate(token.split('\n')):
            if i:
                lines.append([])
            if segment:
                lines[-1].append((segment, pigment(kind)))
    return lines


@lru_cache(400)
def row(source, n):
    line = Image.new('RGB',(962,50),INK)
    d = ImageDraw.Draw(line)
    label(d,77,24,str(n+1),29,GREY,'rm')
    x = 106
    for text, color in syntax(source)[n]:
        label(d,round(x),23,text,35,color)
        x += font(35).getlength(text)
        if x >= line.width:
            break
    return line


def editor(im, event, focus):
    name, source = event['file'], event['source']
    panel = Image.new('RGBA',(1000,842))
    d = ImageDraw.Draw(panel)
    chrome(d,1000,842,name)
    label(d,791,46,f"{event['lines']} lines",32,INK,'rm')
    viewport = Image.new('RGB',(962,700),INK)
    start = max(0,focus - 7)
    for i in range(floor(start),min(event['lines'],floor(start)+15)):
        tile = row(source,i)
        if i == round(focus):
            tile = tile.copy()
            tile.paste(RED,(0,4,6,46))
            tile.paste(Image.blend(tile,Image.new('RGB',tile.size,GOLD),.1),(0,0))
        viewport.paste(tile,(0,round((i-start)*50)))
    panel.paste(viewport,(12,119))
    y = mix(122,732,focus/event['lines'])
    d.rounded_rectangle((976,y,983,y+84),4,RED)
    im.paste(panel,(40,598),panel)


def timecode(d, x, y, num, w, h, color):
    for char in num:
        width = w if char != ':' else w//3
        size = round(width*.63) if char == '1' else width-9
        mask = type_mask(char,size,h if char!=':' else int(h*.68),0,FACE)
        d.bitmap((x+(width-size)//2,y+(h-mask.height)//2),mask,color)
        x += width
    return x


def clock(d, elapsed, fraction):
    whole = int(elapsed)
    d.ellipse((79,36,106,63), RED)
    label(d,127,47,'ELAPSED',33,face=HEAVY)
    label(d,994,47,'GPT-6',33,anchor='rm',face=HEAVY)
    code = f'{whole//60:02}:{whole%60:02}'
    x = timecode(d,50,104,code,130,162,INK)
    d.rectangle((x+1,238,x+28,265),RED)
    timecode(d,x+42,157,f'{int(elapsed*100)%100:02}',78,109,RED)
    dial(d,elapsed)
    d.line((50,312,1030,312),INK,6)
    x = mix(50,1030,fraction)
    d.line((50,312,x,312),RED,8)
    d.polygon([(x-12,298),(x+12,298),(x,327)],RED)


def dial(d, elapsed):
    for i in range(60):
        a = i*pi/30
        r = 81 if i%5 else 70
        d.line((921+r*sin(a),185-r*cos(a),921+94*sin(a),185-94*cos(a)),INK,4 if i%5 else 6)
    a = elapsed*pi/30
    d.line((921-18*sin(a),185+18*cos(a),921+75*sin(a),185-75*cos(a)),RED,10)
    d.ellipse((909,173,933,197),RED)


def tree(d, files, active):
    d.polygon([(52,359),(52,405),(112,405),(112,368),(86,368),(80,359)],INK)
    label(d,130,379,'build/',37,face=HEAVY)
    for i,name in enumerate(files):
        x,y = 84+(i//4)*485, 432+(i%4)*44
        d.line((x,y-44,x,y,x+28,y),INK,3)
        if i == 4:
            d.line((280,388,x,388),INK,3)
        if name == active:
            d.rounded_rectangle((x+34,y-19,x+52+22*len(name),y+22),6,RED)
        label(d,x+43,y-2,name,36,face=HEAVY if name==active else MONO)


def shell(im, commands, pulse):
    d = ImageDraw.Draw(im)
    label(d,54,1498,'TERMINAL',33,face=HEAVY)
    d.line((254,1502,1029,1502),INK,4)
    for index,cmd in enumerate(commands[-5:]):
        y = 1564+index*55
        label(d,53,y,'$',39,RED,face=HEAVY)
        if cmd.startswith('timeout'):
            d.rectangle((96,y-20,110+22*len(cmd),y+24),GOLD)
        label(d,103,y,cmd,36)
    if pulse:
        x = min(1014, round(106+font(36).getlength(cmd)))
        d.rectangle((x,y-16,x+16,y+20),RED)


def workspace(elapsed, total, files, event, focus, commands, pulse):
    im = paper()
    d = ImageDraw.Draw(im)
    clock(d,elapsed,elapsed/total)
    tree(d,files,files[-1] if files[-1]=='video.mp4' else event['file'])
    editor(im,event,focus)
    shell(im,commands,pulse)
    return im
