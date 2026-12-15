# MorningShow2Grow news frame overlays for face videos.
# usage: news_gfx.py <outdir> "<Quelle/Thema, z.B. Wolfgang Pauli>" "<Zitat oder Themenzeile>" "<ticker text>" [date|auto]
# Bauchbinde zeigt IMMER den Moderator (REPORTER/ROLE), das Thema nur als Zitat mit kleiner kursiver Quelle.
import sys, datetime, zoneinfo
from PIL import Image, ImageDraw, ImageFont
W,H=1080,1920; G=(11,123,69,255); G2=(56,146,106,255); WH=(255,255,255,255)
FD='/home/claude/fonts/'; A='/home/claude/intro/'
out,source,quote,tick=sys.argv[1:5]; title=source.upper()
REPORTER='LEON FISCHER'; ROLE='Independent Reporter & Founder'
d=sys.argv[5] if len(sys.argv)>5 and sys.argv[5]!='auto' else None
if not d:
    t=datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Berlin')).date(); d=t.strftime('%a, %b ').upper()+str(t.day)
def mont(s,w='Bold'):
    f=ImageFont.truetype(FD+'Montserrat.ttf',s); f.set_variation_by_name(w); return f
anton=lambda s: ImageFont.truetype(FD+'Anton.ttf',s)
def tw(dr,txt,f,sp=0): return dr.textlength(txt,font=f)+sp*(len(txt)-1)
def spaced(dr,xy,txt,f,fill,sp):
    x,y=xy
    for c in txt: dr.text((x,y),c,font=f,fill=fill); x+=dr.textlength(c,font=f)+sp
B=12; BOT=150; TK=62
# frame
fr=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(fr)
dr.rectangle([0,0,W-1,H-1],outline=G,width=B)
dr.rectangle([0,H-BOT,W,H],fill=G)
wm=Image.open(A+'assets_wm.png').convert('RGBA'); ww=700; wm=wm.resize((ww,int(ww*wm.height/wm.width)),Image.LANCZOS)
fr.alpha_composite(wm,((W-ww)//2,H-BOT+(BOT-wm.height)//2))
ty=H-BOT-TK
# white ticker band drawn in ffmpeg (drawbox) below the ticker
lab='TODAY'; lf=anton(40); lw=int(tw(dr,lab,lf,3))+48
dr.rectangle([B,ty,B+lw,H-BOT],fill=G2); spaced(dr,(B+24,ty+6),lab,lf,WH,3)
# top bug
lion=Image.open(A+'assets_lion.png').convert('RGBA'); lion=lion.crop(lion.getbbox()).resize((74,74),Image.LANCZOS)
f1=mont(30,'Bold'); f2=mont(24,'SemiBold')
l1='DAILY NEWS'; l2=d
bw=int(max(tw(dr,l1,f1,4),tw(dr,l2,f2,3)))+74+60; bx,by=44,64
dr.rounded_rectangle([bx,by,bx+bw,by+110],radius=18,fill=G)
fr.alpha_composite(lion,(bx+18,by+18))
spaced(dr,(bx+110,by+20),l1,f1,WH,4); spaced(dr,(bx+110,by+62),l2,f2,(207,230,218,255),3)
fr.save(out+'/frame.png')
# lower third: reporter name + role, then the topic quote with small italic source
import textwrap
def monti(sz,w='Medium'):
    f=ImageFont.truetype(FD+'Montserrat-Italic.ttf',sz); f.set_variation_by_name(w); return f
lt=Image.new('RGBA',(W,460),(0,0,0,0)); dl=ImageDraw.Draw(lt)
tf=anton(50); sf=mont(26,'SemiBold'); qf=mont(34,'SemiBold'); af=monti(28,'Medium Italic')
w1=int(tw(dl,REPORTER,tf,2))+44; w2=int(tw(dl,ROLE,sf))+44
dl.rectangle([0,0,w1,78],fill=G); spaced(dl,(22,4),REPORTER,tf,WH,2)
dl.rectangle([0,78,w2,124],fill=WH); dl.text((22,86),ROLE,font=sf,fill=G)
dl.rectangle([0,0,7,124],fill=(207,230,218,255))
ql=textwrap.wrap('\u201c'+quote.strip('"\u201c\u201d')+'\u201d',44); y=140
qw=int(max([tw(dl,l,qf) for l in ql]+[tw(dl,'\u2013 '+source,af)]))+56
qh=len(ql)*46+58
dl.rectangle([0,y,qw,y+qh],fill=(255,255,255,235))
for i,l in enumerate(ql): dl.text((28,y+14+i*46),l,font=qf,fill=(16,32,26,255))
dl.text((28,y+18+len(ql)*46),'\u2013 '+source,font=af,fill=G)
lt.save(out+'/lt.png')
# ticker strip
tf2=mont(32,'SemiBold'); seg=tick+'   •   '
sw=int(tw(dl,seg,tf2)); n=max(3,int(4000/sw)+2)
st=Image.new('RGBA',(sw*n,TK),(0,0,0,0)); ds=ImageDraw.Draw(st)
for i in range(n): ds.text((i*sw,12),seg,font=tf2,fill=G)
st.save(out+'/ticker.png'); print(sw,ty,lw)
# cutaway card (covers restless moments; voice keeps running). Fact = first ticker item.
import textwrap
card=Image.new('RGBA',(W,H),G); dc=ImageDraw.Draw(card)
big=Image.open(A+'assets_lion.png').convert('RGBA'); big=big.crop(big.getbbox()).resize((900,900),Image.LANCZOS)
fa=Image.new('RGBA',big.size,(255,255,255,0)); fa.putalpha(big.getchannel('A').point(lambda p:p*0.10)); card.alpha_composite(fa,(W-760,260))
fact=tick.split('•')[0].strip()
ct=anton(110); y=700
spaced(dc,(90,y),title,ct,WH,3); y+=170
dc.rectangle([90,y,330,y+8],fill=(207,230,218,255)); y+=50
cf=mont(56,'SemiBold')
for line in textwrap.wrap(fact,26): dc.text((90,y),line,font=cf,fill=WH); y+=76
card.save(out+'/card.png')
