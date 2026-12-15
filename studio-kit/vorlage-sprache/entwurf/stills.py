import sys; sys.path.insert(0,'/home/claude/vc')
from clip_gfx import *
P='/mnt/project-files/portraits/'
fr=Image.open('gfx/frame.png'); tk=Image.open('gfx/ticker.png')
def finish(img,name):
    img=img.convert('RGBA'); d=ImageDraw.Draw(img); d.rectangle([12,1708,1068,1770],fill=WH)
    img.alpha_composite(tk.crop((0,0,W-163-12,62)),(163,1708)); img.alpha_composite(fr)
    img.convert('RGB').save('stills/'+name+'.jpg',quality=88)
# 1 Aufmacher
b=shade(photo_bg(P+'carl-gustav-jung/carl-gustav-jung_02.jpg',zoom=1.08)); b.alpha_composite(hook(['He lost','everything','he didn\'t own'],1)); b.alpha_composite(credit('Photo: ETH-Bibliothek Zürich / Wikimedia Commons (public domain)')); finish(b,'1_aufmacher')
# 2 Bildszene mit Untertitel
b=shade(photo_bg(P+'wolfgang-pauli/wolfgang-pauli_01.jpg',zoom=1.04)); b.alpha_composite(subtitle('But the rights belong to the studio, not to him'.split(),4)); b.alpha_composite(credit('Photo: Bettina Katzenstein / Wikimedia Commons (CC BY-SA 4.0)')); finish(b,'2_bild_untertitel')
# 3 Zahlenkarte
b=stat_card('1928','He draws a character he owns himself','Steamboat Willie, same year'); b.alpha_composite(subtitle('On the train home he draws a new character'.split(),7)); finish(b,'3_zahlenkarte')
# 4 Kernsatz
b=core_card("If you don't own what you create, someone else will."); finish(b,'4_kernsatz')
