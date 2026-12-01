import math, subprocess, sys, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H, FPS = 1080, 1920, 30
U = '/root/.claude/uploads/439ef021-bb31-5794-b266-2e934a188cb8/'
OUT = sys.argv[1]
PREVIEW = sys.argv[2:]  # optional list of times to dump as stills

GOLD = (246, 186, 48); CREAM = (255, 246, 226); BROWN = (43, 22, 8); RED = (200, 40, 60)
FD = '/usr/share/fonts/opentype/inter/'
F_BLACK = FD + 'InterDisplay-Black.otf'
F_BOLD = FD + 'InterDisplay-Bold.otf'
F_SEMI = FD + 'InterDisplay-SemiBold.otf'
F_SERIF = '/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf'

def load(name, maxh=2400):
    im = ImageOps.exif_transpose(Image.open(U + name)).convert('RGB')
    s = maxh / im.height
    return im.resize((round(im.width * s), maxh), Image.LANCZOS)

IMG_RAW1 = load('36af7611-image.jpg')   # raw, wide shot
IMG_RAW2 = load('fbecc62a-image.jpg')   # raw, several trays
IMG_RAW3 = load('06739a8b-image.jpg')   # raw close-up
IMG_BAKE1 = load('f60e29fb-image.jpg')  # baked, sharp
IMG_BAKE2 = load('aec496bf-image.jpg')  # baked, close
LOGO = Image.open('logo.png').convert('RGBA')
def logo_sized(S):
    return LOGO.resize((S, round(S * LOGO.height / LOGO.width)), Image.LANCZOS)
