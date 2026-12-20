"""Versión con MÁS EFECTOS del anuncio '¡ALTO!' (render5): pulso al ritmo, partículas doradas, vapor,
destellos de luz en los cortes, temblor + aberración cromática en cada golpe, latido rojo en el gancho
y confeti en el cierre.
Uso: python3 render6.py <carpeta_segmentos> <salida.mp4> [tiempos para previsualizar...]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, os.environ.get('FX_BASE', 'render5.py'))).read()
exec(_src[:_src.index("if __name__ == '__main__':")])
from PIL import ImageChops
import random

BEAT = 60 / 112
RNG = random.Random(7)

# ---------- impact moments (sticker landings and big words) ----------
HITS = globals().get('HITS_FX') or [.15, V(2.68), V(5.28) + .12, V(7.36) + .1, V(8.68) + .1, V(10.88) + .1, V(14.32) + .12,
        V(19.28) + .1, V(23.48) + .1, V(26.94) + .12]

def chroma(f, k):
    if k < 1: return f
    r, g, b, a = f.split(); k = int(k)
    r = ImageChops.offset(r, k, 0); b = ImageChops.offset(b, -k, 0)
    return Image.merge('RGBA', (r, g, b, a))

def beat_zoom(f, s):
    if s <= 1.001: return f
    w, h = int(W / s), int(H / s)
    return f.crop(((W - w) // 2, (H - h) // 2, (W - w) // 2 + w, (H - h) // 2 + h)).resize((W, H), Image.BILINEAR)

# ---------- glowing gold particles (bokeh) ----------
def glow_sprite(r, col, a=255):
    s = Image.new('RGBA', (r * 4, r * 4), (0, 0, 0, 0))
    ImageDraw.Draw(s).ellipse((r, r, r * 3, r * 3), fill=col + (a,))
    return s.filter(ImageFilter.GaussianBlur(r * .6))
SPR = [glow_sprite(r, c) for r in (4, 7, 11) for c in ((255, 214, 120), (255, 180, 70))]
PART = [dict(x=RNG.uniform(0, W), y=RNG.uniform(0, H), v=RNG.uniform(40, 140), sw=RNG.uniform(10, 40),
             ph=RNG.uniform(0, 6.3), s=RNG.randrange(len(SPR)), a=RNG.uniform(.35, .9)) for _ in range(46)]
def particles(f, t, dens=1.):
    for i, p in enumerate(PART):
        if i > len(PART) * dens: break
        y = (p['y'] - p['v'] * t) % (H + 100) - 50
        x = p['x'] + p['sw'] * math.sin(t * 1.3 + p['ph'])
        tw = .6 + .4 * math.sin(t * 4 + p['ph'] * 3)
        place(f, SPR[p['s']], x, y, p['a'] * tw)

# ---------- steam wisps ----------
STEAM = []
for i in range(5):
    s = Image.new('RGBA', (520, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    for _ in range(9):
        cx, cy, r = RNG.uniform(160, 360), RNG.uniform(180, 520), RNG.uniform(60, 130)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 250, 240, 38))
    STEAM.append(s.filter(ImageFilter.GaussianBlur(45)))
def steam(f, lt, strength=1.):
    for i, s in enumerate(STEAM):
        ph = (lt * .35 + i / len(STEAM)) % 1
        x = 150 + i * 200 + 50 * math.sin(lt + i)
        y = 1500 - ph * 1100
        place(f, s, x, y, math.sin(ph * math.pi) * strength, .9 + ph * .7)

# ---------- warm light leak at cuts ----------
LEAK = Image.new('RGB', (1400, 1400), (0, 0, 0))
ImageDraw.Draw(LEAK).ellipse((200, 200, 1200, 1200), fill=(255, 150, 40))
LEAK = LEAK.filter(ImageFilter.GaussianBlur(200))
def leak(f, p, flip=False):
    if not 0 <= p <= 1: return f
    lay = Image.new('RGB', (W, H), (0, 0, 0))
    x = int(-700 + p * (W + 700)) if not flip else int(W - p * (W + 700))
    lay.paste(LEAK, (x - 300, int(300 + 500 * p)))
    lay = Image.blend(Image.new('RGB', (W, H)), lay, math.sin(p * math.pi) * .85)
    rgb = ImageChops.screen(f.convert('RGB'), lay)
    return rgb.convert('RGBA')

# ---------- red heartbeat vignette for the hook ----------
yy, xx = np.mgrid[0:H, 0:W]
_d = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
_va = np.zeros((H, W, 4), np.uint8); _va[..., 0] = 170; _va[..., 1] = 10; _va[..., 2] = 10
_va[..., 3] = (np.clip((_d - .3) / .9, 0, 1) ** 1.6 * 255).astype(np.uint8)
RED_VIG = Image.fromarray(_va, 'RGBA'); del yy, xx, _d, _va
def heartbeat(t):  # double thump, ~80 bpm
    ph = (t % .75) / .75
    return max(math.exp(-ph * 18), .7 * math.exp(-max(0, ph - .22) * 18) * (ph > .22))

# ---------- confetti ----------
CONF_COL = [GOLD, RED, CREAM, (255, 140, 30), (120, 200, 90)]
def make_burst(t0, n, cx, cy, seed, a0=-math.pi, a1=0):
    r = random.Random(seed); out = []
    for _ in range(n):
        w, h = r.randint(12, 22), r.randint(22, 38)
        sp = Image.new('RGBA', (w, h), r.choice(CONF_COL) + (255,))
        ang = r.uniform(a0, a1); v = r.uniform(1300, 2200)
        out.append(dict(t0=t0, sp=sp, x=cx, y=cy, vx=math.cos(ang) * v, vy=math.sin(ang) * v,
                        rot=r.uniform(0, 360), vr=r.uniform(-600, 600)))
    return out
def cannons(t0, n, seed):  # two side confetti cannons shooting up and inward
    return make_burst(t0, n, -20, 1750, seed, -1.35, -.95) + make_burst(t0, n, W + 20, 1750, seed + 50, -2.19, -1.79)
_ct = globals().get('CONF_T') or (V(19.28), V(23.48), V(26.94))
CONF = cannons(_ct[0], 15, 1) + cannons(_ct[1], 15, 2) + cannons(_ct[2], 24, 3)
def confetti(f, t):
    for c in CONF:
        dt = t - c['t0']
        if not 0 < dt < 3: continue
        x = c['x'] + c['vx'] * dt * math.exp(-dt * .8)
        y = c['y'] + c['vy'] * dt * math.exp(-dt * .8) + 520 * dt * dt
        if y > H + 50: continue
        sp = c['sp'].rotate(c['rot'] + c['vr'] * dt, Image.NEAREST, expand=True)
        place(f, sp, x, y, clamp((3 - dt) / .6))

# ---------- wrap scenes with extra effects ----------
_base = {fn.__name__: fn for fn in FNS}
def fx_hook(lt, d, t0):
    f = _base['s_hook'](lt, d, t0)
    if lt > 1.25:
        place(f, RED_VIG, W / 2, H / 2, .35 + .65 * heartbeat(lt - 1.25))
        particles(f, lt, .5)
    return f
def fx_steamy(name, dens=.8, st=1.):
    def g(lt, d, t0):
        f = _base[name](lt, d, t0); steam(f, lt, st); particles(f, t0 + lt, dens); return f
    return g
def fx_plain(name, dens=.6):
    def g(lt, d, t0):
        f = _base[name](lt, d, t0); particles(f, t0 + lt, dens); return f
    return g
def fx_out(lt, d, t0):
    f = _base['s_out'](lt, d, t0)
    particles(f, t0 + lt, 1.)
    confetti(f, t0 + lt)
    return f
_style = globals().get('FX_STYLE') or {'s_dough': ('steam', .6, .7), 's_oven': ('steam', .8, 1.),
                                       's_racks': ('steam', .8, 1.2), 's_shop': ('plain', .4, 0)}
def _wrap(fn):
    n = fn.__name__
    if n == 's_hook': return fx_hook
    if n == 's_out': return fx_out
    kind, dens, st = _style.get(n, ('plain', .6, 0))
    return fx_steamy(n, dens, st) if kind == 'steam' else fx_plain(n, dens)
FNS[:] = [_wrap(fn) for fn in FNS]

_render_base = render
def render(t):
    f = _render_base(t).convert('RGBA')
    # light leak across every cut
    for i, c in enumerate(CUTS[1:-1]):
        if c - .35 < t < c + .45: f = leak(f, (t - (c - .35)) / .8, i % 2 == 1)
    # beat pulse (music groove) between the hook and the outro end
    if V(3.5) < t < TOTAL - .8:
        ph = ((t - V(3.5)) % BEAT) / BEAT
        f = beat_zoom(f, 1 + .022 * math.exp(-ph * 7))
    # impacts: shake + chromatic split + tiny flash
    for h in HITS:
        dt = t - h
        if 0 <= dt < .35:
            f = shake(f, dt, 18, .3)
            f = chroma(f, 10 * (1 - dt / .35))
            if dt < .08: f = Image.blend(f, Image.new('RGBA', (W, H), (255, 245, 225, 255)), .25 * (1 - dt / .08))
    return f.convert('RGB')

if __name__ == '__main__':
    print('TOTAL', round(TOTAL, 2), 'CUTS', [round(c, 2) for c in CUTS], flush=True)
    if PREVIEW:
        for s in PREVIEW:
            render(float(s)).resize((540, 960)).save(f'{SEG}/prev_{s}.jpg', quality=85)
        sys.exit()
    N = int(TOTAL * FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21',
                          '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(render(i / FPS).tobytes())
        if i % 150 == 0: print(i, '/', N, flush=True)
    p.stdin.close(); p.wait()
    json.dump({'total': TOTAL, 'cuts': CUTS[1:-1], 'pops': sorted(POPS), 'vo': VO, 'hit': .12, 'hits': HITS,
               'beat0': V(3.5)}, open(f'{SEG}/timeline.json', 'w'))
