"""'A semana em 3': vídeo horizontal (1920x1080) para o YouTube, montado com os vídeos da semana.

uso: python engine/semana.py specs/<id>.json   -> out/<id>/<id>_youtube.mp4
spec: {"id", "periodo": "1 a 7 de dezembro",
       "intro": "fala de abertura", "outro": "fala de fechamento",
       "capitulos": [{"video": "videos/....mp4", "titulo", "area", "dado", "cor"}]}   (5 a 7 capítulos)
"""
import sys, os, json, subprocess
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import render as R
from render import txt, fit_txt, stamp, col, place, F_BLACK, F_BOLD, F_SEMI, F_MED, NAVY, NAVY_D, YEL, GRN, WHITE, SOFT
import audio as A

HW, HH = 1920, 1080
VW = 608               # vídeo vertical encaixado à direita (608x1080)
VX = HW - VW - 90
CTA_TRIM = 3.2         # corta a chamada final de cada vertical

def bg():
    grad = Image.linear_gradient("L").rotate(90).resize((HW, HH))
    b = Image.composite(Image.new("RGB", (HW, HH), NAVY), Image.new("RGB", (HW, HH), NAVY_D), grad).convert("RGBA")
    d = ImageDraw.Draw(b)
    d.arc((-900, 820, 300, 2020), start=290, end=335, fill=GRN + (35,), width=20)
    return b

def wrap(text, size, maxw):
    f = R.font(F_BLACK, size); words = text.split(); lines = []; cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) > maxw and cur: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    return lines

MARCA = {"sub": "A semana em 3", "t1": "A SEMANA", "t2": "EM 3"}  # Edição do dia: spec "marca": {"sub": "Edição do dia", "t1": "EDIÇÃO", "t2": "DO DIA"}

def brand(c):
    c.alpha_composite(R.logo_disc(110), (80, 60))
    place(c, txt("BRASIL EM 3", F_BLACK, 46, WHITE), 210, 100, anchor="l")
    place(c, txt(MARCA["sub"], F_MED, 30, SOFT), 211, 145, anchor="l")

def card_intro(spec):
    c = bg(); brand(c)
    place(c, txt(MARCA["t1"], F_BLACK, 150, WHITE), HW / 2, 360)
    place(c, txt(MARCA["t2"], F_BLACK, 190, YEL, stroke=8, scol=NAVY_D), HW / 2, 540)
    place(c, stamp(spec["periodo"].upper(), 48, WHITE, NAVY_D, padx=34, pady=14), HW / 2, 720)
    caps = spec["capitulos"]
    place(c, fit_txt("  ·  ".join(f"{i + 1}. {ch.get('area', '').upper()}" for i, ch in enumerate(caps)), F_BOLD, 38, SOFT, 1700), HW / 2, 860)
    return c

def card_chapter(ch, i, n):
    c = bg(); brand(c); cc = col(ch.get("cor", ["blue", "yellow", "green", "red", "gold", "blue", "yellow"][i % 7]))
    fg = NAVY_D if ch.get("cor") in ("yellow", "gold", "white") else WHITE
    place(c, txt(f"CAPÍTULO {i + 1} DE {n}", F_BOLD, 40, SOFT), 90, 300, anchor="l")
    place(c, stamp(ch.get("area", "").upper(), 40, cc, fg, padx=28, pady=12), 90, 380, anchor="l")
    y = 520
    for ln in wrap(ch["titulo"], 78, VX - 200)[:3]:
        place(c, txt(ln, F_BLACK, 78, WHITE), 90, y, anchor="l"); y += 96
    if ch.get("dado"): place(c, stamp(ch["dado"], 110, cc, fg, padx=46, pady=20), 90, y + 110, anchor="l", rot=-2)
    d = ImageDraw.Draw(c); d.rounded_rectangle((VX - 12, -10, VX + VW + 12, HH + 10), radius=30, fill=(0, 0, 0, 90))
    return c

def card_outro():
    c = bg(); brand(c)
    place(c, R.logo_disc(300), HW / 2, 380)
    place(c, txt("SE INSCREVA", F_BLACK, 110, WHITE), HW / 2, 640)
    place(c, txt("Os 3 assuntos mais importantes do Brasil, todo dia.", F_SEMI, 48, SOFT), HW / 2, 760)
    place(c, txt("@brasilem3", F_BLACK, 64, YEL), HW / 2, 870)
    return c

