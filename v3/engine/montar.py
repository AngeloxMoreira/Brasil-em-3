"""Monta o Reel a partir do roteiro e da narração.

uso: python3 engine/montar.py producao/AAAA-MM-DD/<slot>
     (a pasta precisa ter roteiro.json e a narração: narracao.wav + narracao_tempos.json
      gerados por engine/narrar.py com a voz clonada, ou um áudio gravado narracao.*)

Saída na mesma pasta:
  video.mp4       1080x1920, 30 fps, H.264 + AAC (serve para Instagram, TikTok e YouTube)
  capa.jpg        capa do Reel
  previa.jpg      folha com um quadro de cada cena (para conferir)
  relatorio.json  duração, modo de sincronia e avisos
"""
import glob, json, os, re, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from alinhar import sincronizar, duracao, alinhar_transcricao

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
CAUDA = 0.8  # segundos de respiro no fim


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"falhou: {' '.join(cmd[:4])}…\n{r.stderr[-1500:]}")
    return r


def tratar_voz(entrada, saida):
    """limpa e nivela a narração: corta silêncio do começo/fim, tira ronco grave, volume padrão de rede social (-14 LUFS)"""
    filtros = ",".join([
        "highpass=f=80",
        "afftdn=nf=-25",
        "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.12",
        "areverse",
        "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.25",
        "areverse",
        "acompressor=threshold=-20dB:ratio=3:attack=5:release=120",
        "loudnorm=I=-14:TP=-1.5:LRA=9",
    ])
    sh(["ffmpeg", "-y", "-i", entrada, "-af", filtros, "-ar", str(SR), "-ac", "1", saida])


def tratar_voz_clonada(entrada, saida):
    """narração da voz clonada: só tira grave e nivela o volume, SEM cortar nada (os tempos já estão medidos)"""
    sh(["ffmpeg", "-y", "-i", entrada, "-af", "highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", str(SR), "-ac", "1", saida])


def sincronia_clonada(tempos, falas):
    """palavras do roteiro com os tempos medidos pelo narrar.py, cena a cena"""
    pal, inicios, notas = [], [], []
    for f, c in zip(falas, tempos["cenas"]):
        inicios.append(c["ini"])
        if not f:
            continue
        ww = [tuple(w) for w in c["palavras"]]
        if ww:
            ps, cob = alinhar_transcricao(f, ww)
        else:
            ws = f.split(); ps, cob = [(w, c["ini"] + k * 0.35, c["ini"] + (k + 1) * 0.35) for k, w in enumerate(ws)], 0.0
        pal += ps; notas.append(cob)
    cob = sum(notas) / max(1, len(notas))
    return {"modo": "voz_clonada", "cobertura": round(cob, 3), "palavras": pal}, inicios


def whoosh(d=0.42, g=0.22):
    rng = np.random.default_rng(3)
    n = int(d * SR); t = np.linspace(0, 1, n)
    x = rng.standard_normal(n)
    # passa-baixa que abre ao longo do tempo
    y = np.zeros(n); acc = 0.0
    ks = 1 - np.exp(-2 * np.pi * np.geomspace(300, 5000, n) / SR)
    for i in range(n):
        acc += ks[i] * (x[i] - acc); y[i] = acc
    y *= np.sin(np.pi * t) ** 2
    return y / (np.abs(y).max() + 1e-9) * g


def trilha_efeitos(dur, inicios, saida):
    buf = np.zeros(int((dur + 1) * SR))
    w = whoosh()
    for t in inicios:
        a = max(0, int((t - 0.18) * SR))
        buf[a:a + len(w)] += w[: len(buf) - a]
    sf.write(saida, buf.astype(np.float32), SR)


def abs_img(pasta, caminho):
    if not caminho:
        return caminho
    if caminho.startswith(("http://", "https://", "file://")):
        return caminho
    p = caminho if os.path.isabs(caminho) else os.path.join(pasta, caminho)
    if not os.path.exists(p):
        p2 = os.path.join(ROOT, caminho)
        if os.path.exists(p2):
            p = p2
        else:
            raise SystemExit(f"imagem não encontrada: {caminho}")
    return "file://" + os.path.abspath(p)


