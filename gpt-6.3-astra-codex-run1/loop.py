"""The last player grows until its picture is the first frame."""
from editor import *

PERIOD = 78

def player(frame, width, progress, paused=False):
    height = round(width*H/W)
    im = window(width+30,height+158,WHITE,BLACK,77)
    d = ImageDraw.Draw(im)
    label(im,(width//2+25,38),'video.mp4',34,BLACK,BOLD,'mm')
    d.line((width-30,29,width-10,49),BLACK,5)
    d.line((width-30,49,width-10,29),BLACK,5)
    stamp(im,frame.resize((width,height),Image.Resampling.LANCZOS),(15),84)
    y = height+120
    if paused:
        play(d,46,y,19,WHITE)
    else:
        for x in [34,49]: d.rectangle((x,y-14,x+8,y+14),WHITE)
    d.rounded_rectangle((92,y-4,width-56,y+4),4,'#716d77')
    x = 92+round((width-148)*progress)
    d.rounded_rectangle((92,y-4,x,y+4),4,YELLOW)
    d.ellipse((x-10,y-10,x+10,y+10),YELLOW)
    for dx in (-1,1):
        for dy in (-1,1):
            a,b = width-9+dx*15,y+dy*15
            d.line((a-dx*10,b,a,b,a,b-dy*10),WHITE,4)
    return im

@lru_cache(3)
def cover(minutes):
    im = paper().copy()
    title(im,'This video',54,69,972,158)
    title(im,'is a time-lapse of',83,250,914,126,ITALIC,spacing=-5)
    title(im,'GPT-6.3 Astra',58,402,964,110,HEAD,spacing=-12)
    title(im,'making this video.',65,537,941,121,ITALIC,spacing=-6)
    band = Image.new('RGBA',(895,119))
    ImageDraw.Draw(band).rounded_rectangle((0,0,893,117),23,BLACK)
    title(band,f'{minutes} minutes, real commands.',37,31,818,58,HEAD,YELLOW,-7)
    return im,rotate(band,2.7)

@lru_cache(1)
def wings():
    from pathlib import Path
    back = editor('ink.py',Path('ink.py').read_text(),45,646,782)
    front = editor('loop.py',Path('loop.py').read_text(),17,646,782)
    ImageDraw.Draw(back).rounded_rectangle((7,7,639,73),14,MINT)
    for x in (39,73,107):
        ImageDraw.Draw(back).ellipse((x-10,28,x+10,48),BLACK)
    label(back,(156,38),'ink.py',36,BLACK,BOLD)
    return back,front

def spread(minutes,phase):
    base,band = cover(minutes)
    im = base.copy()
    a,b = wings()
    k = sin(phase)
    c = cos(phase)
    place(im,a,430+40*k,1152+46*c,13+6*k)
    place(im,b,654-36*c,1178+42*k,-13-6*c)
    return im

def foreground(im,minutes,picture,phase):
    k = sin(phase)
    c = cos(phase)
    pane = player(picture,448,.06+.05*k)
    place(im,pane,540+18*k,1200-12*c,-4+5*k)
    place(im,cover(minutes)[1],540,1721)
    cursor(im,727+88*c,1341+80*k,clamp((phase-2.6)*2)%1 if 2.6<phase<3.1 else 0)
    return im

@lru_cache(2)
def tunnel(minutes):
    base = spread(minutes,0)
    inner = base
    for _ in range(5):
        inner = foreground(base.copy(),minutes,inner,0)
    return inner

def opening(frame,minutes):
    phase = TAU*frame/PERIOD
    return foreground(spread(minutes,phase),minutes,tunnel(minutes),phase)
