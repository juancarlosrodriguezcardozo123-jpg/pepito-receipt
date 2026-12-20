"""Anuncio '¡ALTO!' v2: almojábanas y pandeyucas, + clips de bandejas y almojábanas doradas. Voz nueva de Lina.
Uso: python3 render5.py <carpeta_segmentos> <salida.mp4> [tiempos para previsualizar...]
"""
import os, sys, json, math, glob, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = sys.argv[1]
src = open(os.path.join(HERE, 'render.py')).read().split('\n')
helpers = '\n'.join(src[:148]).replace("Image.open('logo.png')", "Image.open(os.path.join(HERE, 'logo.png'))")
helpers = helpers.replace("OUT = sys.argv[1]", "OUT = sys.argv[2]").replace("PREVIEW = sys.argv[2:]", "PREVIEW = sys.argv[3:]")
helpers = '\n'.join(l for l in helpers.split('\n') if not l.startswith('IMG_') and not l.startswith('VFRAMES'))
exec(helpers)
tsrc = '\n'.join(src)
exec(tsrc[tsrc.index('def zoom_img'):tsrc.index('def render(')])

F_ANTON = os.path.join(HERE, 'fonts', 'anton.ttf')
F_BEBAS = os.path.join(HERE, 'fonts', 'bebas-neue.ttf')
F_SCRIPT = os.path.join(HERE, 'fonts', 'pacifico.ttf')
VO = .3
NUM1, NUM2 = '310 232 2809', '310 307 6720'

FR = {}
def seg_frame(name, i):
    fs = FR.setdefault(name, sorted(glob.glob(f'{SEG}/{name}/*.jpg')))
    i = max(0, min(len(fs) - 1, i)); key = (name, i)
    if key not in VCACHE:
        if len(VCACHE) > 30: VCACHE.clear()
        VCACHE[key] = Image.open(fs[i]).convert('RGB')
    return VCACHE[key]

def clip(name, lt, d, speed=1., z0=1.0, z1=1.12, cx0=.5, cx1=.5, cy=.5, grade=1.15):
    img = seg_frame(name, int(lt * speed * 30))
    return warm(kenburns(img, clamp(lt / d), z0, z1, cx0, cy, cx1, cy), grade).convert('RGBA')

def punch(lt, amt=.1, dur=.3):
    return 1 + amt * (1 - ease_out_cubic(lt / dur)) if lt < dur else 1

def shake(img, lt, amp=22, dur=.35):
    if lt > dur or lt < 0: return img
    k = (1 - lt / dur) * amp
    return img.transform((W, H), Image.AFFINE, (1, 0, -k * math.sin(lt * 95), 0, 1, -k * math.cos(lt * 77)), Image.BILINEAR)

# ---------- new type system ----------
def anton(t, size, fill=CREAM, stroke=0):
    return text_layer(t, F_ANTON, size, fill=fill, tracking=1, stroke=stroke, stroke_fill=BROWN)
def script(t, size, fill=GOLD):
    return text_layer(t, F_SCRIPT, size, fill=fill, stroke=3, stroke_fill=BROWN)
def sticker(t, size, bg=GOLD, fg=BROWN, angle=-3, font=None, padx=34, pady=10):
    """bold label on a tilted color block"""
    tl = text_layer(t, font or F_ANTON, size, fill=fg, tracking=1, shadow=False)
    w, h = tl.width + padx * 2, tl.height + pady * 2
    lay = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((20, 28, w + 20, h + 28), fill=(0, 0, 0, 140))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(lay).rectangle((20, 20, w + 20, h + 20), fill=bg + (255,))
    lay.alpha_composite(tl, (20 + padx, 20 + pady))
    return lay.rotate(angle, Image.BICUBIC, expand=True)
def bebas(t, size, fill=CREAM, tracking=6):
    return text_layer(t, F_BEBAS, size, fill=fill, tracking=tracking)

