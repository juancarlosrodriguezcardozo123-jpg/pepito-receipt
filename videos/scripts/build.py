#!/usr/bin/env python3
"""Arma el video vertical "El pozo de Ramiro".
Uso: build.py <carpeta video> [inicio fin]   (inicio/fin en segundos para un avance parcial)
Cada escena se anima con anim.py (personajes separados del fondo) y se guarda en clips/;
si el clip ya existe no se vuelve a generar.
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim

D = os.path.abspath(sys.argv[1])
W, H = 1080, 1920
words = [w for w in json.load(open(f"{D}/words.json"))["words"]
         if w["type"] == "word" and not w["text"].startswith("[") and not w["text"].endswith("]")]
AUDIO_END = words[-1]["end"]
TOTAL = AUDIO_END + 1.6

# imagen, inicio, movimiento, particulas, foco horizontal (0-1), ajuste
SCENES = [
    ("01",  0.00, "panR", "dust",   0.5,  ""),
    ("02",  6.04, "in",   "dust",   0.3,  ""),
    ("03", 10.80, "panL", "mist",   0.5,  ""),
    ("04", 19.12, "in",   "embers", 0.5,  ""),
    ("05", 27.92, "in",   "embers", 0.48, ""),
    ("06", 29.60, "out",  "dust",   0.4,  ""),
    ("07", 33.36, "in",   "dust",   0.55, ""),
    ("08", 39.20, "in",   "dust",   0.52, ""),
    ("09", 43.40, "panR", "dust",   0.5,  ""),
    ("10", 50.44, "in",   "mist",   0.47, ""),
    ("11", 60.32, "in",   "embers", 0.5,  ""),
    ("12", 64.40, "out",  "mist",   0.42, ""),
    ("11", 71.12, "in",   "embers", 0.5,  "dark"),
]

def img(name):
    for ext in ("png", "jpg"):
        if os.path.exists(f"{D}/img/{name}.{ext}"):
            return f"{D}/img/{name}.{ext}"
    return None

def clip(i):
    name, start, move, parts, focus, grade = SCENES[i]
    end = SCENES[i + 1][1] if i + 1 < len(SCENES) else TOTAL
    out = f"{D}/clips/{i:02d}_{name}.mp4"
    if not os.path.exists(out):
        src = img(name)
        if not src:
            raise SystemExit(f"falta la imagen de la escena {name}")
        cut = f"{D}/cut{name}.png"
        anim.render(src, cut if os.path.exists(cut) else None, out, end - start, move, parts,
                    seed=i + 1, fade_out=(i == len(SCENES) - 1), focus=focus, grade=grade)
        print("escena", i + 1, "lista", flush=True)
    return out, start, end

# ---------- subtitulos palabra por palabra (ASS) ----------
KEYWORDS = {"ramiro", "pozo", "hombre", "rojos", "condición", "medianoche", "mano", "lleno",
            "monedas", "lupita", "suficiente", "más", "triple", "doce", "cubeta", "tensó",
            "abajo", "sombrero", "aquí", "brasas", "agua"}
norm = lambda s: re.sub(r"[^\wáéíóúñü]", "", s.lower())

def chunks(ws, maxw=4):
    cur = []
    for w in ws:
        cur.append(w)
        if len(cur) >= maxw or re.search(r"[.,:;!?»…]$", w["text"]):
            yield cur; cur = []
    if cur:
        yield cur

def ts(t):
    t = max(0, t); h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"

def write_ass(path, offset=0.0):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,0,3,8,90,90,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    cs = list(chunks(words))
    for ci, c in enumerate(cs):
        chunk_end = cs[ci + 1][0]["start"] if ci + 1 < len(cs) else AUDIO_END + 1.0
        for wi, w in enumerate(c):
            st = w["start"]
            en = c[wi + 1]["start"] if wi + 1 < len(c) else chunk_end
            parts = []
            for k, x in enumerate(c):
                txt = x["text"]
                if k == wi:
                    box = r"\3c&HE8A04A&\bord3\shad0" if norm(txt) in KEYWORDS else ""
                    parts.append(r"{\1c&HFFFFFF&\alpha&H00&\fscx106\fscy106" + box + "}" + txt + r"{\r}")
                elif k < wi:
                    parts.append(r"{\1c&HD8D8D8&\alpha&H30&}" + txt + r"{\r}")
                else:
                    parts.append(r"{\1c&HB4B4B4&\alpha&H70&}" + txt + r"{\r}")
            pop = r"{\fad(80,0)}" if wi == 0 else ""
            ev.append(f"Dialogue: 0,{ts(st - offset)},{ts(en - offset)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    open(path, "w").write(head + "\n".join(ev) + "\n")

def main():
    a = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    b = float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    os.makedirs(f"{D}/clips", exist_ok=True)
    sel = [i for i, s in enumerate(SCENES)
           if s[1] < b and (SCENES[i + 1][1] if i + 1 < len(SCENES) else TOTAL) > a]
    a, b = SCENES[sel[0]][1], (SCENES[sel[-1] + 1][1] if sel[-1] + 1 < len(SCENES) else TOTAL)
    files = [clip(i)[0] for i in sel]
    with open(f"{D}/list.txt", "w") as f:
        f.writelines(f"file '{p}'\n" for p in files)
    write_ass(f"{D}/subs.ass", offset=a)
    dur = b - a
    out = f"{D}/final.mp4" if (a == 0 and b == TOTAL) else f"{D}/avance_{int(a)}-{int(b)}.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", f"{D}/list.txt",
        "-ss", f"{a:.2f}", "-i", f"{D}/voz.mp3",
        "-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anoisesrc=color=brown:amplitude=0.5:seed=7",
        "-filter_complex",
        f"[0:v]ass={D}/subs.ass[v];"
        f"[2:a]lowpass=f=380,highpass=f=60,tremolo=f=0.15:d=0.6,volume=0.10,afade=t=in:d=2,afade=t=out:st={max(0, dur-2):.2f}:d=2[amb];"
        f"[1:a]apad[vo];[vo][amb]amix=inputs=2:duration=longest:normalize=0,atrim=0:{dur:.2f}[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    print("listo", out)

if __name__ == "__main__":
    main()
