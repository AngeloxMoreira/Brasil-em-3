"""Baixa a foto principal de uma matéria da Agência Brasil, só se o crédito for da própria Agência Brasil.

Uso: python3 engine/fotos.py <url da matéria em agenciabrasil.ebc.com.br> <nome>
Saída: assets/fotos/<nome>.jpg e o crédito impresso (vai no campo "credit" da cena photo).

A Agência Brasil autoriza a reprodução jornalística com crédito "Fotógrafo/Agência Brasil".
Fotos de agências parceiras (Reuters, AFP, AP, EFE...) ou com "direitos reservados" NÃO podem ser usadas: o script recusa.
Depois de baixar, abra a imagem com Read: não use foto em que uma pessoa apareça em destaque (rosto identificável).
"""
import html, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROIBIDO = re.compile(r"reuters|afp|\bap\b|associated press|efe|getty|direitos reservados|epa|ansa|xinhua", re.I)


def get(url, out=None):
    cmd = ["curl", "-sL", "-m", "30", "-A", "BrasilEm3/1.0 (canal de noticias; credita a Agencia Brasil)", url]
    if out:
        cmd += ["-o", out, "-w", "%{http_code}"]
        return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def main(url, nome):
    if "agenciabrasil.ebc.com.br" not in url:
        raise SystemExit("Use só matérias de agenciabrasil.ebc.com.br")
    page = get(url)
    m = re.search(r'<figcaption class="credito-foto[^"]*">\s*(.*?)</figcaption>', page, re.S)
    credit = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip(" ©.\n") if m else ""
    plain = credit.lower().replace("ê", "e")
    if not credit or "agencia brasil" not in plain or PROIBIDO.search(credit):
        raise SystemExit(f"RECUSADA: crédito '{credit or 'não encontrado'}' não é da Agência Brasil")
    og = re.search(r'og:image" content="([^"]+)"', page)
    if not og:
        raise SystemExit("RECUSADA: matéria sem foto")
    src = html.unescape(og.group(1))
    orig = re.search(r"(https://agenciabrasil\.ebc\.com\.br/sites/default/files/[^?]+)", src)
    os.makedirs(os.path.join(ROOT, "assets", "fotos"), exist_ok=True)
    out = os.path.join(ROOT, "assets", "fotos", f"{nome}.jpg")
    tmp = out + ".dl"
    ok = False
    for cand in ([orig.group(1)] if orig else []) + [src]:
        if get(cand, tmp) == "200" and os.path.getsize(tmp) > 20000:
            ok = True
            break
    if not ok:
        raise SystemExit("RECUSADA: não consegui baixar a imagem")
    from PIL import Image
    im = Image.open(tmp).convert("RGB")
    if im.width < 900:
        os.remove(tmp)
        raise SystemExit(f"RECUSADA: foto pequena demais ({im.width}px)")
    im.save(out, quality=92)
    os.remove(tmp)
    meta = {"src": f"assets/fotos/{nome}.jpg", "credit": credit, "materia": url, "largura": im.width, "altura": im.height}
    json.dump(meta, open(out.replace(".jpg", ".json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
