"""A player inside a player, turning like the shutter of a camera."""
from ink import *
from pathlib import Path


@lru_cache(4)
def cover(minutes):
    im = paper()
    d = ImageDraw.Draw(im)
    triangle(d, 92, 50, 16, RED)
    label(d, 122, 47, 'video.mp4', 31)
    label(d, 989, 47, '00:20', 31, anchor='rm')
    d.line((53,90,1027,90),INK,4)
    headline(im, (48,120), 'THIS VIDEO', 984, 232)
    headline(im, (57,385), 'IS A TIME-LAPSE OF', 966, 82, spacing=-6)
    headline(im, (54,1298), 'GPT-6 MAKING', 972, 139)
    headline(im, (49,1464), 'THIS VIDEO.', 982, 218, RED)
    d.line((53,1723,1027,1723),INK,4)
    label(d, 540, 1781, f'{minutes} minutes, real commands.', 53, INK, 'mm', HEAVY)
    for n in range(91):
        x = 90+n*10
        d.line((x,1854 if n%5 else 1841,x,1879),INK,3)
    return im


@lru_cache(1)
def proof():
    # The picture behind the play button is the code that draws it.
    im = Image.new('RGB', (960,1100), INK)
    draw = ImageDraw.Draw(im)
    lines = Path(__file__).read_text().splitlines()
    for i, line in enumerate(lines[37:]):
        label(draw, 15, 18+i*34, str(i+38), 25, GREY)
        label(draw, 70, 18+i*34, line, 27, (PAPER,MINT,GOLD,PAPER)[i%4])
    return im


def play_button(d, t):
    cx, cy = 480, 336
    points = []
    for i in range(40):
        angle = pi*i/20 + pi*t/5
        r = (178 if i%2 else 146) * (1+.055*cos(t*4*pi/5))
        points.append((cx+r*cos(angle),cy+r*sin(angle)))
    d.polygon(points, RED)
    triangle(d, cx, cy, 82, INK)


def rotate_onto(im, layer, x, y, degrees, scale=1):
    if scale != 1:
        layer = layer.resize((round(layer.width*scale),round(layer.height*scale)),Image.Resampling.BICUBIC)
    part = layer.rotate(degrees, resample=Image.Resampling.BILINEAR, expand=True)
    im.paste(part,(x-part.width//2,y-part.height//2),part)


def opening(t, minutes):
    page = cover(minutes).copy()
    angle = 4.2*cos(2*pi*t/2.5)
    for depth in (2,1,0):
        pane = Image.new('RGBA', (960,630))
        d = ImageDraw.Draw(pane)
        chrome(d,960,630,'video.mp4', (RED, PAPER, RED)[depth])
        if depth == 2:
            offset = int(408*t/2.5)%408
            pane.paste(proof().crop((11,offset,949,offset+448)),(11,101))
            play_button(d,t)
        else:
            rotate_onto(pane,inner,480,331,-2*angle,0.689)
        transport(d,42,584,873,(t/20+.21*depth)%1)
        inner = pane
    rotate_onto(page,pane,540,885,angle)
    return page


if __name__ == '__main__':
    import sys
    opening(0,int(sys.argv[1])).save('build/cover.png')
