# MorningShow2Grow Sprach-/Bild-Clips: Grafik-Ebenen (PIL). Entwurf fuer Standbilder.
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
W,H=1080,1920; G=(11,123,69,255); G2=(56,146,106,255); G3=(207,230,218,255); WH=(255,255,255,255); INK=(16,32,26,255)
FD='/home/claude/fonts/'; A='/home/claude/intro/'
def mont(s,w='Bold'):
    f=ImageFont.truetype(FD+'Montserrat.ttf',s); f.set_variation_by_name(w); return f
def monti(s,w='Medium Italic'):
    f=ImageFont.truetype(FD+'Montserrat-Italic.ttf',s); f.set_variation_by_name(w); return f
anton=lambda s: ImageFont.truetype(FD+'Anton.ttf',s)
def wrap(d,txt,f,maxw):
    out=['']
    for w in txt.split():
        t=(out[-1]+' '+w).strip()
        if d.textlength(t,font=f)<=maxw or not out[-1]: out[-1]=t
        else: out.append(w)
    return out

def photo_bg(path,focus=(0.5,0.35),zoom=1.0,dx=0.0):
    """Bild fuellt 1080x1920. Querformat/Dokument: unscharfer Hintergrund + Bild weiss gerahmt in der Mitte."""
    im=Image.open(path).convert('RGB'); r=im.width/im.height
    if r<0.8:  # Hochformat-Foto: vollflaechig
        bw,bh=int(W*zoom),int(H*zoom)
        f=ImageOps.fit(im,(bw,bh),Image.LANCZOS,centering=focus)
        x=int((bw-W)/2+dx*(bw-W)/2); y=int((bh-H)/2)
        return f.crop((x,y,x+W,y+H))
    bg=ImageOps.fit(im,(W//4,H//4),Image.BILINEAR).filter(ImageFilter.GaussianBlur(10)).resize((W,H))
    bg=Image.blend(bg,Image.new('RGB',(W,H),(6,40,24)),0.45)
    iw=int(980*zoom); ih=int(iw/r); f=im.resize((iw,ih),Image.LANCZOS)
    c=Image.new('RGB',(iw+20,ih+20),'white'); c.paste(f,(10,10))
    bg.paste(c,((W-iw-20)//2,(H-ih-20)//2-120)); return bg

def shade(img):
    """dunkler Verlauf unten, damit Untertitel lesbar sind"""
    g=Image.new('L',(1,H),0)
    for y in range(H): g.putpixel((0,y),int(max(0,(y-H*0.45)/(H*0.55))**1.4*200))
    img=img.convert('RGBA'); img.alpha_composite(Image.merge('RGBA',(*[Image.new('L',(W,H),0)]*3,g.resize((W,H)))))
    return img

def subtitle(words,active,dark=False):
    """Untertitel: max 2 Zeilen, Montserrat ExtraBold weiss, aktuelles Wort mit gruener Box."""
    L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L); f=mont(64,'ExtraBold')
    txt=' '.join(words).upper(); lines=wrap(d,txt,f,900); y=1600-len(lines)*88; k=0
    for ln in lines:
        x=(W-d.textlength(ln,font=f))/2
        for w in ln.split():
            ww=d.textlength(w,font=f)
            if k==active: d.rounded_rectangle([x-12,y-4,x+ww+12,y+80],radius=12,fill=G)
            if dark and k!=active: d.text((x,y),w,font=f,fill=INK)
            else: d.text((x+3,y+4),w,font=f,fill=(0,0,0,150)); d.text((x,y),w,font=f,fill=WH)
            x+=ww+d.textlength(' ',font=f); k+=1
        y+=88
    return L

def credit(txt):
    L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L); f=mont(20,'Medium')
    w=d.textlength(txt,font=f); x=W-12-28-w; y=1708-44
    d.rectangle([x-10,y-4,x+w+10,y+28],fill=(0,0,0,140)); d.text((x,y),txt,font=f,fill=G3); return L

def hook(lines,hi,on_green=False):
    """Aufmacher in den ersten 2 s: grosse Anton-Zeilen, Schluesselzeile gruen hinterlegt."""
    L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L); f=anton(132); y=560
    for i,ln in enumerate(lines):
        ln=ln.upper(); w=d.textlength(ln,font=f)
        if i==hi: d.rectangle([60,y+18,60+w+40,y+170],fill=WH if on_green else G)
        if not on_green: d.text((84,y+6),ln,font=f,fill=(0,0,0,120))
        d.text((80,y),ln,font=f,fill=G if (on_green and i==hi) else WH); y+=168
    return L

def stat_card(num,label,source=None):
    c=Image.new('RGBA',(W,H),G); d=ImageDraw.Draw(c)
    big=Image.open(A+'assets_lion.png').convert('RGBA'); big=big.crop(big.getbbox()).resize((900,900),Image.LANCZOS)
    fa=Image.new('RGBA',big.size,(255,255,255,0)); fa.putalpha(big.getchannel('A').point(lambda p:p*0.10)); c.alpha_composite(fa,(W-760,260))
    f=anton(360); w=d.textlength(num,font=f); d.text(((W-w)/2,430),num,font=f,fill=WH)
    d.rectangle([(W-240)/2,930,(W+240)/2,940],fill=G3)
    lf=mont(62,'ExtraBold'); y=990
    for ln in wrap(d,label.upper(),lf,880): d.text(((W-d.textlength(ln,font=lf))/2,y),ln,font=lf,fill=WH); y+=80
    if source: sf=monti(30); d.text(((W-d.textlength(source,font=sf))/2,y+30),source,font=sf,fill=G3)
    return c

def core_card(text,tag='THE POINT'):
    c=Image.new('RGBA',(W,H),WH); d=ImageDraw.Draw(c)
    d.rectangle([0,0,W,H],fill=(246,250,247,255))
    tf=mont(34,'Bold'); d.rectangle([90,560,90+d.textlength(tag,font=tf)+48,620],fill=G); d.text((114,569),tag,font=tf,fill=WH)
    f=anton(118); y=680
    for ln in wrap(d,text.upper(),f,900): d.text((90,y),ln,font=f,fill=INK); y+=150
    d.rectangle([90,y+30,330,y+40],fill=G); return c

def green_card():
    c=Image.new('RGBA',(W,H),G)
    big=Image.open(A+'assets_lion.png').convert('RGBA'); big=big.crop(big.getbbox()).resize((900,900),Image.LANCZOS)
    fa=Image.new('RGBA',big.size,(255,255,255,0)); fa.putalpha(big.getchannel('A').point(lambda p:p*0.10)); c.alpha_composite(fa,(W-760,260))
    return c
