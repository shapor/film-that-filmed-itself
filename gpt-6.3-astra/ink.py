"""The type and paper shared by the desktop and the movie."""
from functools import lru_cache
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 30
BLACK = '#17161b'
DARK = '#222128'
WHITE = '#fffbed'
PAPER = '#fff6d9'
YELLOW = '#ffda22'
BLUE = '#b7a1ff'
PINK = '#ff91bd'
MINT = '#9ee7b5'
GRAY = '#aaa6b3'
MONO = 'SourceCodePro-Semibold.otf'
BOLD = 'SourceCodePro-Bold.otf'
HEAD = 'Montserrat-ExtraBold.otf'
HEAVY = 'Montserrat-Black.otf'
ITALIC = 'NimbusRoman-BoldItalic.otf'
TAU = 2 * pi

def clamp(x):
    return min(1,max(0,x))

def ease(x):
    x = clamp(x)
    return x*x*(3-2*x)

def spring(x):
    return 1 + (1-3.7*clamp(x))*(clamp(x)-1)**3

@lru_cache(None)
def font(face,size):
    return ImageFont.truetype(face, size, layout_engine=ImageFont.Layout.BASIC)

def label(im,xy,s,size=32,fill=BLACK,face=MONO,anchor='lm'):
    ImageDraw.Draw(im).text(xy,s,font=font(face,size),fill=fill,anchor=anchor)

@lru_cache(128)
def display(s,w,h,face,fill,spacing):
    f = font(face,220)
    mask = Image.new('L',(5500,400))
    d = ImageDraw.Draw(mask)
    x = 20
    for char in s:
        d.text((x,260),char,fill=255,font=f,anchor='ls')
        x += f.getlength(char)+spacing+(24 if char==" " else 0)
    a = mask.crop(mask.getbbox()).resize((w,h),Image.Resampling.LANCZOS)
    out = Image.new('RGBA',a.size,fill)
    out.putalpha(a)
    return out

def title(im,s,x,y,w,h,face=HEAVY,fill=BLACK,spacing=-11):
    patch = display(s,w,h,face,fill,spacing)
    im.paste(patch,(x,y),patch)

def stamp(im,patch,x,y):
    im.paste(patch,(round(x),round(y)),patch if patch.mode=='RGBA' else None)

def rotate(im,angle):
    return im.rotate(angle, Image.Resampling.BICUBIC, expand=True)

def place(im,patch,x,y,angle=0):
    if angle: patch = rotate(patch,angle)
    stamp(im,patch,x-patch.width/2,y-patch.height/2)

def play(d,x,y,r,fill):
    d.polygon([(x-r*.55,y-r),(x+r,y),(x-r*.55,y+r)],fill)

@lru_cache(1)
def arrow():
    im = Image.new('RGBA',(410,500))
    d = ImageDraw.Draw(im)
    path = [(30,20),(350,259),(216,272),(288,411),
            (202,452),(132,310),(30,413),(30,20)]
    d.line([(x+18,y+24) for x,y in path],BLACK,45,joint='curve')
    d.polygon(path,WHITE)
    d.line(path,BLACK,36,joint='curve')
    return im.resize((137,167),Image.Resampling.LANCZOS)

def cursor(im,x,y,click=0):
    a = arrow()
    if click:
        d = ImageDraw.Draw(im)
        for i in range(8):
            c,s = cos(i*TAU/8),sin(i*TAU/8)
            near = 28+click*80
            far = 78+click*30
            d.line((x+near*c,y+near*s,x+far*c,y+far*s),BLACK,10)
        k = 1-.18*sin(pi*click)
        a = a.resize((int(137*k),int(167*k)))
    stamp(im,a,x-9,y-7)

def window(w,h,bar,body,bar_h=77):
    im = Image.new('RGBA',(w+16,h+16))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((13,14,w+14,h+14),25,BLACK)
    d.rounded_rectangle((0,0,w,h),25,body,BLACK,7)
    d.rounded_rectangle((0,0,w,bar_h),25,bar,BLACK,7)
    d.rectangle((7,bar_h//2,w-7,bar_h-1),bar)
    d.line((0,bar_h,w,bar_h),BLACK,6)
    for i in range(3):
        x = 39+i*34
        d.ellipse((x-10,bar_h//2-10,x+10,bar_h//2+10),BLACK)
    return im

@lru_cache(1)
def paper():
    im = Image.new('RGB',(W,H),YELLOW)
    d = ImageDraw.Draw(im)
    for x in range(0,W,30):
        for y in range(0,H,30):
            d.ellipse((x,y,x+3,y+3),'#d8b61e')
    return im
