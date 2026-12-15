# v6: tribal hit - two hand-drum pickups, deep frame drum + slap + low nylon strum (E minor) on the hit, shaker tail
import numpy as np, wave, sys
SR = 48000; T = 2.5; N = int(SR * T); HIT = 0.60
rng = np.random.default_rng(11)
L = np.zeros(N); R = np.zeros(N)
def add(x, t0, g=1.0, pan=0.0):
    i = int(t0 * SR); n = min(len(x), N - i)
    L[i:i + n] += x[:n] * g * (1 - max(0, pan)); R[i:i + n] += x[:n] * g * (1 + min(0, pan))
def tt(d): return np.arange(int(d * SR)) / SR
def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))
def nrm(x): return x / (np.abs(x).max() + 1e-9)
def drum(f_hi, f_lo, dec, skin, d=1.2):
    s = tt(d); ph = 2 * np.pi * np.cumsum(f_lo + (f_hi - f_lo) * np.exp(-s * 28)) / SR
    tone = (np.sin(ph) + 0.25 * np.sin(1.59 * ph) * np.exp(-s * 9) + 0.12 * np.sin(2.14 * ph) * np.exp(-s * 14)) * np.exp(-s * dec)
    hit = nrm(lp(rng.standard_normal(len(s)), 2500)) * np.exp(-s * 60) * skin
    return (tone + hit) * np.minimum(1, s / 0.0015)
def slap(d=0.25):
    s = tt(d); return (nrm(bp(rng.standard_normal(len(s)), 600, 5000)) * np.exp(-s * 38) + 0.5 * np.sin(2 * np.pi * 330 * s) * np.exp(-s * 30))
def ks(freq, dur, decay):
    n = int(dur * SR); p = int(SR / freq); b = lp(rng.uniform(-1, 1, p * 4), 1800)[:p]
    out = np.zeros(n); i = 0
    for k in range(n):
        out[k] = b[i]; j = (i + 1) % p; b[i] = decay * 0.5 * (b[i] + b[j]); i = j
    return out
def note(m): return 440 * 2 ** ((m - 69) / 12)
# pickups "ta-ka" on a small hand drum
add(drum(260, 180, 14, 0.5, 0.4), HIT - 0.30, 0.30, -0.2)
add(drum(240, 170, 14, 0.4, 0.4), HIT - 0.15, 0.36, 0.2)
# main hit: deep frame drum + slap
add(drum(110, 52, 3.2, 0.7, 1.8), HIT, 0.95)
add(slap(), HIT + 0.005, 0.28, 0.1)
# low nylon strum, E minor (E2 B2 E3 G3 B3), slightly after the drum
for k, (m, pn) in enumerate(zip([40, 47, 52, 55, 59], [-0.3, -0.15, 0, 0.15, 0.3])):
    x = ks(note(m), 1.8, 0.9985 if m < 50 else 0.997) * np.linspace(1, 0, int(1.8 * SR)) ** 0.8
    add(lp(x, 2200), HIT + 0.012 + k * 0.028, 0.32 if m < 50 else 0.22, pn)
# echo drum hit (softer, later) for depth
add(drum(100, 50, 4.0, 0.3, 1.2), HIT + 0.75, 0.30)
# shaker tail
s = tt(0.9); sh = nrm(bp(rng.standard_normal(len(s)), 5000, 12000)) * (np.abs(np.sin(2 * np.pi * 3.3 * s)) ** 3) * np.exp(-s * 2.2)
add(sh, HIT + 0.08, 0.06, 0.35)
# warm room
for dl, g in ((0.031, 0.20), (0.047, 0.16), (0.077, 0.12), (0.113, 0.09), (0.163, 0.06)):
    k = int(dl * SR); L[k:] += R[:-k] * g; R[k:] += L[:-k] * g * 0.9
fade = np.ones(N); fade[-int(0.3 * SR):] = np.linspace(1, 0, int(0.3 * SR)); L *= fade; R *= fade
m = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L / m * 1.4) * 0.85, np.tanh(R / m * 1.4) * 0.85
st = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
