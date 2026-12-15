"""Rasterize each saved source once. Move the viewport over real lines."""
from ink import *
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Comment, Name, String, Number, Keyword, Operator

ROW = 46
CELL = 21
THEME = [(Comment,GRAY),(Keyword,PINK),(String,MINT),(Number,YELLOW),
         (Name.Function,BLUE),(Name.Builtin,'#9edfff'),(Operator,PINK)]

def syntax(kind):
    return next((rgb for family,rgb in THEME if kind in family),WHITE)

@lru_cache(8)
def sheet(source):
    lines = source.splitlines()
    h = ROW * (len(lines)+1)
    page = Image.new('RGBA',(1050,h))
    strip = Image.new('RGB',(56,h),DARK)
    d = ImageDraw.Draw(strip)
    row = col = 0
    for kind,token in lex(source,PythonLexer(stripnl=False)):
        color = syntax(kind)
        for i,word in enumerate(token.split('\n')):
            if i:
                col = 0
                row += 1
            if word.strip():
                if len(word)==7 and word[0]=='#' and kind in String:
                    left = (col+10)*CELL
                    top = ROW*row+4
                    ImageDraw.Draw(page).rounded_rectangle(
                        (left,top,left+36,top+36),9,word,WHITE,2)
                label(page,(col*CELL,ROW*row+21),word,35,color)
                left = 2+col
                d.rectangle((left,row*ROW,left+len(word),row*ROW+30),color)
            col += len(word)
    strip = strip.resize((56,min(len(lines)*6,664)),Image.Resampling.BOX)
    return page,strip

@lru_cache(32)
def shell(name,w,h):
    im = window(w,h,BLUE,DARK)
    label(im,(156,38),name,36,BLACK,BOLD)
    label(im,(w-40,38),'<>',36,BLACK,BOLD,'rm')
    return im

def editor(name,source,focus,w=978,h=846,pan=0):
    im = shell(name,w,h).copy()
    page,strip = sheet(source)
    d = ImageDraw.Draw(im)
    view = h-112
    lines = source.splitlines()
    n = len(lines)
    cur = min(n-1,round(focus))
    offset = min(max(0,ROW*n-view),max(0,round(ROW*focus-view*.64)))
    cy = 94+cur*ROW-offset
    d.rectangle((8,cy-1,w-88,cy+ROW),'#3c3944')
    d.rectangle((9,cy-1,16,cy+ROW),YELLOW)
    for k in range(offset//ROW,min(n,(offset+view)//ROW+1)):
        y = 114+k*ROW-offset
        if 97<=y<h-25:
            label(im,(82,y),str(k+1),26,YELLOW if k==cur else GRAY,MONO,'rm')
    x = int(pan*CELL)
    stamp(im,page.crop((x,offset,x+w-194,offset+view)),104,94)
    caret = min(w-105,104+len(lines[cur])*CELL-x)
    d.rectangle((caret,cy+3,caret+9,cy+40),YELLOW)
    stamp(im,strip,w-74,104)
    sy = 104+round(offset*strip.height/(n*ROW))
    sh = min(strip.height,round(view*strip.height/(n*ROW)))
    d.rectangle((w-80,sy,w-14,sy+sh),outline=WHITE,width=2)
    return im
