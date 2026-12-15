"""Click through to a delayed copy of the finished frames."""
from ink import *
from editor import dial
from PIL import ImageFilter
from title import opening, rotate_onto, play_button

CLICK = 15.6
LOOP = 17.5
DELAY = 11
VIEW = (738,1312)


def pointer(im, x, y, press):
    # Draw at twice size so even the tip has a clean edge.
    cursor = Image.new('RGBA',(220,268))
    d = ImageDraw.Draw(cursor)
    points = [(15,12),(20,202),(65,162),(102,244),(143,225),(105,145),(169,141)]
    d.polygon(points,PAPER)
    d.line(points+[points[0]],INK,13,joint='curve')
    zoom = 1-.24*max(0,1-abs(press)/.13)
    rotate_onto(im,cursor,x+round(46*zoom),y+round(60*zoom),0,.55*zoom)
    if 0 < press < .24:
        d = ImageDraw.Draw(im)
        r = int(38+press*370)
        d.ellipse((x-r,y-r,x+r,y+r),outline=RED,width=max(1,int(15-press*57)))


def enter(t, minutes, desk):
    page = opening(t,minutes)
    move = ease((t-1.33)/.83)
    pointer(page,mix(1150,534,move),mix(1440,877,move*move),t-2.2)
    if t < 2.23:
        return page
    # Match the teeth of the central play button.
    wipe = Image.new('L',page.size)
    draw = ImageDraw.Draw(wipe)
    for delay, color in [(0,130),(.083,255)]:
        f = clamp((t-2.23-delay)/.38)
        radius = 1510*f*f
        points = []
        for i in range(40):
            a = pi*i/20+t*.65
            r = radius*(1 if i%2 else .82)
            points.append((540+cos(a)*r,885+sin(a)*r))
        draw.polygon(points,color)
    page.paste(RED, (0,0,W,H), wipe.point([255 if n else 0 for n in range(256)]))
    page.paste(desk, (0,0), wipe.point([255 if n==255 else 0 for n in range(256)]))
    return page


def window(frame, elapsed):
    w,h = 794,1516
    player = Image.new('RGBA',(w,h))
    d = ImageDraw.Draw(player)
    chrome(d,w,h,'video.mp4')
    player.paste(frame,(28,102))
    transport(d,50,1462,531,elapsed/20)
    label(d,755,1460,f'00:{int(elapsed):02}',38,PAPER,'rm')
    return player


def playback(t, desk, previous, minutes):
    dt = t-CLICK
    if dt <= 0:
        f = ease((t-14.57)/.9)
        pointer(desk,mix(1100,770,f),mix(1620,558,f),dt)
        return desk
    if t >= LOOP:
        frame = opening(t-LOOP,minutes).resize(VIEW, Image.Resampling.LANCZOS)
        player = window(frame,t-LOOP)
    else:
        player = window(previous,t-DELAY/30)
    f = 1 - (1-clamp(dt/.62))**3
    x,y = mix(760,540,f),mix(558,960,f)
    scale = .06+.94*f+.054*sin(pi*clamp(dt/.62))
    if dt < .62:
        for n in (3,2,1):
            k = max(0,scale-.11*n)
            if k > 0:
                rotate_onto(desk,player,x+n*25,y-n*33,0,k)
    rotate_onto(desk,player,x,y,0,scale)
    if dt < .3:
        pointer(desk,770,558,dt)
    if t > 18.63:
        # The movie fills the screen. Match frame zero on the next beat.
        crop = ease((t-18.63)/1.37)
        factor = 1+(VIEW[0]/W-1)*crop
        if factor <= VIEW[0]/W+.00065:
            return opening(t-LOOP,minutes)
        dx,dy = W*(1-factor)/2,H*(1-factor)/2
        desk = desk.resize((W,H),Image.Resampling.BICUBIC,box=(dx,dy,W-dx,H-dy))
    return desk


def preview(page, name, f, elapsed):
    # Pop the actual output of the three drawing functions off their source.
    if name not in ('title.py', 'editor.py', 'player.py'):
        return
    scale = ease((f-.10)/.19) * ease((.93-f)/.19)
    if scale < .01:
        return
    sticker = Image.new('RGBA',(480,480))
    d = ImageDraw.Draw(sticker)
    if name == 'title.py':
        raw = Image.new('RGBA',(720,576))
        play_button(ImageDraw.Draw(raw), f*2)
        sticker = raw.crop((240,96,720,576))
    elif name == 'editor.py':
        raw = Image.new('RGBA',(1040,308))
        glass = ImageDraw.Draw(raw)
        glass.ellipse((816,80,1026,290),INK)
        glass.ellipse((821,85,1021,285),PAPER)
        dial(glass,elapsed)
        sticker = raw.crop((801,65,1041,305)).resize((480,480))
    else:
        raw = Image.new('RGBA',(360,360))
        pointer(raw,166,158,f-.49)
        sticker = raw.resize((480,480))
    small = sticker.getchannel('A').resize((120,120))
    edge = small.filter(ImageFilter.MaxFilter(9)).resize((480,480))
    border = Image.new('RGBA',sticker.size,PAPER)
    border.putalpha(edge)
    border.alpha_composite(sticker)
    size = scale * (1+.13*sin(10*pi*(f-.19))*ease((.54-f)/.22))
    if name == 'editor.py':
        rotate_onto(page,border,808,1050,0,size*.84)
    else:
        rotate_onto(page,border,802,1050,13-24*f,size)
