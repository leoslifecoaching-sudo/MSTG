# MorningShow2Grow Sprach-/Bild-Clips: rendert Szenen (Foto, Aufmacher, Zahl, Text, Kernsatz) mit Bewegung,
# Karaoke-Untertiteln, Rahmen, Ticker. Schreibt stummes Video + Schnittzeiten.
# usage: render.py <spec.json> <out_video.mp4> <cuts.txt>
import sys, json, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clip_gfx import *
spec = json.load(open(sys.argv[1])); OUT = sys.argv[2]; FPS = 30
GFX = spec['_gfx']  # Ordner mit frame.png / ticker.png (news_gfx.py)
fr = Image.open(GFX + '/frame.png').convert('RGBA'); tk = Image.open(GFX + '/ticker.png').convert('RGBA'); TW = spec['_tw']
ZB = 1.10  # Vorrat fuer Ken-Burns-Zoom

def base_layer(sc):
    t = sc['type']
    if sc.get('img'):
        im = photo_bg(sc['img'], focus=tuple(sc.get('focus', (0.5, 0.35))))
        im = shade(im) if t in ('photo', 'hook') else im.convert('RGBA')
    elif t == 'stat': im = stat_card(sc['num'], sc['label'], sc.get('source'))
    elif t == 'core': im = core_card(sc['text'], sc.get('tag', 'THE POINT'))
    else: im = green_card()  # gruene Flaeche mit Loewe (Aufmacher/Textzeile ohne Foto)
    return im.convert('RGB').resize((int(W*ZB), int(H*ZB)), Image.LANCZOS)

def line_card(text):
    """Textzeile ohne Foto: grosse weisse Anton-Schrift auf Gruen, wie Aufmacher."""
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); f = anton(120)
    lines = wrap(d, text.upper(), f, 900); y = 820 - len(lines) * 80
    for ln in lines: d.text((90, y), ln, font=f, fill=WH); y += 160
    return L

def top_layer(sc):
    t = sc['type']; L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if t == 'hook': L.alpha_composite(hook(sc['lines'], sc.get('hi', 0), on_green=not sc.get('img')))
    if t == 'line': L.alpha_composite(line_card(sc['text']))
    if sc.get('credit'): L.alpha_composite(credit(sc['credit']))
    return L

# Szenenzeiten
scenes = spec['scenes']; t = 0.0
for sc in scenes: sc['t0'] = t; t += sc['dur']; sc['t1'] = t
TOT = spec.get('length', t); scenes[-1]['t1'] = max(scenes[-1]['t1'], TOT); TOT = scenes[-1]['t1']
open(sys.argv[3], 'w').write(','.join('%.3f' % sc['t0'] for sc in scenes[1:]))
# Untertitel: Liste {t0,t1,text}; Woerter nach Zeichenlaenge verteilt
words = []
for c in spec.get('subs', []):
    ws = c['text'].split(); n = sum(len(w) + 1 for w in ws); a = c['t0']
    for i, w in enumerate(ws):
        b = a + (c['t1'] - c['t0']) * (len(w) + 1) / n; words.append((a, b, c, i)); a = b
subcache = {}
def sub_at(tm, dark=False):
    for a, b, c, i in words:
        if a <= tm < b:
            k = (id(c), i, dark)
            if k not in subcache: subcache.clear(); subcache[k] = subtitle(c['text'].split(), i, dark=dark)
            return subcache[k]
    return None

def ease(x): return 1 - (1 - min(1, max(0, x))) ** 3
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
cur = None; nf = int(round(TOT * FPS))
whitebar = Image.new('RGBA', (W - 24, 62), WH)
for f in range(nf):
    tm = f / FPS
    sc = next(s for s in scenes if s['t0'] <= tm < s['t1'] or s is scenes[-1])
    if sc is not cur:
        cur = sc; big = base_layer(sc); top = top_layer(sc)
    p = (tm - sc['t0']) / (sc['t1'] - sc['t0'])
    # Ken Burns: langsam rein (oder raus bei 'out'), plus Ruck beim Schnitt
    z = 1.0 + 0.08 * (p if not sc.get('out') else 1 - p)
    punch = 0.06 * (1 - ease((tm - sc['t0']) / 0.25))
    k = 1 / (z + punch); cw, ch = W * ZB * k, H * ZB * k
    dx = sc.get('pan', 0) * (W * ZB - cw) / 2 * (p - 0.5) * 2
    cx, cy = W * ZB / 2 + dx, H * ZB / 2
    img = big.resize((W, H), Image.BILINEAR, box=(cx - cw/2, cy - ch/2, cx + cw/2, cy + ch/2)).convert('RGBA')
    # Textebene: schiebt sich in 0,3 s von rechts rein
    e = ease((tm - sc['t0']) / 0.3)
    if e < 1:
        tl = top.copy(); a = 0.35 + 0.65 * e; tl.putalpha(tl.getchannel('A').point(lambda v, a=a: int(v * a)))
        img.alpha_composite(tl, (int(140 * (1 - e)), 0))
    else: img.alpha_composite(top)
    s = sub_at(tm, sc['type'] == 'core') if not (sc['type'] == 'core' and not spec.get('audio')) else None
    if s is not None: img.alpha_composite(s)
    img.alpha_composite(whitebar, (12, 1708))
    off = int((tm * 110) % TW)
    img.alpha_composite(tk.crop((off, 0, off + W - 163 - 12, 62)), (163, 1708))
    img.alpha_composite(fr)
    ff.stdin.write(img.convert('RGB').tobytes())
ff.stdin.close(); ff.wait()
print('%.2f' % TOT)
