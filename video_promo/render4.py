"""Anuncio 'Haz una parada': mañana en la vía, carro de almojábanas recién horneadas, paquetes para llevar.
Uso: python3 render4.py <carpeta_segmentos> <salida.mp4> [tiempos para previsualizar...]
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

FR = {}
def seg_frame(name, i):
    fs = FR.setdefault(name, sorted(glob.glob(f'{SEG}/{name}/*.jpg')))
    i = max(0, min(len(fs) - 1, i)); key = (name, i)
    if key not in VCACHE:
        if len(VCACHE) > 30: VCACHE.clear()
        VCACHE[key] = Image.open(fs[i]).convert('RGB')
    return VCACHE[key]
BOLSAS = Image.open(f'{SEG}/bolsas.jpg').convert('RGB')

def punch(lt, amt=.09, dur=.3):
    return 1 + amt * (1 - ease_out_cubic(lt / dur)) if lt < dur else 1

# ---------- text ----------
def big(t, size, fill=GOLD): return text_layer(t, F_BLACK, size, fill=fill, tracking=2, stroke=5, stroke_fill=BROWN)
T1a = pill('¿VAS DE CAMINO?', 50, bg=RED, fg=CREAM, tracking=6, padx=40, pady=18)
T1b = big('HAZ UNA PARADA', 104, CREAM)
T1c = text_layer('deliciosa', F_SERIF, 110, fill=GOLD)
T2a = text_layer('Te esperamos en', F_SERIF, 70, fill=CREAM)
T2b = big('Almojábanas Lili', 104)
T3a = pill('RECIÉN HORNEADAS', 52, bg=CREAM, tracking=4)
T3b = big('¡Doraditas', 118, CREAM)
T3c = big('y calientitas!', 110)
T4a = pill('PARA LLEVAR', 56, bg=RED, fg=CREAM, tracking=8, padx=46, pady=20)
T4b = big('Listas para', 104, CREAM)
T4c = big('el camino', 120)
T4d = text_layer('¡perfectas para compartir en el viaje!', F_SERIF, 52, fill=CREAM)
O1 = big('¡PÁSATE HOY!', 118)
O2 = text_layer('o haz tu pedido', F_SERIF, 66, fill=CREAM)
O_LBL = text_layer('PEDIDOS  •  LLAMA O ESCRIBE', F_BOLD, 40, fill=GOLD, tracking=6)
def phone_layer():
    num = text_layer('310 232 2809', F_BLACK, 100, fill=CREAM, tracking=3)
    D = 120
    ic = Image.new('RGBA', (D, D), (0, 0, 0, 0)); dr = ImageDraw.Draw(ic)
    dr.ellipse((0, 0, D - 1, D - 1), fill=GOLD + (255,))
    fi = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 70)
    dr.text((D / 2, D / 2 + 2), '\u260E', font=fi, fill=BROWN, anchor='mm')
    lay = Image.new('RGBA', (D + 26 + num.width, max(D, num.height)), (0, 0, 0, 0))
    lay.alpha_composite(ic, (0, (lay.height - D) // 2)); lay.alpha_composite(num, (D + 26, (lay.height - num.height) // 2 + 4))
    return lay
O_PHONE = phone_layer()
O_BTN = pill('¡TE ESPERAMOS!', 60, tracking=6, padx=58, pady=26)
O_TAG = text_layer('Almojábanas Lili  •  Una tradición llena de sabor', F_SEMI, 36, fill=CREAM)
LOGO_BIG = with_shadow(logo_sized(540), 18, .65, (0, 16))
RAYS = Image.new('RGBA', (1500, 1500), (0, 0, 0, 0))
_d = ImageDraw.Draw(RAYS)
for i in range(18): _d.pieslice((0, 0, 1499, 1499), i * 20, i * 20 + 9, fill=GOLD + (55,))
_m = Image.new('L', RAYS.size, 0); ImageDraw.Draw(_m).ellipse((0, 0, 1499, 1499), fill=255)
_m = _m.filter(ImageFilter.GaussianBlur(120))
RAYS.putalpha(Image.fromarray((np.asarray(RAYS.split()[3]).astype(np.float32) * np.asarray(_m) / 255).astype(np.uint8)))

POPS = []  # times of text pops, for the sound effects
def hl(f, lay, y, t_in, lt, t0, kind='pop', out=1e9):
    tp = round(t0 + t_in, 2)
    if tp not in POPS: POPS.append(tp)
    anim(f, lay, W / 2, y, lt, t_in, out, kind, .5)

# ---------- scenes ----------
def s_road(lt, d, t0):
    img = seg_frame('road', int(lt * 30 * .77))
    f = warm(kenburns(img, lt / d, 1.15, 1.0, .5, .45, .5, .5), 1.1).convert('RGBA')
    f.alpha_composite(G_BOTTOM)
    hl(f, T1a, 1150, .45, lt, t0, 'drop')
    hl(f, T1b, 1300, 2.35, lt, t0)
    hl(f, T1c, 1440, 3.3, lt, t0, 'up')
    return f

def s_shop(lt, d, t0):
    img = seg_frame('shop', int(lt * 30 * .85))
    f = warm(kenburns(img, lt / d, 1.05 * punch(lt), 1.15, .55, .45, .6, .45), 1.1).convert('RGBA')
    f.alpha_composite(G_BOTTOM)
    hl(f, T2a, 1260, .15, lt, t0, 'up')
    hl(f, T2b, 1390, .85, lt, t0)
    return f

def s_rack(lt, d, t0):
    img = seg_frame('rack', int(lt * 30 * 1.15))
    f = warm(kenburns(img, lt / d, 1.15 * punch(lt, .12), 1.05, .30, .5, .55, .5), 1.15).convert('RGBA')
    f.alpha_composite(G_BOTTOM)
    hl(f, T3a, 1150, .95, lt, t0, 'right')
    hl(f, T3b, 1300, 2.35, lt, t0)
    hl(f, T3c, 1440, 3.35, lt, t0)
    return f

def s_bolsas(lt, d, t0):
    p = lt / d
    f = warm(kenburns(BOLSAS, p, 1.0 * punch(lt), 1.28, .47, .42, .5, .5), 1.1).convert('RGBA')
    f.alpha_composite(G_BOTTOM)
    hl(f, T4a, 1180, .3, lt, t0, 'drop')
    hl(f, T4b, 1330, 1.4, lt, t0, 'left')
    hl(f, T4c, 1470, 2.1, lt, t0, 'right')
    return f

BG_O = None
def s_out(lt, d, t0):
    global BG_O
    if BG_O is None:
        b = kenburns(BOLSAS, 0, 1.1, 1.1).filter(ImageFilter.GaussianBlur(26))
        BG_O = Image.blend(b, Image.new('RGB', (W, H), BROWN), .55).convert('RGBA')
    z = 1 + .05 * lt / d
    f = BG_O.resize((round(W * z), round(H * z)), Image.BILINEAR).crop(
        (round((W * z - W) / 2), round((H * z - H) / 2), round((W * z - W) / 2) + W, round((H * z - H) / 2) + H))
    place(f, RAYS.rotate(lt * 16, Image.BILINEAR), W / 2, 470, clamp(lt / .6), .55 + .4 * ease_out_cubic(lt / .8))
    p = (lt - .05) / .9
    if p > 0:
        rl = LOGO_BIG.rotate(-360 * (1 - ease_out_cubic(p)), Image.BICUBIC)
        place(f, rl, W / 2, 470, clamp(p * 2.5), ease_out_back(p) * (1 + .025 * math.sin(lt * 3.2)))
    hl(f, O1, 860, .15, lt, t0)
    hl(f, O2, 990, 1.45, lt, t0, 'up')
    hl(f, O_LBL, 1110, 2.2, lt, t0, 'up')
    hl(f, O_PHONE, 1220, 2.65, lt, t0)
    if lt > 3.8:
        q = (lt - 3.8) / .55
        place(f, O_BTN, W / 2, 1400, clamp(q * 2), ease_out_back(q) * (1 + .045 * math.sin((lt - 3.8) * 2 * math.pi * 1.3)))
    hl(f, O_TAG, 1550, 4.4, lt, t0, 'up')
    return f

# durations follow the narration (voice starts at 0.4 s)
SCENES = [(s_road, 5.3, 'zoom'), (s_shop, 2.8, 'flash'), (s_rack, 5.15, 'circle'), (s_bolsas, 3.35, 'slide'), (s_out, 8.4, None)]
TR = .4
starts = []; t = 0
for fn, d, tr in SCENES:
    starts.append(t); t += d - TR
TOTAL = starts[-1] + SCENES[-1][1]

def scene(k, t):
    return SCENES[k][0](t - starts[k], SCENES[k][1], starts[k])

def render(t):
    k = max(i for i in range(len(SCENES)) if starts[i] <= t)
    f = scene(k, t)
    if k > 0 and t < starts[k] + TR:
        f = transition(SCENES[k - 1][2], scene(k - 1, t), f, (t - starts[k]) / TR)
    f = f.copy(); f.alpha_composite(VIGNETTE)
    if t < starts[-1] - .1:
        place(f, LOGO_WM, W - 125, 145, clamp((t - .4) / .4) * .95)
    if t < .3: f = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), f, t / .3)
    if t > TOTAL - .5: f = Image.blend(f, Image.new('RGBA', (W, H), (0, 0, 0, 255)), clamp((t - (TOTAL - .5)) / .5))
    return f.convert('RGB')

if __name__ == '__main__':
    print('TOTAL', round(TOTAL, 2), 'starts', [round(s, 2) for s in starts], flush=True)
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
    json.dump({'total': TOTAL, 'cuts': starts[1:], 'pops': sorted(POPS)}, open(f'{SEG}/timeline.json', 'w'))
