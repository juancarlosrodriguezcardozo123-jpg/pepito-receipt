"""Mezcla de audio para render3: sonido real de los clips + efectos + música + voz (opcional).
Uso: python3 mix3.py <carpeta_segmentos> <salida.wav> [voz.mp3]
"""
import os, sys, json, wave, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SEG, OUT = sys.argv[1], sys.argv[2]
VOICE = sys.argv[3] if len(sys.argv) > 3 else None
SR = 44100
tl = json.load(open(f'{SEG}/timeline.json'))
TOTAL, CUTS, VO = tl['total'], tl['cuts'], tl['vo']
WORDS = json.load(open(os.path.join(HERE, 'narracion_tiempos.json')))
n = int(TOTAL * SR) + SR
rng = np.random.default_rng(7)

def wt(word, k=1):
    c = 0
    for w, a, b in WORDS:
        if w == word or w.strip('¡!.,:') == word:
            c += 1
            if c == k: return a + VO
def load_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
    if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(1)
    return a
def decode(p):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'])
    return np.frombuffer(raw, '<i2').astype(np.float32) / 32768
def add(buf, sig, t, g=1.):
    i = int(t * SR); j = min(len(buf), i + len(sig))
    if i < len(buf) and j > i: buf[i:j] += sig[:j - i] * g
def fade(sig, fi=.06, fo=.12):
    s = sig.copy(); a = int(fi * SR); b = int(fo * SR)
    if len(s) > a + b:
        s[:a] *= np.linspace(0, 1, a); s[-b:] *= np.linspace(1, 0, b)
    return s
def env(L, a=.005, d=.3):
    t = np.arange(int(L * SR)) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d), t

# ---------- 1. real sound from the clips (mixer, room, street) ----------
amb = np.zeros(n)
def place_clip(name, t, dur, speed=1., gain=1.):
    if not KEEP_CLIP_AUDIO: return
    a = load_wav(f'{SEG}/{name}.wav')
    rms = np.sqrt(np.mean(a ** 2)) + 1e-6
    a = a / rms * 0.05  # normalize loudness
    need = int(dur * SR)
    idx = np.arange(need) * speed
    idx = idx[idx < len(a) - 1]
    s = np.interp(idx, np.arange(len(a)), a)
    add(amb, fade(s), t, gain)
C = CUTS
KEEP_CLIP_AUDIO = os.environ.get('CLIP_AUDIO', '0') == '1'  # off: no original sound from the clips
place_clip('night', C[0], C[1] - C[0] + .3, 5.2 / 6.3, .5)
place_clip('cheese', C[1], C[2] - C[1] + .3, 1, 1)
place_clip('flour', C[2], 2.0 + .1); place_clip('corn', C[2] + 2.0, 2.1); place_clip('mix', C[2] + 4.0, C[3] - C[2] - 4 + .3)
place_clip('hands', C[3], 1.8); place_clip('dough', C[3] + 1.7, C[4] - C[3] - 1.7 + .3)
place_clip('shape', C[4], C[5] - C[4] + .3, 3.2 / 3.7, .8)
place_clip('oven', C[5], C[6] - C[5] + .3, 1, .9)
place_clip('pile', C[6], C[7] - C[6] + .3, 4.1 / 5.6, .7)
place_clip('dawn', C[7], C[8] - C[7] + .3, 1, .5)

# ---------- 2. sound effects ----------
sfx = np.zeros(n)
# night crickets
t = np.arange(int((C[1] + .3) * SR)) / SR
chirp = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 28 * t) > .2) * (np.sin(2 * np.pi * 1.4 * t + 1) > .55)
chirp2 = np.sin(2 * np.pi * 3900 * t) * (np.sin(2 * np.pi * 31 * t) > .2) * (np.sin(2 * np.pi * 1.1 * t) > .6)
add(sfx, fade((chirp * .012 + chirp2 * .008), .5, .4), 0)
# soft "pop" when each headline appears
def pop(tt, g=.18, f0=900, f1=420):
    e, x = env(.14, .002, .035); fr = np.linspace(f0, f1, len(x))
    add(sfx, np.sin(2 * np.pi * np.cumsum(fr) / SR) * e, tt, g)
