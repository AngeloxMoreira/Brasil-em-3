"""Confere um roteiro antes de narrar.

uso: python3 engine/conferir_roteiro.py producao/AAAA-MM-DD/<slot>
Também (re)gera o roteiro.md (texto corrido da narração) a partir do roteiro.json.
"""
import json, os, re, sys

PROIBIDAS = ["vamos checar", "comenta aí", "segue a gente", "e você?", "fica ligado", "você sabia", "neste vídeo",
             "confira", "não perca", "isso mesmo!", "mas não é bem assim", "bora"]
TIPOS = {"gancho", "print", "foto", "numero", "citacao", "final"}


def main(pasta):
    spec = json.load(open(os.path.join(pasta, "roteiro.json"), encoding="utf-8"))
    cenas, erros, avisos = spec.get("cenas", []), [], []
    for k in ("id", "slot", "ordem", "editoria", "data"):
        if not spec.get(k):
            erros.append(f"falta o campo '{k}'")
    if not cenas or cenas[0].get("tipo") != "gancho":
        erros.append("a primeira cena precisa ser 'gancho'")
    if cenas and cenas[-1].get("tipo") != "final":
        avisos.append("a última cena normalmente é 'final'")
    for i, c in enumerate(cenas, 1):
        t = c.get("tipo")
        if t not in TIPOS:
            erros.append(f"cena {i}: tipo '{t}' não existe ({', '.join(sorted(TIPOS))})")
        if not c.get("fala", "").strip():
            erros.append(f"cena {i}: sem fala")
        if t in ("print", "foto") and not c.get("imagem"):
            erros.append(f"cena {i} ({t}): sem imagem")
        if c.get("imagem") and not os.path.exists(os.path.join(pasta, c["imagem"])):
            erros.append(f"cena {i}: imagem não encontrada: {c['imagem']}")
        if t == "print" and not c.get("veiculo"):
            erros.append(f"cena {i} (print): falta 'veiculo' (nome do veículo e data)")
        if t == "foto" and not c.get("credito"):
            erros.append(f"cena {i} (foto): falta 'credito'")
        if t == "numero" and not c.get("numero"):
            erros.append(f"cena {i} (numero): falta 'numero'")
        if t == "citacao" and not (c.get("citacao") and c.get("autor")):
            erros.append(f"cena {i} (citacao): falta 'citacao' ou 'autor'")
        if i > 1 and cenas[i - 2].get("tipo") == t and t not in ("foto",):
            avisos.append(f"cenas {i - 1} e {i} são do mesmo tipo ({t})")
        n = len(c.get("fala", "").split())
        if n > 26:
            avisos.append(f"cena {i}: fala longa ({n} palavras, ~{n / 2.4:.0f} s) — considere dividir")
    texto = " ".join(c.get("fala", "") for c in cenas)
    np_ = len(texto.split())
    if not 125 <= np_ <= 160:
        avisos.append(f"{np_} palavras (~{np_ / 2.4:.0f} s); o alvo é 135–150 (~60 s com a voz clonada)")
    if texto.count("!") > 1:
        avisos.append("mais de uma exclamação")
    low = texto.lower()
    for f in PROIBIDAS:
        if f in low:
            erros.append(f"frase proibida: '{f}'")
    if len(cenas[0].get("fala", "").split()) > 14 if cenas else False:
        avisos.append("o gancho passa de 14 palavras: o fato precisa vir rápido")
    # texto corrido da narração
    hora = spec.get("slot", "").replace("h", "h")
    titulo = re.sub(r"[*_]", "", (spec.get("capa") or {}).get("titulo") or cenas[0].get("titulo", "")).replace("|", " ")
    md = [f"# {hora} — {titulo}"] + [c.get("fala", "").strip() for c in cenas if c.get("fala")]
    open(os.path.join(pasta, "roteiro.md"), "w", encoding="utf-8").write("\n\n".join(md) + "\n")
    print(f"{np_} palavras · {len(cenas)} cenas · ~{np_ / 2.4:.0f} s estimados")
    for a in avisos:
        print("AVISO:", a)
    for e in erros:
        print("ERRO:", e)
    print("ROTEIRO OK" if not erros else "CORRIJA OS ERROS")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main(sys.argv[1])
