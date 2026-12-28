"""Generate the original MVA PNG and Windows ICO from the same two-view design."""
from pathlib import Path
from PIL import Image, ImageDraw
root=Path(__file__).resolve().parents[1]
scale=4
im=Image.new('RGBA',(256*scale,256*scale))
d=ImageDraw.Draw(im)
def rect(b,r,fill=None,outline=None,width=1):
    d.rounded_rectangle(tuple(int(x*scale) for x in b),radius=r*scale,fill=fill,outline=outline,width=width*scale)
def line(points,color,width):
    d.line([(int(x*scale),int(y*scale)) for x,y in points],fill=color,width=width*scale,joint='curve')
def circle(x,y,r,fill=None,outline=None,width=1):
    d.ellipse(tuple(int(z*scale) for z in (x-r,y-r,x+r,y+r)),fill=fill,outline=outline,width=width*scale)
rect((4,4,252,252),42,fill='#102b3d')
for x in (23,142):
    rect((x,39,x+91,167),12,outline='#8de7dd',width=8)
    rect((x+19,54,x+72,149),5,outline='#2dd4bf',width=6)
    c=x+45.5
    circle(c,74,8,outline='#f5f8ff',width=6)
    line([(c,85),(c,115)],'#f5f8ff',6)
    line([(c-17,102),(c,85),(c+17,102)],'#f5f8ff',6)
    line([(c-12,138),(c,115),(c+12,138)],'#f5f8ff',6)
line([(68,167),(68,210),(188,210),(188,167)],'#8de7dd',8)
line([(128,210),(128,230)],'#8de7dd',8)
circle(128,210,12,fill='#2dd4bf')
folder=root/'assets';folder.mkdir(exist_ok=True)
im=im.resize((256,256),Image.Resampling.LANCZOS)
im.save(folder/'mva-logo.png')
im.save(folder/'mva.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
