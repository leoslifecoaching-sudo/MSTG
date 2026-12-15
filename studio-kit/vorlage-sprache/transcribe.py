#!/usr/bin/env python3
"""Untertitel fuer MorningShow2Grow-Sprach-Clips: Whisper small.en (sherpa-onnx, offline).
usage: transcribe.py <audio> [max_woerter_pro_zeile=6]  -> JSON [{t0,t1,text}] auf stdout
Holt beim ersten Lauf: pip sherpa-onnx + Modell von GitHub (Hugging Face ist hier gesperrt), ~640 MB nach /home/claude.
Zeiten: Sprechpausen als Grenzen, Woerter nach Zeichenlaenge verteilt (keine Wort-Zeitstempel)."""
import sys, os, json, subprocess
import numpy as np
M = '/home/claude/sherpa-onnx-whisper-small.en'
if not os.path.isdir(M):
    subprocess.run('pip install -q sherpa-onnx >&2 && cd /home/claude && curl -sSfL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/'
                   'sherpa-onnx-whisper-small.en.tar.bz2 | tar xj', shell=True, check=True)
import sherpa_onnx
src = sys.argv[1]; MAXW = int(sys.argv[2]) if len(sys.argv) > 2 else 6
SR = 16000
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32)
# Sprechpausen finden (20-ms-Rahmen, Schwelle relativ zum Pegel)
fl = SR // 50; nfr = len(x) // fl
e = 20 * np.log10(np.sqrt((x[:nfr*fl].reshape(nfr, fl) ** 2).mean(1)) + 1e-9)
voiced = e > max(np.percentile(e, 95) - 30, -55)
# Stuecke: an Pausen >= 0.25 s trennen, max 12 s
segs = []; i = 0
while i < nfr:
    while i < nfr and not voiced[i]: i += 1
    if i >= nfr: break
    j = i; last = i; gap = 0
    while j < nfr:
        if voiced[j]: last = j; gap = 0
        else:
            gap += 1
            if gap >= 15 and (j - i) > 400: break  # Pause und schon >8 s Text (mehr Zusammenhang = weniger Fehler)
        if j - i > 1250 and gap >= 5: break      # spaetestens ab 25 s an der naechsten kleinen Pause
        if j - i > 1400: break                      # 28 s (Whisper max 30 s)
        j += 1
    segs.append((i, last + 1)); i = j
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M + '/small.en-encoder.int8.onnx', decoder=M + '/small.en-decoder.int8.onnx',
                                                 tokens=M + '/small.en-tokens.txt', language='en', task='transcribe', num_threads=4)
out = []
for a, b in segs:
    s = rec.create_stream(); s.accept_waveform(SR, x[max(0, a*fl - 4000):b*fl + 4000]); rec.decode_stream(s)
    words = s.result.text.strip().split()
    if not words: continue
    t0, t1 = a / 50, b / 50
    lines = [[]]  # Zeilen: max MAXW Woerter, nach Satzzeichen neu beginnen
    for w in words:
        lines[-1].append(w)
        if len(lines[-1]) >= MAXW or (w[-1] in '.!?' and len(lines[-1]) >= 3) or (w[-1] in ',;:' and len(lines[-1]) >= 4): lines.append([])
    lines = [l for l in lines if l]
    n = sum(len(w) + 1 for w in words); t = t0
    for ln in lines:
        d = (t1 - t0) * sum(len(w) + 1 for w in ln) / n
        out.append({'t0': round(t, 2), 't1': round(t + d, 2), 'text': ' '.join(ln)}); t += d
print(json.dumps(out, ensure_ascii=False, indent=1))
