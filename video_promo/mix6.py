"""Audio para render6 (¡ALTO! con más efectos): música latina generada (musica_alto.mp3), golpes en cada impacto,
latido en el gancho, 'pops' de texto, subidas suaves antes de cada corte, destello del logo y voz de Lina.
Uso: python3 mix6.py <carpeta_segmentos> <salida.wav> <voz.mp3>
"""
import os, sys, json, wave, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SEG, OUT, VOICE = sys.argv[1], sys.argv[2], sys.argv[3]
SR = 44100
MUSIC_OFS = float(os.environ.get('MUSIC_OFS', .9))  # song's first hit lands on "HAMBRE"
# optional: repeat one bar of the song (start,end seconds) to make it longer, e.g. MUSIC_INSERT=6.456,8.593
MUSIC_INSERT = os.environ.get('MUSIC_INSERT')
tl = json.load(open(f'{SEG}/timeline.json'))
TOTAL, CUTS, POPS, HITS = tl['total'], tl['cuts'], sorted({round(p, 2) for p in tl['pops']}), tl['hits']
n = int(TOTAL * SR)
rng = np.random.default_rng(3)
def load(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'])
    return np.frombuffer(raw, '<i2').astype(np.float32) / 32768
def env(L, a=.005, d=.3):
    t = np.arange(int(L * SR)) / SR; return np.minimum(t / a, 1) * np.exp(-t / d), t
def add(buf, s, t, g=1.):
    i = int(t * SR); j = min(len(buf), i + len(s))
    if i < 0: s, i = s[-i:], 0
    if i < len(buf): buf[i:j] += s[:j - i] * g
def note(m): return 440 * 2 ** ((m - 69) / 12)
def lowpass(x, k): return np.convolve(x, np.ones(k) / k, 'same')

song = load(os.path.join(HERE, 'musica_alto.mp3'))
if MUSIC_INSERT:
    b0, b1 = (int(float(x) * SR) for x in MUSIC_INSERT.split(','))
    xf = int(.02 * SR); r = np.linspace(0, 1, xf)
    head, bar, tail = song[:b1].copy(), song[b0:b1 + xf].copy(), song[b1:].copy()
    bar[:xf] = head[-xf:] * (1 - r) + bar[:xf] * r  # smooth seam into the repeated bar
    song = np.concatenate([head[:-xf], bar[:-xf], bar[-xf:] * (1 - r) + tail[:xf] * r, tail[xf:]])
music = np.zeros(n); add(music, song, MUSIC_OFS)
sfx = np.zeros(n)
# impacts: sub thump + short crack
for i, h in enumerate(HITS):
    big = i == 0
    e, x = env(1.0 if big else .5, .002, .22 if big else .12)
    add(sfx, np.sin(2 * np.pi * np.cumsum(np.linspace(150, 40, len(x))) / SR) * e, h - .02, .9 if big else .45)
    e, x = env(.2, .001, .035); add(sfx, lowpass(rng.standard_normal(len(x)), 3) * e, h - .02, .18 if big else .08)
# heartbeat under the hook (matches the red pulse on screen)
t = 1.25
while t < CUTS[0] - .2:
    for dt, g in ((0, .55), (.165, .38)):
        e, x = env(.25, .004, .07); add(sfx, np.sin(2 * np.pi * 55 * x) * e, t + dt, g)
    t += .75
# soft risers into each cut (filtered noise swell, no harsh whoosh)
for c in CUTS:
    L = .5; x = np.arange(int(L * SR)) / SR
    add(sfx, lowpass(rng.standard_normal(len(x)), 60) * (x / L) ** 2.5 * 1.4, c - L, .5)
# text pops
for tt in POPS:
    e, x = env(.14, .002, .035); fr = np.linspace(900, 420, len(x))
    add(sfx, np.sin(2 * np.pi * np.cumsum(fr) / SR) * e, tt, .13)
# logo sparkle at the outro
for i in range(9):
    e, x = env(.6, .003, .18); add(sfx, np.sin(2 * np.pi * note(91 + (i * 3) % 12) * x) * e, CUTS[-1] + .1 + i * .06, .04)

voice = np.zeros(n); v = load(VOICE); add(voice, v / np.abs(v).max() * .9, tl['vo'])
k = int(.3 * SR); e = np.sqrt(np.convolve(voice ** 2, np.ones(k) / k, 'same'))
duck = 1 - .5 * np.convolve(np.clip(e / .03, 0, 1), np.ones(k) / k, 'same')
mix = music * .55 * duck + sfx * (1 - .3 * (1 - duck)) + voice
fo = int(.8 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
mix = np.tanh(mix * 1.1) / np.tanh(1.1)  # gentle glue / limiter
mix /= np.abs(mix).max() / .95
st = np.stack([mix, mix], 1)
o = wave.open(OUT, 'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR)
o.writeframes((st * 32767).astype('<i2').tobytes()); o.close(); print('ok')