for tt in [.3, wt('Almojábanas'), wt('queso'), wt('harina'), wt('masa'), wt('amor') - .3, wt('mano') - .2, wt('una'),
           wt('horno'), wt('doraditas'), wt('calientitas'), wt('suaves'), wt('sabor'), C[8] + .1, wt('310 232 2809')]:
    pop(tt)
# soft chime on every scene change
def note(m): return 440 * 2 ** ((m - 69) / 12)
for k, c in enumerate(C[1:-1]):
    for m, dt, g in ((88, 0, .07), (95, .06, .04)):
        e, x = env(1.0, .004, .3); f = note(m - (k % 3) * 2)
        add(sfx, (np.sin(2 * np.pi * f * x) + .25 * np.sin(2 * np.pi * 2.01 * f * x)) * e, c - .02 + dt, g)
# oven: warm crackle + "ding" of the oven timer at the end
L = C[6] - C[5]
cr = np.zeros(int(L * SR))
for _ in range(int(L * 60)):
    i = rng.integers(0, len(cr) - 400); cr[i:i + 300] += rng.standard_normal(300) * np.exp(-np.arange(300) / 40) * rng.uniform(.2, 1)
add(sfx, fade(cr * .05, .3, .3), C[5])
for m, g in ((84, .16), (96, .05)):
    e, x = env(2.2, .002, .7); f = note(m)
    add(sfx, (np.sin(2 * np.pi * f * x) + .3 * np.sin(2 * np.pi * 2.76 * f * x) * np.exp(-x * 6)) * e, C[6] - .35, g)
# sparkle shimmer when the logo appears
for i in range(7):
    e, x = env(.6, .003, .18); f = note(91 + (i * 3) % 12)
    add(sfx, np.sin(2 * np.pi * f * x) * e, wt('Almojábanas', 2) - .3 + i * .07, .035)

# ---------- 3. music bed (same style as the other videos) ----------
subprocess.run(['python3', os.path.join(HERE, 'music.py'), str(TOTAL), ','.join(str(c) for c in C[1:-1]), 'soft'],
               cwd=SEG, check=True)
m = load_wav(f'{SEG}/music.wav'); mus = np.zeros(n); mus[:len(m)] = m[:n]
# remove the music's own transition chimes duplication: keep it, it is soft

# ---------- 4. voice + ducking ----------
voice = np.zeros(n)
speaking = np.zeros(n)
for w, a, b in WORDS:
    speaking[int((a + VO - .15) * SR):int((b + VO + .25) * SR)] = 1
k = int(.25 * SR); speaking = np.convolve(speaking, np.ones(k) / k, 'same')
if VOICE:
    v = decode(VOICE); v = v / (np.abs(v).max() + 1e-6) * .9
    add(voice, v, VO)
duck = 1 - .55 * speaking if VOICE else np.ones(n)
mix = voice * 1.0 + mus * .45 * duck + amb * .9 * (1 - .4 * speaking if VOICE else 1) + sfx
if VOICE:
    bed = mix - voice; sp = speaking > .9
    r = lambda x: 20 * np.log10(np.sqrt(np.mean(x[sp] ** 2)) + 1e-9)
    print('voz %.1f dB | fondo mientras habla %.1f dB' % (r(voice), r(bed)))
mix[int(TOTAL * SR):] = 0
fo = int(.6 * SR); e = int(TOTAL * SR); mix[e - fo:e] *= np.linspace(1, 0, fo)
mix = mix / (np.abs(mix).max() + 1e-6) * .95
st = np.stack([mix, mix], 1)[:int(TOTAL * SR)]
w = wave.open(OUT, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st * 32767).astype('<i2').tobytes()); w.close()
print('ok', OUT, 'voice' if VOICE else 'sin voz')
