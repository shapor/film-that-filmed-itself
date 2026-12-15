"""Ink, paper, and type for a 9:16 print."""
from functools import lru_cache
from math import cos, pi, sin
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
PAPER = '#F6F1DE'
INK = '#161619'
RED = '#FF4824'
GOLD = '#FFD75C'
MINT = '#92E5CF'
LILAC = '#C7B0FF'
GREY = '#918F89'
DARK = '#302F34'
MONO = 'adobe-source-code-pro-fonts/SourceCodePro-Semibold.otf'
HEAVY = MONO.replace('Semibold', 'Black')
FACE = 'urw-base35/NimbusSans-Bold.otf'


def clamp(x):
    return min(1, max(0, x))


def ease(x):
    x = clamp(x)
    return x*x*(3 - 2*x)


def mix(a, b, x):
    return round(a + (b-a)*x)


@lru_cache(None)
def font(size, face=MONO):
    return ImageFont.truetype('/usr/share/fonts/' + face, size)


def label(draw, x, y, text, size=34, color=INK, anchor='lm', face=MONO):
    draw.text((x, y), text, color, font(size, face), anchor)


@lru_cache(48)
def type_mask(text, width, height, spacing, face):
    # Optical spacing for very large, tightly set headlines.
    f = font(260, face)
    sheet = Image.new('L', (round(f.getlength(text))+600, 480))
    d = ImageDraw.Draw(sheet)
    x = 50
    for char in text:
        d.text((x, 330), char, 255, f, 'ls')
        x += f.getlength(char) + spacing
    return sheet.crop(sheet.getbbox()).resize((width, height), Image.Resampling.LANCZOS)


def headline(im, xy, text, w, h, color=INK, spacing=-11, face=FACE):
    mask = type_mask(text, w, h, spacing, face)
    im.paste(color, xy, mask)


def cross(d, x, y, r=11, color=INK):
    d.line((x-r, y, x+r, y), color, 3)
    d.line((x, y-r, x, y+r), color, 3)


def triangle(d, x, y, r, color):
    d.polygon([(x-r*.67,y-r), (x+r,y), (x-r*.67,y+r)], color)


def chrome(d, w, h, title, color=RED):
    d.rounded_rectangle((1, 1, w-2, h-2), 21, INK)
    d.rounded_rectangle((6, 6, w-7, 90), 16, color)
    d.rectangle((6, 52, w-7, 90), color)
    label(d, 28, 46, title, 41, face=HEAVY)
    d.line((w-157,58,w-127,58), INK, 5)
    d.rectangle((w-106,33,w-80,59), outline=INK,width=5)
    for i in (-1,1):
        d.line((w-58,46+i*13,w-32,46-i*13), INK, 6)


def paper():
    page = Image.new('RGB', (W,H), PAPER)
    d = ImageDraw.Draw(page)
    for x in (46, W-46):
        for y in (50, H-50):
            cross(d,x,y)
    return page


def transport(d, x, y, width, progress):
    for offset in (-6,6):
        d.line((x+offset,y-13,x+offset,y+13), PAPER, 7)
    left, right = x+43, x+width
    d.line((left,y,right,y), '#656569', 6)
    head = mix(left, right, progress)
    d.line((left,y,head,y), RED, 6)
    d.ellipse((head-11,y-11,head+11,y+11), RED)
