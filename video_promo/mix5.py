"""Audio para render5 (video ¡ALTO!): música suave + golpe del hook + 'pop' en cada texto + destello del logo + voz de Lina."""
import os, sys, json, wave, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SEG, OUT = sys.argv[1], sys.argv[2]
SR = 44100
tl = json.load(open(f'{SEG}/timeline.json')); TOTAL, CUTS, POPS = tl['total'], tl['cuts'], sorted({round(p, 2) for p in tl['pops']})
n = int(TOTAL * SR)
def env(L, a=.005, d=.3):
    t = np.arange(int(L * SR)) / SR; return np.minimum(t / a, 1) * np.exp(-t / d), t
def add(buf, s, t, g=1.):
    i = int(t * SR); j = min(len(buf), i + len(s))
    if 0 <= i < len(buf): buf[i:j] += s[:j - i] * g
def note(m): return 440 * 2 ** ((m - 69) / 12)
subprocess.run(['python3', os.path.join(HERE, 'music.py'), str(TOTAL), ','.join(str(c) for c in CUTS), 'soft'], cwd=SEG, check=True)
w = wave.open(f'{SEG}/music.wav'); m = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2)[:, 0] / 32768
sfx = np.zeros(n)
for tt in POPS:
    e, x = env(.14, .002, .035); fr = np.linspace(900, 420, len(x))
    add(sfx, np.sin(2 * np.pi * np.cumsum(fr) / SR) * e, tt, .16)
# hook impact: low thump + noise burst on '¡ALTO!'
e, x = env(.7, .002, .16); add(sfx, np.sin(2 * np.pi * np.cumsum(np.linspace(140, 45, len(x))) / SR) * e, tl.get('hit', .12), .7)
e, x = env(.25, .001, .04); add(sfx, np.random.default_rng(1).standard_normal(len(x)) * e, tl.get('hit', .12), .12)
for i in range(7):  # logo sparkle
    e, x = env(.6, .003, .18); add(sfx, np.sin(2 * np.pi * note(91 + (i * 3) % 12) * x) * e, CUTS[-1] + .1 + i * .07, .04)
VOICE = sys.argv[3] if len(sys.argv) > 3 else None
VO = tl.get('vo', .3)
voice = np.zeros(n); duck = np.ones(n)
if VOICE:
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', VOICE, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'])
    v = np.frombuffer(raw, '<i2').astype(np.float32) / 32768; v = v / np.abs(v).max() * .9
    add(voice, v, VO)
    k = int(.3 * SR); e = np.sqrt(np.convolve(voice ** 2, np.ones(k) / k, 'same'))
    speaking = np.clip(e / .03, 0, 1); duck = 1 - .6 * np.convolve(speaking, np.ones(k) / k, 'same')
mix = np.zeros(n); mix[:min(n, len(m))] += m[:n] * .8 * duck[:min(n, len(m))]; mix += sfx * (1 - .3 * (1 - duck)) + voice
fo = int(.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
mix /= np.abs(mix).max() / .95
st = np.stack([mix, mix], 1)
o = wave.open(OUT, 'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR)
o.writeframes((st * 32767).astype('<i2').tobytes()); o.close(); print('ok')