# hook
H_ALTO = sticker('¡ALTO!', 300, bg=RED, fg=CREAM, angle=-4, padx=50, pady=6)
HOOK_W = [('NO', 0), ('VEAS', 0), ('ESTE', 1), ('VIDEO', 1), ('CON', 2), ('HAMBRE', 3)]
HOOK_L = {w: anton(w, {'HAMBRE': 250, 'CON': 120}.get(w, 170), fill=GOLD if w == 'HAMBRE' else CREAM, stroke=4) for w, _ in HOOK_W}
HOOK_Y = {0: 690, 1: 900, 2: 1070, 3: 1250}
HOOK_X = {}
for _r in range(4):  # lay each row out centered, words side by side
    ws = [w for w, r in HOOK_W if r == _r]
    tot = sum(HOOK_L[w].width for w in ws) - 5 * (len(ws) - 1)
    x = W / 2 - tot / 2
    for w in ws:
        HOOK_X[w] = x + HOOK_L[w].width / 2; x += HOOK_L[w].width - 5
# scenes
T_EN = bebas('EN', 64, GOLD, 14)
T_LILI = script('Almojábanas Lili', 120)
T_CERO = sticker('TODO DESDE CERO', 120, bg=GOLD, angle=-3)
T_MASA = sticker('MASA FRESCA', 130, bg=CREAM, angle=2)
T_HORNO = sticker('HORNO BIEN CALIENTE', 104, bg=RED, fg=CREAM, angle=-2)
T_BAND = sticker('BANDEJAS LISTAS', 104, bg=GOLD, angle=-2)
T_ALMO = anton('ALMOJÁBANAS', 160, GOLD, 5)
T_PANY = sticker('Y PANDEYUCAS', 120, bg=RED, fg=CREAM, angle=-3)
T_DORA = script('doraditas', 120)
T_CALI = script('y calientitas', 110, CREAM)
T_FRESQ = sticker('¡FRESQUITAS!', 150, bg=GOLD, angle=-4)
T_MESA = script('listas para tu mesa', 100, CREAM)
T_VEN = anton('VEN A VISITARNOS', 116, CREAM, 4)
# outro
LOGO_BIG = with_shadow(logo_sized(470), 18, .65, (0, 16))
O_PIDE = sticker('HAZ TU PEDIDO', 110, bg=GOLD, angle=-2)
def phone(num, bg):
    D = 112
    ic = Image.new('RGBA', (D, D), (0, 0, 0, 0)); dr = ImageDraw.Draw(ic)
    dr.ellipse((0, 0, D - 1, D - 1), fill=bg + (255,))
    fi = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 64)
    dr.text((D / 2, D / 2 + 2), '\u260E', font=fi, fill=BROWN if bg != RED else CREAM, anchor='mm')
    n = anton(num, 116, CREAM, 3)
    lay = Image.new('RGBA', (D + 26 + n.width, max(D, n.height)), (0, 0, 0, 0))
    lay.alpha_composite(ic, (0, (lay.height - D) // 2)); lay.alpha_composite(n, (D + 26, (lay.height - n.height) // 2))
    return lay
O_N1, O_N2 = phone(NUM1, GOLD), phone(NUM2, RED)
O_O = script('o', 70, GOLD)
O_LBL = bebas('LLAMA O ESCRIBE', 54, GOLD, 10)
O_TE = sticker('¡TE ESPERAMOS!', 96, bg=RED, fg=CREAM, angle=-3)
O_TAG = bebas('ALMOJÁBANAS LILI  •  UNA TRADICIÓN LLENA DE SABOR', 38, CREAM, 4)
RAYS = Image.new('RGBA', (1500, 1500), (0, 0, 0, 0))
_d = ImageDraw.Draw(RAYS)
for i in range(18): _d.pieslice((0, 0, 1499, 1499), i * 20, i * 20 + 9, fill=GOLD + (50,))
_m = Image.new('L', RAYS.size, 0); ImageDraw.Draw(_m).ellipse((0, 0, 1499, 1499), fill=255)
_m = _m.filter(ImageFilter.GaussianBlur(120))
RAYS.putalpha(Image.fromarray((np.asarray(RAYS.split()[3]).astype(np.float32) * np.asarray(_m) / 255).astype(np.uint8)))

POPS = []
def hl(f, lay, y, t_abs, lt, t0, kind='pop', x=W / 2, out=1e9):
    tp = round(t_abs, 2)
    if tp not in POPS: POPS.append(tp)
    anim(f, lay, x, y, lt, t_abs - t0, out, kind, .45)

def V(t): return t + VO  # narration time -> timeline time

# ---------- scenes ----------
def s_hook(lt, d, t0):
    if lt < 1.25:  # ¡ALTO! slam over the glowing oven
        f = clip('ovenglow', lt, d, 1, 1.35 * punch(lt, .25, .25), 1.2, .5, .5, .5, 1.25)
        f = shake(f, lt - .15)
        dark = Image.new('RGBA', (W, H), (40, 0, 0, 90)); f.alpha_composite(dark)
        p = (lt - .12) / .22
        if p > 0:
            place(f, H_ALTO, W / 2, 900, clamp(p * 3), 2.6 - 1.6 * ease_out_cubic(p))
        if .12 < lt < .3:
            f = Image.blend(f, Image.new('RGBA', (W, H), (255, 240, 220, 255)), (1 - (lt - .12) / .18) * .6)
        return f
    l = lt - 1.25
    f = clip('oven2', l, d - 1.25, 1, 1.15 * punch(l), 1.3, .5, .5, .5, 1.2)
    f.alpha_composite(Image.new('RGBA', (W, H), (20, 9, 2, 70)))
    times = [V(1.2), V(1.44), V(1.84), V(2.08), V(2.4), V(2.6)]
    for (w, r), tt in zip(HOOK_W, times):
        hl(f, HOOK_L[w], HOOK_Y[r], tt, lt, t0, 'pop', x=HOOK_X[w])
    return f

def s_dough(lt, d, t0):
    f = clip('dough', lt, d, 1.2, 1.0, 1.15, .5, .5, .5)
    f.alpha_composite(G_BOTTOM)
    hl(f, T_EN, 1060, V(3.88), lt, t0, 'up')
    hl(f, T_LILI, 1190, V(4.0), lt, t0)
    hl(f, T_CERO, 1390, V(5.2), lt, t0, 'drop')
    return f

def s_trays(lt, d, t0):
    f = clip('trays', lt, d, 1, 1.05 * punch(lt), 1.2, .45, .55, .5, 1.25)
    f.alpha_composite(G_BOTTOM)
    hl(f, T_MASA, 1180, V(7.44), lt, t0, 'left')
    hl(f, T_BAND, 1400, V(8.72), lt, t0, 'right')
    return f

def s_oven(lt, d, t0):
    f = clip('ovenA', lt, d, .9, 1.1 * punch(lt), 1.3, .5, .5, .5, 1.25)
    f.alpha_composite(G_BOTTOM)
    hl(f, T_HORNO, 1300, V(10.24), lt, t0, 'drop')
    return f

SPLIT = .75  # rack1 ("¡y salen…") then the golden almojábanas clip
def s_racks(lt, d, t0):
    if lt < SPLIT: name, l, f = 'rack1', lt, clip('rack1', lt, SPLIT, 1, 1.15 * punch(lt), 1.05, .4, .5, .5, 1.2)
    else:
        name, l = 'golden', lt - SPLIT
        f = clip('golden', l, d - SPLIT, 1, 1.12 * punch(l), 1.0, .55, .7, .5, 1.15)
    f.alpha_composite(G_BOTTOM)
    hl(f, T_ALMO, 1080, V(13.16), lt, t0)
    hl(f, T_PANY, 1260, V(13.92), lt, t0, 'drop')
    hl(f, T_DORA, 1440, V(14.64), lt, t0, 'left')
    hl(f, T_CALI, 1580, V(15.44), lt, t0, 'right')
    if name == 'golden' and l < .18:
        f = Image.blend(f, Image.new('RGBA', (W, H), (255, 250, 235, 255)), (1 - l / .18) * .6)
    return f

def s_truck(lt, d, t0):
    f = clip('truck', lt, d, 1, 1.05, 1.15, .45, .55, .5)
    f.alpha_composite(G_BOTTOM)
    hl(f, T_FRESQ, 1220, V(16.96), lt, t0, 'drop')
    hl(f, T_MESA, 1420, V(18.0), lt, t0, 'up')
    return f

def s_shop(lt, d, t0):
    f = clip('shop', lt, d, 1, 1.0, 1.15, .35, .45, .5)
    f.alpha_composite(G_BOTTOM)
    hl(f, T_VEN, 1300, V(19.73), lt, t0)
    return f

BG_O = {}
def s_out(lt, d, t0):
    k = int(lt * 30 * .5)
    if k not in BG_O:
        BG_O.clear()
        b = kenburns(seg_frame('rack2', k), 0, 1.15, 1.15).filter(ImageFilter.GaussianBlur(26))
        BG_O[k] = Image.blend(b, Image.new('RGB', (W, H), BROWN), .58).convert('RGBA')
    f = BG_O[k].copy()
    place(f, RAYS.rotate(lt * 16, Image.BILINEAR), W / 2, 420, clamp(lt / .6), .5 + .4 * ease_out_cubic(lt / .8))
    p = (lt - .05) / .9
    if p > 0:
        rl = LOGO_BIG.rotate(-360 * (1 - ease_out_cubic(p)), Image.BICUBIC)
        place(f, rl, W / 2, 420, clamp(p * 2.5), ease_out_back(p) * (1 + .025 * math.sin(lt * 3.2)))
    hl(f, O_PIDE, 790, V(20.72), lt, t0, 'drop')
    hl(f, O_LBL, 930, V(21.3), lt, t0, 'up')
    hl(f, O_N1, 1060, V(21.8), lt, t0)
    hl(f, O_O, 1185, V(25.36), lt, t0, 'up')
    hl(f, O_N2, 1300, V(25.88), lt, t0)
    if lt > V(29.27) - t0:
        q = (lt - (V(29.27) - t0)) / .5
        if round(V(29.27), 2) not in POPS: POPS.append(round(V(29.27), 2))
        place(f, O_TE, W / 2, 1500, clamp(q * 2), ease_out_back(q) * (1 + .04 * math.sin(q * 6)))
    hl(f, O_TAG, 1680, V(26.4), lt, t0, 'up')
    return f

CUTS = [0, V(3.6), V(7.3), V(10.15), V(12.3), V(16.85), V(19.65), V(20.65), V(30.4) + 1.0]
FNS = [s_hook, s_dough, s_trays, s_oven, s_racks, s_truck, s_shop, s_out]
TRK = ['flash', 'zoom', 'whip', 'flash', 'whip', 'zoom', 'circle', None]
# effects layer (render6.py) settings for this version
HITS_FX = [.15, V(2.6), V(5.2) + .12, V(7.44) + .1, V(8.72) + .1, V(10.24) + .12, V(12.48), V(13.92) + .12,
           V(16.96) + .12, V(21.8) + .1, V(25.88) + .1, V(29.27) + .12]
CONF_T = (V(21.8), V(25.88), V(29.27))
FX_STYLE = {'s_dough': ('steam', .6, .7), 's_trays': ('plain', .7, 0), 's_oven': ('steam', .8, 1.), 's_racks': ('steam', .8, 1.2),
            's_shop': ('plain', .4, 0)}
TR = .3
TOTAL = CUTS[-1]

def scene(k, t):
    return FNS[k](t - CUTS[k], CUTS[k + 1] - CUTS[k], CUTS[k])

def render(t):
    k = max(i for i in range(len(FNS)) if CUTS[i] <= t)
    f = scene(k, t)
    if k > 0 and t < CUTS[k] + TR:
        f = transition(TRK[k - 1], scene(k - 1, t), f, (t - CUTS[k]) / TR)
    f = f.copy(); f.alpha_composite(VIGNETTE)
    if 1.0 < t < CUTS[-2] - .1:
        place(f, LOGO_WM, W - 125, 145, clamp((t - 1.0) / .4) * .95)
    if t > TOTAL - .5: f = Image.blend(f, Image.new('RGBA', (W, H), (0, 0, 0, 255)), clamp((t - (TOTAL - .5)) / .5))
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
    json.dump({'total': TOTAL, 'cuts': CUTS[1:-1], 'pops': sorted(POPS), 'vo': VO, 'hit': .12},
              open(f'{SEG}/timeline.json', 'w'))