def with_shadow(l, r=14, a=.6, off=(0, 12)):
    pad = r * 3
    base = Image.new('RGBA', (l.width + pad * 2, l.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', l.size, (0, 0, 0, 255)); sh.putalpha(l.split()[3].point(lambda v: int(v * a)))
    base.alpha_composite(sh, (pad + off[0], pad + off[1])); base = base.filter(ImageFilter.GaussianBlur(r))
    base.alpha_composite(l, (pad, pad)); return base
LOGO_INTRO = with_shadow(logo_sized(400))
LOGO_OUT = logo_sized(600)
LOGO_WM = with_shadow(logo_sized(170), 8, .5, (0, 6))
VFRAMES = sorted(glob.glob('vf/*.jpg'))
VCACHE = {}

# ---------- helpers ----------
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease_out_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp(x); return 3 * x * x - 2 * x * x * x
def ease_out_back(x, s=1.9):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1

def kenburns(src, t, z0, z1, cx0=.5, cy0=.5, cx1=.5, cy1=.5):
    """crop a moving/zooming window from src and render at W x H (sub-pixel smooth)."""
    e = ease_in_out(t)
    z = z0 + (z1 - z0) * e
    cx = cx0 + (cx1 - cx0) * e; cy = cy0 + (cy1 - cy0) * e
    sw, sh = src.size
    # base crop: cover-fit aspect W/H
    bh = sh; bw = bh * W / H
    if bw > sw: bw = sw; bh = bw * H / W
    cw, ch = bw / z, bh / z
    x0 = clamp(cx * sw - cw / 2, 0, sw - cw); y0 = clamp(cy * sh - ch / 2, 0, sh - ch)
    return src.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)

def vframe(i):
    i = max(0, min(len(VFRAMES) - 1, i))
    if i not in VCACHE:
        VCACHE[i] = Image.open(VFRAMES[i]).convert('RGB')
    return VCACHE[i]

def text_layer(text, font, size, fill=CREAM, tracking=0, stroke=0, stroke_fill=BROWN, shadow=True):
    f = ImageFont.truetype(font, size)
    # measure with tracking
    widths = [f.getlength(c) for c in text]
    tw = int(sum(widths) + tracking * (len(text) - 1)) + stroke * 2 + 40
    asc, desc = f.getmetrics()
    th = asc + desc + stroke * 2 + 40
    lay = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = 20 + stroke
    for c, w in zip(text, widths):
        d.text((x, 20 + stroke), c, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        x += w + tracking
    if shadow:
        a = lay.split()[3].filter(ImageFilter.GaussianBlur(10))
        sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
        sh.putalpha(a.point(lambda v: int(v * .75)))
        base = Image.new('RGBA', (tw + 12, th + 12), (0, 0, 0, 0))
        base.alpha_composite(sh, (8, 10)); base.alpha_composite(lay, (0, 0))
        lay = base
    return lay.crop(lay.getbbox())

def pill(text, size=54, bg=GOLD, fg=BROWN, font=F_BLACK, padx=44, pady=22, tracking=2):
    t = text_layer(text, font, size, fill=fg, tracking=tracking, shadow=False)
    w, h = t.width + padx * 2, t.height + pady * 2
    lay = Image.new('RGBA', (w + 30, h + 30), (0, 0, 0, 0))
    sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((15, 20, w + 15, h + 20), h // 2, fill=(0, 0, 0, 150))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(lay).rounded_rectangle((15, 15, w + 15, h + 15), h // 2, fill=bg + (255,))
    lay.alpha_composite(t, (15 + padx, 15 + pady))
    return lay

def place(frame, lay, cx, cy, alpha=1., scale=1., dx=0, dy=0):
    if alpha <= 0.01 or scale <= 0.01: return
    l = lay
    if abs(scale - 1) > 1e-3:
        l = lay.resize((max(1, round(lay.width * scale)), max(1, round(lay.height * scale))), Image.BICUBIC)
    if alpha < .999:
        a = l.split()[3].point(lambda v: int(v * alpha)); l = l.copy(); l.putalpha(a)
    frame.alpha_composite(l, (round(cx - l.width / 2 + dx), round(cy - l.height / 2 + dy)))

def anim(frame, lay, cx, cy, lt, t_in, t_out, kind='pop', dur=.55):
    """animate a layer in at t_in and out at t_out (scene-local seconds)."""
    if lt < t_in: return
    p = (lt - t_in) / dur
    q = clamp((t_out - lt) / .3)  # out fade
    a = clamp(p * 2.2) * q
    if kind == 'pop':
        place(frame, lay, cx, cy, a, ease_out_back(p) * (0.85 + .15 * q))
    elif kind == 'left':
        place(frame, lay, cx, cy, a, 1, dx=-(1 - ease_out_cubic(p)) * 700 - (1 - q) * 120)
    elif kind == 'right':
        place(frame, lay, cx, cy, a, 1, dx=(1 - ease_out_cubic(p)) * 700 + (1 - q) * 120)
    elif kind == 'up':
        place(frame, lay, cx, cy, a, 1, dy=(1 - ease_out_cubic(p)) * 160)
    elif kind == 'drop':
        place(frame, lay, cx, cy, a, 1 + (1 - ease_out_cubic(p)) * 1.2)

# gradients / vignette (precomputed)
def grad(top_a, bot_a, y0=0., y1=1.):
    ys = np.linspace(0, 1, H)[:, None]
    k = np.clip((ys - y0) / (y1 - y0), 0, 1)
    a = (top_a + (bot_a - top_a) * k) * 255
    arr = np.zeros((H, W, 4), np.uint8); arr[..., 3] = np.repeat(a, W, 1).astype(np.uint8)
    arr[..., 0] = 20; arr[..., 1] = 9; arr[..., 2] = 2
    return Image.fromarray(arr, 'RGBA')
G_BOTTOM = grad(0, .85, .45, 1.)
G_TOP = grad(.7, 0, 0, .3)
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .72)) ** 2)
va = np.zeros((H, W, 4), np.uint8); va[..., 3] = (np.clip(r - .55, 0, 1) * 1.3 * 255).clip(0, 200).astype(np.uint8)
VIGNETTE = Image.fromarray(va, 'RGBA')

def warm(img, k=1.0):
    """slight warm/contrast grade."""
    a = np.asarray(img).astype(np.float32)
    a = (a - 128) * (1 + .10 * k) + 128
    a[..., 0] *= 1 + .05 * k; a[..., 2] *= 1 - .06 * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ---------- text layers ----------
T_TAG = pill('HECHA EN CASA', 40, bg=RED, fg=CREAM, tracking=8, padx=36, pady=16)
T_TORTA = text_layer('TORTA DE', F_BLACK, 110, fill=CREAM, tracking=14)
T_ALMO = text_layer('ALMOJÁBANAS', F_BLACK, 110, fill=GOLD, tracking=2, stroke=4, stroke_fill=BROWN)
T_SUB1 = text_layer('el sabor de siempre, horneado con amor', F_SERIF, 46, fill=CREAM)

T_S2a = pill('ALMOJÁBANA ARTESANAL', 52)
T_S2b = text_layer('suave, esponjosa y recién hecha', F_SERIF, 50, fill=CREAM)