def main(pasta):
    pasta = os.path.abspath(pasta)
    spec = json.load(open(os.path.join(pasta, "roteiro.json"), encoding="utf-8"))
    cenas = spec["cenas"]
    falas = [c.get("fala", "").strip() for c in cenas]
    voz = os.path.join(pasta, "narracao_tratada.wav")
    ftempos = os.path.join(pasta, "narracao_tempos.json")
    if os.path.exists(ftempos) and os.path.exists(os.path.join(pasta, "narracao.wav")):
        tempos = json.load(open(ftempos, encoding="utf-8"))
        if len(tempos["cenas"]) != len(cenas) or [c.get("fala", "") for c in tempos["cenas"]] != falas:
            raise SystemExit("o roteiro mudou depois da narração: rode de novo python3 engine/narrar.py nesta pasta")
        tratar_voz_clonada(os.path.join(pasta, "narracao.wav"), voz)
        sinc, inicios = sincronia_clonada(tempos, falas)
        pal = sinc["palavras"]
    else:
        audios = [f for f in glob.glob(os.path.join(pasta, "narracao.*"))
                  if not f.endswith((".tmp", "_tratada.wav", ".json"))]
        if not audios:
            raise SystemExit("falta a narração: rode python3 engine/narrar.py nesta pasta (voz clonada)")
        tratar_voz(audios[0], voz)
        texto = " ".join(f for f in falas if f)
        sinc = sincronizar(texto, voz)
        pal = sinc["palavras"]
        # início de cada cena = primeira palavra da sua fala
        idx, inicios = 0, []
        for f in falas:
            n = len(f.split())
            inicios.append(pal[idx][1] if n and idx < len(pal) else (inicios[-1] if inicios else 0.0))
            idx += n
    dvoz = duracao(voz)
    inicios[0] = 0.0
    inicios = [max(0.0, t - 0.08) if i else 0.0 for i, t in enumerate(inicios)]
    dur = round(dvoz + CAUDA, 2)

    dados = {k: spec.get(k) for k in ("editoria", "data", "ordem", "destaques")}
    dados.update({"fps": 30, "dur": dur, "palavras": [{"w": w, "s": round(s, 3), "e": round(e, 3)} for w, s, e in pal], "cenas": []})
    for i, c in enumerate(cenas):
        c2 = {k: v for k, v in c.items() if k != "fala"}
        c2["ini"] = round(inicios[i], 3)
        c2["fim"] = round(inicios[i + 1] if i + 1 < len(cenas) else dur, 3)
        if c2.get("imagem"):
            c2["imagem"] = abs_img(pasta, c2["imagem"])
        dados["cenas"].append(c2)
    if spec.get("capa"):
        dados["capa"] = dict(spec["capa"])
        if dados["capa"].get("imagem"):
            dados["capa"]["imagem"] = abs_img(pasta, dados["capa"]["imagem"])
    dj = os.path.join(pasta, "dados.json")
    json.dump(dados, open(dj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    js = os.path.join(ROOT, "engine", "quadros.js")
    mudo = os.path.join(pasta, "mudo.mp4")
    print(f"renderizando {dur:.1f} s ({len(cenas)} cenas, sincronia: {sinc['modo']})…", flush=True)
    subprocess.run(["node", js, dj, mudo], check=True)
    sfx = os.path.join(pasta, "efeitos.wav")
    trilha_efeitos(dur, inicios[1:], sfx)
    final = os.path.join(pasta, "video.mp4")
    sh(["ffmpeg", "-y", "-i", mudo, "-i", voz, "-i", sfx, "-filter_complex",
        f"[1:a]apad=whole_dur={dur}[v];[v][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", str(dur),
        "-movflags", "+faststart", final])
    subprocess.run(["node", js, dj, os.path.join(pasta, "capa.jpg"), "capa"], check=True)
    meios = [round((dados["cenas"][i]["ini"] + dados["cenas"][i]["fim"]) / 2, 2) for i in range(len(cenas))]
    meios = [0.6] + meios[1:]
    subprocess.run(["node", js, dj, os.path.join(pasta, "previa.jpg"), "previa", ",".join(map(str, meios))], check=True)
    for f in (mudo, sfx):
        os.remove(f)

    avisos = []
    if sinc["modo"] == "voz_clonada":
        if sinc["cobertura"] < 0.8:
            avisos.append(f"a voz bate só {sinc['cobertura']:.0%} com o roteiro: ouça o vídeo e refaça as cenas com conferência baixa")
    elif sinc["modo"] != "transcricao":
        avisos.append(sinc.get("aviso", "sincronia aproximada"))
    elif sinc.get("cobertura", 1) < 0.8:
        avisos.append(f"a narração bate só {sinc['cobertura']:.0%} com o roteiro: confira a legenda (o dono pode ter mudado o texto)")
    if dur < 45:
        avisos.append(f"vídeo curto ({dur:.0f} s); o alvo é ~60 s")
    if dur > 75:
        avisos.append(f"vídeo longo ({dur:.0f} s); o alvo é ~60 s")
    for i, c in enumerate(dados["cenas"]):
        d = c["fim"] - c["ini"]
        if d > 9 and c["tipo"] not in ("numero", "final"):
            avisos.append(f"cena {i + 1} ({c['tipo']}) fica {d:.1f} s parada: considere dividir")
    rel = {"duracao": dur, "sincronia": sinc["modo"], "cenas": [{"tipo": c["tipo"], "ini": c["ini"], "fim": c["fim"]} for c in dados["cenas"]],
           "avisos": avisos, "transcrito": sinc.get("transcrito")}
    json.dump(rel, open(os.path.join(pasta, "relatorio.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in rel.items() if k != "transcrito"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
