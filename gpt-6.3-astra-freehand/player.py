"""The player contains the film that contains the player."""
from functools import lru_cache
from math import pi, sin, cos
from PIL import Image, ImageDraw
from ink import W,H,ink,jet,white,grey,lime,lilac,pink,heavy,backdrop,box,play,pointer,text,ease


def counter(frame):
    return f'00:{frame//30:02}.{frame%30:02}'


def player(film, frame, w=432):
    h = round(w*H/W)
    shell = Image.new('RGBA', (w+24,h+126))
    d = ImageDraw.Draw(shell)
    box(d,(0,0,w+23,h+125),lime,28)
    box(d,(7,62,w+16,h+118),jet,21)
    play(d,23,31,13,jet)
    text(d,60,42,'video.mp4',30,jet)
    for x in [w-76,w-45,w-14]:
        d.ellipse((x-7,24,x+7,38),jet)
    shell.paste(film.resize((w,h),Image.Resampling.BILINEAR),(12,67))
    y = h+92
    for x in [24,37]:
        d.rectangle((x,y-10,x+6,y+10),white)
    text(d,60,y+8,counter(frame),22,white)
    x = round(193+(w-200)*frame/600)
    box(d,(193,y-3,w-6,y+3),'#5A546A',3)
    box(d,(193,y-3,x+1,y+3),lime,3)
    d.ellipse((x-7,y-7,x+7,y+7),lime)
    return shell


def center(base, card, x, y, angle=0):
    if abs(angle) > .1:
        card = card.rotate(angle, Image.Resampling.BILINEAR, expand=True)
    base.paste(card,(round(x-card.width/2),round(y-card.height/2)),card)


@lru_cache(None)
def face(minutes):
    im = backdrop().copy()
    d = ImageDraw.Draw(im)
    for i,c in enumerate([pink,lilac,lime]):
        play(d,68+i*17,111,21,c)
    text(d,164,124,'video.mp4',39)
    text(d,1007,123,'/ 00:20',34,grey,anchor='rs')
    d.line((69,168,1011,168),'#524963',2)
    text(d,62,294,'This video is a',111,white,heavy)
    text(d,62,404,'time-lapse of',111,white,heavy)
    text(d,62,520,'GPT-6.3 Astra',118,lilac,heavy)
    text(d,62,631,'making',94,white,heavy)
    box(d,(459,543,1013,659),lime,11)
    text(d,476,631,'this video.',94,ink,heavy)
    text(d,69,734,f'{minutes} minutes, real commands.',45,white)
    return im


@lru_cache(None)
def echo(i):
    # A fan of displaced window frames, like a deck of cards.
    card = Image.new('RGBA',(456,894))
    d = ImageDraw.Draw(card)
    accent = [lilac,pink,'#966BFE','#8263CD','#6844B6','#604398','#503777'][i]
    box(d,(0,0,455,893),ink,29,accent,5)
    box(d,(0,0,455,61),accent,25)
    d.rectangle((0,34,455,61),accent)
    play(d,23,31,13,jet)
    text(d,60,42,'video.mp4',30,jet)
    for x in [342,373,404]:
        d.ellipse((x,24,x+14,38),jet)
    for j in range(17):
        d.line((19,97+j*44,435,97+j*44),'#34284F',2)
    return card


def opening(frame, minutes):
    im = face(minutes).copy()
    d = ImageDraw.Draw(im)
    text(d,830,123,counter(frame),34,lime,anchor='rs')
    phase = frame*pi/33
    for i in range(6,-1,-1):
        a = (i+1)*(5.8+2.5*sin(phase-.28*i+1.6))
        center(im,echo(i),540,1322,a*(-1)**i)
    # The front window opens on the very first frame. Once it is
    # square to camera, we can push straight through it on the last beat.
    drift = 1-ease(frame/42)
    canvas = im.copy() if not frame else cover(minutes)
    for _ in range(3 if not frame else 1):
        p = player(canvas,0)
        canvas = im.copy()
        center(canvas,p,540,1319+15*sin(phase)*drift,3*cos(phase)*drift)
    pointer(canvas,878-119*ease((frame-32)/34),1540-218*ease((frame-32)/34),
            (frame-69)/12,1.22-.19*sin(pi*ease((frame-66)/8)))
    return canvas


@lru_cache(None)
def cover(minutes):
    return opening(0,minutes)