T_S3a = pill('QUESO FRESCO', 56, bg=CREAM)
T_S3b = text_layer('+', F_BLACK, 110, fill=GOLD)
T_S3c = pill('BOCADILLO DE GUAYABA', 56, bg=RED, fg=CREAM)

T_S4a = text_layer('Cremosa', F_BLACK, 150, fill=CREAM, tracking=2)
T_S4b = text_layer('por dentro', F_SERIF, 96, fill=GOLD)

T_S5a = text_layer('Horneada', F_BLACK, 140, fill=CREAM)
T_S5b = text_layer('a la perfección', F_SERIF, 92, fill=GOLD)
T_S5c = pill('DORADA • CRUJIENTE • DELICIOSA', 40, tracking=3, padx=34, pady=16)

T_S6top = pill('ANTES', 46, bg=CREAM, tracking=8)
T_S6bot = pill('DESPUÉS', 46, bg=RED, fg=CREAM, tracking=8)

T_O1 = text_layer('TORTA DE', F_BLACK, 96, fill=CREAM, tracking=14)
T_O2 = text_layer('ALMOJÁBANAS', F_BLACK, 106, fill=GOLD, tracking=2, stroke=4, stroke_fill=BROWN)
T_O3 = text_layer('¡Pide la tuya hoy!', F_SERIF, 78, fill=CREAM)
T_O4 = pill('HAZ TU PEDIDO', 62, tracking=6, padx=60, pady=28)
T_O5 = text_layer('Porciones individuales  •  Por encargo', F_SEMI, 40, fill=CREAM)
def phone_layer():
    num = text_layer('310 232 2809', F_BLACK, 92, fill=CREAM, tracking=3)
    D = 112
    ic = Image.new('RGBA', (D, D), (0, 0, 0, 0)); dr = ImageDraw.Draw(ic)
    dr.ellipse((0, 0, D - 1, D - 1), fill=GOLD + (255,))
    fi = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 66)
    dr.text((D / 2, D / 2 + 2), '\u260E', font=fi, fill=BROWN, anchor='mm')
    gap = 26
    lay = Image.new('RGBA', (D + gap + num.width, max(D, num.height)), (0, 0, 0, 0))
    lay.alpha_composite(ic, (0, (lay.height - D) // 2))
    lay.alpha_composite(num, (D + gap, (lay.height - num.height) // 2 + 4))
    return lay
T_PHONE = phone_layer()
T_PHONE_LBL = text_layer('PEDIDOS  •  LLAMA O ESCRIBE', F_BOLD, 38, fill=GOLD, tracking=6)
T_PHONE_SM = pill('PEDIDOS: 310 232 2809', 40, tracking=2, padx=34, pady=16)


# ---------- scenes: each returns RGBA frame for local time lt (seconds) ----------
def finish(img):
    return img.convert('RGBA')

def s1(lt, d):  # intro: baked hero
    f = finish(warm(kenburns(IMG_BAKE1, lt / d, 1.05, 1.32, .5, .55, .48, .5)))
    f.alpha_composite(G_BOTTOM); f.alpha_composite(G_TOP)
    if lt > .1:
        p = (lt - .1) / .8
        rl = LOGO_INTRO.rotate(-200 * (1 - ease_out_cubic(p)), Image.BICUBIC)
        place(f, rl, W / 2, 360, clamp(p * 2.5) * clamp((d - lt) / .3), ease_out_back(p) * (1 + .02 * math.sin(lt * 4)))
    anim(f, T_TAG, W / 2, 1180, lt, .25, d, 'drop', .45)
    anim(f, T_TORTA, W / 2, 1330, lt, .45, d, 'up')
    anim(f, T_ALMO, W / 2, 1480, lt, .7, d, 'pop', .6)
    anim(f, T_SUB1, W / 2, 1625, lt, 1.3, d, 'up')
    return f

def s2(lt, d):  # raw wide, pan
    f = finish(warm(kenburns(IMG_RAW1, lt / d, 1.15, 1.35, .35, .5, .5, .5)))
    f.alpha_composite(G_BOTTOM)
    anim(f, T_S2a, W / 2, 1460, lt, .35, d, 'left')
    anim(f, T_S2b, W / 2, 1590, lt, .7, d, 'right')
    return f

def s3(lt, d):  # close-up zoom to guava + cheese
    f = finish(warm(kenburns(IMG_RAW3, lt / d, 1.0, 1.7, .5, .5, .45, .45)))
    f.alpha_composite(G_BOTTOM)
    anim(f, T_S3a, W / 2, 1340, lt, .3, d, 'left')
    anim(f, T_S3b, W / 2, 1470, lt, .65, d, 'pop')
    anim(f, T_S3c, W / 2, 1600, lt, .9, d, 'right')
    return f

def s4(lt, d):  # real video clip
    i = int(lt * FPS)
    f = finish(warm(kenburns(vframe(i), lt / d, 1.0, 1.12)))
    f.alpha_composite(G_BOTTOM)
    anim(f, T_S4a, W / 2, 1430, lt, .4, d, 'pop')
    anim(f, T_S4b, W / 2, 1580, lt, .8, d, 'up')
    return f

def s5(lt, d):  # baked close, zoom out
    f = finish(warm(kenburns(IMG_BAKE2, lt / d, 1.5, 1.08, .5, .62, .5, .55)))
    f.alpha_composite(G_BOTTOM)
    anim(f, T_S5a, W / 2, 1350, lt, .3, d, 'pop')
    anim(f, T_S5b, W / 2, 1490, lt, .65, d, 'up')
    anim(f, T_S5c, W / 2, 1630, lt, 1.0, d, 'up')
    anim(f, T_PHONE_SM, W / 2, 1760, lt, 1.4, d, 'up')
    return f

def s6(lt, d):  # split before / after with sliding divider
    p = lt / d
    top = kenburns(IMG_RAW2, p, 1.2, 1.35, .5, .55, .5, .5)
    bot = kenburns(IMG_BAKE1, p, 1.3, 1.15, .5, .5, .5, .5)
    half = H // 2
    f = Image.new('RGBA', (W, H))
    # top: raw tray area, bottom: baked; reveal bottom with slide
    f.paste(warm(top).crop((0, half // 2, W, half // 2 + half)), (0, 0))
    rev = ease_out_cubic((lt - .15) / .6)
    bimg = warm(bot).crop((0, half // 2, W, half // 2 + half))
    off = round((1 - rev) * W)
    f.paste(Image.new('RGB', (W, half), BROWN), (0, half))
    f.paste(bimg, (off, half))
    ImageDraw.Draw(f).rectangle((0, half - 6, W, half + 6), fill=GOLD + (255,))
    anim(f, T_S6top, W / 2, 120 + 40, lt, .2, d, 'drop', .4)
    anim(f, T_S6bot, W / 2, half + 120 + 40, lt, .75, d, 'drop', .4)
    return f

BG_OUT = None
def s7(lt, d):  # outro / CTA
    global BG_OUT
    if BG_OUT is None:
        b = kenburns(IMG_BAKE1, 0, 1.1, 1.1).filter(ImageFilter.GaussianBlur(26))
        BG_OUT = Image.blend(b, Image.new('RGB', (W, H), BROWN), .55)
    z = 1 + .05 * lt / d
    f = finish(BG_OUT.resize((round(W * z), round(H * z)), Image.BILINEAR).crop(
        (round((W * z - W) / 2), round((H * z - H) / 2), round((W * z - W) / 2) + W, round((H * z - H) / 2) + H)))
    # logo spins in
    p = (lt - .1) / .9
    if p > 0:
        rl = LOGO_OUT.rotate(-360 * (1 - ease_out_cubic(p)), Image.BICUBIC, expand=False)
        glow = 1 + .025 * math.sin(lt * 3)
        place(f, with_shadow(rl, 18, .65, (0, 16)), W / 2, 500, clamp(p * 2.5), ease_out_back(p) * glow)
    anim(f, T_O1, W / 2, 900, lt, .5, d + 1, 'up')
    anim(f, T_O2, W / 2, 1020, lt, .7, d + 1, 'pop')
    anim(f, T_O3, W / 2, 1150, lt, 1.0, d + 1, 'up')
    if lt > 1.3:
        pulse = 1 + .045 * math.sin((lt - 1.3) * 2 * math.pi * 1.3)
        p = (lt - 1.3) / .55
        place(f, T_O4, W / 2, 1300, clamp(p * 2), ease_out_back(p) * pulse)
    anim(f, T_PHONE_LBL, W / 2, 1455, lt, 1.7, d + 1, 'up')
    anim(f, T_PHONE, W / 2, 1560, lt, 1.9, d + 1, 'pop', .6)
    anim(f, T_O5, W / 2, 1700, lt, 2.3, d + 1, 'up')
    return f

# timeline: (fn, duration, transition-into-next)
SCENES = [(s1, 3.6, 'zoom'), (s2, 3.0, 'whip'), (s3, 3.0, 'flash'), (s4, 4.6, 'circle'),
          (s5, 3.2, 'slide'), (s6, 3.0, 'zoom'), (s7, 5.8, None)]
TR = .5
starts = []; t = 0
for fn, d, tr in SCENES:
    starts.append(t); t += d - TR
TOTAL = starts[-1] + SCENES[-1][1]
TRANS_TIMES = [starts[i + 1] for i in range(len(SCENES) - 1)]

def scene_at(k, t):
    fn, d, _ = SCENES[k]
    return fn(t - starts[k], d)

def zoom_img(img, z):
    if abs(z - 1) < 1e-3: return img
    w, h = W / z, H / z
    return img.transform((W, H), Image.EXTENT, ((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2), Image.BILINEAR)

def transition(kind, a, b, p):
    e = ease_in_out(p)
    if kind == 'zoom':
        A = zoom_img(a, 1 + .45 * e); B = zoom_img(b, 1.35 - .35 * e)
        blur = 14 * math.sin(math.pi * p)
        out = Image.blend(A, B, e)
        return out.filter(ImageFilter.GaussianBlur(blur)) if blur > .5 else out
    if kind == 'whip':
        off = round(e * H)
        out = Image.new('RGBA', (W, H)); out.paste(a, (0, -off)); out.paste(b, (0, H - off))
        blur = 22 * math.sin(math.pi * p)
        return out.filter(ImageFilter.BoxBlur(blur)) if blur > .5 else out
    if kind == 'flash':
        base = a if p < .5 else b
        wv = 1 - abs(p - .5) * 2
        return Image.blend(base, Image.new('RGBA', (W, H), (255, 250, 235, 255)), clamp(wv * 1.15) * .95)
    if kind == 'circle':
        R = e * math.hypot(W, H) / 2 * 1.02
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).ellipse((W / 2 - R, H / 2 - R, W / 2 + R, H / 2 + R), fill=255)
        out = a.copy(); out.paste(b, (0, 0), m)
        if 2 < R < max(W, H):
            ImageDraw.Draw(out).ellipse((W / 2 - R, H / 2 - R, W / 2 + R, H / 2 + R), outline=GOLD + (255,), width=12)
        return out
    if kind == 'slide':
        off = round(e * W)
        out = Image.new('RGBA', (W, H)); out.paste(zoom_img(a, 1 + .1 * e), (-off // 3, 0)); out.paste(b, (W - off, 0))
        ImageDraw.Draw(out).rectangle((W - off - 10, 0, W - off, H), fill=GOLD + (255,))
        return out
    return Image.blend(a, b, e)

def render(t):
    k = max(i for i in range(len(SCENES)) if starts[i] <= t)
    f = scene_at(k, t)
    if k > 0 and t < starts[k] + TR:  # in transition from k-1
        prev = scene_at(k - 1, t)
        f = transition(SCENES[k - 1][2], prev, f, (t - starts[k]) / TR)
    f = f.copy(); f.alpha_composite(VIGNETTE)
    wa = clamp((t - starts[1] - .2) / .4) * clamp((starts[6] + .1 - t) / .4)
    if 0 < wa and SCENES[k][0] is not s6:
        place(f, LOGO_WM, W - 125, 145, wa * .95)
    # global fade in / out
    if t < .35: f = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), f, t / .35)
    if t > TOTAL - .5: f = Image.blend(f, Image.new('RGBA', (W, H), (0, 0, 0, 255)), clamp((t - (TOTAL - .5)) / .5))
    return f.convert('RGB')

if PREVIEW:
    for s in PREVIEW:
        render(float(s)).resize((540, 960)).save(f'prev_{s}.jpg', quality=85)
    print('TOTAL', TOTAL, 'transitions', TRANS_TIMES); sys.exit()

N = int(TOTAL * FPS)
print('TOTAL', TOTAL, 'frames', N, 'transitions', TRANS_TIMES, flush=True)
open('trans.txt', 'w').write(' '.join(map(str, TRANS_TIMES)) + f'\n{TOTAL}\n')
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                      '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                      '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
for i in range(N):
    p.stdin.write(render(i / FPS).tobytes())
    if i % 60 == 0: print(i, flush=True)
p.stdin.close(); p.wait()
