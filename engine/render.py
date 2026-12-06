"""Motor de vídeo do Brasil em 3: lê specs/<id>.json + out/<id>/voz/voz.json e gera os quadros.

uso:
  python engine/render.py specs/<id>.json preview   -> folha de quadros-chave (out/<id>/preview.png)
  python engine/render.py specs/<id>.json render    -> cenas em mp4 (out/<id>/cenas/)
"""
import sys, os, math, json, re, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from textnorm import plain, spoken, words_for_check
import difflib

def align(text, wwords):
    """palavras do ROTEIRO (como escritas) com os tempos da transcrição"""
    sw = text.split()
    exp, own = [], []
    for i, w in enumerate(sw):
        for t in words_for_check(spoken(w)) or [plain(w).strip() or w]:
            exp.append(t); own.append(i)
    hrd, ht = [], []
    for w, s0, e0 in wwords:
        toks = words_for_check(w) or [plain(w).strip()]
        n = max(1, len(toks))
        for k, t in enumerate(toks):
            hrd.append(t); ht.append((s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n))
    m = {}
    for blk in difflib.SequenceMatcher(None, exp, hrd, autojunk=False).get_matching_blocks():
        for k in range(blk.size): m[blk.a + k] = blk.b + k
    times = [None] * len(sw)
    for ei, wi in enumerate(own):
        if ei in m:
            s0, e0 = ht[m[ei]]
            if times[wi] is None: times[wi] = [s0, e0]
            else: times[wi][1] = max(times[wi][1], e0)
    t0 = wwords[0][1] if wwords else 0.0; t1 = wwords[-1][2] if wwords else 1.0
    known = [i for i, t in enumerate(times) if t]
    for i in range(len(sw)):
        if times[i] is None:
            prev = max([k for k in known if k < i], default=None); nxt = min([k for k in known if k > i], default=None)
            a_ = times[prev][1] if prev is not None else t0; b_ = times[nxt][0] if nxt is not None else t1
            lo = prev if prev is not None else -1; hi = nxt if nxt is not None else len(sw)
            frac = (i - lo) / (hi - lo); st = a_ + (b_ - a_) * frac; times[i] = [st, st + max(0.12, (b_ - a_) / (hi - lo))]
    return [(w, t[0], t[1]) for w, t in zip(sw, times)]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
NAVY = (10, 32, 84); NAVY_D = (5, 16, 44); NAVY_L = (36, 62, 128)
YEL = (255, 194, 14); GOLD = (240, 180, 20); GRN = (22, 160, 72); WHITE = (255, 255, 255)
SOFT = (190, 202, 230); RED = (255, 84, 74); BLUE = (70, 150, 255); INK = (14, 26, 60); GREY = (110, 122, 150)
COLORS = {"green": GRN, "yellow": YEL, "red": RED, "blue": BLUE, "white": WHITE, "gold": GOLD, "grey": GREY}
FD = "/usr/share/fonts/opentype/inter/"
def _f(name, fallback):
    p = FD + name
    return p if os.path.exists(p) else fallback
DJ = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F_BLACK = _f("Inter-Black.otf", DJ); F_BOLD = _f("Inter-Bold.otf", DJ); F_SEMI = _f("Inter-SemiBold.otf", DJ); F_MED = _f("Inter-Medium.otf", DJ)
LEAD, TAIL = 0.2, 0.35
CHROME_IN = 2.0   # cabeçalho só entra depois do gancho
FORMATS = {
    "entenda": ("ENTENDA EM 30s", BLUE if False else (70, 150, 255)),
    "numero": ("NÚMERO DO DIA", (255, 194, 14)),
    "ganha_perde": ("QUEM GANHA E QUEM PERDE", (22, 160, 72)),
    "verdade": ("VERDADE OU MENTIRA?", (255, 84, 74)),
    "dia_em_3": ("O DIA EM 3", (240, 180, 20)),
    "urgente": ("ÚLTIMA HORA", (255, 84, 74)),
}
MINDUR = {"repercussao": 4.0, "quote": 3.6, "photo": 3.0, "headline": 3.6, "hook_gauge": 3.0, "hook_number": 2.6, "hook_text": 2.6, "icons": 4.0, "line_chart": 5.0, "bars": 4.6, "drop_bar": 5.4,
          "true_false": 5.0, "split": 4.6, "recap3": 4.0, "versus": 4.6, "cards": 4.0, "poll": 2.4, "big_fact": 3.0}

# ---------------- helpers ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in(x): x = clamp(x); return x ** 3
def ease_io(x): x = clamp(x); return 3 * x * x - 2 * x ** 3
def back_out(x, s=1.70158): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def prog(t, a, d): return clamp((t - a) / d) if d > 0 else float(t >= a)
def lerp(a, b, k): return a + (b - a) * k
def mix(c1, c2, k): return tuple(int(lerp(c1[i], c2[i], k)) for i in range(3))
def col(name, default=WHITE): return COLORS.get(name, default) if isinstance(name, str) else tuple(name)

@lru_cache(maxsize=None)
def font(p, s): return ImageFont.truetype(p, s)

@lru_cache(maxsize=None)
def txt(text, path, size, color, stroke=0, scol=(0, 0, 0)):
    f = font(path, size); bb = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (max(1, bb[2] - bb[0] + 8), max(1, bb[3] - bb[1] + 8)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), text, font=f, fill=color, stroke_width=stroke, stroke_fill=scol)
    return im

def fit_txt(text, path, size, color, maxw, stroke=0, scol=(0, 0, 0)):
    s = size
    while s > 20:
        im = txt(text, path, s, color, stroke, scol)
        if im.width <= maxw: return im
        s -= 4
    return txt(text, path, s, color, stroke, scol)

def with_alpha(im, a):
    if a >= 0.999: return im
    r, g, b, al = im.split(); al = al.point(lambda v: int(v * a)); return Image.merge("RGBA", (r, g, b, al))

def place(c, im, cx, cy, alpha=1.0, scale=1.0, anchor="c", rot=0):
    if alpha <= 0.01 or scale <= 0.01: return
    if abs(scale - 1) > 0.005: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    im = with_alpha(im, alpha)
    x = cx - im.width / 2 if anchor == "c" else (cx if anchor == "l" else cx - im.width)
    c.alpha_composite(im, (int(x), int(cy - im.height / 2)))

def layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def comp(c, L, a=1.0):
    if a > 0.01: c.alpha_composite(with_alpha(L, a))
def rr(d, box, r, fill=None, outline=None, width=1): d.rounded_rectangle([int(v) for v in box], radius=int(r), fill=fill, outline=outline, width=width)
def zoom(L, s, px, py):
    if abs(s - 1) < 0.003: return L
    return L.transform(L.size, Image.AFFINE, (1 / s, 0, px - px / s, 0, 1 / s, py - py / s), resample=Image.BICUBIC)
def fmt(v, dec): return f"{v:.{dec}f}".replace(".", ",") if dec > 0 else f"{int(round(v)):,}".replace(",", ".")

def stamp(text, size, bg, fg, padx=46, pady=22, maxw=980):
    t = fit_txt(text, F_BLACK, size, fg, maxw - 2 * padx)
    w, h = t.width + padx * 2, t.height + pady * 2
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    rr(d, (0, 0, w - 1, h - 1), min(h // 2, 40), fill=bg + (255,)); L.alpha_composite(t, (padx, pady)); return L

# ---------------- assets ----------------
FUNDOS = {"navy": (NAVY_D, NAVY), "grafite": ((12, 14, 20), (36, 40, 52)), "verde": ((4, 26, 22), (10, 56, 46)), "vinho": ((30, 8, 16), (66, 18, 32))}
FUNDO_ROT = ["navy", "grafite", "verde", "navy", "grafite", "verde"]
def make_bg(nome="navy", flip=False):
    c1, c2 = FUNDOS.get(nome, FUNDOS["navy"])
    grad = Image.linear_gradient("L").resize((W, H))
    bg = Image.composite(Image.new("RGB", (W, H), c1), Image.new("RGB", (W, H), c2), grad).convert("RGBA")
    deco = layer(); d = ImageDraw.Draw(deco)
    if flip:
        d.arc((320, 1300, 1600, 2580), start=200, end=290, fill=YEL + (34,), width=26)
        d.arc((-620, -300, 520, 840), start=15, end=85, fill=GRN + (50,), width=22)
    else:
        d.arc((-520, 1250, 760, 2530), start=250, end=340, fill=GRN + (60,), width=26)
        d.arc((560, -260, 1700, 880), start=95, end=165, fill=YEL + (40,), width=22)
    for y in range(260, 1500, 60):
        for x in range(60, W, 60): d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 255, 9))
    bg.alpha_composite(deco); return bg
BG = make_bg()
_BGS = {}
def bg_for(S):
    nome = S.raw.get("fundo") or FUNDO_ROT[S.i % len(FUNDO_ROT)]
    key = (nome, S.i % 2 == 1)
    if key not in _BGS: _BGS[key] = make_bg(*key)
    return _BGS[key]

def logo_disc(size):
    logo = Image.open(os.path.join(ROOT, "assets", "logo.png")).convert("RGBA").resize((int(size * 0.70),) * 2, Image.LANCZOS)
    disc = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    m = Image.new("L", (size * 4,) * 2, 0); ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    disc.paste(Image.new("RGBA", (size, size), WHITE + (255,)), (0, 0), m.resize((size, size), Image.LANCZOS))
    o = (size - logo.width) // 2; disc.alpha_composite(logo, (o, o)); return disc
LOGO_S = logo_disc(96); LOGO_B = logo_disc(400)

@lru_cache(maxsize=None)
def flag_br(w=104, h=72):
    f = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(f)
    d.rectangle((0, 0, w, h), fill=(0, 156, 59)); d.polygon([(w * .08, h / 2), (w / 2, h * .1), (w * .92, h / 2), (w / 2, h * .9)], fill=(255, 223, 0))
    r = h * .25; d.ellipse((w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), fill=(0, 39, 118))
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=int(h * .12), fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); out.paste(f, (0, 0), m); return out

