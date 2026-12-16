#!/usr/bin/env python3
"""Animacion 2.5D: separa personajes del fondo y los anima (respirar, balanceo, rebote), parallax y particulas."""
import sys, math, random, subprocess
import numpy as np, cv2
from PIL import Image
from scipy import ndimage

W, H, FPS = 1080, 1920, 30

def layers(img_path, cut_path):
    im = np.array(Image.open(img_path).convert("RGB"))
    cut = np.array(Image.open(cut_path).convert("RGBA"))
    a = cut[..., 3]
    mask = (a > 20).astype(np.uint8)
    # fondo sin personajes (inpaint sobre mascara dilatada)
    dil = cv2.dilate(mask * 255, np.ones((25, 25), np.uint8))
    small = cv2.resize(im, None, fx=0.5, fy=0.5)
    sm = cv2.resize(dil, None, fx=0.5, fy=0.5)
    bg = cv2.inpaint(small, sm, 6, cv2.INPAINT_TELEA)
    bg = cv2.resize(bg, (im.shape[1], im.shape[0]))
    bg = im  # fondo original: el personaje animado lo tapa, sin manchas
    # componentes separados (cada personaje/objeto se anima por su lado)
    lab, n = ndimage.label(cv2.dilate(mask, np.ones((9, 9), np.uint8)))
    comps = []
    for k in range(1, n + 1):
        sl = ndimage.find_objects((lab == k).astype(int))[0]
        area = ((lab[sl] == k) & (mask[sl] > 0)).sum()
        if area < 0.002 * mask.size:
            continue
        rgba = cut[sl].copy()
        rgba[..., 3] = np.where(lab[sl] == k, rgba[..., 3], 0)
        comps.append(dict(img=Image.fromarray(rgba), x=sl[1].start, y=sl[0].start,
                          w=sl[1].stop - sl[1].start, h=sl[0].stop - sl[0].start, area=area))
    comps.sort(key=lambda c: -c["area"])
    return Image.fromarray(bg), comps

def render(img_path, cut_path, out, dur, move="in", particles="dust", seed=1, fade_out=False, focus=0.5, grade=""):
    rnd = random.Random(seed)
    if cut_path:
        bg, comps = layers(img_path, cut_path)
    else:
        bg, comps = Image.open(img_path).convert("RGB"), []
    if grade == "dark":
        from PIL import ImageEnhance
        bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(0.7)).enhance(0.75)
    iw, ih = bg.size
    if iw / ih > W / H:
        bh = ih; bw = ih * W / H
    else:
        bw = iw; bh = iw * H / W
    # particulas en coordenadas de imagen
    P = []
    if particles:
        for _ in range({"dust": 70, "embers": 50, "mist": 90}[particles]):
            P.append([rnd.uniform(0, iw), rnd.uniform(0, ih), rnd.uniform(1.5, 5) * iw / 1280,
                      rnd.uniform(-8, 8), rnd.uniform(-14, -3), rnd.uniform(0, 6.28)])
    n = int(round(dur * FPS))
    vf = "vignette=PI/5" + (f",fade=t=out:st={dur-1.2:.3f}:d=1.2" if fade_out else "") + ",format=yuv420p"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18", out],
                         stdin=subprocess.PIPE)
    phases = [rnd.uniform(0, 6.28) for _ in comps]
    for f in range(n):
        t = f / FPS
        u = f / max(1, n - 1); e = u * u * (3 - 2 * u)
        z = {"in": 1.0 + 0.12 * e, "out": 1.12 - 0.12 * e}.get(move, 1.05)
        cw, ch = bw / z, bh / z
        cx, cy = min(max(focus * iw - cw / 2, 0), iw - cw), (ih - ch) / 2
        if move == "panR": cx = (iw - cw) * (0.2 + 0.6 * e)
        if move == "panL": cx = (iw - cw) * (0.8 - 0.6 * e)
        if move == "up": cy = (ih - ch) * (0.8 - 0.6 * e)
        # parallax: el fondo se mueve menos que los personajes
        frame = bg.copy().convert("RGBA")
        for i, c in enumerate(comps):
            ph = phases[i]
            main = i == 0
            breath = 1 + (0.022 if main else 0.012) * math.sin(2 * math.pi * 0.45 * t + ph)
            sway = (1.1 if main else 0.6) * math.sin(2 * math.pi * 0.3 * t + ph)
            bob = 0 * abs(math.sin(2 * math.pi * 0.45 * t + ph)) * c["h"] / 600
            im = c["img"]
            nw, nh = c["w"], max(1, int(c["h"] * breath))
            im2 = im.resize((nw, nh), Image.BICUBIC)
            # rotar alrededor de los pies
            pad = int(max(nw, nh) * 0.15)
            canvas = Image.new("RGBA", (nw + 2 * pad, nh + 2 * pad))
            canvas.paste(im2, (pad, pad))
            canvas = canvas.rotate(sway, resample=Image.BICUBIC, center=(pad + nw / 2, pad + nh))
            px = int(c["x"] - pad)
            py = int(c["y"] + c["h"] - nh - pad - bob)
            frame.paste(canvas, (px, py), canvas)
        # particulas
        if P:
            ov = Image.new("RGBA", frame.size)
            arr = np.zeros((ih, iw, 4), np.uint8)
            for q in P:
                x = (q[0] + q[3] * t * 3 + 10 * math.sin(t + q[5])) % iw
                y = (q[1] + q[4] * t * 3) % ih
                r = q[2]
                col = {"dust": (255, 210, 140), "embers": (255, 90, 30), "mist": (200, 215, 235)}[particles]
                al = int(110 + 80 * math.sin(t * 2 + q[5]))
                cv2.circle(arr, (int(x), int(y)), max(1, int(r)), (*col, max(0, al)), -1, cv2.LINE_AA)
            arr = cv2.GaussianBlur(arr, (0, 0), 1.2)
            frame.alpha_composite(Image.fromarray(arr))
        out_im = frame.convert("RGB").transform((W, H), Image.AFFINE, (cw / W, 0, cx, 0, ch / H, cy), resample=Image.BICUBIC)
        p.stdin.write(out_im.tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5] if len(sys.argv) > 5 else "in")
