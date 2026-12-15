# Portrait insert for face videos: photo + green name bar + years + small credit line.
# usage: portrait_gfx.py <out.png> <photo> "<NAME>" "<years>" "<credit>"
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
out, photo, name, years, credit = sys.argv[1:6]
FD='/home/claude/fonts/'; G=(11,123,69,255); WH=(255,255,255,255); G3=(207,230,218,255)
PW, PH, P = 280, 350, 9
def mont(s,w='SemiBold'):
    f=ImageFont.truetype(FD+'Montserrat.ttf',s); f.set_variation_by_name(w); return f
anton=lambda s: ImageFont.truetype(FD+'Anton.ttf',s)
im=Image.open(photo).convert('RGB')
im=ImageOps.fit(im,(PW,PH),Image.LANCZOS,centering=(0.5,0.3))
W=PW+2*P
cf=mont(14,'Medium'); _d=ImageDraw.Draw(Image.new('RGBA',(1,1))); lines=['']
for w in credit.split():
    t=(lines[-1]+' '+w).strip()
    if _d.textlength(t,font=cf)<=W-20: lines[-1]=t
    else: lines.append(w)
H=PH+2*P+118+8+19*len(lines)
c=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(c)
d.rectangle([0,0,W,PH+2*P],fill=WH); c.paste(im,(P,P))
d.rectangle([0,PH+2*P,W,PH+2*P+78],fill=G)
nf=anton(42)
while d.textlength(name,font=nf)>W-36: nf=anton(nf.size-2)
d.text((18,PH+2*P+8),name,font=nf,fill=WH)
d.rectangle([0,PH+2*P+78,W,PH+2*P+118],fill=WH); d.text((18,PH+2*P+84),years,font=mont(24),fill=G)
y0=PH+2*P+118; d.rectangle([0,y0,W,H],fill=(0,0,0,150))
for i,l in enumerate(lines): d.text((10,y0+4+19*i),l,font=cf,fill=G3)
c.save(out); print(c.size)
