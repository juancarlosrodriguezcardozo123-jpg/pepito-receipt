"""Anuncio 'Así se hacen las almojábanas Lili' con los videos del proceso.
Uso: python3 render3.py <carpeta_segmentos> <salida.mp4> [tiempos para previsualizar...]
"""
import os, sys, json, math, glob, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = sys.argv[1]
# reuse helpers (fonts, kenburns, text layers, logo...) from render.py
src = open(os.path.join(HERE, 'render.py')).read().split('\n')
helpers = '\n'.join(src[:148]).replace("Image.open('logo.png')", "Image.open(os.path.join(HERE, 'logo.png'))")
helpers = helpers.replace("OUT = sys.argv[1]", "OUT = sys.argv[2]").replace("PREVIEW = sys.argv[2:]", "PREVIEW = sys.argv[3:]")
helpers = '\n'.join(l for l in helpers.split('\n') if not l.startswith('IMG_') and not l.startswith('VFRAMES'))
exec(helpers)
tsrc = '\n'.join(src)
exec(tsrc[tsrc.index('def zoom_img'):tsrc.index('def render(')])

VO = 0.5  # narration offset in the timeline
WORDS = json.load(open(os.path.join(HERE, 'narracion_tiempos.json')))
def wt(word, n=1):  # timeline time of the n-th occurrence of a word
    c = 0
    for w, a, b in WORDS:
        if w == word or w.strip('¡!.,:') == word:
            c += 1
            if c == n: return a + VO
    raise KeyError(word)

# ---------- clip frames ----------
FR = {}
def seg_frame(name, i):
    fs = FR.setdefault(name, sorted(glob.glob(f'{SEG}/{name}/*.jpg')))
    i = max(0, min(len(fs) - 1, i))
    key = (name, i)
    if key not in VCACHE:
        if len(VCACHE) > 40: VCACHE.clear()
        VCACHE[key] = Image.open(fs[i]).convert('RGB')
    return VCACHE[key]

def clip(name, lt, speed=1., z0=1.0, z1=1.1, cy=.5, grade=1.0):
    img = seg_frame(name, int(lt * speed * FPS))
    return warm(kenburns(img, clamp(lt / 4), z0, z1, .5, cy, .5, cy), grade).convert('RGBA')

def punch(lt, amt=.08, dur=.3):
    return 1 + amt * (1 - ease_out_cubic(lt / dur)) if lt < dur else 1

def flash(f, lt, dur=.18):
    if lt < dur:
        return Image.blend(f, Image.new('RGBA', (W, H), (255, 250, 235, 255)), (1 - lt / dur) * .7)
    return f

# ---------- text ----------
def big(t, size=120, fill=GOLD): return text_layer(t, F_BLACK, size, fill=fill, tracking=2, stroke=5, stroke_fill=BROWN)
H_MADRU = pill('MADRUGADA', 44, bg=RED, fg=CREAM, tracking=10, padx=36, pady=16)
H_LILI = big('Almojábanas Lili', 104)
H_QUESO = big('QUESO FRESCO', 104)
H_MAIZ = big('HARINA DE MAÍZ', 96)
H_MASA = big('MASA PERFECTA', 96)
H_AMOR = big('HECHO CON AMOR', 94, CREAM)
H_MANO = big('HECHAS A MANO', 100)
H_UNA = pill('UNA POR UNA', 48, bg=CREAM, tracking=6)
H_HORNO = big('AL HORNO', 132, CREAM)
H_DORA = big('¡DORADITAS!', 116)
H_ADJ = [pill(w, 60, bg=c, fg=fg, tracking=4, padx=46, pady=20) for w, c, fg in
         [('CALIENTITAS', RED, CREAM), ('SUAVES', CREAM, BROWN), ('LLENAS DE SABOR', GOLD, BROWN)]]