def enc_still(png, wav, out, extra=1.0):
    dur = sf.info(wav).duration + extra
    mus = A.music(dur) * 0.12
    v, sr = sf.read(wav)
    v = np.interp(np.arange(int(len(v) * 48000 / sr)) * sr / 48000, np.arange(len(v)), v)
    mix = np.zeros((int(dur * 48000), 2)); n = min(len(v), len(mix)); start = int(0.4 * 48000)
    mix[start:start + n - start, 0] += v[: n - start]; mix[start:start + n - start, 1] += v[: n - start]
    mix[: len(mus)] += mus[: len(mix)]
    mix = mix / max(1e-9, np.abs(mix).max()) * 0.85
    tmpw = out + ".wav"; sf.write(tmpw, mix.astype(np.float32), 48000)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", png, "-i", tmpw, "-vf", "format=yuv420p,loop=-1:1",
                    "-t", f"{dur:.2f}", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out], check=True)

def enc_chapter(png, video, out):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video], capture_output=True, text=True).stdout)
    keep = max(5.0, dur - CTA_TRIM)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", png, "-i", video, "-filter_complex",
                    f"[0:v]loop=-1:1,format=yuva420p[bg];[1:v]scale={VW}:{HH},fps=30[v];[bg][v]overlay={VX}:0,format=yuv420p,trim=duration={keep:.2f},fade=t=out:st={keep - .3:.2f}:d=0.3[vo];"
                    f"[1:a]atrim=duration={keep:.2f},afade=t=out:st={keep - .3:.2f}:d=0.3,aresample=48000[ao]",
                    "-map", "[vo]", "-map", "[ao]", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-r", "30",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out], check=True)

def main(spec_path):
    spec = json.load(open(spec_path)); sid = spec["id"]; MARCA.update(spec.get("marca", {})); od = os.path.join(R.ROOT, "out", sid); os.makedirs(od, exist_ok=True)
    vozdir = f"{od}/voz"
    if not (os.path.exists(f"{vozdir}/intro.wav") and os.path.exists(f"{vozdir}/outro.wav")):
        import voice
        rep = voice.gen_lines([("intro", spec["intro"]), ("outro", spec["outro"])], vozdir)
        json.dump(rep, open(f"{vozdir}/voz.json", "w"), ensure_ascii=False, indent=1)
        bad = {k: v["ratio"] for k, v in rep.items() if v["ratio"] < 0.8}
        print("VOZ OK" if not bad else f"ATENCAO, falas com conferencia baixa: {bad}")
    parts = []
    card_intro(spec).convert("RGB").save(f"{od}/intro.png"); enc_still(f"{od}/intro.png", f"{vozdir}/intro.wav", f"{od}/p00.mp4"); parts.append(f"{od}/p00.mp4")
    caps = spec["capitulos"]
    for i, ch in enumerate(caps):
        png = f"{od}/cap{i}.png"; card_chapter(ch, i, len(caps)).convert("RGB").save(png)
        out = f"{od}/p{i + 1:02d}.mp4"; enc_chapter(png, os.path.join(R.ROOT, ch["video"]), out); parts.append(out)
    card_outro().convert("RGB").save(f"{od}/outro.png"); enc_still(f"{od}/outro.png", f"{vozdir}/outro.wav", f"{od}/p99.mp4", extra=1.5); parts.append(f"{od}/p99.mp4")
    lst = f"{od}/semana_list.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    final = f"{od}/{sid}_youtube.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                    "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5", "-movflags", "+faststart", final], check=True)
    # capítulos para a descrição do YouTube
    t = 0.0; chapters = []
    for p, label in zip(parts, ["Abertura"] + [c["titulo"] for c in caps] + ["Encerramento"]):
        chapters.append(f"{int(t // 60)}:{int(t % 60):02d} {label}")
        t += float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)
    open(f"{od}/capitulos.txt", "w").write("\n".join(chapters))
    print(final); print("\n".join(chapters))

if __name__ == "__main__":
    main(sys.argv[1])
