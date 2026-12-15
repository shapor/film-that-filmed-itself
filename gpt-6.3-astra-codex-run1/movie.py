"""Render the session, then play it inside itself."""
import sys
from desktop import *

FRAMES = 20 * FPS
OPEN = FRAMES - PERIOD
events = history()
minutes = max(1,round(events[-1]['elapsed']/60))

def playback(n,background):
    # The picture in the player is the same RGB frame as the opening.
    frame = max(0,n-OPEN)
    picture = opening(frame,minutes)
    lift = spring((n-492)/27)
    zoom = ease((n-565)/35)
    if n<OPEN:
        picture = Image.blend(picture,Image.new('RGB',(W,H),BLACK),.25)
        d = ImageDraw.Draw(picture)
        d.ellipse((387,807,693,1113),BLACK)
        play(d,540,960,90,YELLOW)
    pane = player(picture,740,frame/FRAMES,n<OPEN)
    scale = (.11+.89*lift)*(1-zoom)+W/740*zoom
    size = (round(pane.width*scale),round(pane.height*scale))
    pane = pane.resize(size,Image.Resampling.LANCZOS)
    x = 783-243*lift+8*scale
    y = 586+374*lift+3*scale
    shadow = Image.new('RGB',(W,H),BLACK)
    im = Image.blend(background,shadow,.45*lift)
    place(im,pane,x,y,-8*(1-lift))
    if n<536:
        c = ease((n-490)/29)
        out = ease((n-522)/14)
        cursor(im,866-300*c+610*out,582+406*c+410*out,
               clamp((n-520)/9)%1)
    return im

def draw(n):
    if n<82: return opening(n,minutes)
    if n<107:
        offset = round(H*ease((n-82)/25))
        im = Image.new('RGB',(W,H))
        stamp(im,opening(n,minutes),0,-offset)
        stamp(im,desktop(events,n),0,H-offset)
        return im
    if n<492:
        im = desktop(events,n)
        if n>=437:
            p = ease((n-437)/41)
            cursor(im,1110-244*p-110*sin(pi*p),1700-1118*p,
                   (n-477)%8/8 if n>=477 else 0)
        return im
    return playback(n,desktop(events,491))

def render():
    for n in range(FRAMES):
        sys.stdout.buffer.write(draw(n).tobytes())

def contact(frames):
    w,h = 315,560
    grid = Image.new('RGB',(w*4,h*((len(frames)+3)//4)))
    for k,n in enumerate(frames):
        shot = draw(n).resize((w,h),Image.Resampling.LANCZOS)
        stamp(grid,shot,k%4*w,k//4*h)
    grid.save('contact.png')

if __name__=='__main__':
    if sys.argv[1:]:
        contact([int(n) for n in sys.argv[1:]])
    else:
        render()
