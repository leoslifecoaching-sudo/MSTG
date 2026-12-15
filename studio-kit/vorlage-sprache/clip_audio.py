# MorningShow2Grow Sprach-/Bild-Clips: News-Musikbett + Whoosh/Hit an den Schnitten (alles synthetisch, rechtefrei).
# usage: clip_audio.py <out.wav> <laenge_s> [schnittzeiten, kommagetrennt]
import numpy as np, wave, sys
SR = 48000; out = sys.argv[1]; T = float(sys.argv[2])
cuts = [float(x) for x in sys.argv[3].split(',') if x] if len(sys.argv) > 3 else []
N = int(SR * (T + 0.5)); rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)
def tt(d): return np.arange(int(d * SR)) / SR
def add(x, t0, g=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    n = min(len(x), N - i); L[i:i+n] += x[:n] * g * (1 - max(0, pan)); R[i:i+n] += x[:n] * g * (1 + min(0, pan))
def filt(x, lo=0, hi=1e9, order=4):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / hi) ** order); X *= 1 / (1 + (lo / np.maximum(f, 1)) ** order) if lo else 1
    return np.fft.irfft(X, len(x))
def nrm(x): return x / (np.abs(x).max() + 1e-9)
def note(m): return 440 * 2 ** ((m - 69) / 12)
BPM = 112; B = 60 / BPM
# Bausteine
s = tt(0.5); kick = np.sin(2*np.pi*np.cumsum(48 + 110*np.exp(-s*30))/SR) * np.exp(-s*7) * np.minimum(1, s/0.002)
s = tt(0.06); hat = nrm(filt(rng.standard_normal(len(s)), 7000)) * np.exp(-s*70)
s = tt(0.25); clap = nrm(filt(rng.standard_normal(len(s)), 900, 6000)) * (np.exp(-s*25) + 0.6*np.exp(-np.abs(s-0.012)*400))
def bass(m, d):
    s = tt(d); ph = 2*np.pi*note(m)*s
    x = np.tanh(2.2*(np.sin(ph) + 0.3*np.sin(2*ph))) * np.exp(-s*5) * np.minimum(1, s/0.004)
    return filt(x, 0, 900)
def pad(ms, d):
    s = tt(d); x = sum(np.sin(2*np.pi*note(m)*s*(1+det)) for m in ms for det in (-0.003, 0.003))
    env = np.minimum(1, s/0.4) * np.minimum(1, (d - s)/0.5)
    return filt(x, 0, 1600) * env / (2*len(ms))
def pluck(m, d=0.35):
    s = tt(d); return (np.sin(2*np.pi*note(m)*s) + 0.4*np.sin(4*np.pi*note(m)*s)) * np.exp(-s*12) * np.minimum(1, s/0.002)
# Akkordfolge Em - C - G - D, je 1 Takt
CH = [(40, [64, 67, 71]), (36, [60, 64, 67]), (43, [62, 67, 71]), (38, [62, 66, 69])]
ARP = [[76, 71, 67, 71], [72, 67, 64, 67], [74, 71, 67, 71], [74, 69, 66, 69]]
bar = 4 * B; nb = int(T / bar) + 2
for b in range(nb):
    t0 = b * bar; root, pd = CH[b % 4]
    add(pad(pd, bar + 0.3), t0, 0.22)
    for q in range(4):
        add(kick, t0 + q*B, 0.55 if q in (0, 2) else 0.0)
        if q in (1, 3): add(clap, t0 + q*B, 0.16, 0.1)
        for e in range(2): add(bass(root + (12 if e else 0), B/2), t0 + q*B + e*B/2, 0.30)
        for h in range(4): add(hat, t0 + q*B + h*B/4, 0.05 if h % 2 else 0.09, 0.3)
        if b >= 2: add(pluck(ARP[b % 4][q]), t0 + q*B + B/2, 0.07, -0.3)
# Start-Hit und Whoosh an jedem Schnitt
s = tt(1.5); hit = np.sin(2*np.pi*np.cumsum(40 + 90*np.exp(-s*18))/SR) * np.exp(-s*3) + nrm(filt(rng.standard_normal(len(s)), 0, 3000))*np.exp(-s*20)*0.5
add(hit, 0.0, 0.8)
def whoosh(d=0.45):
    s = tt(d); x = rng.standard_normal(len(s)); out = np.zeros_like(x)
    for k, (lo, hi) in enumerate(((300, 1500), (1000, 4000), (3000, 9000))):  # Sweep nach oben
        seg = filt(x, lo, hi); w = np.exp(-((s/d - (0.35 + 0.2*k)) ** 2) / 0.02); out += seg * w
    return nrm(out) * np.minimum(1, s/0.05)
for c in cuts:
    add(whoosh(), max(0, c - 0.32), 0.22, rng.uniform(-0.4, 0.4))
    add(kick, c, 0.25)
# Raum, Fade-out, Limiter
for dl, g in ((0.029, 0.12), (0.053, 0.09), (0.089, 0.06)):
    k = int(dl * SR); L[k:] += R[:-k] * g; R[k:] += L[:-k] * g
fade = np.ones(N); fl = int(1.5 * SR); fade[-fl:] = np.linspace(1, 0, fl); L *= fade; R *= fade
m = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L/m*1.6)*0.8, np.tanh(R/m*1.6)*0.8
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1)*32767).astype(np.int16).tobytes())
