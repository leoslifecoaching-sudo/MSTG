#!/usr/bin/env python3
"""MorningShow2Grow Sprach-/Bild-Clip (ohne Gesicht) aus einer Szenenliste.

usage: python3 sprach_clip.py <spec.json> <out.mp4>

spec.json:
{
  "ticker": "1928: Walt Disney loses ...   •   ...",
  "date": "auto",                       # oder z. B. "WED, DEC 16"
  "audio": "/pfad/leo.m4a",             # optional: Leos Stimme. Ohne = Bild-Clip mit Musik + Text
  "subs": [{"t0":0.2,"t1":2.1,"text":"..."}],   # optional (Stimme): sonst automatisch per transcribe.py
  "scenes": [
    {"type":"hook",  "lines":["He lost","everything","he didn't own"], "hi":1, "img":"...", "credit":"...", "say":"..."},
    {"type":"photo", "img":"/pfad.jpg", "credit":"Photo: ... (CC BY-SA 4.0)", "say":"Untertiteltext", "pan":0.5},
    {"type":"line",  "text":"1923: his first studio goes bankrupt", "say":"..."},
    {"type":"stat",  "num":"1928", "label":"...", "source":"...", "say":"..."},
    {"type":"core",  "text":"If you don't own what you create, someone else will.", "say":"..."}
  ]
}
"dur" pro Szene optional. Ohne Stimme: aus der Textlaenge von "say". Mit Stimme: "at" (Startsekunde) oder gleichmaessig verteilt.
Regel (Leo): nur sicher freie Fotos (PD/CC0/CC BY/CC BY-SA, nicht "nur US-gemeinfrei"). Sonst keine Fotos, nur Karten.
"""
import json, os, subprocess, sys, tempfile, datetime, zoneinfo, shutil
V = os.path.dirname(os.path.abspath(__file__)); FACE = '/mnt/project-files/vorlage-face'
spec = json.load(open(sys.argv[1])); OUT = sys.argv[2]
Wd = tempfile.mkdtemp(prefix='sc.', dir='/home/claude')
def sh(*a, **k): return subprocess.run(a, check=True, text=True, capture_output=True, **k).stdout
def dur(p): return float(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p))

# 0 Schriften + Markenteile
os.makedirs('/home/claude/fonts', exist_ok=True); os.makedirs('/home/claude/intro', exist_ok=True)
F = 'https://raw.githubusercontent.com/google/fonts/main/ofl'
for fn, url in (('Montserrat.ttf', F + '/montserrat/Montserrat%5Bwght%5D.ttf'), ('Montserrat-Italic.ttf', F + '/montserrat/Montserrat-Italic%5Bwght%5D.ttf'), ('Anton.ttf', F + '/anton/Anton-Regular.ttf')):
    if not os.path.exists('/home/claude/fonts/' + fn): sh('curl', '-sSfL', '-o', '/home/claude/fonts/' + fn, url)
for fn in ('assets_lion.png', 'assets_wm.png', 'assets_wm_green.png'):
    if not os.path.exists('/home/claude/intro/' + fn): shutil.copy('/mnt/project-files/intro/' + fn, '/home/claude/intro/')
DATE = spec.get('date', 'auto')

# 1 Rahmen/Ticker (gleich wie Face-Vorlage)
os.makedirs(Wd + '/gfx'); spec['_gfx'] = Wd + '/gfx'
spec['_tw'] = int(sh('python3', FACE + '/news_gfx.py', Wd + '/gfx', 'x', 'x', spec['ticker'], DATE).split()[0])

# 2 Ton und Szenenlaengen
sc = spec['scenes']; voice = None
if spec.get('audio'):
    voice = Wd + '/voice.wav'
    sh('ffmpeg', '-v', 'error', '-y', '-i', spec['audio'], '-af',
       'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
       'highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.5,adelay=400|400',
       '-ar', '48000', '-ac', '2', voice)
    LEN = dur(voice) + 0.5
    if not spec.get('subs'):
        spec['subs'] = json.loads(sh('python3', V + '/transcribe.py', voice))
    if all('at' in s for s in sc):
        for a, b in zip(sc, sc[1:] + [None]): a['dur'] = (b['at'] if b else LEN) - a['at']
    elif not all('dur' in s for s in sc):
        for s in sc: s['dur'] = LEN / len(sc)
    spec['length'] = LEN
else:
    t = 0.3; subs = []
    for s in sc:
        n = len(s.get('say', '').split())
        s.setdefault('dur', max(2.6 if s['type'] != 'hook' else 2.4, n / 2.5 + 0.9))
        if n: subs.append({'t0': t + 0.25, 't1': t + s['dur'] - 0.3, 'text': s['say']})
        t += s['dur']
    sc[0]['dur'] += 0.3; spec['subs'] = subs
json.dump(spec, open(Wd + '/spec.json', 'w'))
TOT = float(sh('python3', V + '/render.py', Wd + '/spec.json', Wd + '/video.mp4', Wd + '/cuts.txt').strip())
cuts = open(Wd + '/cuts.txt').read()
sh('python3', V + '/clip_audio.py', Wd + '/music.wav', str(TOT), cuts)

# 3 Mischung: Musik unter der Stimme (Ducking), ohne Stimme Musik vorne
if voice:
    fc = ('[1:a]volume=0.30[m];[m][0:a]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];'
          '[0:a][md]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5[a]')
    sh('ffmpeg', '-v', 'error', '-y', '-i', voice, '-i', Wd + '/music.wav', '-filter_complex', fc, '-map', '[a]', '-t', str(TOT), '-ar', '48000', Wd + '/mix.wav')
else:
    sh('ffmpeg', '-v', 'error', '-y', '-i', Wd + '/music.wav', '-af', 'loudnorm=I=-14:TP=-1.5', '-t', str(TOT), '-ar', '48000', Wd + '/mix.wav')
sh('ffmpeg', '-v', 'error', '-y', '-i', Wd + '/video.mp4', '-i', Wd + '/mix.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', Wd + '/main.mp4')

# 4 Loewen-Abspann (pro Tag gecacht, wie Face-Vorlage)
DK = datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Berlin')).date()
OUTRO = f'/mnt/project-files/intro/MorningShow2Grow_Intro_v6_{DK}.mp4'
if DATE != 'auto' or not os.path.exists(OUTRO):
    if DATE != 'auto': OUTRO = Wd + '/outro.mp4'
    sh('python3', FACE + '/intro_gfx4.py', Wd + '/ov.mp4', DATE); sh('python3', FACE + '/intro_audio6.py', Wd + '/oa.wav')
    sh('ffmpeg', '-v', 'error', '-y', '-i', Wd + '/ov.mp4', '-i', Wd + '/oa.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUTRO)
sh('ffmpeg', '-v', 'error', '-y', '-i', Wd + '/main.mp4', '-i', OUTRO, '-filter_complex',
   '[0:v]setsar=1[a];[1:v]fps=30,setsar=1,format=yuv420p[b];[0:a]aresample=48000,aformat=channel_layouts=stereo[x];'
   '[1:a]aresample=48000,aformat=channel_layouts=stereo[y];[a][x][b][y]concat=n=2:v=1:a=1[v][au]',
   '-map', '[v]', '-map', '[au]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT)
L = dur(OUT)
print(f'fertig: {OUT} ({L:.1f} s)' + ('  ACHTUNG: ueber 90 s!' if L > 90 else ''))
shutil.rmtree(Wd)