H_TRAD = text_layer('una tradición llena de sabor', F_SERIF, 66, fill=CREAM)
LOGO_BIG = with_shadow(logo_sized(560), 18, .65, (0, 16))
O_PIDE = big('¡HAZ TU PEDIDO!', 100)
O_LBL = text_layer('PEDIDOS  •  LLAMA O ESCRIBE', F_BOLD, 40, fill=GOLD, tracking=6)
def phone_layer():
    num = text_layer('310 232 2809', F_BLACK, 100, fill=CREAM, tracking=3)
    D = 120
    ic = Image.new('RGBA', (D, D), (0, 0, 0, 0)); dr = ImageDraw.Draw(ic)
    dr.ellipse((0, 0, D - 1, D - 1), fill=GOLD + (255,))
    fi = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 70)
    dr.text((D / 2, D / 2 + 2), '☎', font=fi, fill=BROWN, anchor='mm')
    lay = Image.new('RGBA', (D + 26 + num.width, max(D, num.height)), (0, 0, 0, 0))
    lay.alpha_composite(ic, (0, (lay.height - D) // 2)); lay.alpha_composite(num, (D + 26, (lay.height - num.height) // 2 + 4))
    return lay
O_PHONE = phone_layer()
O_BTN = pill('PÍDELAS CALIENTITAS', 54, tracking=4, padx=50, pady=24)

def hl(f, lay, y, t_abs, lt0, kind='pop', x=W / 2, out=None):
    """headline: appears at absolute timeline time t_abs (scene started at lt0)."""
    anim(f, lay, x, y, lt0, t_abs, out if out is not None else 1e9, kind, .5)

# ---------- captions (karaoke style) ----------
CHUNKS = []
cur = []
for w, a, b in WORDS:
    cur.append((w, a + VO, b + VO))
    if w[-1] in '.,:!' or w.endswith('...') or len(cur) >= 5 or w == '310 232 2809':
        CHUNKS.append(cur); cur = []
if cur: CHUNKS.append(cur)
_m = []
for ch in CHUNKS:  # never leave a single word alone on screen
    if len(ch) == 1 and _m and len(_m[-1]) + 1 <= 7 and ch[0][0] != '310 232 2809':
        _m[-1] = _m[-1] + ch
    else:
        _m.append(ch)
CHUNKS = _m
CF = ImageFont.truetype(F_BLACK, 62)
CAP_CACHE = {}
def caption_layer(ci, wi):
    key = (ci, wi)
    if key in CAP_CACHE: return CAP_CACHE[key]
    words = [w for w, _, _ in CHUNKS[ci]]
    sp = CF.getlength(' ')
    widths = [CF.getlength(w) for w in words]
    tw = sum(widths) + sp * (len(words) - 1)
    # wrap into 2 lines if too wide
    lines = [list(range(len(words)))]
    if tw > W - 140:
        acc = 0; cut = 0
        for i, wd in enumerate(widths):
            if acc + wd > tw / 2 and i > 0: cut = i; break
            acc += wd + sp
        lines = [list(range(cut)), list(range(cut, len(words)))]
    lh = 80
    lw = max(sum(widths[i] for i in ln) + sp * (len(ln) - 1) for ln in lines)
    bw, bh = int(lw + 70), int(lh * len(lines) + 34)
    lay = Image.new('RGBA', (bw + 20, bh + 20), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((10, 10, bw + 10, bh + 10), 26, fill=(20, 9, 2, 170))
    d = ImageDraw.Draw(lay)
    for li, ln in enumerate(lines):
        x = 10 + (bw - (sum(widths[i] for i in ln) + sp * (len(ln) - 1))) / 2
        y = 10 + 17 + li * lh
        for i in ln:
            on = i == wi
            d.text((x, y), words[i], font=CF, fill=(GOLD if on else CREAM), stroke_width=3, stroke_fill=BROWN)
            x += widths[i] + sp
    CAP_CACHE[key] = lay
    return lay

CAP_END = wt('Haz')  # captions stop when the outro card takes over
def draw_caption(f, t):
    if t >= CAP_END - .05: return
    ci = None
    for i, ch in enumerate(CHUNKS):
        nxt = CHUNKS[i + 1][0][1] if i + 1 < len(CHUNKS) else 1e9
        if ch[0][1] - .05 <= t < min(nxt, ch[-1][2] + .6): ci = i
    if ci is None: return
    ch = CHUNKS[ci]
    wi = max([j for j, (_, a, _) in enumerate(ch) if a <= t] or [0])
    lay = caption_layer(ci, wi)
    p = (t - ch[0][1] + .05) / .18
    place(f, lay, W / 2, 1650, clamp(p * 1.5), .9 + .1 * ease_out_back(p))

# ---------- scenes (local time lt, duration d) ----------
def sc_night(lt, d, t0):
    f = clip('night', lt, 5.2 / 6.3, 1.1, 1.22, .45, .9)
    f.alpha_composite(G_BOTTOM); f.alpha_composite(G_TOP)
    hl(f, H_MADRU, 1180, .3, lt)
    hl(f, H_LILI, 1320, wt('Almojábanas') - t0, lt)
    return f

def sc_cheese(lt, d, t0):
    f = clip('cheese', lt, 1, 1.0, 1.15).convert('RGBA')
    f.alpha_composite(G_BOTTOM)
    hl(f, H_QUESO, 1290, wt('queso') - t0, lt)
    return flash(f, lt)

def sc_mix(lt, d, t0):  # three quick cuts
    sub = [('flour', 0), ('corn', 2.0), ('mix', 4.0)]
    name, s0 = [s for s in sub if lt >= s[1]][-1]
    l = lt - s0
    f = clip(name, l, 1, 1.05 * punch(l), 1.15, .5)
    f.alpha_composite(G_BOTTOM)
    hl(f, H_MAIZ, 1290, wt('harina') - t0, lt, out=wt('lograr') - t0)
    hl(f, H_MASA, 1290, wt('masa') - t0, lt)
    return flash(f, l) if s0 > 0 else f

def sc_love(lt, d, t0):
    name, l = ('hands', lt) if lt < 1.7 else ('dough', lt - 1.7)
    f = clip(name, l, 1, 1.05 * punch(l), 1.12)
    f.alpha_composite(G_BOTTOM)
    hl(f, H_AMOR, 1290, wt('amor') - t0 - .3, lt)
    return flash(f, l) if name == 'dough' else f

def sc_shape(lt, d, t0):
    f = clip('shape', lt, 3.2 / 3.7, 1.0, 1.1, .5)
    f.alpha_composite(G_BOTTOM)
    hl(f, H_MANO, 1270, wt('mano') - t0 - .2, lt)
    hl(f, H_UNA, 1400, wt('una') - t0, lt, 'up')
    return f

def sc_oven(lt, d, t0):
    f = clip('oven', lt, 1, 1.05, 1.25, .6, 1.3)
    f.alpha_composite(G_BOTTOM)
    hl(f, H_HORNO, 1270, wt('horno') - t0, lt, out=wt('doraditas') - t0 - .1)
    hl(f, H_DORA, 1270, wt('doraditas') - t0, lt)
    return f

def sc_pile(lt, d, t0):
    f = clip('pile', lt, 4.1 / 5.6, 1.2 * punch(lt, .12), 1.0, .5, 1.1)
    f.alpha_composite(G_BOTTOM)
    for i, w in enumerate(['calientitas', 'suaves', 'sabor']):
        hl(f, H_ADJ[i], 1080 + i * 140, wt(w) - t0, lt)
    return flash(f, lt, .25)

def sc_dawn(lt, d, t0):
    f = clip('dawn', lt, 1, 1.0, 1.12, .5)
    f.alpha_composite(G_BOTTOM)
    p = (lt - (wt('Almojábanas', 2) - t0 - .3)) / .9
    if p > 0:
        rl = LOGO_BIG.rotate(-360 * (1 - ease_out_cubic(p)), Image.BICUBIC)
        place(f, rl, W / 2, 760, clamp(p * 2.5), ease_out_back(p) * .9)
    return f

BG_O = {}
def sc_out(lt, d, t0):
    img = seg_frame('outbg', int(lt * .8 * FPS))
    k = int(lt * .8 * FPS)
    if k not in BG_O:
        BG_O.clear()
        b = kenburns(img, 0, 1.15, 1.15).filter(ImageFilter.GaussianBlur(24))
        BG_O[k] = Image.blend(b, Image.new('RGB', (W, H), BROWN), .5).convert('RGBA')
    f = BG_O[k].copy()
    place(f, RAYS.rotate(lt * 16, Image.BILINEAR), W / 2, 470, clamp(lt / .6), .55 + .4 * ease_out_cubic(lt / .8))
    place(f, LOGO_BIG, W / 2, 470, clamp(lt / .3), 1 + .025 * math.sin(lt * 3.2))
    hl(f, O_PIDE, 900, .1, lt)
    hl(f, O_LBL, 1060, wt('al') - t0 - .3, lt, 'up')
    hl(f, O_PHONE, 1175, wt('310 232 2809') - t0, lt)
    if lt > 2.2:
        p = (lt - 2.2) / .55
        place(f, O_BTN, W / 2, 1360, clamp(p * 2), ease_out_back(p) * (1 + .045 * math.sin((lt - 2.2) * 2 * math.pi * 1.3)))
    hl(f, text_layer('Una tradición llena de sabor', F_SEMI, 40, fill=CREAM), 1500, 3.0, lt, 'up')
    return f

RAYS = Image.new('RGBA', (1500, 1500), (0, 0, 0, 0))
_d = ImageDraw.Draw(RAYS)
for i in range(18): _d.pieslice((0, 0, 1499, 1499), i * 20, i * 20 + 9, fill=GOLD + (55,))
_m = Image.new('L', RAYS.size, 0); ImageDraw.Draw(_m).ellipse((0, 0, 1499, 1499), fill=255)
_m = _m.filter(ImageFilter.GaussianBlur(120))
RAYS.putalpha(Image.fromarray((np.asarray(RAYS.split()[3]).astype(np.float32) * np.asarray(_m) / 255).astype(np.uint8)))

# cut points follow the narration
CUTS = [0, wt('Todo') - .1, wt('Lo') - .1, wt('Con') - .1, wt('Cada') - .1, wt('Al') - .1,
        wt('¡Y') - .1, wt('Almojábanas', 2) - .25, wt('Haz') - .1, wt('310 232 2809') + 4.0 + 2.4]
FNS = [sc_night, sc_cheese, sc_mix, sc_love, sc_shape, sc_oven, sc_pile, sc_dawn, sc_out]
TRK = ['zoom', 'flash', 'flash', 'zoom', 'flash', 'circle', 'zoom', 'slide', None]
TR = .3
TOTAL = CUTS[-1]

def scene(k, t):
    t0 = CUTS[k]
    return FNS[k](t - t0, CUTS[k + 1] - t0, t0)

def render(t):
    k = max(i for i in range(len(FNS)) if CUTS[i] <= t)
    f = scene(k, t)
    if k > 0 and t < CUTS[k] + TR:
        f = transition(TRK[k - 1], scene(k - 1, t), f, (t - CUTS[k]) / TR)
    f = f.copy(); f.alpha_composite(VIGNETTE)
    if t < CUTS[-2] - .2:  # watermark logo until the outro
        place(f, LOGO_WM, W - 125, 145, clamp((t - .4) / .4) * .95)
    draw_caption(f, t)
    if t < .3: f = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), f, t / .3)
    if t > TOTAL - .5: f = Image.blend(f, Image.new('RGBA', (W, H), (0, 0, 0, 255)), clamp((t - (TOTAL - .5)) / .5))
    return f.convert('RGB')

if __name__ == '__main__':
    print('TOTAL', round(TOTAL, 2), 'CUTS', [round(c, 2) for c in CUTS], flush=True)
    json.dump({'total': TOTAL, 'cuts': CUTS, 'vo': VO}, open(os.path.join(SEG, 'timeline.json'), 'w'))
    if PREVIEW:
        for s in PREVIEW:
            render(float(s)).resize((540, 960)).save(f'{SEG}/prev_{s}.jpg', quality=85)
        sys.exit()
    N = int(TOTAL * FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                          '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(render(i / FPS).tobytes())
        if i % 150 == 0: print(i, '/', N, flush=True)
    p.stdin.close(); p.wait()
