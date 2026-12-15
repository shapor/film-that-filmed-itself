"""Decode actual encoded frames, then draw a contact sheet for a text terminal."""
import subprocess, sys
from pathlib import Path
from PIL import Image

base = Path(__file__).parent
movie = sys.argv[1]
frames = [int(n) for n in sys.argv[2:]]
select = '+'.join(f'eq(n\\,{n})' for n in frames)
subprocess.run(['ffmpeg','-v','error','-y','-threads','2','-i',movie,
                '-vf','select='+select,'-fps_mode','vfr','-threads','2',str(base/'shot%02d.png')],check=True)
for i in range(0,len(frames),3):
    sheets = []
    for j,n in enumerate(frames[i:i+3],i+1):
        im = Image.open(base/f'shot{j:02}.png').convert('L').resize((50,48))
        sheets.append([''.join(' .:;/+*#%@'[min(9,im.getpixel((x,y))//20)] for x in range(im.width)) for y in range(im.height)])
    print(frames[i:i+3])
    for row in zip(*sheets):
        print(' | '.join(row))
