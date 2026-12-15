# Finds restless moments (hand at camera, climbing on chair, reaching to stop) from frame differences.
# usage: motion.py <in.mp4> <sil.txt> <segs.json> <speed>  -> prints JSON {segs, zoom_first, covers(out-time)}
import sys, json, subprocess, re, tempfile, os
inp, silf, segf, S = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
tmp = tempfile.mktemp(suffix='.txt')
subprocess.run(['ffmpeg','-v','error','-i',inp,'-vf',f'scale=180:320,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file={tmp}','-f','null','-'],check=True)
v = [float(l.split('=')[1]) for l in open(tmp) if 'YAVG' in l]; os.remove(tmp)
fps = 30; D = len(v) / fps
# events: runs of >=3 frames above 6
ev = []; i = 0
while i < len(v):
    if v[i] > 6:
        j = i
        while j < len(v) and v[j] > 4: j += 1
        if j - i >= 3: ev.append((i / fps, j / fps))
        i = j
    else: i += 1
sil = []; s = None
for l in open(silf):
    m = re.match(r'silence_(start|end): ([\d.]+)', l)
    if not m: continue
    if m.group(1) == 'start': s = float(m.group(2))
    elif s is not None: sil.append((s, float(m.group(2)))); s = None
segs = json.load(open(segf)); zoom_first = False; covers = []
# leading/trailing segments much quieter than the speech (knocks, mumbling while sitting down) are dropped
import numpy as np
pcm = subprocess.run(['ffmpeg','-v','error','-i',inp,'-ac','1','-ar','8000','-f','s16le','-'],capture_output=True,check=True).stdout
a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
def peak(x, y):
    q = np.sort(np.abs(a[int(x*8000):int(y*8000)]))
    return 20*np.log10(q[int(len(q)*0.99)] + 1e-9) if len(q) else -99   # 99th percentile: ignores single clicks
pk = [peak(x, y) for x, y in segs]; ref = float(np.median(pk))
dur = lambda sg: sg[1] - sg[0]
while len(segs) > 1 and (pk[0] < ref - 10 or (dur(segs[0]) < 1.2 and pk[0] < ref - 4)): segs.pop(0); pk.pop(0)
while len(segs) > 1 and (pk[-1] < ref - 10): segs.pop(); pk.pop()
for a, b in ev:
    if a < 1.5: zoom_first = segs[0][0] < b + 0.3                      # restless start: punch in on the first sentence
    elif a > D - 2.0:                                   # reaching for the phone at the end: cut before
        segs = [[x, min(y, a - 0.15)] for x, y in segs if x < a - 0.3]
    else:                                               # mid-video repositioning: cover with a brand card, voice keeps running
        ends = [e for st, e in sil if e >= a + 2.3]
        c1 = min(ends[0] if ends else b + 1.0, a + 4.0); covers.append((a - 0.5, c1))
def out_t(t):  # source time -> output time after cuts and speed
    acc = 0.0
    for x, y in segs:
        if t <= x: break
        acc += min(t, y) - x
    return acc / S
print(json.dumps({'segs': segs, 'zoom_first': zoom_first, 'events': ev,
                  'covers': [[round(out_t(a), 3), round(out_t(b), 3)] for a, b in covers]}))
