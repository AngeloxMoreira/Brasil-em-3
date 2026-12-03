"""Carrossel "O dia em 3" (Instagram, 1080x1350): capa + 1 slide por assunto + slide final.

uso: python engine/carousel.py specs/<id>.json   -> out/<id>/slide_1.png ... slide_5.png
spec: {"id", "data": "03/12", "items": [{"area", "titulo", "big", "linhas": [..], "fonte", "cor", "icon"}] x3}
"""
import sys, os, json
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import render as R
from render import txt, fit_txt, stamp, icon_img, col, rr, place, F_BLACK, F_BOLD, F_SEMI, F_MED, NAVY, NAVY_D, YEL, GRN, WHITE, SOFT, INK

CW, CH = 1080, 1350

def bg():
    grad = Image.linear_gradient("L").resize((CW, CH))
    b = Image.composite(Image.new("RGB", (CW, CH), NAVY_D), Image.new("RGB", (CW, CH), NAVY), grad).convert("RGBA")
    d = ImageDraw.Draw(b)
    d.arc((-700, 1150, 500, 2350), start=270, end=330, fill=GRN + (45,), width=20)
    d.arc((850, -500, 1750, 400), start=100, end=150, fill=YEL + (30,), width=16)
    return b

def wrap(text, font_path, size, maxw):
    words = text.split(); lines = []; cur = ""
    f = R.font(font_path, size)
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) > maxw and cur: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    return lines

def header(c, page, total):
    c.alpha_composite(R.logo_disc(90), (60, 60))
    place(c, txt("BRASIL EM 3", F_BLACK, 38, WHITE), 168, 92, anchor="l")
    place(c, txt("O dia em 3", F_MED, 26, SOFT), 169, 132, anchor="l")
    place(c, txt(f"{page}/{total}", F_BOLD, 30, SOFT), CW - 60, 105, anchor="r")

def cover(spec, total):
    c = bg(); header(c, 1, total)
    place(c, txt("O DIA", F_BLACK, 150, WHITE), CW / 2, 330)
    place(c, txt("EM 3", F_BLACK, 190, YEL, stroke=8, scol=NAVY_D), CW / 2, 500)
    place(c, stamp(spec["data"], 44, WHITE, NAVY_D, padx=30, pady=12), CW / 2, 650)
    for i, it in enumerate(spec["items"][:3]):
        y = 800 + i * 150; cc = col(it.get("cor", ["blue", "yellow", "green"][i]))
        d = ImageDraw.Draw(c); d.ellipse((90, y - 50, 190, y + 50), fill=cc + (255,))
        place(c, txt(str(i + 1), F_BLACK, 64, NAVY_D if it.get("cor") in ("yellow", "gold", "white") else WHITE), 140, y)
        lines = wrap(it["titulo"], F_BLACK, 46, 800)[:2]
        for j, ln in enumerate(lines):
            place(c, txt(ln, F_BLACK, 46, WHITE), 225, y + (j - (len(lines) - 1) / 2) * 54, anchor="l")
    place(c, txt("ARRASTA PRO LADO  →", F_BLACK, 40, YEL), CW / 2, 1270)
    return c

def item_slide(it, i, total):
    c = bg(); header(c, i + 2, total); cc = col(it.get("cor", ["blue", "yellow", "green"][i]))
    fg = NAVY_D if it.get("cor") in ("yellow", "gold", "white") else WHITE
    place(c, stamp(f"{i + 1} · {it.get('area', '').upper()}", 34, cc, fg, padx=26, pady=12), 60, 240, anchor="l")
    if it.get("icon"): place(c, icon_img(it["icon"], 60, cc), CW - 140, 250)
    if it.get("big"): place(c, stamp(it["big"], 130, cc, fg, padx=50, pady=22), CW / 2, 450, rot=-2)
    y = 640
    for ln in wrap(it["titulo"], F_BLACK, 66, 950)[:3]:
        place(c, txt(ln, F_BLACK, 66, WHITE), CW / 2, y); y += 80
    y += 30
    for ln in it.get("linhas", [])[:3]:
        d = ImageDraw.Draw(c); d.ellipse((80, y - 10, 100, y + 10), fill=cc + (255,))
        for k, sub in enumerate(wrap(ln, F_SEMI, 42, 860)[:2]):
            place(c, txt(sub, F_SEMI, 42, SOFT), 125, y + k * 52, anchor="l")
        y += 120
    place(c, fit_txt("Fonte: " + it.get("fonte", ""), F_MED, 28, SOFT, 960), CW / 2, 1270, alpha=.85)
    return c

def final_slide(total):
    c = bg(); header(c, total, total)
    place(c, R.logo_disc(320), CW / 2, 420)
    place(c, txt("SIGA", F_BLACK, 90, WHITE), CW / 2, 680)
    place(c, txt("@brasilem3.oficial", F_BLACK, 70, YEL), CW / 2, 780)
    for j, ln in enumerate(["Os 3 assuntos mais importantes", "do Brasil, todo dia, em minutos."]):
        place(c, txt(ln, F_SEMI, 44, SOFT), CW / 2, 900 + j * 58)
    place(c, stamp("SALVE E MANDE PRA ALGUÉM", 40, YEL, NAVY_D, padx=34, pady=16), CW / 2, 1120)
    return c

def main(spec_path):
    spec = json.load(open(spec_path)); od = os.path.join(R.ROOT, "out", spec["id"]); os.makedirs(od, exist_ok=True)
    items = spec["items"][:3]; total = len(items) + 2
    slides = [cover(spec, total)] + [item_slide(it, i, total) for i, it in enumerate(items)] + [final_slide(total)]
    paths = []
    for k, s in enumerate(slides, 1):
        p = f"{od}/{spec['id']}_slide_{k}.jpg"; s.convert("RGB").save(p, quality=92); paths.append(p)
    print("\n".join(paths))
    return paths

if __name__ == "__main__":
    main(sys.argv[1])
