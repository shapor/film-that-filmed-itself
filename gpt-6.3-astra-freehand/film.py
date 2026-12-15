"""Cut a 20 second silent loop. Replay the opening inside the final shot."""
from functools import lru_cache
from math import pi, sin
from subprocess import Popen, PIPE
import sys
from PIL import Image, ImageDraw
from editor import Timeline
from ink import H,W,jet,lime,ease,play,pointer
from player import opening, player, center, cover
from record import root, out

cut = Timeline()
print(f'Log cutoff: {cut.duration:.1f}s, caption: {cut.minutes} minutes',flush=True)


def reveal(f):
    im = opening(f,cut.minutes)
    if f < 70:
        return im
    over = cut.frame(f)
    p = ease((f-70)/11)
    x,y = 759,1322
    r = int(1450*p)
    rect = (max(x-r,0), max(y-r,0), min(x+r,W), min(y+r,H))
    im.paste(over.crop(rect),rect[:2])
    ImageDraw.Draw(im).rectangle((x-r,y-r,x+r,y+r),outline=lime,width=10)
    return im


@lru_cache(None)
def desk():
    return cut.frame(462)


def premiere(f):
    # Open the file and wait on the poster until the second click.
    im = desk().copy()
    grow = ease((f-467)/21)
    zoom = ease((f-568)/31)
    if grow:
        im = Image.blend(im,Image.new('RGB',im.size,jet),.75*grow)
        n = min(69,max(0,f-526))
        movie = opening(n,cut.minutes) if n else cover(cut.minutes).copy()
        if f<526:
            d = ImageDraw.Draw(movie)
            d.ellipse((417,837,663,1083),lime,jet,9)
            play(d,504,960,65,jet)
        w = 778
        card = player(movie,n,w)
        if grow < 1:
            card = card.resize((max(1,round(card.width*grow)),max(1,round(card.height*grow))))
        center(im,card,319+221*grow,610+350*grow)
    if zoom:
        # The inner 432px viewport is itself inside a 778px player.
        # Sample it at full resolution as it fills the outer screen.
        target = 778*432/W
        scale = (W/target)**zoom
        cy = 960 + 266*zoom
        im = im.transform(im.size,Image.Transform.AFFINE,
             (1/scale,0,540-540/scale,0,1/scale,cy-960/scale),Image.Resampling.BILINEAR)
        w = round(target*scale)
        inner = cover(cut.minutes).resize((w,round(w*H/W)),Image.Resampling.LANCZOS)
        im.paste(inner,(round(540-w/2),round(960+(1226-cy)*scale-inner.height/2)))
    if f<553:
        here = ease((f-489)/34)
        away = ease((f-526)/27)
        pointer(im,319+208*here+643*away,610+350*here+354*away,
                (f-(462 if f<500 else 524))/12,1-.15*sin(pi*ease((f-521)/7)))
    return im


def frame(f):
    if f < 81:
        return reveal(f)
    if f >= 462:
        return premiere(f)
    im = cut.frame(f)
    if f>=428:
        p = ease((f-428)/30)
        pointer(im,1110-791*p,1550-940*p-260*sin(p*pi))
    return im


def render(destination):
    options = ['ffmpeg','-loglevel','error','-y','-f','rawvideo',
               '-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-',
               '-an','-threads','4','-pix_fmt','yuv420p','-c:v','libopenh264',
               '-profile:v','high','-rc_mode','bitrate','-b:v','3050k',
               '-g','90','-movflags','+faststart',str(destination)]
    with Popen(options,stdin=PIPE) as encoder:
        for f in range(600):
            encoder.stdin.write(frame(f).tobytes())
            if not f%60:
                print(f,flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('encode failed')
    print(destination.stat().st_size,'bytes')


if __name__ == '__main__':
    if 'proof' in sys.argv:
        print('minutes',cut.minutes, 'saves',cut.saves)
        for n in (99,155,226,309,391,455,579,599):
            frame(n).save(root/f'proof{n}.png')
        assert frame(0).tobytes() == frame(599).tobytes()
    else:
        render((out if 'final' in sys.argv else root)/'video.mp4')