@lru_cache(maxsize=None)
def icon_img(kind, s, color):
    """ícones simples desenhados: heart book coin people building ballot chart_up chart_down alert globe house check cross clock"""
    S = int(s * 2.6); L = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(L); c = S / 2; C = color + (255,); B = INK + (255,)
    lw = max(3, int(s / 8))
    if kind == "heart":
        d.ellipse((c - s, c - s * .8, c, c + s * .2), fill=C); d.ellipse((c, c - s * .8, c + s, c + s * .2), fill=C)
        d.polygon([(c - s * .97, c - .15 * s), (c + s * .97, c - .15 * s), (c, c + s * .95)], fill=C)
    elif kind == "book":
        d.polygon([(c - s, c - s * .6), (c - 4, c - s * .4), (c - 4, c + s * .8), (c - s, c + s * .6)], fill=C)
        d.polygon([(c + s, c - s * .6), (c + 4, c - s * .4), (c + 4, c + s * .8), (c + s, c + s * .6)], fill=C)
        for i in range(3):
            y = c - s * .2 + i * s * .25
            d.line((c - s * .8, y - s * .05, c - s * .25, y + s * .05), fill=B, width=lw); d.line((c + s * .25, y + s * .05, c + s * .8, y - s * .05), fill=B, width=lw)
    elif kind == "coin":
        d.ellipse((c - s, c - s, c + s, c + s), fill=C); d.ellipse((c - s * .78, c - s * .78, c + s * .78, c + s * .78), outline=B, width=lw)
        place(L, txt("R$", F_BLACK, int(s * .8), INK), c, c)
    elif kind == "people":
        for dx, sc in [(-s * .55, .8), (s * .55, .8), (0, 1.0)]:
            r = s * .32 * sc; d.ellipse((c + dx - r, c - s * .55 - r, c + dx + r, c - s * .55 + r), fill=C)
            d.pieslice((c + dx - s * .55 * sc, c - s * .1, c + dx + s * .55 * sc, c + s * 1.0), 180, 360, fill=C)
            d.rectangle((c + dx - s * .55 * sc, c + s * .44, c + dx + s * .55 * sc, c + s * .8), fill=C)
    elif kind == "building":
        d.polygon([(c - s, c - s * .45), (c, c - s), (c + s, c - s * .45)], fill=C)
        for i in range(4):
            x = c - s * .75 + i * s * .5; d.rectangle((x - s * .1, c - s * .35, x + s * .1, c + s * .6), fill=C)
        d.rectangle((c - s, c + s * .65, c + s, c + s * .85), fill=C)
    elif kind == "ballot":
        d.rectangle((c - s * .9, c - s * .1, c + s * .9, c + s * .9), fill=C); d.rectangle((c - s * .5, c - s * .12, c + s * .5, c), fill=B)
        d.polygon([(c - s * .35, c - s * .9), (c + s * .45, c - s * .9), (c + s * .45, c - s * .05), (c - s * .35, c - s * .05)], fill=WHITE + (255,))
        d.line((c - s * .15, c - s * .5, c, c - s * .3, c + s * .3, c - s * .7), fill=GRN + (255,), width=lw)
    elif kind in ("chart_up", "chart_down"):
        d.line((c - s, c + s * .9, c + s, c + s * .9), fill=C, width=lw); d.line((c - s, c - s, c - s, c + s * .9), fill=C, width=lw)
        pts = [(c - s * .8, c + s * .5), (c - s * .2, c), (c + s * .2, c + s * .3), (c + s * .85, c - s * .6)]
        if kind == "chart_down": pts = [(x, 2 * c - y + s * .1) for x, y in pts]
        d.line(pts, fill=C, width=lw * 2, joint="curve")
    elif kind == "alert":
        d.polygon([(c, c - s), (c + s * 1.1, c + s * .85), (c - s * 1.1, c + s * .85)], fill=C)
        d.rectangle((c - s * .1, c - s * .4, c + s * .1, c + s * .35), fill=B); d.ellipse((c - s * .12, c + s * .48, c + s * .12, c + s * .72), fill=B)
    elif kind == "globe":
        d.ellipse((c - s, c - s, c + s, c + s), outline=C, width=lw * 2)
        d.ellipse((c - s * .45, c - s, c + s * .45, c + s), outline=C, width=lw); d.line((c - s, c, c + s, c), fill=C, width=lw)
        d.line((c - s * .85, c - s * .5, c + s * .85, c - s * .5), fill=C, width=lw); d.line((c - s * .85, c + s * .5, c + s * .85, c + s * .5), fill=C, width=lw)
    elif kind == "house":
        d.polygon([(c - s, c - s * .1), (c, c - s), (c + s, c - s * .1)], fill=C); d.rectangle((c - s * .75, c - s * .15, c + s * .75, c + s * .9), fill=C)
        d.rectangle((c - s * .2, c + s * .3, c + s * .2, c + s * .9), fill=B)
    elif kind == "check":
        d.ellipse((c - s, c - s, c + s, c + s), fill=C); d.line((c - s * .45, c, c - s * .1, c + s * .35, c + s * .5, c - s * .35), fill=B, width=lw * 2)
    elif kind == "cross":
        d.ellipse((c - s, c - s, c + s, c + s), fill=C); d.line((c - s * .4, c - s * .4, c + s * .4, c + s * .4), fill=B, width=lw * 2); d.line((c - s * .4, c + s * .4, c + s * .4, c - s * .4), fill=B, width=lw * 2)
    elif kind == "clock":
        d.ellipse((c - s, c - s, c + s, c + s), fill=C); d.line((c, c, c, c - s * .6), fill=B, width=lw); d.line((c, c, c + s * .45, c + s * .2), fill=B, width=lw)
    elif kind == "leaf":
        d.line((c - s * .7, c + s * .9, c + s * .2, c - s * .1), fill=C, width=lw)
        d.pieslice((c - s * .6, c - s * 1.0, c + s * 1.0, c + s * .6), 135, 315, fill=C); d.pieslice((c - s * .2, c - s * 1.4, c + s * 1.4, c + s * .2), 315, 135, fill=C)
    elif kind == "factory":
        d.rectangle((c - s, c - s * .1, c + s, c + s * .85), fill=C)
        d.polygon([(c - s, c - s * .1), (c - s * .35, c - s * .55), (c - s * .35, c - s * .1)], fill=C); d.polygon([(c - s * .35, c - s * .1), (c + s * .3, c - s * .55), (c + s * .3, c - s * .1)], fill=C)
        d.rectangle((c + s * .5, c - s * 1.0, c + s * .8, c - s * .1), fill=C)
        for i in range(3): d.rectangle((c - s * .75 + i * s * .6, c + s * .25, c - s * .45 + i * s * .6, c + s * .55), fill=B)
    elif kind == "cart":
        d.polygon([(c - s * .9, c - s * .55), (c + s, c - s * .55), (c + s * .7, c + s * .3), (c - s * .6, c + s * .3)], fill=C)
        d.line((c - s * 1.2, c - s * .85, c - s * .9, c - s * .55), fill=C, width=lw)
        r = s * .18; d.ellipse((c - s * .5 - r, c + s * .65 - r, c - s * .5 + r, c + s * .65 + r), fill=C); d.ellipse((c + s * .5 - r, c + s * .65 - r, c + s * .5 + r, c + s * .65 + r), fill=C)
    else:
        d.ellipse((c - s, c - s, c + s, c + s), fill=C)
    return L

