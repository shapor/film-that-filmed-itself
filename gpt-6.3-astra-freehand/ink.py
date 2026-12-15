"""Shared typography and vector marks for the two screens."""
from functools import lru_cache
from math import cos, pi, sin
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
ink, panel, jet = '#100E1A', '#211D31', '#0B0912'
white, grey, wire = '#FAF8F2', '#A39DBA', '#443B5A'
lime, lilac, pink, peach = '#D1FF48', '#BBA3FF', '#FF82B8', '#FFBD83'
fonts = '/usr/share/fonts/'
mono = fonts + 'adwaita-mono-fonts/AdwaitaMono-Bold.ttf'
plain = mono.replace('Bold', 'Regular')
heavy = fonts + 'julietaula-montserrat-fonts/Montserrat-ExtraBold.otf'


def ease(x):
    x = max(0, min(1, x))
    return x*x*(3-2*x)


@lru_cache(None)
def font(size, face=mono):
    return ImageFont.truetype(face, size)


def text(d, x, y, s, size, fill=white, face=mono, anchor='ls'):
    d.text((x, y), s, font=font(size, face), fill=fill, anchor=anchor)


def box(d, xy, color, radius=0, edge=None, width=2):
    d.rounded_rectangle(xy, radius, color, edge, width)


def play(d, x, y, s, color):
    d.polygon([(x,y-s), (x+1.6*s,y), (x,y+s)], color)


def pointer(im, x, y, hit=-1, scale=1):
    # Oversample the edges of the arrow, including the offset shadow.
    p = Image.new('RGBA', (720,720))
    d = ImageDraw.Draw(p)
    if 0 <= hit < 1:
        r = 20 + 76*ease(hit)
        for j in range(8):
            a = j*pi/4
            v = [r, r+28*sin(pi*hit)]
            d.line([(280+t*2*cos(a),280+t*2*sin(a)) for t in v], lime, 9)
    arrow = [(0,0),(8,113),(36,88),(58,134),(84,121),(62,76),(99,72),(0,0)]
    for shift, color in [(7,jet),(0,lime)]:
        pts = [(280+2*(i+shift),280+2*(j+shift)) for i,j in arrow]
        d.polygon(pts, color)
        d.line(pts, jet, 10, joint='curve')
    n = round(360*scale)
    p = p.resize((n,n), Image.Resampling.LANCZOS)
    im.paste(p, (round(x-140*scale),round(y-140*scale)),p)


@lru_cache(None)
def backdrop():
    glow = Image.new('L', (135,240))
    d = ImageDraw.Draw(glow)
    d.ellipse((21,111,119,217), 210)
    glow = glow.filter(ImageFilter.GaussianBlur(33)).resize((W,H))
    base = Image.composite(Image.new('RGB',(W,H),'#6141A1'), Image.new('RGB',(W,H),ink), glow)
    d = ImageDraw.Draw(base)
    for x in range(12,W,48):
        for y in range(16,H,48):
            d.ellipse((x,y,x+3,y+3), '#39324A' if y<850 else '#645688')
    return base