def hand_img():
    L = Image.new("RGBA", (120, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for cl, g in [(INK + (255,), 6), (WHITE + (255,), 0)]:
        rr(d, (38 - g, 4 - g, 68 + g, 100), 15 + g, fill=cl); rr(d, (14 - g, 70 - g, 106 + g, 160 + g), 28 + g, fill=cl); rr(d, (2 - g, 84 - g, 36 + g, 128 + g), 16 + g, fill=cl)
    return L
HAND = hand_img()

def thumb_img(up, color):
    L = Image.new("RGBA", (135, 135), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    rr(d, (16, 56, 38, 119), 5, fill=color + (255,)); rr(d, (43, 54, 115, 119), 16, fill=color + (255,)); rr(d, (47, 13, 76, 72), 14, fill=color + (255,))
    return L if up else L.rotate(180)

def bell_img(color):
    L = Image.new("RGBA", (126, 126), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.ellipse((54, 7, 72, 25), fill=color + (255,)); d.pieslice((27, 18, 99, 90), 180, 360, fill=color + (255,))
    d.polygon([(27, 54), (99, 54), (112, 94), (14, 94)], fill=color + (255,)); rr(d, (9, 90, 117, 103), 6, fill=color + (255,)); d.ellipse((52, 101, 74, 121), fill=color + (255,))
    return L

def ball_img(r=36):
    s = r * 2 + 4; L = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(L); c = s / 2
    d.ellipse((2, 2, s - 2, s - 2), fill=WHITE + (255,), outline=INK + (255,), width=3)
    pent = [(c + r * .38 * math.cos(-math.pi / 2 + i * 2 * math.pi / 5), c + r * .38 * math.sin(-math.pi / 2 + i * 2 * math.pi / 5)) for i in range(5)]
    d.polygon(pent, fill=INK + (255,))
    for (x, y) in pent: d.line((x, y, c + (x - c) * 2.4, c + (y - c) * 2.4), fill=INK + (255,), width=3)
    return L
BALL = ball_img()

# ---------------- timeline ----------------
NO_CAP = {"hook_text", "headline", "repercussao", "quote", "true_false"}  # o texto da tela já é a fala: sem legenda por cima
class Scene:
    def __init__(self, i, spec_scene, voz):
        self.i = i; self.type = spec_scene["type"]; self.P = spec_scene.get("params", {}); self.raw = spec_scene
        self.legenda = spec_scene.get("legenda", self.type not in NO_CAP)
        self.v1 = voz.get(f"s{i}"); self.v2 = voz.get(f"s{i}b")
        self.off1 = LEAD; self.off2 = None
        d1 = self.v1["dur"] if self.v1 else 0
        if self.type == "quiz":
            self.countdown = LEAD + d1 + 0.1
            self.reveal = self.countdown + float(self.P.get("countdown", 1.6))
            self.off2 = self.reveal + 0.1
            d2 = self.v2["dur"] if self.v2 else 0
            self.dur = max(self.off2 + d2 + TAIL, self.reveal + 3.0)
        else:
            self.dur = max(LEAD + d1 + TAIL, MINDUR.get(self.type, 3.0))
            if self.v2:
                self.pausa = float(self.P.get("pausa", 0.25))
                self.off2 = LEAD + d1 + self.pausa; self.dur = max(self.dur, self.off2 + self.v2["dur"] + TAIL)
        self.dur = round(self.dur * FPS) / FPS
        self.words = []
        if self.v1: self.words += [(w, s + self.off1, e + self.off1) for w, s, e in align(self.v1.get("text", ""), self.v1["words"])] if self.v1.get("text") else [(w, s + self.off1, e + self.off1) for w, s, e in self.v1["words"]]
        if self.v2: self.words += [(w, s + self.off2, e + self.off2) for w, s, e in align(self.v2.get("text", ""), self.v2["words"])] if self.v2.get("text") else [(w, s + self.off2, e + self.off2) for w, s, e in self.v2["words"]]
        self.voice_end = max([e for _, _, e in self.words], default=LEAD)
        self.cap_words = [w for w in self.words if not (self.v2 and self.P.get("text2") and w[1] >= self.off2 - .01)]
        if self.type == "icons" and self.P.get("merge_text"):
            items = self.P.get("items", [])[:4]
            last = max([self.cue(it.get("cue"), 1.0 + i * 0.6) for i, it in enumerate(items)] + [1.0])
            tm = max(last + 0.9, self.voice_end - 0.6)
            self.dur = round(max(self.dur, tm + 1.6) * FPS) / FPS
    def cue(self, word, default=None):
        if word is None: return default
        key = plain(str(word)).replace(" ", "")
        for w, s, e in self.words:
            if plain(w).replace(" ", "").startswith(key): return s
        return default

class Timeline:
    def __init__(self, spec, voz, version):
        self.spec = spec; self.version = version
        self.scenes = [Scene(i, sc, voz) for i, sc in enumerate(spec["scenes"])]
        cta_key = "cta_" + version; vc = voz.get(cta_key)
        self.cta_off = 0.15; self.cta_words = [(w, s + self.cta_off, e + self.cta_off) for w, s, e in (align(vc["text"], vc["words"]) if vc.get("text") else vc["words"])] if vc else []
        self.cta_dur = max(2.6, self.cta_off + (vc["dur"] if vc else 0) + 0.35)
        t = 0.0; self.start = []
        for sc in self.scenes: self.start.append(t); t += sc.dur
        self.cta_start = t; self.total = round((t + self.cta_dur) * FPS) / FPS
        kw = set(plain(k).replace(" ", "") for k in spec.get("keywords", []))
        allw = []
        for st, sc in zip(self.start, self.scenes):
            if sc.legenda: allw += [(w, s + st, e + st) for w, s, e in sc.cap_words]
        allw += [(w, s + self.cta_start, e + self.cta_start) for w, s, e in self.cta_words]
        self.captions = self._chunks(allw, kw)
    def _merge(self, words):
        m = []
        for w, s, e in words:
            w = w.strip()
            if not w: continue
            if m and (re.match(r"^[,.]\d", w) or w in ("%",) or (re.match(r"^\d", w) and m[-1][0].endswith((",",))  and re.search(r"\d,$", m[-1][0]))):
                m[-1] = (m[-1][0] + w, m[-1][1], e)
            else:
                m.append((w, s, e))
        fix = {"TRAVI": "TRAVE", "ÔNU": "ONU", "TRÁVI": "TRAVE", "XUTA": "CHUTA", "AZERBAIJAN": "AZERBAIJÃO"}
        fix.update({k.upper(): v.upper() for k, v in self.spec.get("caption_fix", {}).items()})
        out = []
        for w, s, e in m:
            core = re.sub(r"[.,!?:;]+$", "", w); tail = w[len(core):]
            out.append(((fix.get(core.upper(), core) + tail), s, e))
        return out
    def _chunks(self, words, kw):
        words = self._merge(words)
        out = []; cur = []
        def flush():
            if cur: out.append([cur[0][1] - 0.05, cur[-1][2], [x[0] for x in cur]])
        for w in words:
            if cur and w[1] - cur[-1][2] > 0.35:
                flush(); cur = []
            cur.append(w)
            chars = sum(len(x[0]) for x in cur)
            if len(cur) >= 3 or chars >= 18 or re.search(r"[.,!?:;]$", w[0]):
                flush(); cur = []
        flush()
        caps = []
        for i, (s, e, ws) in enumerate(out):
            nxt = out[i + 1][0] if i + 1 < len(out) else self.total
            e2 = min(nxt, e + 0.3)
            disp = []
            for w in ws:
                clean = w.strip().upper().rstrip(".;").replace("…", "")
                key = plain(w).replace(" ", "")
                hl = key in kw or any(ch.isdigit() for ch in w)
                disp.append(("*" if hl else "") + clean)
            caps.append((s, e2, " ".join(disp)))
        return caps

# ---------------- captions & chrome ----------------
@lru_cache(maxsize=None)
def caption_img(disp):
    ims = []
    for wd in disp.split(" "):
        if not wd: continue
        key = wd.startswith("*"); clean = wd.replace("*", "")
        ims.append(txt(clean, F_BLACK, 70, YEL if key else WHITE, stroke=9, scol=NAVY_D))
    if not ims: return Image.new("RGBA", (1, 1))
    sp = 16; wt = sum(i.width for i in ims) + sp * (len(ims) - 1); ht = max(i.height for i in ims)
    L = Image.new("RGBA", (wt, ht), (0, 0, 0, 0)); x = 0
    for i in ims: L.alpha_composite(i, (x, ht - i.height)); x += i.width + sp
    if L.width > 960: L = L.resize((960, int(L.height * 960 / L.width)), Image.LANCZOS)
    return L

class Ctx:
    pass

def chrome(c, T, TL):
    a = ease_out(prog(T, CHROME_IN, 0.4))
    if a <= 0.01: return
    L = layer(); d = ImageDraw.Draw(L)
    rr(d, (60, 70, W - 60, 80), 5, fill=(255, 255, 255, 40))
    pw = int((W - 120) * clamp(T / TL.total))
    if pw > 10: rr(d, (60, 70, 60 + pw, 80), 5, fill=YEL + (255,))
    L.alpha_composite(LOGO_S, (60, 120))
    place(L, txt("BRASIL EM 3", F_BLACK, 40, WHITE), 176, 152, anchor="l")
    n = TL.spec.get("assunto")
    place(L, txt(f"Assunto {n} de 3" if n else "Notícias do dia", F_MED, 28, SOFT), 177, 196, anchor="l")
    fk = TL.spec.get("formato", "entenda")
    lab, fc = FORMATS.get(fk, FORMATS["entenda"])
    fg = NAVY_D if fk in ("numero", "dia_em_3") else WHITE
    place(L, stamp(lab, 26, fc, fg, padx=22, pady=13, maxw=560), W - 60, 158, anchor="r")
    place(L, fit_txt("Fonte: " + TL.spec.get("fonte", ""), F_MED, 26, SOFT, 960), W / 2, 1425, alpha=0.8)
    comp(c, L, a)

def draw_caption(c, T, TL):
    for s, e, disp in TL.captions:
        if s <= T < e:
            k = prog(T, s, 0.12)
            place(c, caption_img(disp), W / 2, 1300, alpha=clamp(k * 2), scale=1.12 - 0.12 * ease_out(k)); return

def fw(t, dur, fin=0.2, fout=0.25):
    return min(ease_out(t / fin) if fin > 0 else 1, ease_out((dur - t) / fout) if fout > 0 else 1)

# ======================= SCENE TYPES =======================
# Cada tipo: draw(c, t, S) e sfx(S) -> lista de (tempo_local, efeito)

# ---- hook_gauge: P = value, min, max, threshold, threshold_label, big_text, decimals
def hook_gauge(c, t, S):
    P = S.P; vmin, vmax = P.get("min", 0), P.get("max", 100); thr = P.get("threshold"); dec = P.get("decimals", 0)
    CX, CY, R = 540, 860, 380
    ang = lambda v: 180 + clamp((v - vmin) / (vmax - vmin)) * 180
    pt = lambda a, r: (CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a)))
    target = P["value"]; k = ease_out(prog(t, 0.0, 0.8)); v = lerp(vmin + (target - vmin) * 0.6, target, k)
    if t > 1.2: v = target + (vmax - vmin) * 0.004 * math.sin(t * 38) * math.exp(-(t - 1.2) * 0.4)
    L = layer(); d = ImageDraw.Draw(L); box = (CX - R, CY - R, CX + R, CY + R)
    d.arc(box, 180, 360, fill=NAVY_L + (255,), width=54)
    if thr is not None: d.arc(box, ang(thr), 360, fill=GOLD + (255,), width=54)
    if v > vmin: d.arc(box, 180, ang(v), fill=col(P.get("color", "green")) + (255,), width=54)
    for i in range(7):
        val = vmin + i * (vmax - vmin) / 6; a = ang(val); x1, y1 = pt(a, R - 40); x2, y2 = pt(a, R - 70)
        d.line((x1, y1, x2, y2), fill=(255, 255, 255, 200), width=5)
        if i in (0, 2, 6): lx, ly = pt(a, R - 115); place(L, txt(fmt(val, dec), F_BOLD, 30, SOFT), lx, ly)
    if thr is not None and P.get("threshold_label"):
        mx, my = pt(ang(thr + (vmax - thr) * 0.25), R + 92); place(L, stamp(P["threshold_label"], 32, GOLD, NAVY_D, padx=20, pady=10), mx, my)
    a = ang(v); tx, ty = pt(a, R - 30); b1 = pt(a + 90, 18); b2 = pt(a - 90, 18)
    d.polygon([(tx, ty), b1, b2], fill=WHITE + (255,)); d.ellipse((CX - 66, CY - 66, CX + 66, CY + 66), fill=WHITE + (255,))
    L.alpha_composite(flag_br(), (CX - 52, CY - 36))
    z = 1 + 0.12 * ease_io(prog(t, 0.9, 2.4))
    comp(c, zoom(L, z, (tx + CX) / 2, (ty + CY) / 2), fw(t, S.dur, 0))
    pulse = 1 + 0.04 * math.sin(t * 7)
    place(c, fit_txt(P.get("big_text", fmt(target, dec)), F_BLACK, 230, YEL, 980, stroke=8, scol=NAVY_D), W / 2, 1080, alpha=fw(t, S.dur, 0), scale=pulse)
def hook_gauge_sfx(S): return [(0, "riser"), (1.2, "boom")]

# ---- hook_number: P = top_text, big_text, bottom_text, color, icon
def hook_number(c, t, S):
    P = S.P; f = fw(t, S.dur, 0)
    pulse = 1 + 0.035 * math.sin(t * 7)
    if P.get("icon"):
        place(c, icon_img(P["icon"], 90, col(P.get("icon_color", "white"))), W / 2, 500, alpha=f, scale=1 + 0.06 * math.sin(t * 5))
    if P.get("top_text"): place(c, fit_txt(P["top_text"], F_BLACK, 82, WHITE, 980), W / 2, 700, alpha=f)
    p = prog(t, 0.0, 0.25)
    place(c, fit_txt(P["big_text"], F_BLACK, 260, col(P.get("color", "yellow")), 1010, stroke=8, scol=NAVY_D), W / 2, 900, alpha=f, scale=(1.12 - 0.12 * ease_out(p)) * pulse)
    if P.get("bottom_text"): place(c, fit_txt(P["bottom_text"], F_BLACK, 74, WHITE, 980), W / 2, 1100, alpha=f * (0.6 + 0.4 * ease_out(prog(t, 0.3, 0.3))))
def hook_number_sfx(S): return [(0, "boom")]

# ---- hook_text: frase-gancho gigante, visível desde o 1º quadro. P = lines [até 3, *palavra* em amarelo], icon, icon_color, emoji_free
def _rich_line(text, size, maxw):
    parts = [w for w in text.split(" ") if w]; ims = []; on = False
    for w in parts:  # *uma ou mais palavras* = amarelo
        st = w.startswith("*"); hl = on or st; on = hl and not w.rstrip("?!.,:;").endswith("*")
        ims.append(txt(w.replace("*", ""), F_BLACK, size, YEL if hl else WHITE, stroke=8, scol=NAVY_D))
    sp = int(size * 0.25); wt = sum(i.width for i in ims) + sp * (len(ims) - 1); ht = max(i.height for i in ims)
    L = Image.new("RGBA", (wt, ht), (0, 0, 0, 0)); x = 0
    for i in ims: L.alpha_composite(i, (x, ht - i.height)); x += i.width + sp
    if L.width > maxw: L = L.resize((maxw, int(L.height * maxw / L.width)), Image.LANCZOS)
    return L
def hook_text(c, t, S):
    P = S.P; f = fw(t, S.dur, 0); lines = P.get("lines", [])[:3]
    if P.get("icon"):
        place(c, icon_img(P["icon"], 80, col(P.get("icon_color", "yellow"))), W / 2, 520, alpha=f, scale=1 + 0.06 * math.sin(t * 5))
    y0 = 860 - (len(lines) - 1) * 70
    if not hasattr(S, "_hk"):
        raw = [_rich_line(ln, 108, 10 ** 5) for ln in lines]; sc_ = min(1.0, 900 / max(r.width for r in raw))
        S._hk = [r.resize((int(r.width * sc_), int(r.height * sc_)), Image.LANCZOS) if sc_ < 1 else r for r in raw]
    for i, ln in enumerate(lines):
        k = ease_out(prog(t, 0.0 + i * 0.12, 0.25))
        place(c, S._hk[i], W / 2, y0 + i * 140, alpha=f, scale=1.04 - 0.04 * k)
def hook_text_sfx(S): return [(0, "boom")]

# ---- big_fact: P = title, big_text, sub_text, color, icon, cue
def big_fact(c, t, S):
    P = S.P; f = fw(t, S.dur)
    if S.v2 and P.get("text2") and t >= S.off2 - .15:
        k2 = ease_out(prog(t, S.off2 - .15, .35)); lines = P["text2"] if isinstance(P["text2"], list) else [P["text2"]]
        y0 = 860 - (len(lines) - 1) * 70
        for i, ln in enumerate(lines): place(c, _rich_line(ln, 96, 900), W / 2, y0 + i * 130, alpha=f * k2, scale=1.05 - .05 * k2)
        if P.get("icon2"): place(c, icon_img(P["icon2"], 80, YEL), W / 2, y0 - 170, alpha=f * k2)
        return
    place(c, fit_txt(P.get("title", ""), F_BLACK, 72, WHITE, 960), W / 2, 430, alpha=f * ease_out(prog(t, 0, 0.3)))
    tc = S.cue(P.get("cue"), 0.5)
    if P.get("icon"):
        k = back_out(prog(t, 0.2, 0.45)); place(c, icon_img(P["icon"], 80, col(P.get("icon_color", "white"))), W / 2, 620, alpha=f * clamp(k * 2), scale=max(.05, k))
    p = prog(t, tc, 0.3)
    place(c, stamp(P["big_text"], 110, col(P.get("color", "yellow")), NAVY_D if P.get("color", "yellow") in ("yellow", "gold", "white") else WHITE, padx=50, pady=24), W / 2, 860, alpha=f * clamp(p * 3), scale=1.4 - 0.4 * ease_out(p), rot=-3)
    if P.get("sub_text"):
        ts = S.cue(P.get("sub_cue"), tc + 0.4); ks = prog(t, ts, 0.35)
        place(c, fit_txt(P["sub_text"], F_BLACK, 64, WHITE, 960), W / 2, 1060 + 30 * (1 - ease_out(ks)), alpha=f * ease_out(ks))
def big_fact_sfx(S): return [(0, "whoosh"), (S.cue(S.P.get("cue"), 0.5), "pop_low")]

# ---- icons: P = card_text, items [{icon,label,color,cue}], merge_text
def icons(c, t, S):
    P = S.P; f = fw(t, S.dur)
    if P.get("card_text"):
        dk = ease_out(prog(t, 0.15, 0.5)); L = layer(); d = ImageDraw.Draw(L); y = lerp(380, 560, dk)
        lab = fit_txt(P["card_text"], F_BLACK, 44, INK, 760); w = lab.width + 90
        rr(d, (540 - w / 2, y - 55, 540 + w / 2, y + 55), 18, fill=WHITE + (255,)); d.rectangle((540 - w / 2, y - 55, 540 - w / 2 + 22, y + 55), fill=YEL + (255,))
        place(L, lab, 552, y); comp(c, L, f * dk)
    items = P.get("items", [])[:4]; n = max(1, len(items))
    xs = [540 + (i - (n - 1) / 2) * (900 / max(n, 3)) for i in range(n)]
    merge = P.get("merge_text"); last = max([S.cue(it.get("cue"), 1.0 + i * 0.6) for i, it in enumerate(items)] + [1.0])
    tm = max(last + 0.9, S.voice_end - 0.6) if merge else 1e9
    mk = ease_io(prog(t, tm, 0.45))
    for i, it in enumerate(items):
        ts = S.cue(it.get("cue"), 1.0 + i * 0.6) - 0.05
        k = back_out(prog(t, ts, 0.4)); al = clamp(prog(t, ts, 0.15))
        if al <= 0: continue
        x = lerp(xs[i], 540, mk)
        place(c, icon_img(it.get("icon", "check"), 70, col(it.get("color", ["green", "yellow", "blue", "red"][i % 4]))), x, 900, alpha=al * f * (1 - mk), scale=max(.05, k * (1 - .6 * mk)))
        place(c, fit_txt(it.get("label", "").upper(), F_BLACK, 40, WHITE, 900 / max(n, 3) - 10), xs[i], 1030, alpha=al * f * (1 - mk))
    if merge:
        sk = back_out(prog(t, tm + 0.35, 0.45))
        if sk > 0:
            L = layer(); d = ImageDraw.Draw(L); d.ellipse((390, 750, 690, 1050), fill=YEL + (255,), outline=WHITE + (255,), width=10)
            place(L, fit_txt(merge, F_BLACK, 120, NAVY_D, 260), 540, 900); comp(c, zoom(L, max(.05, sk), 540, 900), f * clamp(sk * 2))
icons._tm = None
def icons_sfx(S):
    ev = [(0, "whoosh")]; items = S.P.get("items", [])[:4]
    for i, it in enumerate(items): ev.append((S.cue(it.get("cue"), 1.0 + i * 0.6) - 0.05, "pop"))
    if S.P.get("merge_text"):
        last = max([S.cue(it.get("cue"), 1.0 + i * 0.6) for i, it in enumerate(items)] + [1.0]); tm = max(last + 0.9, S.voice_end - 0.6)
        ev += [(tm + 0.35, "click"), (tm + 0.4, "pop_hi")]
    return ev

# ---- quiz: P = title, options [3], correct (0-2), reveal_stamp, reveal_sub
_rng = np.random.default_rng(7)
CONF = [(_rng.uniform(-1, 1), _rng.uniform(.6, 1.4), _rng.uniform(-1, 1), int(_rng.integers(0, 3))) for _ in range(70)]
def quiz(c, t, S):
    P = S.P; f = fw(t, S.dur); R = S.reveal; opts = P["options"][:3]; ok = P.get("correct", 1)
    QX = [210, 540, 870]
    place(c, fit_txt(P.get("title", "CHUTA AÍ"), F_BLACK, 76, WHITE, 960), W / 2, 400, alpha=f * clamp(prog(t, 0, .25)), scale=.9 + .1 * back_out(prog(t, 0, .4)))
    tk = clamp((t - S.countdown) / (R - S.countdown)) if t > S.countdown else 0
    L = layer(); d = ImageDraw.Draw(L); d.ellipse((480, 490, 600, 610), outline=(255, 255, 255, 60), width=12)
    if t > S.countdown: d.arc((480, 490, 600, 610), -90, -90 + 360 * (1 - tk), fill=YEL + (255,), width=12)
    secs = max(1, math.ceil(3 * (1 - tk))) if t < R else 0
    place(L, txt(str(secs) if t < R else "!", F_BLACK, 52, WHITE), 540, 550); comp(c, L, f)
    rv = prog(t, R, .35)
    for i in range(len(opts)):
        ent = back_out(prog(t, .2 + i * .12, .45)); ea = clamp(prog(t, .2 + i * .12, .15))
        L = layer(); d = ImageDraw.Draw(L); x, y = QX[i], 830
        if i == ok: cc = mix(WHITE, GRN, rv); sc = 1 + .14 * back_out(rv); dy = 0; a2 = 1; tc = mix(NAVY_D, WHITE, rv)
        else: cc = mix(WHITE, (70, 84, 120), rv); sc = 1 - .1 * rv; dy = 600 * ease_in(prog(t, R + .15, .6)); a2 = 1 - prog(t, R + .3, .45); tc = NAVY_D
        rr(d, (x - 140, y - 160, x + 140, y + 160), 34, fill=cc + (255,)); place(L, fit_txt(opts[i], F_BLACK, 92, tc, 250), x, y)
        L = zoom(L, sc * ent, x, y)
        if dy: L = L.transform(L.size, Image.AFFINE, (1, 0, 0, 0, 1, -dy))
        comp(c, L, f * ea * a2)
    if 0.6 < t < R:
        place(c, HAND, 540 + 330 * math.sin((t - .6) * 2.3) + 30, 1050 + 20 * math.sin((t - .6) * 5), alpha=f * clamp(prog(t, .6, .3)) * (1 - prog(t, R - .25, .25)))
    if R < t < R + 1.4:
        L = layer(); d = ImageDraw.Draw(L); tt = t - R
        for vx, vy, sp, ci in CONF:
            x = QX[ok] + vx * 520 * tt; y = 830 - vy * 900 * tt + 1300 * tt * tt; a_ = sp * tt * 10
            d.polygon([(x + 10 * math.cos(a_ + k * math.pi / 2), y + 6 * math.sin(a_ + k * math.pi / 2)) for k in range(4)], fill=[GRN, YEL, WHITE][ci] + (255,))
        comp(c, L, f * (1 - prog(t, R + 1.0, .4)))
    if P.get("reveal_stamp"):
        sk = back_out(prog(t, R + .7, .4)); place(c, stamp(P["reveal_stamp"], 64, WHITE, NAVY_D, padx=40, pady=18), W / 2, 1080, alpha=f * clamp(sk * 2), scale=max(.05, sk))
def quiz_sfx(S):
    ev = [(0, "whoosh"), (.2, "pop"), (.32, "pop"), (.44, "pop")]
    t = S.countdown; k = 0
    while t < S.reveal - .05: ev.append((t, "tick" if k % 2 == 0 else "tock")); t += .5; k += 1
    ev.append((S.reveal, "ding"))
    if S.P.get("reveal_stamp"): ev.append((S.reveal + .7, "pop_hi"))
    return ev

# ---- line_chart: P = header, points [{x, v, label}], ymin, ymax, decimals, threshold {v,label,cue}, stamp {text,cue}, ball
def line_chart(c, t, S):
    P = S.P; f = fw(t, S.dur); pts = P["points"]; dec = P.get("decimals", 0)
    X0, X1, Y0, Y1 = 190, 920, 480, 1010; ymin, ymax = P["ymin"], P["ymax"]
    ly = lambda v: Y1 - (v - ymin) / (ymax - ymin) * (Y1 - Y0)
    n = len(pts); xs = [X0 + 80 + i * (X1 - X0 - 160) / max(1, n - 1) for i in range(n)]
    L = layer(); d = ImageDraw.Draw(L)
    for v in P.get("yticks") or [ymin + (ymax - ymin) * j / 3 for j in range(4)]:
        y = ly(v)
        d.line((X0, y, X1, y), fill=(255, 255, 255, 28), width=2); place(L, txt(fmt(v, dec), F_BOLD, 28, SOFT), X0 - 12, y, anchor="r")
    d.line((X0, Y1, X1, Y1), fill=(255, 255, 255, 120), width=3)
    for i, p in enumerate(pts): place(L, fit_txt(str(p["x"]), F_BOLD, 34, SOFT, (X1 - X0) / max(n, 2)), xs[i], Y1 + 45)
    comp(c, L, f * ease_out(prog(t, .05, .35)))
    th = P.get("threshold")
    if th:
        tk = ease_out(prog(t, S.cue(th.get("cue"), 2.0) - .1, .6))
        if tk > 0:
            L = layer(); d = ImageDraw.Draw(L); y = ly(th["v"]); xe = lerp(X0, X1, tk); x = X0
            while x < xe: d.line((x, y, min(x + 30, xe), y), fill=GOLD + (255,), width=8); x += 48
            if th.get("label"): place(L, txt(th["label"], F_BLACK, 34, GOLD), X0 + 10, y - 40, anchor="l")
            comp(c, L, f)
    seg_t = [0.5 + i * max(.5, (min(S.voice_end, S.dur - 1.5) - 1.0) / max(1, n)) for i in range(n)]
    L = layer(); d = ImageDraw.Draw(L); lc = col(P.get("color", "green"))
    for i in range(n - 1):
        gk = ease_io(prog(t, seg_t[i] + .2, seg_t[i + 1] - seg_t[i] - .1))
        if gk > 0:
            x1, y1, x2, y2 = xs[i], ly(pts[i]["v"]), xs[i + 1], ly(pts[i + 1]["v"])
            d.line((x1, y1, lerp(x1, x2, gk), lerp(y1, y2, gk)), fill=lc + (255,), width=14)
    for i, p in enumerate(pts):
        pk = back_out(prog(t, seg_t[i], .35))
        if pk > 0:
            x, y = xs[i], ly(p["v"]); r = 20 * pk
            d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE + (255,), outline=lc + (255,), width=6)
            lab = p.get("label", fmt(p["v"], dec)); below = (i % 2 == 0) or y < Y0 + 60
            place(L, txt(lab, F_BLACK, 46, WHITE), x, y + (62 if below else -62), alpha=clamp(pk))
    comp(c, L, f)
    if P.get("header"): place(c, fit_txt(P["header"], F_BLACK, 78, WHITE, 960), W / 2, 345, alpha=f * ease_out(prog(t, .2, .35)))
    st = P.get("stamp")
    if st:
        ts = S.cue(st.get("cue"), S.voice_end - .8) + .3
        if P.get("ball") and th:
            if t > ts - .6:
                x2, y2 = xs[-1], ly(pts[-1]["v"]); hit = ts
                if t < hit: bk = ease_in(prog(t, ts - .45, .45)); by = lerp(y2 - 50, ly(th["v"]) + 30, bk); bx = x2
                else: bk = ease_out(prog(t, hit, .5)); by = lerp(ly(th["v"]) + 30, y2 - 70, bk); bx = x2 + 40 * bk
                place(c, BALL, bx, by - 6, alpha=f * clamp(prog(t, ts - .6, .2)), rot=-(t * 400) % 360)
        nk = back_out(prog(t, ts, .35))
        if nk > 0: place(c, stamp(st["text"], 60, YEL, NAVY_D), W / 2, 1150, alpha=f * clamp(nk * 2), scale=max(.05, nk), rot=3)
def line_chart_sfx(S):
    n = len(S.P["points"]); ev = [(0, "whoosh")]
    for i in range(n): ev.append((0.5 + i * max(.5, (min(S.voice_end, S.dur - 1.5) - 1.0) / max(1, n)), "pop"))
    st = S.P.get("stamp")
    if st:
        ts = S.cue(st.get("cue"), S.voice_end - .8) + .3; ev.append((ts, "clang" if S.P.get("ball") else "pop_hi"))
    return ev

# ---- bars: P = header, items [{label, value, display, color, cue}], max, unit
def bars(c, t, S):
    P = S.P; f = fw(t, S.dur); items = P["items"][:5]; n = len(items)
    vmax = P.get("max", max(it["value"] for it in items) * 1.1)
    if P.get("header"): place(c, fit_txt(P["header"], F_BLACK, 72, WHITE, 960), W / 2, 380, alpha=f * ease_out(prog(t, 0, .3)))
    top, bot = 500, 1180; rowh = min(170, (bot - top) / max(1, n)); X0, X1 = 110, 970
    for i, it in enumerate(items):
        ts = S.cue(it.get("cue"), .5 + i * .45); k = ease_out(prog(t, ts, .8)); a = clamp(prog(t, ts - .1, .2))
        if a <= 0: continue
        y = top + rowh * (i + .5); L = layer(); d = ImageDraw.Draw(L)
        place(L, fit_txt(it["label"].upper(), F_BLACK, 40, WHITE, 860), X0, y - rowh * .28, anchor="l")
        bw = (X1 - X0) * clamp(it["value"] / vmax) * k; cc = col(it.get("color", "green"))
        rr(d, (X0, y - 4, X1, y + rowh * .32), 18, fill=(255, 255, 255, 25))
        if bw > 10: rr(d, (X0, y - 4, X0 + bw, y + rowh * .32), 18, fill=cc + (255,))
        place(L, txt(it.get("display", fmt(it["value"] * k, P.get("decimals", 0))) if k >= .99 else fmt(it["value"] * k, P.get("decimals", 0)), F_BLACK, 44, WHITE, stroke=5, scol=NAVY_D), min(X1 - 10, X0 + bw + 14), y + rowh * .14, anchor="l" if X0 + bw + 200 < X1 else "r")
        comp(c, L, f * a)
def bars_sfx(S): return [(0, "whoosh")] + [(S.cue(it.get("cue"), .5 + i * .45), "pop") for i, it in enumerate(S.P["items"][:5])]

# ---- versus: P = header, left {label, lines[], color, icon}, right {...}, vs_text
def versus(c, t, S):
    P = S.P; f = fw(t, S.dur)
    if P.get("header"): place(c, fit_txt(P["header"], F_BLACK, 70, WHITE, 960), W / 2, 390, alpha=f * ease_out(prog(t, 0, .3)))
    for side, x0, key in [(0, 70, "left"), (1, 560, "right")]:
        sd = P[key]; ts = S.cue(sd.get("cue"), .4 + side * 1.2)
        k = ease_out(prog(t, ts, .45)); a = clamp(prog(t, ts, .2))
        if a <= 0: continue
        L = layer(); d = ImageDraw.Draw(L); cc = col(sd.get("color", "blue" if side == 0 else "red"))
        dx = (-1 if side == 0 else 1) * 400 * (1 - k)
        rr(d, (x0 + dx, 500, x0 + 450 + dx, 1180), 40, fill=cc + (60,), outline=cc + (255,), width=6)
        if sd.get("icon"): place(L, icon_img(sd["icon"], 52, cc), x0 + 225 + dx, 620)
        place(L, fit_txt(sd["label"].upper(), F_BLACK, 52, WHITE, 410), x0 + 225 + dx, 750)
        for j, line in enumerate(sd.get("lines", [])[:3]):
            place(L, fit_txt(line.upper(), F_BOLD, 40, WHITE, 400), x0 + 225 + dx, 860 + j * 90, alpha=clamp(prog(t, ts + .3 + j * .25, .3)))
        comp(c, L, f * a)
    vk = back_out(prog(t, S.cue(P.get("left", {}).get("cue"), .4) + .6, .4))
    if vk > 0:
        L = layer(); d = ImageDraw.Draw(L); d.ellipse((470, 770, 610, 910), fill=YEL + (255,), outline=NAVY_D + (255,), width=8)
        place(L, txt(P.get("vs_text", "X"), F_BLACK, 60, NAVY_D), 540, 840); comp(c, zoom(L, max(.05, vk), 540, 840), f * clamp(vk * 2))
def versus_sfx(S):
    P = S.P; return [(0, "whoosh"), (S.cue(P["left"].get("cue"), .4), "whoosh_short"), (S.cue(P["right"].get("cue"), 1.6), "whoosh_short"), (S.cue(P["left"].get("cue"), .4) + .6, "pop_hi")]

# ---- drop_bar: P = stamp, from_v, to_v, min, max, decimals, badge, icons [3], crack_cue
def drop_bar(c, t, S):
    P = S.P; f = fw(t, S.dur, .15); dec = P.get("decimals", 0); BX0, BX1 = 110, 970; vmin, vmax = P.get("min", 0), P["max"]
    bx = lambda v: BX0 + (BX1 - BX0) * (v - vmin) / (vmax - vmin); BY0, BY1 = 760, 900; fv, tv = P["from_v"], P["to_v"]
    dark = layer(); ImageDraw.Draw(dark).rectangle((0, 0, W, H), fill=(0, 0, 0, 70)); comp(c, dark, f * ease_out(prog(t, 0, .3)))
    if P.get("stamp"):
        sk = prog(t, .08, .28); place(c, stamp(P["stamp"], 56, YEL, NAVY_D), W / 2, 420, alpha=f * clamp(sk * 3), scale=1.6 - .6 * ease_out(sk), rot=-3)
    tcr = S.cue(P.get("crack_cue"), 2.0); step = (fv - tv) / 3
    pieces = [(fv - step * (j + 1), fv - step * j) for j in range(3)]
    tf = [tcr + .45 + .6 * j for j in range(3)]
    v = fv
    for (a, b), tt in zip(pieces, tf): v -= (b - a) * ease_io(prog(t, tt, .45))
    redk = clamp((fv - v) / max(1e-9, fv - tv)); cc = mix(GRN, RED, redk)
    L = layer(); d = ImageDraw.Draw(L)
    rr(d, (BX0, BY0, BX1, BY1), 28, fill=(255, 255, 255, 28)); d.rounded_rectangle((BX0, BY0, bx(fv), BY1), radius=28, outline=(255, 255, 255, 80), width=4)
    rr(d, (BX0, BY0, max(BX0 + 56, bx(tv)), BY1), 28, fill=cc + (255,))
    for j in range(3):
        vv = vmin + (vmax - vmin) * j / 2; x = bx(vv); d.line((x, BY1 + 18, x, BY1 + 38), fill=(255, 255, 255, 130), width=3); place(L, txt(fmt(vv, dec), F_MED, 30, SOFT), x, BY1 + 68)
    comp(c, L, f * ease_out(prog(t, .25, .3)))
    ic = P.get("icons", ["alert", "alert", "alert"])
    for j, ((a, b), tt) in enumerate(zip(pieces, tf)):
        fk = prog(t, tt, .9); x0, x1 = bx(a) + 3, bx(b) - 3
        Pz = layer(); d = ImageDraw.Draw(Pz); rr(d, (x0, BY0, x1, BY1), 8, fill=cc + (255,))
        if x1 - x0 > 70: place(Pz, icon_img(ic[j % len(ic)], 28, WHITE), (x0 + x1) / 2, (BY0 + BY1) / 2)
        if t > tcr and fk == 0: d.line((x1 + 3, BY0, x1 - 6, (BY0 + BY1) / 2, x1 + 4, BY1), fill=NAVY_D + (255,), width=5)
        if fk > 0:
            crop = Pz.crop((int(x0) - 10, BY0 - 10, int(x1) + 10, BY1 + 10))
            place(c, crop, (x0 + x1) / 2, (BY0 + BY1) / 2 + 900 * fk * fk, alpha=f * (1 - prog(t, tt + .5, .4)), rot=(8 if j % 2 == 0 else -6) * fk * 3)
        else: comp(c, Pz, f * ease_out(prog(t, .25, .3)))
    place(c, fit_txt(P.get("prefix", "") + fmt(v, dec) + P.get("suffix", ""), F_BLACK, 200, mix(WHITE, RED, redk), 1000, stroke=6, scol=NAVY_D), W / 2, 610, alpha=f * ease_out(prog(t, .3, .3)))
    if P.get("badge"):
        bk = prog(t, tf[2] + .75, .3); place(c, stamp(P["badge"], 100, RED, WHITE, padx=50, pady=20), W / 2, 1090, alpha=f * clamp(bk * 3), scale=1.5 - .5 * ease_out(bk), rot=-4)
def drop_bar_sfx(S):
    tcr = S.cue(S.P.get("crack_cue"), 2.0); tf = [tcr + .45 + .6 * j for j in range(3)]
    ev = [(.08, "boom_soft"), (.1, "glass_soft"), (tcr, "glass_soft")] + [(x + .35, "thud") for x in tf] + [(tf[0], ("descend", tf[2] + .45 - tf[0]))]
    if S.P.get("badge"): ev.append((tf[2] + .75, "boom_soft"))
    return ev

# ---- cards: P = title, cards [{big, small, color, cue}]
def cards(c, t, S):
    P = S.P; f = fw(t, S.dur)
    place(c, fit_txt(P.get("title", "EM 3 PONTOS"), F_BLACK, 84, WHITE, 960), W / 2, 420, alpha=f * ease_out(prog(t, 0, .3)))
    for i, cd in enumerate(P["cards"][:3]):
        ts = S.cue(cd.get("cue"), .6 + i * 1.0) - .1; k = ease_out(prog(t, ts, .4)); a = clamp(prog(t, ts, .15))
        if a <= 0: continue
        bg = col(cd.get("color", ["green", "yellow", "red"][i])); fg = NAVY_D if cd.get("color", ["green", "yellow", "red"][i]) in ("yellow", "gold", "white") else WHITE
        L = layer(); d = ImageDraw.Draw(L); y = 640 + i * 210; x = 540 + 700 * (1 - k)
        rr(d, (x - 410, y - 85, x + 410, y + 85), 36, fill=bg + (255,))
        big = fit_txt(cd["big"], F_BLACK, 88, fg, 470); place(L, big, x - 370, y, anchor="l")
        place(L, fit_txt(cd.get("small", "").upper(), F_BLACK, 36, fg, 760 - big.width - 30), x + 375, y, anchor="r")
        comp(c, L, f * a)
def cards_sfx(S): return [(0, "whoosh")] + [(S.cue(cd.get("cue"), .6 + i * 1.0) - .1, "pop") for i, cd in enumerate(S.P["cards"][:3])]

# ---- poll: P = line1, line2, yes, no, comment_cue
def poll(c, t, S):
    P = S.P; f = fw(t, S.dur); a = ease_out(prog(t, 0, .3))
    place(c, fit_txt(P.get("line1", "E VOCÊ,"), F_BLACK, 80, WHITE, 960), W / 2, 420, alpha=f * a)
    place(c, fit_txt(P.get("line2", "O QUE ACHA?"), F_BLACK, 80, YEL, 960), W / 2, 510, alpha=f * a)
    opts = P.get("options")  # opcional: até 3 opções numeradas [{label, color}] no lugar de SIM/NÃO
    if opts:
        for i, o in enumerate(opts[:3]):
            ts = .25 + i * .2; k = back_out(prog(t, ts, .4)); al = clamp(prog(t, ts, .15))
            cname = o.get("color", ["blue", "red", "gold"][i]); cc = col(cname); fg = NAVY_D if cname in ("yellow", "gold", "white") else WHITE
            L = layer(); d = ImageDraw.Draw(L); x = 200 + i * 340; y = 790
            rr(d, (x - 150, y - 150, x + 150, y + 150), 40, fill=cc + (255,))
            place(L, txt(str(i + 1), F_BLACK, 120, fg), x, y - 40)
            place(L, fit_txt(o["label"].upper(), F_BLACK, 44, fg, 260), x, y + 85); comp(c, zoom(L, max(.05, k), x, y), f * al)
    else:
      for i, (lab, cc, up) in enumerate([(P.get("yes", "SIM"), GRN, True), (P.get("no", "NÃO"), RED, False)]):
        ts = .25 + i * .25; k = back_out(prog(t, ts, .4)); al = clamp(prog(t, ts, .15))
        pulse = 1 + .06 * max(0, math.sin((t - .9) * 6 + i * math.pi)) if t > .9 else 1
        L = layer(); d = ImageDraw.Draw(L); x = 300 + i * 480; y = 790
        rr(d, (x - 190, y - 120, x + 190, y + 120), 40, fill=cc + (255,)); place(L, thumb_img(up, WHITE), x - 85, y)
        place(L, fit_txt(lab, F_BLACK, 68, WHITE, 200), x + 60, y); comp(c, zoom(L, max(.05, k * pulse), x, y), f * al)
    ck = ease_out(prog(t, S.cue(P.get("comment_cue", "comenta"), 1.2) - .1, .3))
    if ck > 0:
        place(c, fit_txt(P.get("comment_text", "COMENTA AÍ"), F_BLACK, 70, WHITE, 480), 470, 1040, alpha=f * ck)
        L = layer(); d = ImageDraw.Draw(L); o = 14 * math.sin(t * 9); x0, x1, y = 720, 880 + o, 1040
        d.line((x0, y, x1, y), fill=YEL + (255,), width=14); d.polygon([(x1 + 30, y), (x1 - 8, y - 30), (x1 - 8, y + 30)], fill=YEL + (255,)); comp(c, L, f * ck)
def poll_sfx(S): return [(0, "whoosh"), (.25, "pop"), (.5, "pop_hi")]


# ---- true_false: Verdade ou mentira. P = claim, verdict (VERDADE|MENTIRA|ENGANOSO|FALTA CONTEXTO), cue, who
VERD = {"VERDADE": GRN, "MENTIRA": RED, "ENGANOSO": (255, 140, 30), "FALTA CONTEXTO": YEL}
def true_false(c, t, S):
    P = S.P; f = fw(t, S.dur)
    L = layer(); d = ImageDraw.Draw(L); k = ease_out(prog(t, .1, .4))
    rr(d, (90, 520, 990, 980), 44, fill=(255, 255, 255, 235))
    place(L, txt(P.get("label", "O QUE O POST DIZ"), F_BLACK, 32, (120, 130, 160)), W / 2, 585)
    words = P["claim"].split(); lines = []; cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if font(F_BLACK, 60).getlength(test) > 780 and cur: lines.append(cur); cur = w
        else: cur = test
    lines.append(cur); lines = lines[:4]
    for i, ln in enumerate(lines): place(L, txt(ln, F_BLACK, 60, INK), W / 2, 750 - (len(lines) - 1) * 38 + i * 76)
    if P.get("who"): place(L, fit_txt(P["who"], F_SEMI, 34, (90, 100, 130), 760), W / 2, 935)
    comp(c, zoom(L, .92 + .08 * k, 540, 750), f * k)
    tv = S.cue(P.get("cue"), S.voice_end - 1.2)
    if S.v2 and S.pausa >= 1.0 and S.off1 + S.v1["dur"] <= t < S.off2:
        p0 = S.off1 + S.v1["dur"]; n = max(1, 3 - int((t - p0) / (S.pausa / 3)))
        L2 = layer(); d2 = ImageDraw.Draw(L2); a0 = -90 + 360 * clamp((t - p0) / S.pausa)
        d2.ellipse((440, 1010, 640, 1210), outline=(255, 255, 255, 60), width=14)
        d2.arc((440, 1010, 640, 1210), start=-90, end=a0, fill=YEL + (255,), width=14)
        place(L2, txt(str(n), F_BLACK, 110, WHITE), 540, 1110)
        place(L2, txt("PENSA AÍ", F_BLACK, 40, YEL), 540, 1270)
        comp(c, L2, f)
    elif t < tv:
        place(c, txt("?", F_BLACK, 150, YEL, stroke=8, scol=NAVY_D), W / 2, 1110, alpha=f * ease_out(prog(t, .5, .3)), scale=1 + .1 * math.sin(t * 8))
    else:
        v = P.get("verdict", "MENTIRA").upper(); sk = prog(t, tv, .25)
        place(c, stamp(v, 96, VERD.get(v, RED), WHITE, padx=44, pady=18), W / 2, 1100, alpha=f * clamp(sk * 3), scale=1.6 - .6 * ease_out(sk), rot=-5)
def true_false_sfx(S): return [(0, "whoosh"), (.5, "tick"), (1.0, "tock"), (S.cue(S.P.get("cue"), S.voice_end - 1.2), "boom")]

# ---- split: Quem ganha e quem perde (versus com cores e rótulos fixos)
def split(c, t, S):
    P = dict(S.P)
    P.setdefault("header", "QUEM GANHA E QUEM PERDE")
    l = dict(P.get("left", {})); r = dict(P.get("right", {}))
    l.setdefault("label", "GANHA"); l.setdefault("color", "green"); l.setdefault("icon", "chart_up")
    r.setdefault("label", "PERDE"); r.setdefault("color", "red"); r.setdefault("icon", "chart_down")
    P["left"], P["right"] = l, r; P.setdefault("vs_text", "X")
    orig = S.P; S.P = P
    try: versus(c, t, S)
    finally: S.P = orig
def split_sfx(S):
    P = dict(S.P); P.setdefault("left", {}); P.setdefault("right", {})
    orig = S.P; S.P = P
    try: return versus_sfx(S)
    finally: S.P = orig

# ---- recap3: O dia em 3, um cartão por vez. P = items [{title, big, color, cue}]
def recap3(c, t, S):
    P = S.P; f = fw(t, S.dur); items = P["items"][:3]
    cues = [S.cue(it.get("cue"), .3 + i * (S.dur / 3)) for i, it in enumerate(items)]
    for i, it in enumerate(items):
        t0 = cues[i]; t1 = cues[i + 1] if i + 1 < len(cues) else S.dur + 1
        if not (t0 - .05 <= t < t1 + .2): continue
        kin = ease_out(prog(t, t0, .35)); kout = ease_in(prog(t, t1 - .1, .25)) if i + 1 < len(cues) else 0
        x = 540 + 900 * (1 - kin) - 900 * kout; cc = col(it.get("color", ["blue", "yellow", "green"][i]))
        L = layer(); d = ImageDraw.Draw(L)
        d.ellipse((x - 90, 380, x + 90, 560), fill=cc + (255,))
        place(L, txt(str(i + 1), F_BLACK, 120, NAVY_D if it.get("color", "") in ("yellow", "gold", "white") else WHITE), x, 470)
        place(L, fit_txt(it["title"].upper(), F_BLACK, 70, WHITE, 960), x, 660)
        if it.get("big"): place(L, stamp(it["big"], 110, cc, NAVY_D if it.get("color", "") in ("yellow", "gold", "white") else WHITE, padx=44, pady=20), x, 880, rot=-2)
        if it.get("line"): place(L, fit_txt(it["line"].upper(), F_BOLD, 46, SOFT, 960), x, 1070)
        comp(c, L, f)
def recap3_sfx(S): return [(S.cue(it.get("cue"), .3 + i * (S.dur / 3)), "whoosh_short") for i, it in enumerate(S.P["items"][:3])]


# ---- photo: foto real (Agência Brasil, com crédito). P = src, credit, text, cue
_IMG = {}
def _photo_assets(src):
    if src not in _IMG:
        im = Image.open(os.path.join(ROOT, src)).convert("RGB")
        fw_, fh_ = 1000, 720
        sc = max(fw_ * 1.12 / im.width, fh_ * 1.12 / im.height); big = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        from PIL import ImageFilter, ImageEnhance
        bs = max(W / im.width, H / im.height); blur = im.resize((int(im.width * bs), int(im.height * bs)))
        blur = blur.crop(((blur.width - W) // 2, (blur.height - H) // 2, (blur.width - W) // 2 + W, (blur.height - H) // 2 + H))
        blur = ImageEnhance.Brightness(blur.filter(ImageFilter.GaussianBlur(40))).enhance(0.35).convert("RGBA")
        mask = Image.new("L", (fw_, fh_), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, fw_ - 1, fh_ - 1), 36, fill=255)
        _IMG[src] = (big, blur, mask, fw_, fh_)
    return _IMG[src]
def photo(c, t, S):
    P = S.P; f = fw(t, S.dur, 0.15); big, blur, mask, fw_, fh_ = _photo_assets(P["src"])
    comp(c, blur, f)
    k = t / max(S.dur, .1); z = 1.0 + 0.06 * k
    cw, ch = fw_ / z * (big.width / (fw_ * 1.12)), fh_ / z * (big.height / (fh_ * 1.12))
    cx = big.width / 2 + (big.width - cw) * 0.25 * (k - .5); cy = big.height / 2
    crop = big.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((fw_, fh_), Image.LANCZOS).convert("RGBA")
    crop.putalpha(mask); L = layer(); L.alpha_composite(crop, ((W - fw_) // 2, 300))
    if P.get("credit"): place(L, txt("Foto: " + P["credit"], F_MED, 24, (235, 235, 235), stroke=3, scol=(0, 0, 0)), (W + fw_) // 2 - 20, 300 + fh_ - 26, anchor="r")
    comp(c, L, f)
    if P.get("text"):
        tc = S.cue(P.get("cue"), .3)
        place(c, fit_txt(P["text"].upper(), F_BLACK, 64, WHITE, 960, stroke=6, scol=NAVY_D), W / 2, 1130, alpha=f * ease_out(prog(t, tc, .3)))
def photo_sfx(S): return [(0, "whoosh_short")]

# ---- headline: manchete real de um veículo (texto citado, sem logo). P = source, date, text, mark, cue
def headline(c, t, S):
    P = S.P; f = fw(t, S.dur); k = ease_out(prog(t, 0, .35))
    L = layer(); d = ImageDraw.Draw(L); x0, x1, y0 = 80, 1000, 470
    fnt = font(F_BOLD, 62); words = P["text"].split(); lines = [[]]
    for w in words:
        test = " ".join(lines[-1] + [w])
        if fnt.getlength(test) > 800 and lines[-1]: lines.append([w])
        else: lines[-1].append(w)
    lines = lines[:5]; y1 = y0 + 170 + len(lines) * 84 + 40
    if P.get("url"):
        rr(d, (x0, y0 - 96, x1, y0 + 40), 30, fill=(225, 228, 235, 255))
        for k_, cc_ in enumerate([(255, 95, 87), (255, 189, 46), (40, 200, 64)]): d.ellipse((x0 + 30 + k_ * 34, y0 - 66, x0 + 52 + k_ * 34, y0 - 44), fill=cc_ + (255,))
        rr(d, (x0 + 150, y0 - 80, x1 - 30, y0 - 30), 25, fill=(255, 255, 255, 255))
        d.rounded_rectangle((x0 + 172, y0 - 58, x0 + 190, y0 - 42), 3, fill=(90, 160, 90, 255)); d.arc((x0 + 175, y0 - 70, x0 + 187, y0 - 50), 180, 360, fill=(90, 160, 90, 255), width=3)
        place(L, fit_txt(P["url"].replace("https://", "").replace("www.", ""), F_MED, 28, (60, 64, 75), x1 - x0 - 230), x0 + 205, y0 - 55, anchor="l")
    rr(d, (x0, y0, x1, y1), 30, fill=(250, 250, 247, 255))
    sc_ = col(P.get("color", "red"))
    d.rectangle((x0, y0 + 30, x0 + 12, y0 + 110), fill=sc_ + (255,))
    place(L, fit_txt(P.get("source", ""), F_BLACK, 40, sc_, 600), x0 + 50, y0 + 58, anchor="l")
    if P.get("date"): place(L, txt(P["date"], F_MED, 30, (120, 124, 135)), x1 - 50, y0 + 58, anchor="r")
    d.line((x0 + 50, y0 + 115, x1 - 50, y0 + 115), fill=(220, 220, 225, 255), width=2)
    mark = set(plain(m) for m in P.get("mark", "").split()); tm = S.cue(P.get("cue"), .9); mk = ease_io(prog(t, tm, .5))
    for li, ln in enumerate(lines):
        yy = y0 + 190 + li * 84; xx = x0 + 50
        for w in ln:
            ww = fnt.getlength(w)
            if plain(w).strip(".,:;!?\"'") in mark and mk > 0:
                d.rectangle((xx - 6, yy - 30, xx - 6 + (ww + 12) * mk, yy + 36), fill=YEL + (255,))
            xx += ww + fnt.getlength(" ")
        place(L, txt(" ".join(ln), F_BOLD, 62, INK), x0 + 50, yy, anchor="l")
    comp(c, zoom(L, .94 + .06 * k, 540, (y0 + y1) / 2), f * k)
    if P.get("note"): place(c, fit_txt(P["note"], F_SEMI, 40, SOFT, 900), W / 2, y1 + 70, alpha=f * ease_out(prog(t, tm + .3, .3)))
def headline_sfx(S): return [(0, "whoosh"), (S.cue(S.P.get("cue"), .9), "tick")]

# ---- repercussao: a mesma notícia em vários veículos (manchetes reais). P = header, items[{source, domain, text, date, cue}]
def _wrap(text, fnt, maxw, maxl):
    lines = [[]]
    for w in text.split():
        if fnt.getlength(" ".join(lines[-1] + [w])) > maxw and lines[-1]: lines.append([w])
        else: lines[-1].append(w)
    out = [" ".join(l) for l in lines]
    if len(out) > maxl: out = out[:maxl]; out[-1] = out[-1].rstrip(".,;:") + "…"
    return out
def repercussao(c, t, S):
    P = S.P; f = fw(t, S.dur); items = P["items"][:4]; n = len(items)
    if P.get("header"): place(c, fit_txt(P["header"].upper(), F_BLACK, 52, YEL, 960), W / 2, 335, alpha=f * ease_out(prog(t, 0, .3)))
    span = max(.8, S.voice_end - .9); fnt = font(F_BOLD, 40); gap = 22
    maxl = 3
    while True:
        wr = [_wrap(it["text"], fnt, 840, maxl) for it in items]; hs = [100 + 50 * len(w) for w in wr]
        if sum(hs) + gap * (n - 1) <= 940 or maxl == 1: break
        maxl -= 1
    ytop = 395 + (940 - sum(hs) - gap * (n - 1)) / 2; ys = []
    for h_ in hs: ys.append(ytop + h_ / 2); ytop += h_ + gap
    for i, it in enumerate(items):
        ts = S.cue(it.get("cue"), .25 + i * span / n); k = back_out(prog(t, ts, .45)); a = clamp(prog(t, ts, .15))
        if a <= 0: continue
        lines = wr[i]; hh = hs[i]
        L = Image.new("RGBA", (920, hh + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        rr(d, (0, 0, 919, hh), 26, fill=(250, 250, 247, 255))
        cc_ = col(it.get("color", ["red", "blue", "green", "gold"][i % 4]))
        d.rectangle((0, 24, 10, 74), fill=cc_ + (255,))
        place(L, fit_txt(it["source"], F_BLACK, 34, cc_, 520), 40, 50, anchor="l")
        meta = " · ".join(x for x in [it.get("domain"), it.get("date")] if x)
        if meta: place(L, fit_txt(meta, F_MED, 26, (120, 124, 135), 340), 890, 50, anchor="r")
        for li, ln in enumerate(lines): place(L, txt(ln, F_BOLD, 40, INK), 40, 104 + li * 50, anchor="l")
        y = ys[i]; rot = (-1.5 if i % 2 == 0 else 1.5) * (1 - .6 * k)
        place(c, L, W / 2 + (1 - k) * (300 if i % 2 == 0 else -300), y, alpha=f * a, scale=.9 + .1 * k, rot=rot)
def repercussao_sfx(S):
    n = len(S.P["items"][:4]); span = max(.8, S.voice_end - .9)
    return [(S.cue(it.get("cue"), .25 + i * span / n), "whoosh_short") for i, it in enumerate(S.P["items"][:4])]

# ---- quote: fala real de alguém (pessoa ou instituição), sem foto. P = name, role, quote, source, initials, color
def quote(c, t, S):
    P = S.P; f = fw(t, S.dur); k = ease_out(prog(t, 0, .35)); cc_ = col(P.get("color", "blue"))
    L = layer(); d = ImageDraw.Draw(L)
    d.ellipse((540 - 85, 360, 540 + 85, 530), fill=cc_ + (255,))
    ini = P.get("initials") or "".join(w[0] for w in P["name"].split()[:2]).upper()
    place(L, txt(ini, F_BLACK, 70, NAVY_D if P.get("color") in ("yellow", "gold", "white") else WHITE), 540, 447)
    place(L, fit_txt(P["name"], F_BLACK, 52, WHITE, 960), 540, 590)
    if P.get("role"): place(L, fit_txt(P["role"], F_MED, 34, SOFT, 960), 540, 645)
    comp(c, L, f * k)
    fnt = font(F_BLACK, 62); lines = _wrap("“" + P["quote"] + "”", fnt, 900, 5)
    words = [(li, w) for li, ln in enumerate(lines) for w in ln.split()]
    t0, t1 = .3, max(.8, S.voice_end - .3); nshow = int(len(words) * clamp((t - t0) / (t1 - t0))) if t >= t0 else 0
    y0 = 760 + max(0, 4 - len(lines)) * 30
    for li, ln in enumerate(lines):
        ws = ln.split(); shown = sum(1 for (l2, _) in words[:nshow] if l2 == li)
        if shown == 0: continue
        full = txt(ln, F_BLACK, 62, WHITE); part = " ".join(ws[:shown])
        wpx = int(fnt.getlength(part)) + 4
        crop = full.crop((0, 0, min(full.width, wpx + 8), full.height))
        x = W / 2 - full.width / 2
        c.alpha_composite(crop, (int(x), int(y0 + li * 82 - full.height / 2)))
    if P.get("source"): place(c, fit_txt(P["source"], F_SEMI, 32, SOFT, 900), W / 2, y0 + len(lines) * 82 + 40, alpha=f * ease_out(prog(t, .6, .3)))
def quote_sfx(S): return [(0, "whoosh")]

TYPES = {k: (globals()[k], globals()[k + "_sfx"]) for k in ["hook_gauge", "hook_number", "hook_text", "big_fact", "icons", "quiz", "line_chart", "bars", "versus", "drop_bar", "cards", "poll", "true_false", "split", "recap3", "photo", "headline", "repercussao", "quote"]}


# ---- cta (final, por plataforma)
def cta(c, t, dur, version):
    """assinatura final (~3 s): logo + @ + uma linha, sem botão nem cursor"""
    f = min(1, ease_out(t / .2)) * min(1, ease_out((dur - t) / .2) if dur - t < .2 else 1)
    place(c, logo_mid(), W / 2, 700, alpha=f, scale=.94 + .06 * ease_out(prog(t, 0, .5)))
    place(c, txt("@brasilem3", F_BLACK, 64, WHITE), W / 2, 930, alpha=f * ease_out(prog(t, .2, .3)))
    place(c, txt("o que importa, em 30 segundos", F_MED, 40, SOFT), W / 2, 1005, alpha=f * ease_out(prog(t, .35, .3)))
_LOGO_MID = None
def logo_mid():
    global _LOGO_MID
    if _LOGO_MID is None: _LOGO_MID = logo_disc(300)
    return _LOGO_MID
def cta_sfx(): return [(0.25, "ding_soft")]

# ======================= frames =======================
def frame(TL, si, t):
    if si == "cta": T = TL.cta_start + t
    else: T = TL.start[si] + t
    c = (BG if si == "cta" else bg_for(TL.scenes[si])).copy()
    if si == "cta": cta(c, t, TL.cta_dur, TL.version)
    else:
        S = TL.scenes[si]; TYPES[S.type][0](c, t, S)
    chrome(c, T, TL)
    draw_caption(c, T, TL)
    if si != "cta" and TL.scenes[si].type == "drop_bar" and .08 < t < .5:
        amp = 16 * (1 - prog(t, .08, .42)); c = c.transform(c.size, Image.AFFINE, (1, 0, -amp * math.sin(t * 90), 0, 1, -amp * math.cos(t * 70)), fillcolor=NAVY_D + (255,))
    return c.convert("RGB")

def render_part(args):
    spec_path, version, si = args
    spec, voz = load(spec_path); TL = Timeline(spec, voz, version)
    dur = TL.cta_dur if si == "cta" else TL.scenes[si].dur
    od = os.path.join(ROOT, "out", spec["id"], "cenas"); os.makedirs(od, exist_ok=True)
    name = f"cta_{version}" if si == "cta" else f"s{si}"
    tmp, final = f"{od}/{name}.tmp.mp4", f"{od}/{name}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for k in range(int(round(dur * FPS))): p.stdin.write(frame(TL, si, k / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit("falha " + name)
    os.replace(tmp, final); return final

def load(spec_path):
    spec = json.load(open(spec_path))
    voz = json.load(open(os.path.join(ROOT, "out", spec["id"], "voz", "voz.json")))
    return spec, voz

def timeline_json(spec_path):
    spec, voz = load(spec_path); out = {}
    for v in ("ig", "yt"):
        TL = Timeline(spec, voz, v)
        out[v] = {"start": TL.start, "durs": [s.dur for s in TL.scenes], "cta_start": TL.cta_start, "cta_dur": TL.cta_dur, "total": TL.total,
                  "sfx": [(TL.start[i] + tt, e) for i, S in enumerate(TL.scenes) for tt, e in TYPES[S.type][1](S)] + [(TL.cta_start + tt, e) for tt, e in cta_sfx()],
                  "voice": [(f"s{i}", TL.start[i] + S.off1) for i, S in enumerate(TL.scenes) if S.v1] + [(f"s{i}b", TL.start[i] + S.off2) for i, S in enumerate(TL.scenes) if S.v2] + [(f"cta_{v}", TL.cta_start + TL.cta_off)],
                  "captions": TL.captions}
    od = os.path.join(ROOT, "out", spec["id"]); json.dump(out, open(f"{od}/timeline.json", "w"), ensure_ascii=False, indent=1)
    return out

if __name__ == "__main__":
    spec_path, mode = sys.argv[1], sys.argv[2]
    spec, voz = load(spec_path); TL = Timeline(spec, voz, "ig")
    if mode == "preview":
        for i, S in enumerate(TL.scenes):
            if S.dur > 5.5: print(f"AVISO: cena {i} ({S.type}) tem {S.dur:.1f}s — divida a fala em duas cenas (máx. ~5 s parada)")
        print(f"duração total: {TL.total:.1f}s")
        md = TL.spec.get("min_dur") if hasattr(TL, "spec") else None
        if md and TL.total < md:
            print(f"AVISO: vídeo com {TL.total:.1f}s, abaixo do mínimo de {md}s deste spec (TikTok só remunera vídeos com mais de 1 minuto) — acrescente uma cena com informação nova, nunca silêncio")
        shots = [(0, 0.0)]  # primeiro quadro: precisa estar cheio e sem cabeçalho
        for i, S in enumerate(TL.scenes):
            shots += [(i, min(S.dur - .3, S.dur * .45)), (i, S.dur - .35)]
        shots.append(("cta", min(2.0, TL.cta_dur - 0.4)))
        ims = [frame(TL, si, t).resize((270, 480)) for si, t in shots]
        cols = 6; rows = math.ceil(len(ims) / cols); sheet = Image.new("RGB", (270 * cols, 480 * rows))
        for k, im in enumerate(ims): sheet.paste(im, ((k % cols) * 270, (k // cols) * 480))
        p = os.path.join(ROOT, "out", spec["id"], "preview.png"); sheet.save(p); print(p)
    elif mode == "render":
        from multiprocessing import Pool
        jobs = [(spec_path, "ig", i) for i in range(len(TL.scenes))] + [(spec_path, "ig", "cta"), (spec_path, "yt", "cta")]
        with Pool(max(1, os.cpu_count() or 1)) as pool: print(pool.map(render_part, jobs))
        timeline_json(spec_path)
